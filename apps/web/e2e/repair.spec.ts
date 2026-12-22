import {test,expect} from "@playwright/test";
test("repair workbench generates a patch and records actual blocked status",async({page})=>{
 await page.goto("/");
 await page.getByRole("button",{name:"自动修复",exact:true}).click();
 await page.getByLabel("Benchmark 场景").selectOption("ui-mobile");
 await page.getByRole("button",{name:"开始修复"}).click();
 await expect(page.getByText("统一 Diff",{exact:true})).toBeVisible();
 await expect(page.locator(".repair-diff")).toContainText("client/src/layout.ts",{timeout:30000});
 await expect(page.getByRole("link",{name:"下载补丁"})).toBeVisible();
 await expect(page.getByText("apply_patch_in_sandbox",{exact:false})).toBeVisible();
 if(process.env.REPAIR_SCREENSHOT)await page.screenshot({path:process.env.REPAIR_SCREENSHOT,fullPage:true});
});
