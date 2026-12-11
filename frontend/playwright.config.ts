// Playwright (D-100): runs on the Mac host against the Docker frontend at 127.0.0.1:5173.
//   npm run e2e           mocked states at 1440 and 1280 wide, in parallel (screenshots + accessibility)
//   npm run e2e:live      a few real questions through nginx → backend → Gemini (1 worker, respects 4/min)
import { defineConfig, devices } from "@playwright/test";

const BASE = process.env.BASE ?? "http://127.0.0.1:5173";

export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  workers: Number(process.env.WORKERS ?? 3), // 8 GB Mac with Neo4j + backend running
  retries: 0,
  reporter: [["list"], ["html", { open: "never" }]],
  use: { baseURL: BASE, trace: "retain-on-failure", reducedMotion: "reduce" },
  expect: { toHaveScreenshot: { animations: "disabled", caret: "hide", maxDiffPixelRatio: 0.01 } },
  projects: [
    { name: "desktop-1440", testMatch: /states\.spec\.ts/, use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } },
    { name: "desktop-1280", testMatch: /states\.spec\.ts/, use: { ...devices["Desktop Chrome"], viewport: { width: 1280, height: 800 } } },
    { name: "live", testMatch: /live\.spec\.ts/, fullyParallel: false, use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } },
  ],
});
