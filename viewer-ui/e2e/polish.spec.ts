import { expect, type Page, test } from "@playwright/test";
import { POLISH, type Replay, startReplay } from "./replay";

// Runs against tests/data/events_polish.jsonl at 10 events per second (one loop is about 5.4 s).
const PORT = 8772;

// 0.1 s of silence, 16-bit mono PCM at 16 kHz, as GET /audio/<id>.wav serves it.
function silentWav(seconds = 0.1, rate = 16000): Buffer {
  const n = Math.round(seconds * rate);
  const b = Buffer.alloc(44 + 2 * n);
  b.write("RIFF", 0);
  b.writeUInt32LE(36 + 2 * n, 4);
  b.write("WAVEfmt ", 8);
  b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20); // PCM
  b.writeUInt16LE(1, 22); // mono
  b.writeUInt32LE(rate, 24);
  b.writeUInt32LE(2 * rate, 28);
  b.writeUInt16LE(2, 32);
  b.writeUInt16LE(16, 34);
  b.write("data", 36);
  b.writeUInt32LE(2 * n, 40);
  return b;
}
const mockAudio = (page: Page) =>
  page.route("**/audio/*.wav", (r) => r.fulfill({ status: 200, contentType: "audio/wav", body: silentWav() }));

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

test("V3: the sound bar goes on the first click and clips then play once each", async ({ page }) => {
  await mockAudio(page);
  await page.goto(replay.url);
  await expect(page.getByTestId("sound-bar")).toBeVisible();
  await page.getByTestId("sound-bar").click();
  await expect(page.getByTestId("sound-bar")).toBeHidden();
  await expect
    .poll(() => page.evaluate(() => (window as Window & { __audioPlayed?: number[] }).__audioPlayed), { timeout: 15_000 })
    .toContain(1);
  const played = await page.evaluate(() => (window as Window & { __audioPlayed?: number[] }).__audioPlayed!);
  expect(new Set(played).size).toBe(played.length);
});

test("?mute=1 hides the bar and fetches no audio", async ({ page }) => {
  let fetched = 0;
  await page.route("**/audio/*.wav", (r) => {
    fetched++;
    return r.abort();
  });
  await page.goto(replay.url + "/?mute=1");
  await expect(page.getByTestId("mode-badge")).toBeVisible({ timeout: 10_000 });
  await page.waitForTimeout(8000);
  await expect(page.getByTestId("sound-bar")).toHaveCount(0);
  expect(fetched).toBe(0);
});

test("sound bar stays and nothing throws when play() rejects", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.route("**/audio/*.wav", (r) => r.fulfill({ status: 404 }));
  await page.goto(replay.url);
  await page.waitForTimeout(8000);
  await expect(page.getByTestId("sound-bar")).toBeVisible();
  await expect(page.getByTestId("board")).toBeVisible();
  expect(errors).toEqual([]);
});

test("V6: the head eases through the nod", async ({ page }) => {
  await page.goto(replay.url);
  const pitch = () => page.getByTestId("scene").getAttribute("data-head-pitch").then(Number);
  await expect.poll(async () => Math.abs(await pitch()), { timeout: 15_000 }).toBeGreaterThan(4);
  await expect.poll(async () => Math.abs(await pitch()), { timeout: 15_000 }).toBeLessThan(0.5);
});

test("V8, V10: the piece shows with a pose, fades without, at 30 frames per second or more", async ({ page }) => {
  await page.goto(replay.url);
  const scene = page.getByTestId("scene");
  await expect(scene).toHaveAttribute("data-piece-visible", "true", { timeout: 15_000 });
  await expect(scene).toHaveAttribute("data-piece-visible", "false", { timeout: 15_000 });
  const renders = () => page.evaluate(() => (window as Window & { __sceneRenders?: number }).__sceneRenders ?? 0);
  const n0 = await renders();
  await page.waitForTimeout(2000);
  const n1 = await renders();
  expect((n1 - n0) / 2).toBeGreaterThanOrEqual(30);
});
