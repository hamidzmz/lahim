// Screenshots for the 5-minute demo video, one per scene of docs/demo/2026-12-18-demo-video-plan.md.
//
//   node scripts/demo-screenshots.mjs [--base https://lahim.hirasatech.ir] [--out artifacts/demo-evidence/<date>]
//
// Drives headless Chrome over the DevTools protocol (no dependency, Node 22+): real navigation, typing and
// clicks on the live site, the same way the video will be recorded. Read-only: it never submits anything to a
// shop; the BOM calculation and file import are Lahim's own API. Retake everything after a new snapshot goes
// live, because prices and counts on screen change.
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const args = process.argv.slice(2);
const opt = (name, fallback) => {
  const i = args.indexOf(`--${name}`);
  return i >= 0 ? args[i + 1] : fallback;
};
const BASE = opt("base", "https://lahim.hirasatech.ir");
const DAY = new Date().toISOString().slice(0, 10);
const OUT = path.resolve(opt("out", `artifacts/demo-evidence/${DAY}`));
const CHROME = process.env.CHROME_PATH ?? ["C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe", "/usr/bin/google-chrome", "/usr/bin/chromium"].find((p) => fs.existsSync(p));
if (!CHROME) throw new Error("Chrome not found: set CHROME_PATH");
const FIXTURES = path.resolve("tests/fixtures/bom");
const PORT = 9400 + Math.floor(Math.random() * 400);
fs.mkdirSync(OUT, { recursive: true });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const q = encodeURIComponent;
const results = [];

const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), "lahim-demo-"));
const chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${userDataDir}`, "--disable-gpu", "--no-first-run", "--lang=fa-IR", "--force-color-profile=srgb", "about:blank"], { stdio: "ignore" });

async function connect() {
  for (let i = 0; i < 50; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
      const page = list.find((t) => t.type === "page");
      if (page) return page.webSocketDebuggerUrl;
    } catch {}
    await sleep(200);
  }
  throw new Error("Chrome did not start");
}

const ws = new WebSocket(await connect());
await new Promise((r) => (ws.onopen = r));
let nextId = 1;
const pending = new Map();
ws.onmessage = (m) => {
  const msg = JSON.parse(m.data);
  if (msg.id && pending.has(msg.id)) {
    const { res, rej } = pending.get(msg.id);
    pending.delete(msg.id);
    msg.error ? rej(new Error(msg.error.message)) : res(msg.result);
  }
};
const send = (method, params = {}) => new Promise((res, rej) => {
  const id = nextId++;
  pending.set(id, { res, rej });
  ws.send(JSON.stringify({ id, method, params }));
});
const ev = async (expression) => {
  const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? "evaluate failed");
  return r.result.value;
};
await send("Page.enable");
await send("Runtime.enable");
await send("DOM.enable");

const viewport = (w, h, mobile = false) => send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile });
const go = async (p) => {
  await send("Page.navigate", { url: p.startsWith("http") ? p : BASE + p });
  await sleep(2500);
  await ev("document.fonts && document.fonts.ready.then(() => true)");
};
const shot = async (name, note) => {
  const r = await send("Page.captureScreenshot", { format: "png" });
  fs.writeFileSync(path.join(OUT, name), Buffer.from(r.data, "base64"));
  results.push({ file: name, note });
  console.log("saved", name);
};
const scrollTo = (selectorExpr, block = "start", offset = 70) => ev(`(() => { const e = ${selectorExpr}; if (!e) return false; e.scrollIntoView({ block: ${JSON.stringify(block)} }); window.scrollBy(0, -${offset}); return true; })()`);
const clickText = (text, sel = "button, a, label, [role=tab], [role=radio]") => ev(`(() => { const e = [...document.querySelectorAll(${JSON.stringify(sel)})].find((x) => x.textContent.includes(${JSON.stringify(text)})); if (!e) return false; e.click(); return true; })()`);
const ONLY = opt("only", "");
const scene = async (name, fn) => {
  if (ONLY && !name.startsWith(ONLY)) return;
  try {
    await fn();
  } catch (e) {
    results.push({ file: name, note: `FAILED: ${e.message}` });
    console.log("FAILED", name, e.message);
  }
};

const PART = (key) => `/part/${q(key)}`;

try {
  // ---------------------------------------------------------------- desktop 1440x900
  await viewport(1440, 900);

  await scene("01-home", async () => {
    await go("/");
    await shot("01-home-1440x900.png", "0:30 why this market: the home page line with the price and shop counts");
  });

  await scene("02-search", async () => {
    await go("/");
    await ev(`document.querySelector('input[role=combobox]').focus()`);
    await send("Input.insertText", { text: "IRF3205" });
    await sleep(1500);
    await shot("02a-suggestions-IRF3205-1440x900.png", "1:00 search: suggestions open for IRF3205");
    await go(`/search?q=IRF3205`);
    await shot("02b-results-IRF3205-1440x900.png", "1:00 search: one group IRF3205 TO-220 first");
  });

  await scene("03-part-irf3205", async () => {
    await go(PART("chip:IRF3205:TO-220"));
    await shot("03a-part-IRF3205-top-1440x900.png", "1:00 part page: three separate price fields (original, copy, unknown), facts, buy button");
    await scrollTo(`document.querySelector('#offers-h')?.closest('section')`);
    await shot("03b-part-IRF3205-offers-1440x900.png", "1:00 offers table: shop, class, per-piece price, minimum order, stock, crawl age, one click-out button per offer");
    await scrollTo(`document.getElementById('spread-h')?.closest('section')`);
    await shot("03c-part-IRF3205-chart-1440x900.png", "1:00 quantity calculator and price spread chart");
  });

  await scene("04-flagged", async () => {
    await go(PART("chip:555:DIP"));
    await scrollTo(`document.querySelector('#offers-h')?.closest('section')`);
    await ev(`(() => { const r = [...document.querySelectorAll('table tbody tr')].find((x) => x.querySelector('s')); if (r) { r.scrollIntoView({ block: 'center' }); } return !!r; })()`);
    await shot("04a-flagged-555DIP-offers-1440x900.png", "1:00 a flagged price: struck through, marked, never the cheapest");
    await scrollTo(`document.getElementById('spread-h')?.closest('section')`);
    await shot("04b-flagged-555DIP-chart-1440x900.png", "1:00 the same part in the chart: flagged prices in their own row");
  });

  await scene("05-chart-arduino", async () => {
    await go(PART("board:Arduino Uno"));
    await scrollTo(`document.getElementById('spread-h')?.closest('section')`);
    // A real mouse press on one dot of the first row (the dots take pointer selection from the lane).
    const pt = await ev(`(() => { const s = document.getElementById('spread-h').closest('section'); const b = s.querySelectorAll('button')[3]; const r = b.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
    for (const type of ["mouseMoved", "mousePressed", "mouseReleased"]) await send("Input.dispatchMouseEvent", { type, x: pt.x, y: pt.y, button: "left", clickCount: 1 });
    await sleep(500);
    await shot("05-chart-ArduinoUno-readout-1440x900.png", "1:00 chart: one row per class, a flagged row, the readout with the shop link");
  });

  for (const [q2, label] of [["ESP32", "30-pin and 38-pin boards and different silicon are different pages"], ["ATMEGA328P", "DIP and TQFP are different pages"], ["LM2596", "module, HV module and chip are different things"], ["1N4007", "through-hole and surface-mount are two pages"]]) {
    await scene(`06-${q2}`, async () => {
      await go(`/search?q=${q2}`);
      await shot(`06-grouping-${q2}-1440x900.png`, `2:00 grouping: ${label}`);
    });
  }

  await scene("07-bom", async () => {
    await go("/list");
    await shot("07a-list-empty-1440x900.png", "2:30 parts list: empty state, the example chips, the three class choices");
    await clickText("چسباندن لیست", "button, [role=tab], a");
    await sleep(500);
    await clickText("تعمیر منبع تغذیه");
    await sleep(500);
    await clickText("محاسبهٔ ارزان‌ترین خرید", "button");
    await sleep(4000);
    await ev("window.scrollTo(0, 230)"); // the plan's total card, fully below the sticky header
    await sleep(300);
    await shot("07b-plan-any-1440x900.png", "2:30 plan for the 9-line power-supply list: total, shops, shipping as a labelled assumption");
    await ev("window.scrollTo(0, document.body.scrollHeight)");
    await sleep(500);
    await shot("07c-plan-any-bottom-1440x900.png", "2:30 plan: the shipping line, the free-shipping note and unavailable lines");
    await go("/list");
    await clickText("چسباندن لیست", "button, [role=tab], a");
    await sleep(500);
    await clickText("تعمیر منبع تغذیه");
    await clickText("فقط اصل");
    await clickText("محاسبهٔ ارزان‌ترین خرید", "button");
    await sleep(4000);
    await ev("window.scrollTo(0, 230)");
    await sleep(300);
    await shot("07d-plan-original-1440x900.png", "2:30 the same list, originals only: higher total, two shops, lines no shop has as an original");
  });

  await scene("08-upload", async () => {
    await go("/list");
    await clickText("بارگذاری فایل", "button, [role=tab], a");
    await sleep(600);
    await shot("08a-upload-tab-1440x900.png", "2:30 upload tab before a file is chosen");
    const doc = await send("DOM.getDocument");
    const node = await send("DOM.querySelector", { nodeId: doc.root.nodeId, selector: "input[type=file]" });
    if (!node.nodeId) throw new Error("no file input");
    await send("DOM.setFileInputFiles", { nodeId: node.nodeId, files: [path.join(FIXTURES, "styles", "01_fa_invoice.xlsx")] });
    await sleep(4000);
    await shot("08b-upload-columns-fa-invoice-1440x900.png", "2:30 step 2: header found below a merged title, columns detected, totals row skipped");
  });

  await scene("09-how", async () => {
    await go("/how");
    await shot("09a-how-top-1440x900.png", "3:50 how it works");
    await scrollTo(`[...document.querySelectorAll('h2, h3')].find((h) => /Torob|ترب/.test(h.textContent))`);
    await shot("09b-how-comparison-1440x900.png", "3:50 the labelled comparison block against Torob");
  });

  await scene("10-shops", async () => {
    await go("/shops");
    await shot("10-shops-1440x900.png", "3:50 shops: prices per shop, classes, free-shipping thresholds, last read");
  });

  // ---------------------------------------------------------------- phone 390x844
  await viewport(390, 844, true);
  await scene("11-phone", async () => {
    await go("/search?q=ESP32");
    await shot("11a-phone-search-ESP32-390x844.png", "phone contract: four result rows above the fold");
    await go(PART("chip:IRF3205:TO-220"));
    await shot("11b-phone-part-IRF3205-390x844.png", "phone: part page");
    await go("/list");
    await shot("11c-phone-list-390x844.png", "phone: parts list");
  });
} finally {
  const idx = results.map((r) => `- \`${r.file}\`: ${r.note}`).join("\n");
  fs.writeFileSync(path.join(OUT, "INDEX.md"), `# Demo screenshots, ${DAY}, from ${BASE}\n\n${idx}\n`);
  ws.close();
  chrome.kill();
  try {
    fs.rmSync(userDataDir, { recursive: true, force: true });
  } catch {}
}
const failed = results.filter((r) => r.note.startsWith("FAILED"));
console.log(`\n${results.length - failed.length} saved, ${failed.length} failed -> ${OUT}`);
process.exit(failed.length ? 1 : 0);
