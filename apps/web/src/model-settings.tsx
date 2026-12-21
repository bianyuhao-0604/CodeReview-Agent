import { useState } from "react";

export type Settings = {
  provider: string;
  base_url: string;
  model: string;
  reasoning_effort: string;
  reasoning_supported: boolean;
  reasoning_mode: string;
  token_limit_field: string;
  max_tokens: number;
  configured?: boolean;
  requires_key?: boolean;
  api_key?: string;
};

export type Preset = {
  id: string;
  name: string;
  provider: string;
  base_url: string;
  region: string;
  token_limit_field: string;
};

export const defaults: Settings = {
  provider: "mock", base_url: "https://api.openai.com/v1", model: "mock-v1",
  reasoning_effort: "auto", reasoning_supported: false, reasoning_mode: "unknown",
  token_limit_field: "auto", max_tokens: 8192,
};

const protocols = [
  ["mock", "Demo / Mock"], ["openai_compatible", "OpenAI Chat Completions"],
  ["openai_responses", "OpenAI Responses"], ["anthropic", "Anthropic Messages"],
  ["gemini", "Google Gemini GenerateContent"],
];

const capabilityModes: Record<string, [string,string][]> = {
  openai_compatible: [
    ["effort", "OpenAI reasoning_effort（low / medium / high）"],
    ["deepseek", "DeepSeek thinking + reasoning_effort（medium 映射 high）"],
    ["qwen_budget", "Qwen enable_thinking + thinking_budget"],
    ["thinking_toggle", "仅 enable_thinking（不区分深度）"],
  ],
  openai_responses: [["effort", "Responses reasoning.effort"]],
  anthropic: [
    ["claude_adaptive", "Claude adaptive thinking + output_config.effort"],
    ["claude_budget", "Claude extended thinking token budget"],
  ],
  gemini: [
    ["gemini_level", "Gemini thinkingLevel"],
    ["gemini_budget", "Gemini thinkingBudget"],
  ],
};

type Api = <T>(path: string, method?: string, body?: unknown) => Promise<T>;

export function ModelSettingsDialog({initial, presets, api, onSaved, onClose}: {
  initial: Settings; presets: Preset[]; api: Api; onSaved: (settings: Settings) => void; onClose: () => void;
}) {
  const [draft,setDraft] = useState<Settings>({...defaults,...initial,api_key:""});
  const [presetId,setPresetId] = useState(presets.find(p=>p.base_url===initial.base_url && p.provider===initial.provider)?.id || "");
  const [available,setAvailable] = useState<string[]>([]);
  const [notice,setNotice] = useState("");
  const [error,setError] = useState("");
  const [busy,setBusy] = useState(false);

  const update = (patch: Partial<Settings>) => setDraft(value=>({...value,...patch}));
  function changeEndpoint(patch: Partial<Settings>) {
    update({model:"",...patch,api_key:"",configured:false,reasoning_mode:"unknown",reasoning_supported:false,reasoning_effort:"auto"});
    setAvailable([]);
    setNotice("");
  }
  function choosePreset(id: string) {
    setPresetId(id);
    const preset=presets.find(p=>p.id===id);
    if(preset) changeEndpoint({provider:preset.provider,base_url:preset.base_url,token_limit_field:preset.token_limit_field});
  }
  async function save() {
    const saved=await api<Settings>("/session/model-settings","PUT",draft);
    setDraft({...saved,api_key:""});
    onSaved(saved);
    return saved;
  }
  async function action(fn:()=>Promise<void>) {
    setBusy(true);setError("");setNotice("");
    try { await fn(); } catch(e) { setError(e instanceof Error?e.message:String(e)); }
    finally { setBusy(false); }
  }
  const modes=capabilityModes[draft.provider] || [];
  const local = /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])(?::\d+)?(?:\/|$)/i.test(draft.base_url) && draft.provider==="openai_compatible";
  return <div className="overlay"><section className="modal model-modal" role="dialog" aria-modal="true" aria-label="模型设置">
    <div className="toolbar"><h2>模型设置</h2><div className="spacer"/><button aria-label="关闭模型设置" onClick={onClose}>✕</button></div>
    <label>服务商预设<select value={presetId} onChange={e=>choosePreset(e.target.value)}>
      <option value="">自定义 / Demo</option>
      {["国内","国际","本地"].map(region=><optgroup key={region} label={region}>{presets.filter(p=>p.region===region).map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</optgroup>)}
    </select></label>
    <label>API 协议<select value={draft.provider} onChange={e=>{setPresetId("");changeEndpoint({provider:e.target.value,model:e.target.value==="mock"?"mock-v1":"",token_limit_field:"auto"})}}>
      {protocols.map(([id,label])=><option key={id} value={id}>{label}</option>)}
    </select></label>
    {draft.provider!=="mock"&&<>
      <label>Base URL<input type="url" value={draft.base_url} onChange={e=>{setPresetId("");update({base_url:e.target.value,api_key:"",configured:false});setAvailable([])}}/></label>
      <label>API Key<input type="password" autoComplete="off" value={draft.api_key||""} placeholder={local?"本地服务可留空":draft.configured?"已配置":"输入当前服务商 API Key"} onChange={e=>update({api_key:e.target.value})}/></label>
      <div className="model-field"><label>模型 ID<input list="provider-models" value={draft.model} placeholder="输入模型 ID 或从列表选择" onChange={e=>update({model:e.target.value,reasoning_mode:"unknown",reasoning_supported:false,reasoning_effort:"auto"})}/></label>
      <button disabled={busy} onClick={()=>void action(async()=>{await save();const result=await api<{models:string[]}>("/providers/models");setAvailable(result.models);setNotice(result.models.length?"已获取 "+result.models.length+" 个模型，请选择或输入模型 ID":"服务未返回模型列表，请手动输入模型 ID")})}>获取模型列表</button></div>
      <datalist id="provider-models">{available.map(id=><option key={id} value={id}/>)}</datalist>
      <p className="model-hint">模型列表取决于账户权限与服务商接口。支持手动输入完整 ID 或部署 ID。</p>
      <label>推理能力声明<select value={draft.reasoning_mode==="unknown"&&draft.reasoning_supported?"effort":draft.reasoning_mode} onChange={e=>update({reasoning_mode:e.target.value,reasoning_supported:false,reasoning_effort:e.target.value==="unknown"?"auto":draft.reasoning_effort})}>
        <option value="unknown">未知 / 使用模型默认值</option>{modes.map(([id,label])=><option key={id} value={id}>{label}</option>)}
      </select></label>
      <label>推理强度<select value={draft.reasoning_effort} disabled={draft.reasoning_mode==="unknown"&&!draft.reasoning_supported} onChange={e=>update({reasoning_effort:e.target.value})}>{["auto","low","medium","high"].map(x=><option key={x}>{x}</option>)}</select></label>
      <p className="model-hint">按模型官方能力选择协议和推理参数；auto 使用供应商默认配置。仅支持开关的模型无法细分强度。</p>
      <label>最大输出 Token（含部分模型的推理 Token）<input type="number" min={2048} max={65536} step={1024} value={draft.max_tokens} onChange={e=>update({max_tokens:Number(e.target.value)})}/></label>
      {draft.provider==="openai_compatible"&&<label>输出上限字段<select value={draft.token_limit_field} onChange={e=>update({token_limit_field:e.target.value})}>
        <option value="auto">自动选择</option><option value="max_tokens">max_tokens</option><option value="max_completion_tokens">max_completion_tokens</option>
      </select></label>}
    </>}
    <p>Embedding：本地 Hash Token · 128 维。远程模型会接收必要代码片段，请选择可信端点。</p>
    <div className="toolbar"><button className="primary" disabled={busy} onClick={()=>void action(async()=>{await save();setNotice("设置已保存")})}>保存</button>
    <button disabled={busy} onClick={()=>void action(async()=>{await save();const result=await api<{message:string}>("/providers/test","POST");setNotice(result.message)})}>测试连接</button>
    <button disabled={busy} onClick={()=>void action(async()=>{await api("/session/credentials","DELETE");update({api_key:"",configured:false});onSaved({...initial,configured:false,api_key:""});setNotice("密钥已清除")})}>清除密钥</button></div>
    {error&&<p role="alert" className="error">{error}</p>}{notice&&<p role="status">{notice}</p>}
  </section></div>;
}


