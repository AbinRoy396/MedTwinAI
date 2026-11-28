import { execFileSync } from "node:child_process";
import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";

test("sample predictions, reviews, and exports belong to the selected patient", async ({ page }) => {
  await page.goto(process.env.MEDTWIN_WEB_URL ?? "http://localhost:3000");
  await page.getByRole("button", { name: "Import records" }).click();
  const firstPatient = page.getByRole("button", { name: /A\. Smith/ });
  const secondPatient = page.getByRole("button", { name: /R\. Lee/ });
  const heartRisk = page.getByRole("region", { name: "Heart-risk demo" });
  const review = heartRisk.getByRole("status");

  await firstPatient.click();
  await heartRisk.getByRole("button", { name: "Run sample prediction" }).click();
  await expect(heartRisk.getByText(/% model confidence/)).toBeVisible();
  await expect(heartRisk.getByRole("heading", { name: "Top contributing features" })).toBeVisible();
  await expect(review).toHaveText("Demo review: Pending");
  await heartRisk.getByLabel("Review decision").selectOption("needs_more_information");
  await heartRisk.getByRole("button", { name: "Save demo review" }).click();
  await expect(review).toHaveText("Demo review: Needs more information");
  const exportMedications = async () => {
    const exported = page.waitForEvent("download");
    await page.getByRole("button", { name: "Export summary" }).click();
    const download = await exported;
    const summary = JSON.parse(await readFile(await download.path(), "utf8"));
    expect(download.suggestedFilename()).toBe("medication-summary-pt-1001.json");
    expect(summary.patient_id).toBe("pt-1001");
    return summary.medications;
  };
  const medications = await exportMedications();
  expect(medications.length).toBeGreaterThan(0);

  const condition = page.getByLabel("Prediction condition");
  const diabetes = page.getByRole("region", { name: "Diabetes demo" });
  await condition.selectOption("diabetes");
  await diabetes.getByRole("button", { name: "Load sample inputs" }).click();
  await expect(diabetes.getByLabel("Glucose (mg/dL)")).toHaveValue("148");
  await diabetes.getByLabel("Glucose (mg/dL)").fill("151");
  await diabetes.getByRole("button", { name: "Run diabetes prediction" }).click();
  await expect(diabetes.getByText("Model version 2.0")).toBeVisible();
  await diabetes.getByText("Saved inputs", { exact: true }).click();
  await expect(diabetes.getByText("151", { exact: true })).toBeVisible();
  await diabetes.getByRole("button", { name: "Save demo review" }).click();
  await expect(diabetes.getByRole("status")).toHaveText("Demo review: Accepted");

  const additionalConditions = [
    { id: "chronic-kidney-disease", region: "Kidney disease demo", field: "Serum creatinine (mg/dL)", value: "2.7" },
    { id: "liver-disease", region: "Liver disease demo", field: "Total bilirubin (mg/dL)", value: "3.1" },
  ];
  for (const entry of additionalConditions) {
    await condition.selectOption(entry.id);
    const demo = page.getByRole("region", { name: entry.region });
    await demo.getByRole("button", { name: "Load sample inputs" }).click();
    await expect(demo.getByLabel("Age (years)")).not.toHaveValue("");
    await demo.getByLabel(entry.field, { exact: true }).fill(entry.value);
    await demo.getByRole("button", { name: /^Run .* prediction$/ }).click();
    await expect(demo.getByText(/% model confidence/)).toBeVisible();
    await demo.getByRole("button", { name: "Save demo review" }).click();
    await expect(demo.getByRole("status")).toHaveText("Demo review: Accepted");
  }
  await condition.selectOption("pneumonia");
  const pneumonia = page.getByRole("region", { name: "Pneumonia image demo" });
  const png = await page.evaluate(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 56;
    canvas.height = 28;
    const context = canvas.getContext("2d")!;
    context.fillStyle = "#808080";
    context.fillRect(14, 0, 28, 28);
    return canvas.toDataURL("image/png").split(",")[1];
  });
  await pneumonia.getByLabel(/Benchmark chest X-ray/).setInputFiles({
    name: "synthetic-test.png", mimeType: "image/png", buffer: Buffer.from(png, "base64"),
  });
  await expect(pneumonia.getByRole("img")).toBeVisible();
  const pneumoniaRequest = page.waitForRequest((request) => request.url().endsWith("/predict/pneumonia"));
  await pneumonia.getByRole("button", { name: "Run pneumonia prediction" }).click();
  const submitted = (await pneumoniaRequest).postDataJSON();
  expect(submitted.patient_id).toBe("pt-1001");
  expect(submitted.pixels).toEqual(Array(784).fill(128));
  await expect(pneumonia.getByText(/% model confidence/)).toBeVisible();
  await pneumonia.getByRole("button", { name: "Save demo review" }).click();
  await expect(pneumonia.getByRole("status")).toHaveText("Demo review: Accepted");

  await secondPatient.click();
  await expect(heartRisk.getByRole("button", { name: "Run sample prediction" })).toBeEnabled();
  await expect(heartRisk.getByLabel("Prediction history")).toHaveCount(0);

  const check = page.getByRole("region", { name: "Check a proposed medication" });
  await expect(check.getByText("Saved patient context", { exact: true })).toBeVisible();
  await expect(check.getByText(/Current medications: warfarin, atorvastatin/)).toBeVisible();
  await expect(check.locator('time[datetime="2026-09-02T09:00:00Z"]').first()).toBeVisible();
  await check.getByLabel("Medication name").fill("amoxicillin");
  await check.getByRole("button", { name: "Check medication" }).click();
  await expect(check.getByText(/amoxicillin and warfarin|warfarin and amoxicillin/i)).toBeVisible();
  await check.getByRole("button", { name: "Recheck and save" }).click();
  await expect(check.getByRole("status")).toHaveText(/Saved on/);
  const activity = page.getByRole("region", { name: "Patient activity" });
  await expect(activity.getByText(/Saved medication check · amoxicillin/i)).toBeVisible();
  await expect(page.getByText(/Active meds/).locator("..")).toContainText("warfarin");
  await expect(page.getByText(/Active meds/).locator("..")).not.toContainText("amoxicillin");
  await check.getByLabel("Medication name").fill("unknown-demo-medication");
  await check.getByRole("button", { name: "Check medication" }).click();
  await expect(check.getByText(/did not recognize this medication/)).toBeVisible();
  await expect(check.getByText(/Risk score/)).toHaveCount(0);

  if (process.env.MEDTWIN_RESTART_COMPOSE === "1") {
    await test.step("Recreate the API container", () => {
      execFileSync("docker", ["compose", "up", "-d", "--force-recreate", "--wait", "--no-deps", "backend"], {
        stdio: "inherit",
        timeout: 90_000,
      });
    });
  }
  await page.reload();
  await firstPatient.click();
  await expect(activity.getByText(/Diabetes review · accepted/i)).toBeVisible();
  await expect(activity.getByText(/Saved medication check · amoxicillin/i)).toHaveCount(0);
  const timestamps = await activity.locator("time").evaluateAll((items) =>
    items.map((item) => Date.parse(item.getAttribute("datetime")!)),
  );
  expect(timestamps).toEqual([...timestamps].sort((a, b) => b - a));
  await expect(review).toHaveText("Demo review: Needs more information");
  expect(await exportMedications()).toEqual(medications);
  await condition.selectOption("diabetes");
  await expect(diabetes.getByRole("status")).toHaveText("Demo review: Accepted");
  await diabetes.getByText("Saved inputs", { exact: true }).click();
  await expect(diabetes.getByText("151", { exact: true })).toBeVisible();
  for (const entry of additionalConditions) {
    await condition.selectOption(entry.id);
    const demo = page.getByRole("region", { name: entry.region });
    await expect(demo.getByRole("status")).toHaveText("Demo review: Accepted");
    await demo.getByText("Saved inputs", { exact: true }).click();
    await expect(demo.getByText(entry.value, { exact: true })).toBeVisible();
  }
  await condition.selectOption("pneumonia");
  await expect(pneumonia.getByRole("status")).toHaveText("Demo review: Accepted");
  await expect(pneumonia.getByRole("img")).toHaveCount(0);
  await pneumonia.getByText("Image input record", { exact: true }).click();
  await expect(pneumonia.getByText(/Pixel SHA-256 [0-9a-f]{64}/)).toBeVisible();
  const twinDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export twin" }).click();
  const twinFile = await twinDownload;
  expect(twinFile.suggestedFilename()).toBe("digital-twin-pt-1001.json");
  const twin = JSON.parse(await readFile(await twinFile.path(), "utf8"));
  expect(twin.patient.patient_id).toBe("pt-1001");
  expect(twin.drug_safety_checks).toEqual([]);
  expect(twin.predictions).toEqual(expect.arrayContaining([
    expect.objectContaining({
      condition: "diabetes", inputs_used: expect.objectContaining({ glucose: 151 }),
      clinician_review: expect.objectContaining({ status: "accepted" }),
    }),
    expect.objectContaining({
      condition: "pneumonia", image_input: expect.objectContaining({ pixel_sha256: expect.stringMatching(/^[0-9a-f]{64}$/) }),
      clinician_review: expect.objectContaining({ status: "accepted" }),
    }),
  ]));
  await secondPatient.click();
  await check.getByRole("button", { name: /^amoxicillin/i }).click();
  await expect(check.getByText(/amoxicillin and warfarin|warfarin and amoxicillin/i)).toBeVisible();
  const savedCheckDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export twin" }).click();
  const savedTwin = JSON.parse(await readFile(await (await savedCheckDownload).path(), "utf8"));
  expect(savedTwin.patient.patient_id).toBe("pt-1002");
  expect(savedTwin.drug_safety_checks).toEqual([
    expect.objectContaining({ assessment: expect.objectContaining({ medication_name: "amoxicillin" }) }),
  ]);
});
