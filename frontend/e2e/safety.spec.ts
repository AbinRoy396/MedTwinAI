import { expect, test } from "@playwright/test";

const password = process.env.SAFETY_DEMO_PASSWORD;
test.skip(!password, "Requires the isolated synthetic safety accounts");
test.use({ trace: "off" });

test("review and share a synthetic renal finding", async ({page}) => {
  const web=process.env.MEDTWIN_WEB_URL ?? "http://localhost:3000";
  expect(["localhost","127.0.0.1"]).toContain(new URL(web).hostname);
  await page.goto(web);
  async function login(name:string){
    await page.getByLabel("Username").fill(name);
    await page.getByLabel("Password").fill(password!);
    await page.getByRole("button",{name:"Sign in"}).click();
  }
  await login("demo-safety");
  await expect(page.getByRole("heading",{name:"Medication safety review"})).toBeVisible();
  await expect(page.getByText(/65 → 39/)).toBeVisible();
  await page.getByText("Look up label").click();
  await expect(page.getByText(/US DailyMed v103/)).toBeVisible();
  await page.getByText("Add synthetic medication or symptom").click();
  await page.getByLabel("Symptom",{exact:true}).fill("nausea");
  await page.getByLabel("Onset day").fill("2026-04-25");
  await page.getByText("Record symptom").click();
  await expect(page.getByText(/nausea · onset/).first()).toBeVisible();
  await page.getByLabel("recorded name").fill("topiramate");
  await page.getByText("Record course").click();
  await expect(page.getByRole("heading",{name:"interaction",exact:true}).first()).toBeVisible();
  const item=page.getByRole("article").filter({hasText:"renal review"}).filter({hasText:"benefit-risk"});
  await item.getByLabel("Review decision").selectOption("reviewed");
  await item.getByLabel("Review reason").fill("Synthetic check of current kidney measurements");
  await item.getByText("Save review").click();
  await expect(item.getByText(/Synthetic check of current/).first()).toBeVisible();
  await page.getByRole("button",{name:"Sign out"}).click();
  await page.setViewportSize({width:390,height:844});
  await login("demo-owner");
  await expect(page.getByText("My safety report")).toBeVisible();
  await expect(page.getByText(/benefit-risk/)).toBeVisible();
  await expect(page.getByText("Save review")).toHaveCount(0);
  await expect(page.getByText(/Synthetic check of current/)).toHaveCount(0);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
});
