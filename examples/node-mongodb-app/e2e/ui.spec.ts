import {test,expect} from "@playwright/test";
test("responsive task creation and editing",async({page})=>{
 await page.setViewportSize({width:375,height:800});
 await page.route("**/api/login",r=>r.fulfill({json:{token:"test"}}));
 await page.route("**/api/tasks?*",r=>r.fulfill({json:{items:[{_id:"1",title:"Demo task",status:"todo",priority:"high",dueDate:null}],total:1,stats:{todo:1}}}));
 await page.goto("/");
 await page.getByLabel("邮箱").fill("a@example.test");await page.getByLabel("密码").fill("password123");
 await page.getByRole("button",{name:"登录",exact:true}).click();
 await expect(page.getByText("Demo task")).toBeVisible();
 await expect(page.locator(".task-layout")).toHaveCSS("grid-template-columns",/^[\d.]+px$/);
 await page.getByRole("button",{name:"编辑",exact:true}).click();
 await expect(page.getByLabel("标题")).toHaveValue("Demo task");
 await expect(page.getByLabel("优先级")).toHaveValue("high");
});
