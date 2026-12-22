import {test,expect} from "@playwright/test";

test("register, log in and manage tasks against disposable MongoDB",async({page})=>{
 test.skip(!process.env.REVIEW_FULL_STACK_URL,"Requires an isolated, running full-stack test application");
 const email=`browser-${crypto.randomUUID()}@example.test`;
 await page.setViewportSize({width:375,height:800});
 await page.goto("/");
 await page.getByLabel("邮箱").fill(email);
 await page.getByLabel("密码").fill("test-password-123");
 await page.getByRole("button",{name:"注册",exact:true}).click();
 await expect(page.getByRole("alert")).toContainText("注册成功");
 await page.getByLabel("密码").fill("test-password-123");
 await page.getByRole("button",{name:"登录",exact:true}).click();
 await expect(page.getByRole("heading",{name:"创建任务"})).toBeVisible();
 await page.getByLabel("标题").fill("Full stack task");
 await page.getByLabel("优先级").selectOption("high");
 await page.getByRole("button",{name:"保存任务"}).click();
 await expect(page.locator("article")).toContainText("Full stack task");
 await page.getByRole("button",{name:"编辑",exact:true}).click();
 await page.getByLabel("标题").fill("Updated full stack task");
 await page.getByLabel("状态").selectOption("doing");
 await page.getByRole("button",{name:"保存任务"}).click();
 await expect(page.locator("article")).toContainText("Updated full stack task");
 await expect(page.locator("article")).toContainText("doing · high");
 await page.getByRole("button",{name:"删除",exact:true}).click();
 await expect(page.getByRole("heading",{name:"任务 · 0"})).toBeVisible();
 await expect(page.locator("article")).toHaveCount(0);
});
