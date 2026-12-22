"""Optional local OpenAI-style adapter for offline HF weights."""

import argparse
import json
import os
import select
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def serve(model_dir, port, alias, threads):
    import torch
    from transformers import (
        AutoModelForCausalLM,
        AutoTokenizer,
        StoppingCriteria,
        StoppingCriteriaList,
    )

    torch.set_num_threads(threads)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(
        model_dir, local_files_only=True, trust_remote_code=False
    )
    model = (
        AutoModelForCausalLM.from_pretrained(
            model_dir,
            local_files_only=True,
            trust_remote_code=False,
            torch_dtype=torch.float16 if device == "cuda" else torch.float32,
        )
        .to(device)
        .eval()
    )
    gate = threading.Lock()
    print(
        f"Local model loaded: {alias}, device={device}, threads={threads}", flush=True
    )

    class StopResponse(StoppingCriteria):
        def __init__(self, connection, offset):
            self.connection = connection
            self.offset = offset

        def __call__(self, input_ids, scores, **kwargs):
            try:
                if select.select([self.connection], [], [], 0)[
                    0
                ] and not self.connection.recv(1, socket.MSG_PEEK):
                    return True
            except OSError:
                return True
            # Inspect only generated tokens; finish once a complete JSON object exists.
            generated = input_ids[0, self.offset :]
            if len(generated) % 4 == 0:
                text = tokenizer.decode(generated, skip_special_tokens=True)
                start = text.find("{")
                if start >= 0:
                    try:
                        value, _ = json.JSONDecoder().raw_decode(text[start:])
                        if isinstance(value, dict):
                            return True
                    except ValueError:
                        pass
            return False

    class Handler(BaseHTTPRequestHandler):
        def send_json(self, status, data):
            raw = json.dumps(data, ensure_ascii=False).encode()
            try:
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

        def do_GET(self):
            if self.path == "/v1/models":
                self.send_json(200, {"data": [{"id": alias}]})
            else:
                self.send_json(404, {"error": "not found"})

        def do_POST(self):
            if self.path != "/v1/chat/completions":
                self.send_json(404, {"error": "not found"})
                return
            try:
                size = int(self.headers["Content-Length"])
                if not 0 < size <= 1_000_000:
                    raise ValueError("request size")
                body = json.loads(self.rfile.read(size))
                messages = body["messages"]
                if body.get("model") != alias or not isinstance(messages, list):
                    raise ValueError("model")
                max_tokens = min(
                    2048,
                    max(
                        1,
                        int(
                            body.get(
                                "max_tokens", body.get("max_completion_tokens", 512)
                            )
                        ),
                    ),
                )
                if not gate.acquire(blocking=False):
                    self.send_json(429, {"error": "local model busy"})
                    return
                try:
                    text = tokenizer.apply_chat_template(
                        messages, tokenize=False, add_generation_prompt=True
                    )
                    inputs = tokenizer(text, return_tensors="pt").to(device)
                    n = int(inputs.input_ids.shape[-1])
                    if n + max_tokens > 16384:
                        raise ValueError("context length")
                    with torch.inference_mode():
                        output = model.generate(
                            **inputs,
                            max_new_tokens=max_tokens,
                            do_sample=False,
                            temperature=None,
                            top_p=None,
                            top_k=None,
                            pad_token_id=tokenizer.eos_token_id,
                            stopping_criteria=StoppingCriteriaList(
                                [StopResponse(self.connection, n)]
                            ),
                        )
                    new = output[0, n:]
                    answer = tokenizer.decode(new, skip_special_tokens=True)
                    self.send_json(
                        200,
                        {
                            "choices": [
                                {"message": {"role": "assistant", "content": answer}}
                            ],
                            "usage": {
                                "prompt_tokens": n,
                                "completion_tokens": int(new.shape[-1]),
                                "total_tokens": n + int(new.shape[-1]),
                            },
                        },
                    )
                finally:
                    gate.release()
            except (ValueError, KeyError, TypeError):
                self.send_json(400, {"error": "invalid model request"})
            except (RuntimeError, OSError):
                self.send_json(500, {"error": "local inference failed"})

    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8015)
    parser.add_argument("--alias", default="qwen-local")
    parser.add_argument("--threads", type=int, default=min(8, os.cpu_count() or 4))
    args = parser.parse_args()
    serve(args.model_dir, args.port, args.alias, args.threads)
