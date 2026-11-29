import { expect, type Page, test } from "@playwright/test";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { POLISH, type Replay, ROOT, startReplay } from "./replay";

// Runs against tests/data/events_polish.jsonl at 10 events per second (one loop is about 5.4 s).
const PORT = 8772;
const round1 = (v: number) => Math.round(v * 10) / 10;
const outlines = JSON.parse(readFileSync(`${ROOT}/viewer-ui/src/outlines.json`, "utf8"));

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
  let fetched = 0;
  await page.route("**/audio/*.wav", (r) => {
    fetched++;
    return r.fulfill({ status: 404 });
  });
  await page.goto(replay.url);
  await page.waitForTimeout(8000);
  await expect(page.getByTestId("sound-bar")).toBeVisible();
  await expect(page.getByTestId("board")).toBeVisible();
  expect(errors).toEqual([]);
  // play() is only called once sound is unlocked: the 404 then makes it reject
  await page.getByTestId("sound-bar").click();
  await expect.poll(() => fetched, { timeout: 15_000 }).toBeGreaterThan(0);
  await page.waitForTimeout(500);
  await expect(page.getByTestId("board")).toBeVisible();
  expect(await page.evaluate(() => (window as Window & { __audioPlayed?: number[] }).__audioPlayed ?? [])).toEqual([]);
  expect(errors).toEqual([]);
});

test("V6: the head eases through the nod", async ({ page }) => {
  await page.goto(replay.url);
  const pitch = () => page.getByTestId("scene").getAttribute("data-head-pitch").then(Number);
  // the nod is above 4 degrees for only about 0.3 s per 5.4 s loop: poll every 50 ms, not at the default
  // back-off (up to 1 s), which can step over it
  await expect.poll(async () => Math.abs(await pitch()), { timeout: 15_000, intervals: [50] }).toBeGreaterThan(4);
  await expect.poll(async () => Math.abs(await pitch()), { timeout: 15_000, intervals: [50] }).toBeLessThan(0.5);
});

test("head stays at the last pose when head events stop", async ({ page }) => {
  // one head event pitched 10 degrees, then 8 s of frames with no head event, on its own replay
  const p = (10 * Math.PI) / 180;
  const [c, s] = [Math.cos(p), Math.sin(p)];
  const frame = (t: number) => ({ type: "frame", t, grid: null, rvec: null, tvec: null, decision: { kind: "reject", reason: "no_grid" }, cells: null });
  const events = [
    { type: "mode", source: "sim" },
    { type: "head", pose: [c, 0, s, 0, 0, 1, 0, 0, -s, 0, c, 0, 0, 0, 0, 1] },
    ...Array.from({ length: 80 }, (_, i) => frame(round1(0.1 * (i + 1)))),
  ];
  const file = join(mkdtempSync(join(tmpdir(), "jigsaw-head-")), "events_head_hold.jsonl");
  writeFileSync(file, events.map((e) => JSON.stringify(e)).join("\n") + "\n");
  const own = await startReplay(PORT + 1, 10, file);
  try {
    await page.goto(own.url);
    const pitch = () => page.getByTestId("scene").getAttribute("data-head-pitch").then(Number);
    await expect.poll(pitch, { timeout: 15_000, intervals: [50] }).toBeGreaterThan(9.5);
    const seen: number[] = [];
    for (let i = 0; i < 40; i++) {
      seen.push(await pitch());
      await page.waitForTimeout(100);
    }
    expect(Math.min(...seen)).toBeGreaterThan(9.5);
  } finally {
    await own.stop();
  }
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

test("V11: an announced piece turns into its slot from how it was held", async ({ page }) => {
  await page.goto(replay.url);
  const piece = page.getByTestId("piece-1-2");
  await expect(piece).toHaveAttribute("data-filled", "true", { timeout: 15_000 });
  await expect(piece).toHaveAttribute("data-arrival", "turn");
  expect(await piece.evaluate((el) => getComputedStyle(el).getPropertyValue("--from-deg").trim())).toBe("-90deg");
});

test("V11: the turn starts a quarter turn clockwise, about the centre of the cell", async ({ page }) => {
  // rotate_deg 90 is counter-clockwise (a quarter turn to the left), so the picture starts 90 degrees clockwise
  await page.goto(replay.url);
  const piece = page.getByTestId("piece-1-2");
  await expect(piece).toHaveAttribute("data-arrival", "turn", { timeout: 15_000 });
  // the centre of cell (1, 2) in board units (the outline with its knobs is not centred on it)
  const centre = { x: 2.5 * (outlines.width / outlines.cols), y: 1.5 * (outlines.height / outlines.rows) };
  const r = await piece.evaluate((el, c) => {
    const turn = el.querySelector(".arrive")!;
    const a = turn.getAnimations()[0];
    a.pause();
    a.currentTime = 0;
    const box = (e: Element) => {
      const b = e.getBoundingClientRect();
      return { x: b.x + b.width / 2, y: b.y + b.height / 2, w: b.width, h: b.height };
    };
    const at0 = box(turn.querySelector("image")!);
    a.finish();
    const m = el.closest("svg")!.getScreenCTM()!;
    const cell = new DOMPoint(c.x, c.y).matrixTransform(m);
    return { at0, upright: box(turn.querySelector("image")!), cell: { x: cell.x, y: cell.y } };
  }, centre);
  // the picture centre turns 90 degrees clockwise about the cell centre
  const [dx, dy] = [r.upright.x - r.cell.x, r.upright.y - r.cell.y];
  expect(r.at0.x).toBeCloseTo(r.cell.x - dy, -1);
  expect(r.at0.y).toBeCloseTo(r.cell.y + dx, -1);
  expect(r.at0.w).toBeCloseTo(r.upright.h, -1);
});

test("V14: no text under 28 px at 1920 x 1080", async ({ page }) => {
  await page.goto(replay.url);
  await expect(page.getByTestId("mode-badge")).toBeVisible({ timeout: 10_000 });
  const small = await page.evaluate(() =>
    [...document.querySelectorAll("body *")]
      .filter((el) => [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent!.trim()))
      .filter((el) => !el.closest("svg"))
      .map((el) => [el.tagName, parseFloat(getComputedStyle(el).fontSize)] as const)
      .filter(([, px]) => px < 28),
  );
  expect(small).toEqual([]);
});
