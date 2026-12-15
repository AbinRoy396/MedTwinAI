import { defineConfig } from "@playwright/test";

export default defineConfig({
  webServer: process.env.ECG_COMPONENT_SERVER==="1" ? {
    command: "npm run start -- -H 127.0.0.1 -p 3378",
    url: "http://127.0.0.1:3378",
    reuseExistingServer: false,
  } : undefined,
  testDir: "./e2e",
  timeout: 120_000,
  expect: { timeout: 15_000 },
  use: { browserName: "chromium", trace: "retain-on-failure" },
});
