import {test,expect} from "@playwright/test";

test("provider catalog and protocol configuration",async({page})=>{
  await page.goto("/");
  await page.getByRole("button",{name:"模型设置",exact:true}).click();
  const dialog=page.getByRole("dialog",{name:"模型设置"});
  const presets=dialog.getByLabel("服务商预设");
  await presets.selectOption("anthropic");
  await expect(dialog.getByLabel("API 协议")).toHaveValue("anthropic");
  await expect(dialog.getByLabel("Base URL")).toHaveValue("https://api.anthropic.com/v1");
  await dialog.getByLabel("模型 ID").fill("claude-test");
  await dialog.getByLabel("推理能力声明").selectOption("claude_adaptive");
  await dialog.getByLabel("推理强度").selectOption("medium");
  await dialog.getByRole("button",{name:"保存",exact:true}).click();
  await expect(dialog.getByRole("status")).toContainText("设置已保存");
  await presets.selectOption("gemini");
  await expect(dialog.getByLabel("API 协议")).toHaveValue("gemini");
  await expect(dialog.getByLabel("推理能力声明")).toHaveValue("unknown");
  await presets.selectOption("qwen");
  await expect(dialog.getByLabel("API 协议")).toHaveValue("openai_compatible");
  await expect(dialog.getByLabel("Base URL")).toHaveValue("https://dashscope.aliyuncs.com/compatible-mode/v1");
  await presets.selectOption("ollama");
  await expect(dialog.getByLabel("Base URL")).toHaveValue("http://127.0.0.1:11434/v1");
  await expect(dialog.getByLabel("API Key")).toHaveAttribute("placeholder","本地服务可留空");
  await dialog.getByLabel("API 协议").selectOption("mock");
  await dialog.getByRole("button",{name:"保存",exact:true}).click();
  await expect(dialog.getByRole("status")).toContainText("设置已保存");
});

