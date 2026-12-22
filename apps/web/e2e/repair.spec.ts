import {test,expect} from "@playwright/test";
test("repair workbench displays actual execution results and exports",async({page})=>{
 if(process.env.REPAIR_EXPECT_VERIFIED)test.setTimeout(360000);
 await page.goto("/");
 await page.getByRole("button",{name:"自动修复",exact:true}).click();
 await expect(page.getByLabel("Benchmark 场景").locator("option")).toHaveCount(20);
 await expect(page.getByLabel("实验策略").locator("option")).toHaveCount(4);
 await page.getByLabel("Benchmark 场景").selectOption("ui-mobile");
 await page.getByLabel("实验策略").selectOption("direct");
 await page.getByLabel("实验策略").selectOption("multi");
 await page.getByRole("button",{name:"开始修复"}).click();
 await expect(page.getByText("统一 Diff",{exact:true})).toBeVisible();
 await expect(page.getByLabel("修复补丁")).toContainText("client/src/layout.ts",{timeout:process.env.REPAIR_EXPECT_VERIFIED?180000:30000});
 await expect(page.getByRole("link",{name:"下载补丁"})).toBeVisible();
 await expect(page.getByText("apply_patch_in_sandbox",{exact:false})).toBeVisible();
 if(process.env.REPAIR_EXPECT_VERIFIED){
  await expect(page.locator(".repair-home .badge").first()).toHaveText("verified",{timeout:180000});
  await expect(page.locator(".test-detail").last()).toContainText("25 passed / 0 failed · All 25 unit, MongoDB and browser acceptance checks passed");
  if(await page.getByLabel("实验批次").locator('option[value="repair-evaluation-final"]').count())await page.getByLabel("实验批次").selectOption("repair-evaluation-final");
  for(const name of ["下载补丁","下载修复报告"]){
   const href=await page.getByRole("link",{name}).getAttribute("href");
   expect(href).toBeTruthy();
   expect((await page.request.get(href!)).ok()).toBeTruthy();
  }
 }
 if(process.env.REPAIR_SCREENSHOT)await page.screenshot({path:process.env.REPAIR_SCREENSHOT,fullPage:true});
});
