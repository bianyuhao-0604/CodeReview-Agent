import {test,expect} from "@playwright/test";
test("Mock review workbench",async({page})=>{
 await page.goto("/");
 await expect(page.getByText("Demo / Mock").first()).toBeVisible();
 await page.getByRole("button",{name:"体验多语言 Demo →"}).click();
 await expect(page.getByRole("button",{name:"▶ 开始检查"})).toBeVisible();
 await page.getByRole("button",{name:"▶ 开始检查"}).click();
 await expect(page.getByText("completed",{exact:true})).toBeVisible({timeout:30000});
 await page.getByRole("button",{name:/循环边界越界/}).click();
 await expect(page.getByText("源代码证据",{exact:true})).toBeVisible();
 await expect(page.getByRole("link",{name:"JSON",exact:true})).toBeVisible();
 if(process.env.DEMO_SCREENSHOT) await page.screenshot({path:process.env.DEMO_SCREENSHOT,fullPage:true});
 await page.getByRole("button",{name:"智能体",exact:true}).click();
 await expect(page.getByText("review.completed",{exact:true})).toBeVisible();
});


