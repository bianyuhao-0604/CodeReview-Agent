import {test,expect} from "@playwright/test";
test("uploaded project is available in repair workbench",async({page})=>{
 const created=await page.request.post("/api/v1/projects/snippet",{data:{name:"Phase3 test",file_path:"app.py",content:"def f():\n    return 1"}});
 expect(created.ok()).toBeTruthy();
 const project=await created.json();
 await page.goto("/");
 await page.getByRole("button",{name:"自动修复",exact:true}).click();
 await page.getByLabel("修复来源").selectOption("uploaded");
 await page.getByLabel("选择已上传项目").selectOption(project.id);
 await page.getByLabel("修复需求").fill("Return 2");
 await page.getByRole("button",{name:"开始修复"}).click();
 await expect(page.getByText("blocked",{exact:true}).first()).toBeVisible({timeout:30000});
 await expect(page.getByText(/Uploaded repairs require a configured real model/)).toBeVisible();
 await page.request.delete("/api/v1/projects/"+project.id);
});
