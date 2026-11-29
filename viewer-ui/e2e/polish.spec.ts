import { expect, test } from "@playwright/test";
import { POLISH, type Replay, startReplay } from "./replay";

// Runs against tests/data/events_polish.jsonl at 10 events per second (one loop is about 5.4 s).
const PORT = 8772;

let replay: Replay;
test.beforeEach(async () => {
  replay = await startReplay(PORT, 10, POLISH);
});
test.afterEach(async () => {
  await replay.stop();
});

test("V1: the badge says SIMULATION", async ({ page }) => {
  await page.goto(replay.url);
  await expect(page.getByTestId("mode-badge")).toHaveText("SIMULATION", { timeout: 10_000 });
});

test("V4: buttons and keys post the command", async ({ page }) => {
  const sent: string[] = [];
  await page.route("**/command", (r) => {
    sent.push(r.request().postDataJSON().command);
    return r.fulfill({ status: 204 });
  });
  await page.goto(replay.url);
  await page.getByTestId("cmd-again").click();
  await page.keyboard.press("n");
  await page.getByTestId("cmd-reset").click();
  await expect.poll(() => sent).toEqual(["again", "next", "reset"]);
});

test("a failed command shows a note for 2 s", async ({ page }) => {
  await page.route("**/command", (r) => r.abort());
  await page.goto(replay.url);
  await page.keyboard.press("w");
  await expect(page.getByTestId("cmd-failed")).toBeVisible();
  await expect(page.getByTestId("cmd-failed")).toBeHidden({ timeout: 4000 });
});
