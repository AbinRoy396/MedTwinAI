import { readFile } from "node:fs/promises";
import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import { expect, test } from "@playwright/test";

const password = process.env.MEDTWIN_E2E_PASSWORD;
const web = process.env.MEDTWIN_WEB_URL ?? "http://localhost:3000";
test.skip(!password, "Requires the synthetic authenticated workspace fixture");

for (const role of ["clinician-reviewer", "researcher"] as const) {
  test(`${role} completes the authenticated synthetic workflow`, async ({ page }) => {
    expect(["127.0.0.1", "localhost", "[::1]"]).toContain(new URL(web).hostname);
    await page.goto(web);
    await page.getByLabel("Username").fill(`fixture-${role}`);
    await page.getByLabel("Password").fill(password!);
    await page.getByRole("button", { name: "Sign in" }).click();
    if (role === "clinician-reviewer") {
      const patient = page.getByRole("button", { name: /Synthetic Browser Record/ });
      await expect(patient).toBeVisible();
      await expect(page.getByRole("button", { name: /Unassigned Browser Record/ })).toHaveCount(0);
      await patient.click();
      const demo = page.getByRole("region", { name: "Heart-risk demo" });
      await demo.getByRole("button", { name: "Run sample prediction" }).click();
      await expect(demo.getByText("Unvalidated public benchmark")).toBeVisible();
      await expect(demo.getByRole("heading", { name: "Top contributing features" })).toBeVisible();
      await demo.getByRole("button", {name:"Explain current prediction"}).click();
      await expect(demo.getByRole("region", {name:"Research reference explanation"})).toContainText("Artifact SHA-256");
      await expect(demo.getByRole("status")).toHaveText("Demo review: Pending");
      await demo.getByRole("button", { name: "Save demo review" }).click();
      await expect(demo.getByRole("status")).toHaveText("Demo review: Accepted");
      await page.getByRole("button",{name:"Review trends",exact:true}).click();
      await page.getByText("Research measurement journal", {exact:true}).click();
      await page.getByRole("button", {name:"Create research encounter"}).click();
      await expect(page.getByLabel("Research encounter ID")).toHaveValue(/^[a-f0-9-]{36}$/);
      const id = await page.getByLabel("Research encounter ID").inputValue();
      expect(id).toMatch(/^[a-f0-9-]{36}$/);
      for (let n=0;n<4;n++) {
        await page.getByLabel("Measurement source").fill("Synthetic browser fixture");
        await page.getByLabel("Reading reference").fill(`reading-${n}`);
        await page.getByLabel("Measurement time (UTC)").fill(`2025-01-${String(1+n*7).padStart(2,"0")}T00:00:00`);
        await page.getByLabel(/Recorded value/).fill(String(80-n));
        await page.getByRole("button", {name:"Add or correct reading"}).click();
        await expect(page.getByText(`Current revision ${n+1}`, {exact:true})).toBeVisible();
      }
      await page.getByRole("button", {name:"Compare trend assumptions"}).click();
      await expect(page.getByRole("region", {name:"Journal replay"})).toBeVisible();
      await page.getByText("Research snapshot provenance",{exact:true}).click();
      const receipt = page.waitForEvent("download");
      await page.getByRole("button",{name:"Export research snapshot"}).click();
      const snapshot = JSON.parse(await readFile(await (await receipt).path(),"utf8"));
      expect(snapshot.provenance.revision_count).toBe(4);
      expect(snapshot.provenance.journal_sha256).toMatch(/^[a-f0-9]{64}$/);
      expect(snapshot.provenance.configuration_sha256).toMatch(/^[a-f0-9]{64}$/);
      await page.getByRole("button", {name:"Evidence inventory"}).click();
      await expect(page.getByRole("region", {name:"Research encounter evidence"})).toContainText("lab: 4 accepted");
      async function changeLastReading(withdraw: boolean) {
        await page.getByLabel("Measurement source").fill("Synthetic browser fixture");
        await page.getByLabel("Reading reference").fill("reading-3");
        await page.getByLabel("Measurement time (UTC)").fill("2025-01-22T00:00:00");
        if (withdraw) {
          await page.getByLabel("Withdraw this reference").check();
          await page.getByRole("button", {name:"Confirm withdrawal"}).click();
        } else {
          await page.getByLabel(/Recorded value/).fill("79");
          await page.getByRole("button", {name:"Add or correct reading"}).click();
        }
      }
      await changeLastReading(false);
      await expect(page.getByText("Current revision 5",{exact:true})).toBeVisible();
      await changeLastReading(true);
      await expect(page.getByText("Current revision 6",{exact:true})).toBeVisible();
      await page.getByRole("button",{name:"Evidence inventory"}).click();
      await expect(page.getByRole("region",{name:"Research encounter evidence"})).toContainText("lab: 3 accepted");
      await page.getByRole("button",{name:"Revision history"}).click();
      await page.getByRole("button",{name:"Replay through revision 4",exact:true}).click();
      await expect(page.getByRole("region",{name:"Journal replay"})).toContainText("Research revision 4");
      const exported = page.waitForEvent("download");
      await page.getByRole("button", {name:"Export twin"}).click();
      expect((await exported).suggestedFilename()).toContain(".json");
      await page.getByRole("button", {name:/Sign out/}).click();
      if (process.env.MEDTWIN_RESTART_COMPOSE==="1") {
        execFileSync("docker",["compose","up","-d","--force-recreate","--wait","--no-deps","backend"],{
          cwd: resolve(process.cwd(),".."), timeout:60_000, stdio:"pipe",
        });
      }
      await page.getByLabel("Username").fill(`fixture-${role}`);
      await page.getByLabel("Password").fill(password!);
      await page.getByRole("button", {name:"Sign in"}).click();
      await patient.click();
      await page.getByRole("button",{name:"Review trends",exact:true}).click();
      await page.getByText("Research measurement journal", {exact:true}).click();
      await page.getByRole("button", {name:"Find saved encounters"}).click();
      await page.getByRole("button", {name:new RegExp(id)}).click();
      await page.getByRole("button", {name:"Review latest readings"}).click();
      await expect(page.getByText("Current revision 6", {exact:true})).toBeVisible();
      await expect(page.getByRole("region", {name:"Journal replay"})).toBeVisible();
      await page.getByRole("button",{name:"Revision history"}).click();
      await page.getByRole("button",{name:"Replay through revision 4",exact:true}).click();
      await expect(page.getByRole("region",{name:"Journal replay"})).toContainText("Research revision 4");
      await page.getByText("Research snapshot provenance",{exact:true}).click();
      await expect(page.getByText(`Journal SHA-256 ${snapshot.provenance.journal_sha256}`,{exact:true})).toBeVisible();
    } else {
      await expect(page.getByRole("heading", { name: "Longitudinal measurement research" })).toBeVisible();
      await page.getByLabel("Consented research record").selectOption({ index: 1 });
      await expect(page.getByText(/Day 0.*heart rate.*70 bpm/)).toBeVisible();
      await expect(page.getByText("Synthetic Browser Record")).toHaveCount(0);
    }
    await page.getByRole("button", { name: /Sign out/ }).click();
    await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
  });
}
