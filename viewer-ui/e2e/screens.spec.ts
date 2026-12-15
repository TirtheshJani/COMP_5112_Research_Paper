import { expect, type Page, test } from "@playwright/test";
import { mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { POLISH, type Replay, ROOT, startReplay } from "./replay";

// Four screenshots of the page for the slides. They change on every run (timing), so they are written only
// when asked for: SCREENS=1 npx playwright test e2e/screens.spec.ts. They go to test-results/ (git-ignored).
const OUT = join(ROOT, "viewer-ui", "test-results", "screens");
const PORT = 8773;

test.skip(!process.env.SCREENS, "set SCREENS=1 to write viewer-ui/test-results/screens");
test.use({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 2 });
test.describe.configure({ timeout: 60_000 });

let replay: Replay | null = null;
test.afterEach(async () => {
  await replay?.stop();
  replay = null;
});

const shoot = async (page: Page, name: string) => {
  mkdirSync(OUT, { recursive: true });
  await page.screenshot({ path: join(OUT, `${name}.png`) });
};

// ?mute=1: no sound bar across the top of a slide. Rate 2: the polish sample at a fifth of its speed.
test("idle, read and give-up", async ({ page }) => {
  replay = await startReplay(PORT, 2, POLISH);
  await page.goto(replay.url + "/?mute=1");
  const status = page.getByTestId("status");
  await expect(page.getByTestId("mode-badge")).toBeVisible({ timeout: 15_000 });

  // idle: the board is empty and nothing has been said since the loop started
  await expect(status).toHaveClass(/idle/, { timeout: 40_000 });
  await expect(page.locator('[data-testid^="piece-"][data-filled="true"]')).toHaveCount(0, { timeout: 40_000 });
  await expect(page.getByTestId("decision")).toContainText("no grid", { timeout: 40_000 });
  await shoot(page, "idle");

  await expect(status).toContainText("Row 2, column 3", { timeout: 40_000 });
  await page.waitForTimeout(1200); // the piece has turned into its slot and the 3D piece has settled
  await shoot(page, "read");

  await expect(status).toHaveClass(/give_up/, { timeout: 40_000 });
  await page.waitForTimeout(600);
  await shoot(page, "give-up");
});

test("complete", async ({ page }) => {
  const all = Array.from({ length: 35 }, (_, i) => [Math.floor(i / 5), i % 5]);
  const events = [
    { type: "mode", source: "sim" },
    { type: "board", placed: all },
    ...Array.from({ length: 10 }, (_, i) => ({
      type: "frame",
      t: i * 0.1,
      grid: null,
      rvec: null,
      tvec: null,
      decision: { kind: "reject", reason: "no_grid" },
      cells: null,
    })),
  ];
  const file = join(tmpdir(), `events_complete_${process.pid}.jsonl`);
  writeFileSync(file, events.map((e) => JSON.stringify(e)).join("\n") + "\n");
  replay = await startReplay(PORT + 1, 5, file);
  await page.goto(replay.url + "/?mute=1");
  await expect(page.getByTestId("board-caption")).toHaveText("Puzzle complete", { timeout: 15_000 });
  await expect(page.getByTestId("decision")).toContainText("no grid", { timeout: 15_000 });
  await page.waitForTimeout(800);
  await shoot(page, "complete");
});
