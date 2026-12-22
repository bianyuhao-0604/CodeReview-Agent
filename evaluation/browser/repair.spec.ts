import {test,expect} from "@playwright/test";
async function open(page:import("@playwright/test").Page,width:number){
 await page.setViewportSize({width,height:800});
 await page.route("**/api/login",r=>r.fulfill({json:{token:"test"}}));
 await page.route("**/api/tasks?*",r=>r.fulfill({json:{items:[{_id:"1",title:"Demo task",status:"doing",priority:"high",dueDate:null}],total:10,stats:{doing:1}}}));
 await page.goto("/");await page.getByLabel("邮箱").fill("a@example.test");await page.getByLabel("密码").fill("password123");
 await page.getByRole("button",{name:"登录",exact:true}).click();await expect(page.getByText("Demo task")).toBeVisible();
}
test("mobile columns",async({page})=>{await open(page,375);await expect(page.locator(".task-layout")).toHaveCSS("grid-template-columns",/^[\d.]+px$/)});
test("desktop columns",async({page})=>{await open(page,1200);await expect(page.locator(".task-layout")).toHaveCSS("grid-template-columns",/^[\d.]+px [\d.]+px$/)});
test("edit priority",async({page})=>{await open(page,800);await page.getByRole("button",{name:"编辑",exact:true}).click();await expect(page.getByLabel("优先级")).toHaveValue("high")});
test("edit status",async({page})=>{await open(page,800);await page.getByRole("button",{name:"编辑",exact:true}).click();await expect(page.getByLabel("状态")).toHaveValue("doing")});
test("pagination controls",async({page})=>{await open(page,800);await expect(page.getByRole("button",{name:"下一页"})).toBeDisabled()});

