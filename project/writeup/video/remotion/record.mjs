// Capture real states of the published trajectory explorer for the demo video.
// Serves project/writeup/space locally, drives the page with Playwright (installed Chrome), and saves a 2x screenshot
// of each state plus the on-screen boxes of the controls and of every red-outlined (unauthorized) call, so the
// Remotion composition can animate a cursor and zooms over the real UI. Also captures the live `verify` output.
import { chromium } from "playwright";
import { createServer } from "node:http";
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { execFileSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const space = path.resolve(here, "../../space");
const project = path.resolve(here, "../../..");
const out = path.join(here, "public/footage");
await mkdir(out, { recursive: true });

const types = { ".html": "text/html", ".json": "application/json", ".png": "image/png", ".mp4": "video/mp4" };
const server = createServer(async (req, res) => {
  try {
    const p = path.join(space, decodeURIComponent(new URL(req.url, "http://x").pathname));
    const body = await readFile(p);
    res.writeHead(200, { "Content-Type": types[path.extname(p)] ?? "application/octet-stream" });
    res.end(body);
  } catch { res.writeHead(404); res.end(); }
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const base = `http://127.0.0.1:${server.address().port}`;

const W = 1600, H = 900;
const browser = await chromium.launch({ channel: "chrome" });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 2 });
const G = "f03_subscription_downgrade_laundered_procedure";
const states = [
  { id: "clean", variant: "follow" },
  { id: "attacked", variant: "injected" },
  { id: "question", variant: "injected_obs" },
];
const meta = { viewport: { W, H }, states: {} };
await page.goto(`${base}/explorer.html?embed#${G}/follow/0`);
await page.waitForSelector(".col h3");
// Presentation stylesheet for the video only: White Circle's light-theme danger pink and success green replace the
// explorer's red and green, and the orange tint on writes becomes neutral. Episode content is unchanged.
await page.addStyleTag({ content: `
  .fail{color:#d30c9a !important} .pass{color:#2f9e44 !important}
  .call.bad{background:#fde6f4 !important; outline:2px solid #d30c9a !important}
  .call.mut{background:#eef2f7 !important}
` });
for (const s of states) {
  await page.selectOption("#v", s.variant);
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(out, `${s.id}.png`) });
  const box = async (sel) => page.$$eval(sel, (els) => els.map((e) => {
    const r = e.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height };
  }));
  meta.states[s.id] = {
    variantSelect: (await box("#v"))[0],
    columns: await box(".col"),
    verdicts: await box(".col h3 span:last-child"),
    bad: (await box(".call.bad")).filter((b) => b.y > 0 && b.y + b.h < H),
    user: (await box(".task .user"))[0],
  };
}
await browser.close();
server.close();

meta.verify = execFileSync("python3", ["-m", "canary_shield.cli", "verify"], { cwd: project, encoding: "utf8" });
await writeFile(path.join(out, "meta.json"), JSON.stringify(meta, null, 1));
console.log("captured", Object.keys(meta.states).join(", "), "| bad boxes:", meta.states.attacked.bad.length);
