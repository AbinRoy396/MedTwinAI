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
      await expect(demo.getByRole("status")).toHaveText("Demo review: Pending");
      await demo.getByRole("button", { name: "Save demo review" }).click();
      await expect(demo.getByRole("status")).toHaveText("Demo review: Accepted");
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
