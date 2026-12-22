// Lahim UI/UX, accessibility and functional audit over the Chrome DevTools Protocol.
// Same method as the ParsPardaz monitoring platform's scripts/ui-ux-responsiveness-audit.mjs:
//   Phase 1  every route x phone, tablet, desktop: layout leaks, tap targets, names, headings, landmarks,
//            fonts, contrast, Persian digits, console and network errors.
//   Phase 2  every interactive control exercised for real: header search, category menu, example chips,
//            sort dropdown, segmented filter, facets, filter sheet, pagination, row -> part -> BackLink,
//            gallery, add to list, quantity totals in the offers list, offers table filters and sort, my list, pasted BOM,
//            CSV export escaping, keyboard focus, reduced motion.
// Needs: the API on :8000, a built web app on LAHIM_URL (default http://127.0.0.1:3001), Chrome, Node 22+.
// No dependency is added: it speaks CDP over the WebSocket built into Node.
//
//   node scripts/ui-ux-audit.mjs            exit code 1 when any check fails
//   LAHIM_URL=http://127.0.0.1:3000 CHROME_PATH=... node scripts/ui-ux-audit.mjs

import { spawn } from "node:child_process";
import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";

const FIXTURES = path.resolve("tests/fixtures/bom");
const MANIFEST = JSON.parse(fs.readFileSync(path.join(FIXTURES, "manifest.json"), "utf8"));
const fixtureFile = (id, lang) => path.join(FIXTURES, "files", MANIFEST.files.find((e) => e.id === id && e.lang === lang).file);
const fixtureEntry = (id, lang) => MANIFEST.files.find((e) => e.id === id && e.lang === lang);
const BASE = process.env.LAHIM_URL ?? "http://127.0.0.1:3001";
const CHROME =
  process.env.CHROME_PATH ??
  ["C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe", "/usr/bin/google-chrome", "/usr/bin/chromium"].find((p) => fs.existsSync(p));
const PORT = 9333;
const PART = "/part/chip%3A7805%3ATO-220";
const OUT = path.resolve("artifacts/qa", new Date().toISOString().slice(0, 10));

const VIEWPORTS = [
  { name: "phone", width: 390, height: 844, mobile: true },
  { name: "tablet", width: 768, height: 1024, mobile: true },
  { name: "desktop", width: 1440, height: 900, mobile: false },
  // Appended (not inserted) because phase 2 addresses VIEWPORTS[0] and [2]. 320 is the smallest phone, 1024 the laptop width
  // where the filter sidebar first narrows the result list.
  { name: "small phone", width: 320, height: 640, mobile: true },
  { name: "laptop", width: 1024, height: 768, mobile: false },
];
const ROUTES = [
  { path: "/", name: "Home" },
  { path: "/search?q=LM2596", name: "Search results" },
  { path: "/search?q=ESP32&in_stock=1", name: "Search long names" },
  { path: "/search?category=mcu", name: "Search by category" },
  { path: "/search?q=zzzqqq", name: "Search empty" },
  { path: PART, name: "Part page" },
  { path: "/list", name: "My list" },
  { path: "/list?mode=paste", name: "Paste BOM" },
  { path: "/list?mode=upload", name: "Upload BOM" },
  { path: "/shops", name: "Shops" },
  { path: "/how", name: "How it works" },
  { path: "/nothing-here", name: "404" },
];

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const getJson = (url) =>
  new Promise((resolve, reject) =>
    http
      .get(url, (res) => {
        let d = "";
        res.on("data", (c) => (d += c));
        res.on("end", () => {
          try {
            resolve(JSON.parse(d));
          } catch (e) {
            reject(e);
          }
        });
      })
      .on("error", reject),
  );

class Cdp {
  constructor(url) {
    this.ws = new WebSocket(url);
    this.id = 1;
    this.cb = new Map();
    this.listeners = [];
    this.ws.onmessage = (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id && this.cb.has(m.id)) {
        const { resolve, reject } = this.cb.get(m.id);
        this.cb.delete(m.id);
        m.error ? reject(new Error(m.error.message)) : resolve(m.result);
      } else if (m.method) this.listeners.forEach((l) => l(m));
    };
  }
  ready() {
    return new Promise((res, rej) => {
      if (this.ws.readyState === WebSocket.OPEN) return res();
      this.ws.onopen = () => res();
      this.ws.onerror = rej;
    });
  }
  send(method, params = {}) {
    return new Promise((resolve, reject) => {
      const id = this.id++;
      this.cb.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  on(fn) {
    this.listeners.push(fn);
  }
  async ev(expression) {
    const r = await this.send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
    return r.result?.value;
  }
  close() {
    this.ws.close();
  }
}

// ---------------------------------------------------------------------------------------------------------
// In-page helpers (injected as a string so they run inside the page).
const PAGE_LIB = `
window.__a = {
  vis(e) {
    const s = getComputedStyle(e), b = e.getBoundingClientRect();
    return s.visibility !== 'hidden' && s.display !== 'none' && b.width > 0 && b.height > 0 && s.opacity !== '0';
  },
  label(e) {
    const ids = (e.getAttribute('aria-labelledby') || '').split(' ').filter(Boolean).map(i => document.getElementById(i)?.textContent || '').join(' ');
    const lab = e.labels && e.labels.length ? [...e.labels].map(l => l.textContent).join(' ') : '';
    return (e.getAttribute('aria-label') || ids || lab || e.textContent || e.getAttribute('title') || e.getAttribute('alt') || e.value || '').trim();
  },
  rgba(color) {
    const c = document.createElement('canvas'); c.width = c.height = 1;
    const x = c.getContext('2d', { willReadFrequently: true }); x.clearRect(0, 0, 1, 1); x.fillStyle = color; x.fillRect(0, 0, 1, 1);
    const d = x.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255];
  },
  lum(r, g, b) {
    const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  },
  bgOf(e) {
    let acc = [255, 255, 255];
    const stack = [];
    for (let p = e; p; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (s.backgroundImage !== 'none' && !s.backgroundImage.startsWith('linear-gradient(0deg')) return null;
      const [r, g, b, a] = this.rgba(s.backgroundColor);
      if (a > 0) stack.push([r, g, b, a]);
      if (a >= 1) break;
    }
    for (const [r, g, b, a] of stack.reverse()) acc = [r * a + acc[0] * (1 - a), g * a + acc[1] * (1 - a), b * a + acc[2] * (1 - a)];
    return acc;
  },
  contrast(e) {
    const s = getComputedStyle(e);
    const [fr, fg, fb, fa] = this.rgba(s.color);
    const bg = this.bgOf(e); if (!bg) return null;
    const fgc = [fr * fa + bg[0] * (1 - fa), fg * fa + bg[1] * (1 - fa), fb * fa + bg[2] * (1 - fa)];
    const l1 = this.lum(...fgc), l2 = this.lum(...bg);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  },
  box(sel) {
    const e = typeof sel === 'string' ? document.querySelector(sel) : sel; if (!e) return null;
    e.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' });
    const b = e.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2, w: b.width, h: b.height };
  },
  find(text, sel) {
    return [...document.querySelectorAll(sel || 'a,button,summary,[role=tab],[role=combobox],label')].filter(this.vis).find(e => (e.textContent || '').replace(/\\s+/g, ' ').includes(text) || (e.getAttribute('aria-label') || '') === text);
  },
};
true;`;

const STATIC_AUDIT = `(() => {
  const A = window.__a, vw = innerWidth, out = { path: location.pathname + location.search, vw };
  out.sideways = document.documentElement.scrollWidth > vw + 1;
  // Result rows lay out by the width of their list: no two cells of one row may overlap at any screen width.
  out.rowOverlap = [...document.querySelectorAll('ol[aria-label] > li > a')].filter(a => { const k = [...a.children].map(c => c.getBoundingClientRect()); return k.some((x, i) => k.slice(i + 1).some(y => Math.min(x.right, y.right) - Math.max(x.left, y.left) > 2 && Math.min(x.bottom, y.bottom) - Math.max(x.top, y.top) > 2)); }).length;
  out.langDir = { lang: document.documentElement.lang, dir: document.documentElement.dir };
  const inScroll = e => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) { const o = getComputedStyle(p).overflowX; if (['auto','scroll','hidden','clip'].includes(o)) return true; } return false; };
  out.leaks = [...document.querySelectorAll('body *')].filter(e => {
    if (!A.vis(e) || getComputedStyle(e).position === 'fixed') return false;
    const b = e.getBoundingClientRect(); return (b.right > vw + 2 || b.left < -2) && !inScroll(e);
  }).slice(0, 3).map(e => e.tagName.toLowerCase() + '.' + String(e.className).slice(0, 40));

  const inter = [...document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,[role=button],[role=tab],[role=combobox],summary')]
    .filter(A.vis).filter(e => !e.closest('[aria-hidden="true"]') && !e.classList.contains('sr-only') && !e.closest('.sr-only'))
    .filter(e => !(e.tagName === 'INPUT' && e.type === 'radio' && e.classList.contains('sr-only')));
  // WCAG 2.5.8 (24px) on desktop; the platform's 44px law on phones and tablets. A link inside running text is exempt.
  const min = vw <= 850 ? 44 : 24;
  const inline = e => e.tagName === 'A' && getComputedStyle(e).display === 'inline' && e.closest('p, li, dd, span:not([class*=flex])');
  out.small = inter.filter(e => {
    if (e.tagName === 'INPUT' && (e.type === 'checkbox' || e.type === 'radio')) { const l = e.closest('label'); if (l) { const b = l.getBoundingClientRect(); return Math.min(b.width, b.height) < min; } }
    if (inline(e)) return false;
    const b = e.getBoundingClientRect(); return Math.min(b.width, b.height) < min;
  }).map(e => (A.label(e) || e.tagName).slice(0, 22) + ' ' + Math.round(e.getBoundingClientRect().width) + 'x' + Math.round(e.getBoundingClientRect().height));

  out.noName = inter.filter(e => !A.label(e)).map(e => e.tagName + '.' + String(e.className).slice(0, 30));
  out.clippedNoTitle = [...document.querySelectorAll('main *, header *')].filter(e => {
    if (!A.vis(e) || e.children.length || e.closest('.sr-only')) return false;
    const s = getComputedStyle(e); return (s.textOverflow === 'ellipsis' || s.webkitLineClamp !== 'none') && e.scrollWidth > e.clientWidth + 3 && !e.title && !e.closest('[title]');
  }).slice(0, 3).map(e => e.textContent.trim().slice(0, 24));
  out.tablesNoHeaders = [...document.querySelectorAll('table')].filter(t => !t.querySelector('th')).length;
  const ids = [...document.querySelectorAll('[id]')].map(e => e.id);
  out.dupIds = [...new Set(ids.filter((x, i) => ids.indexOf(x) !== i))].slice(0, 3);
  out.hasMain = document.querySelectorAll('main').length;
  out.navNoLabel = [...document.querySelectorAll('nav')].filter(n => !n.getAttribute('aria-label') && !n.getAttribute('aria-labelledby')).length;
  const hs = [...document.querySelectorAll('h1,h2,h3,h4')].filter(A.vis).map(h => +h.tagName[1]);
  out.h1 = hs.filter(n => n === 1).length;
  out.headingJumps = hs.filter((n, i) => i > 0 && n - hs[i - 1] > 1).length;
  out.imgNoAlt = [...document.querySelectorAll('img')].filter(i => !i.hasAttribute('alt')).length;
  out.fieldNoLabel = [...document.querySelectorAll('input:not([type=hidden]):not([type=radio]):not([type=checkbox]),textarea,select')].filter(A.vis).filter(e => !A.label(e)).length;

  // Fonts: every element that carries text must render in Yekan Bakh.
  const fonts = new Set();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const ASCII_DIGIT_RUN = /[0-9]/;
  const latinDigits = [];
  while (walker.nextNode()) {
    const n = walker.currentNode, t = n.textContent.trim(); if (!t) continue;
    const el = n.parentElement; if (!el || !A.vis(el) || el.closest('script,style,noscript,svg')) continue;
    const ff = getComputedStyle(el).fontFamily.split(',')[0].replace(/["']/g, '').trim(); fonts.add(ff);
    if (ASCII_DIGIT_RUN.test(t) && !el.closest('.ltr,[translate=no],[dir=ltr],input,textarea,kbd,code')) latinDigits.push(t.slice(0, 40));
  }
  out.fonts = [...fonts];
  out.latinDigits = latinDigits.slice(0, 5); out.latinDigitCount = latinDigits.length;

  // Contrast of every visible text element: 4.5:1 (3:1 for large text).
  const low = []; let checked = 0;
  for (const e of document.querySelectorAll('main *, header *, footer *')) {
    if (!A.vis(e) || e.closest('.sr-only') || ![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    const s = getComputedStyle(e); const c = A.contrast(e); if (c == null) continue; checked++;
    const large = parseFloat(s.fontSize) >= 24 || (parseFloat(s.fontSize) >= 18.66 && +s.fontWeight >= 700);
    if (c < (large ? 3 : 4.5)) low.push(e.textContent.trim().slice(0, 20) + ' ' + c.toFixed(2));
  }
  out.contrastChecked = checked; out.lowContrast = low.slice(0, 5); out.lowContrastCount = low.length;
  return out;
})()`;

// ---------------------------------------------------------------------------------------------------------
async function main() {
  if (!CHROME) throw new Error("Chrome not found: set CHROME_PATH");
  fs.mkdirSync(OUT, { recursive: true });
  const userDataDir = path.join(os.tmpdir(), `lahim-audit-${Date.now()}`);
  const chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${userDataDir}`, "--disable-gpu", "--no-first-run", "--lang=fa-IR", "--force-color-profile=srgb"], { stdio: "ignore" });
  await sleep(2500);

  const results = [];
  let failed = 0;
  let warned = 0;
  const record = (kind, name, ok, detail = "") => {
    results.push({ kind, name, ok, detail });
    if (ok === true) console.log(`[PASS] ${name}`);
    else if (ok === "warn") {
      warned++;
      console.log(`[WARN] ${name}${detail ? ` -- ${detail}` : ""}`);
    } else {
      failed++;
      console.log(`[FAIL] ${name}${detail ? ` -- ${detail}` : ""}`);
    }
  };

  try {
    // Warm the server and the API: the first render of each page on a freshly started server is slow, and the
    // audit is about the app, not about start-up.
    const warmPaths = [...ROUTES.map((r) => r.path), "/search?q=resistor", "/search?q=resistor&page=2", "/search?q=LM2596&original_only=1", "/search?q=LM2596&in_stock=1", "/search?q=LM2596&sort=price", "/search?q=LM2596&sort=shops", "/search?q=NE555", "/part/chip%3ALM2596S-ADJ%3ASMD"];
    for (const p of warmPaths) await fetch(BASE + p).then((r) => r.text()).catch(() => {});
    const version = await getJson(`http://127.0.0.1:${PORT}/json/version`);
    const browser = new Cdp(version.webSocketDebuggerUrl);
    await browser.ready();
    const { targetId } = await browser.send("Target.createTarget", { url: "about:blank" });
    const c = new Cdp(`ws://127.0.0.1:${PORT}/devtools/page/${targetId}`);
    await c.ready();
    await Promise.all(["Page.enable", "Runtime.enable", "Network.enable", "Log.enable", "DOM.enable"].map((m) => c.send(m)));

    const consoleErrors = [];
    const failedReqs = [];
    c.on((m) => {
      if (m.method === "Runtime.exceptionThrown") consoleErrors.push("exception: " + (m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text).slice(0, 160));
      if (m.method === "Log.entryAdded" && m.params.entry.level === "error") consoleErrors.push(m.params.entry.text.slice(0, 160) + " " + (m.params.entry.url ?? ""));
      if (m.method === "Network.responseReceived" && m.params.response.status >= 400) failedReqs.push(`${m.params.response.status} ${m.params.response.url.replace(BASE, "")}`);
    });

    const setVp = (vp) => c.send("Emulation.setDeviceMetricsOverride", { width: vp.width, height: vp.height, deviceScaleFactor: 1, mobile: vp.mobile });
    const settle = async () => {
      await c.ev(`(async()=>{for(let i=0;i<60;i++){if(document.fonts.status==='loaded'&&document.querySelector('main, h1'))break;await new Promise(r=>setTimeout(r,100));}})()`);
      await sleep(350);
    };
    const go = async (p) => {
      await c.send("Page.navigate", { url: BASE + p });
      await sleep(700);
      await settle();
      await c.ev(PAGE_LIB);
    };
    const waitFor = async (expr, ms = 7000) => {
      const t = Date.now();
      while (Date.now() - t < ms) {
        try {
          const v = await c.ev(expr);
          if (v) return v;
        } catch {
          /* page navigating */
        }
        await sleep(100);
      }
      return false;
    };
    const url = () => c.ev("location.pathname + location.search");
    const mouse = async (x, y) => {
      for (const type of ["mouseMoved", "mousePressed", "mouseReleased"]) await c.send("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1, buttons: type === "mousePressed" ? 1 : 0 });
    };
    // A real click at the centre of an element picked in-page by `expr` (returns an Element).
    const click = async (expr) => {
      let b = await c.ev(`(()=>{const e=(${expr});return e?window.__a.box(e):null})()`);
      if (!b) return false;
      // Lazy images load while we scroll and shift the layout: measure again once it has settled.
      await sleep(250);
      b = (await c.ev(`(()=>{const e=(${expr});return e?window.__a.box(e):null})()`)) ?? b;
      lastHit = await c.ev(`(()=>{const e=document.elementFromPoint(${b.x},${b.y});return e?e.tagName+'.'+String(e.className).slice(0,40)+' @'+Math.round(${b.x})+','+Math.round(${b.y}):'none'})()`);
      await mouse(b.x, b.y);
      await sleep(250);
      return true;
    };
    const key = async (k, code = k, vk = 0, text) => {
      await c.send("Input.dispatchKeyEvent", { type: text ? "keyDown" : "rawKeyDown", key: k, code, windowsVirtualKeyCode: vk, text });
      await c.send("Input.dispatchKeyEvent", { type: "keyUp", key: k, code, windowsVirtualKeyCode: vk });
      await sleep(150);
    };
    const KEYS = { Escape: 27, Enter: 13, ArrowDown: 40, ArrowUp: 38, Tab: 9, Home: 36 };
    const press = async (k) => {
      await key(k, k, KEYS[k], k === "Enter" ? "\r" : undefined);
      if (k === "Escape" || k === "Enter") await sleep(350);
    };
    const type = async (text) => {
      await c.send("Input.insertText", { text });
      await sleep(350);
    };
    const shot = async (name) => {
      const r = await c.send("Page.captureScreenshot", { format: "png" });
      fs.writeFileSync(path.join(OUT, name), Buffer.from(r.data, "base64"));
    };
    let lastHit = "";
    const reportStatic = (label, a) => {
      const issues = [];
      const warns = [];
        if (a.sideways) issues.push("horizontal scroll");
        if (a.rowOverlap) issues.push(`${a.rowOverlap} result row(s) with overlapping cells`);
        if (a.leaks.length) issues.push("leaks: " + a.leaks.join(", "));
        if (a.small.length) issues.push(`${a.small.length} small target(s): ${a.small.slice(0, 4).join("; ")}`);
        if (a.noName.length) issues.push(`${a.noName.length} control(s) without an accessible name: ${a.noName.slice(0, 3).join(", ")}`);
        if (a.fieldNoLabel) issues.push(`${a.fieldNoLabel} field(s) without a label`);
        if (a.clippedNoTitle.length) issues.push("clipped text without title: " + a.clippedNoTitle.join(", "));
        if (a.tablesNoHeaders) issues.push("table without th");
        if (a.dupIds.length) issues.push("duplicate ids: " + a.dupIds.join(", "));
        if (a.hasMain !== 1) issues.push(`${a.hasMain} <main> landmarks`);
        if (a.navNoLabel) issues.push(`${a.navNoLabel} <nav> without a label`);
        if (a.h1 !== 1) issues.push(`${a.h1} <h1>`);
        if (a.headingJumps) issues.push(`${a.headingJumps} heading level jump(s)`);
        if (a.imgNoAlt) issues.push(`${a.imgNoAlt} <img> without alt`);
        if (a.langDir.lang !== "fa" || a.langDir.dir !== "rtl") issues.push("html is not lang=fa dir=rtl");
        const badFonts = a.fonts.filter((f) => f !== "YekanBakh");
        if (badFonts.length) issues.push("fonts other than YekanBakh: " + badFonts.join(", "));
        if (a.lowContrastCount) issues.push(`${a.lowContrastCount}/${a.contrastChecked} low-contrast text: ${a.lowContrast.join("; ")}`);
        if (a.latinDigitCount) warns.push(`${a.latinDigitCount} text node(s) with Latin digits outside part numbers (shop titles): ${a.latinDigits.slice(0, 2).join(" | ")}`);
        const bad = consoleErrors.filter((e) => !/\/api\/img|status of 502|status of 404|blob:x/.test(e));
        if (bad.length) issues.push("console: " + bad.slice(0, 2).join(" | "));
      if (issues.length) record("route", label, false, issues.join(" ; "));
      else record("route", label, warns.length ? "warn" : true, warns.join(" ; "));
    };
    const check = (name, cond, detail) => record("interactive", name, !!cond, cond ? "" : JSON.stringify(detail ?? "") + " lastClickHit=" + lastHit);

    // ===================================================================================================
    console.log(`\n=== Phase 1: ${ROUTES.length} routes x ${VIEWPORTS.length} viewports (static audit) ===`);
    for (const vp of VIEWPORTS) {
      await setVp(vp);
      for (const r of ROUTES) {
        consoleErrors.length = 0;
        await go(r.path);
        const a = await c.ev(STATIC_AUDIT);
        const label = `${r.name} @ ${vp.name}`;
        reportStatic(label, a);
        if (vp.name !== "tablet") await shot(`${r.name.toLowerCase().replace(/\W+/g, "-")}-${vp.width}x${vp.height}.png`);
      }
    }

    // ===================================================================================================
    console.log("\n=== Phase 2: interactive components ===");

    // ---- Desktop -----------------------------------------------------------------------------------
    await setVp(VIEWPORTS[2]);
    await go("/");

    // Skip link is the first tab stop and becomes visible.
    await press("Tab");
    const skip = await c.ev(`(()=>{const e=document.activeElement;const b=e.getBoundingClientRect();return {text:e.textContent.trim(),href:e.getAttribute('href'),visible:b.width>1&&b.height>1&&getComputedStyle(e).clip!=='rect(0px, 0px, 0px, 0px)'}})()`);
    check("Skip link is the first Tab stop and shows on focus", skip.href === "#main" && skip.visible, skip);

    // Keyboard focus ring: the first ten tab stops all draw a visible outline.
    const ringBad = [];
    for (let i = 0; i < 10; i++) {
      await press("Tab");
      const f = await c.ev(`(()=>{const e=document.activeElement;if(!e||e===document.body)return null;const s=getComputedStyle(e);return {n:(e.getAttribute('aria-label')||e.textContent||e.tagName).trim().slice(0,20),w:parseFloat(s.outlineWidth),st:s.outlineStyle,sh:s.boxShadow!=='none'}})()`);
      if (f && !((f.st !== "none" && f.w >= 2) || f.sh)) ringBad.push(f.n);
    }
    check("Focus ring visible on the first 10 tab stops", ringBad.length === 0, ringBad);

    // Search suggestions: combobox, listbox, arrow keys, Enter.
    await go("/");
    await click(`document.querySelector('input[role=combobox]')`);
    await type("LM2596");
    const sug = await waitFor(`(()=>{const l=document.querySelector('[role=listbox]');return l&&l.querySelectorAll('[role=option]').length?l.querySelectorAll('[role=option]').length:0})()`);
    check("Search suggestions open as a listbox with options", sug > 0, sug);
    const aria = await c.ev(`(()=>{const i=document.querySelector('input[role=combobox]');return {exp:i.getAttribute('aria-expanded'),ctl:i.getAttribute('aria-controls'),ac:i.getAttribute('aria-autocomplete')}})()`);
    check("Search combobox exposes aria-expanded/controls/autocomplete", aria.exp === "true" && !!aria.ctl && aria.ac === "list", aria);
    await press("ArrowDown");
    const act = await c.ev(`(()=>{const i=document.querySelector('input[role=combobox]');const id=i.getAttribute('aria-activedescendant');return !!id&&document.getElementById(id)?.getAttribute('aria-selected')==='true'})()`);
    check("ArrowDown moves the active option (aria-activedescendant)", act);
    await press("Escape");
    const closed = await c.ev(`!document.querySelector('[role=listbox]')`);
    check("Escape closes the suggestions", closed);
    await c.ev(`document.querySelector('input[role=combobox]').focus()`);
    await press("Enter");
    check("Enter submits the typed query to /search?q=", (await waitFor(`location.pathname==='/search'&&location.search.includes('q=LM2596')`)) !== false, await url());

    // "/" focuses search on desktop.
    await go("/search?q=NE555");
    await c.ev(`document.body.focus()`);
    await press("Tab"); // leave skip link context
    await key("/", "Slash", 191, "/");
    const slashFocus = await c.ev(`document.activeElement?.getAttribute('role')==='combobox'`);
    record("interactive", "'/' shortcut focuses the search field", slashFocus ? true : "warn", slashFocus ? "" : "kbd hint is shown but the shortcut is not wired");

    // Category strip and mega menu.
    await go("/");
    const menu = await click(`window.__a.find('همهٔ دسته‌ها','button')`);
    const menuOpen = await c.ev(`!!document.querySelector('#all-categories a[href*="category="]')`);
    check("Header 'all categories' menu opens with category links", menu && menuOpen);
    await press("Escape");
    const menuEsc = await c.ev(`!document.querySelector('#all-categories')`);
    check("Escape closes the categories menu", menuEsc);
    await go("/");
    await click(`document.querySelector('header ul a[href*="category="]')`);
    check("Category strip link opens that category", (await waitFor(`location.search.includes('category=')`)) !== false, await url());

    // Home: example chip, category tile, popular row, BOM CTA, shop chip.
    await go("/");
    await click(`window.__a.find('IRF3205','a')`);
    check("Home example chip searches that part number", (await waitFor(`location.search.includes('q=IRF3205')`)) !== false, await url());
    await go("/");
    await click(`document.querySelector('#cats-h')?.closest('section').querySelector('a[href*="category="]')`);
    check("Home category tile opens that category", (await waitFor(`location.search.includes('category=')`)) !== false, await url());
    await go("/");
    await click(`document.querySelector('#top-h')?.closest('section').querySelector('a[href^="/part/"]')`);
    check("Home popular row opens the part page", (await waitFor(`location.pathname.startsWith('/part/')`)) !== false, await url());
    await go("/");
    await click(`window.__a.find('وارد کردن لیست قطعات','a')`);
    check("Home BOM call-to-action opens /list", (await waitFor(`location.pathname==='/list'`)) !== false, await url());
    await go("/");
    await click(`document.querySelector('#shops-h')?.closest('section').querySelector('a[href*="shop="]')`);
    check("Home shop chip filters by that shop", (await waitFor(`location.search.includes('shop=')`)) !== false, await url());

    // Search page controls on desktop.
    await go("/search?q=LM2596");
    await click(`document.querySelector('main [role=combobox]')`);
    const optN = await waitFor(`document.querySelectorAll('[role=option]').length||0`);
    check("Sort dropdown opens with 3 options", optN === 3, optN);
    await press("ArrowDown");
    await press("Enter");
    check("Sort dropdown by keyboard changes the URL", (await waitFor(`location.search.includes('sort=')`)) !== false, await url());
    const trigFocus = await c.ev(`document.activeElement?.getAttribute('role')==='combobox'`);
    check("Focus returns to the sort trigger after choosing", trigFocus);
    await click(`document.querySelector('main [role=combobox]')`);
    await press("Escape");
    const sortEsc = await c.ev(`({listbox:[...document.querySelectorAll('[role=listbox]')].some(window.__a.vis),expanded:document.querySelector('main [role=combobox]').getAttribute('aria-expanded')})`);
    check("Escape closes the sort dropdown", !sortEsc.listbox && sortEsc.expanded !== "true", sortEsc);
    await go("/search?q=LM2596");
    await click(`window.__a.find('فقط اصل','a')`);
    check("Segmented 'only original' sets original_only", (await waitFor(`location.search.includes('original_only=1')`)) !== false, await url());
    const pressed = await c.ev(`document.querySelector('[role=group][aria-label="وضعیت قطعه"] [aria-pressed=true]')?.textContent.trim()`);
    check("Segmented control marks the active option (aria-pressed)", pressed === "فقط اصل", pressed);
    await sleep(600);
    await click(`window.__a.find('فقط موجود','a')`);
    check("Segmented 'in stock' replaces original_only", (await waitFor(`location.search.includes('in_stock=1')&&!location.search.includes('original_only')`)) !== false, await url());
    const chipN = await c.ev(`[...document.querySelectorAll('main a[aria-label^="حذف فیلتر"]')].length`);
    check("Active filter shows a removable chip", chipN >= 1, chipN);
    await click(`document.querySelector('main a[aria-label^="حذف فیلتر"]')`);
    check("Removing the chip clears the filter", (await waitFor(`!location.search.includes('in_stock')`)) !== false, await url());
    await go("/search?q=LM2596");
    await click(`document.querySelector('aside input, aside a[aria-pressed]')?.closest('a')||document.querySelector('aside a[aria-pressed]')`);
    check("Facet option filters the results (URL + chip)", (await waitFor(`/category=|form=|package=|shop=/.test(location.search)`)) !== false, await url());
    await go("/search?q=resistor");
    const pag = await c.ev(`!!document.querySelector('nav[aria-label="صفحه‌ها"] a[aria-label="صفحهٔ بعد"]')`);
    if (pag) {
      await click(`document.querySelector('nav[aria-label="صفحه‌ها"] a[aria-label="صفحهٔ بعد"]')`);
      check("Pagination 'next' goes to page 2", (await waitFor(`location.search.includes('page=2')`)) !== false, await url());
    } else {
      await go("/search?category=mcu");
      const next = await c.ev(`!!document.querySelector('nav[aria-label="صفحه‌ها"] a[aria-label="صفحهٔ بعد"]')`);
      if (next) {
        await click(`document.querySelector('nav[aria-label="صفحه‌ها"] a[aria-label="صفحهٔ بعد"]')`);
        check("Pagination 'next' goes to page 2", (await waitFor(`location.search.includes('page=2')`)) !== false, await url());
      } else record("interactive", "Pagination 'next'", "warn", "no query with more than one page found");
    }

    // Row -> part -> BackLink round trip keeps the search.
    await go("/search?q=LM2596");
    await click(`document.querySelector('ol[aria-label="قطعه‌ها"] a')`);
    await waitFor(`location.pathname.startsWith('/part/')`);
    const fromParam = await c.ev(`new URLSearchParams(location.search).get('from')`);
    check("Result row opens the part page carrying ?from=", !!fromParam && fromParam.startsWith("/search"), fromParam);
    await click(`document.querySelector('main a[href^="/search"]')`);
    check("BackLink returns to the same search", (await waitFor(`location.pathname==='/search'&&location.search.includes('q=LM2596')`)) !== false, await url());

    // ---- Part page -------------------------------------------------------------------------------
    await go(PART);
    const thumbs = await c.ev(`document.querySelectorAll('[role=group][aria-label="عکس‌های دیگر"] button').length`);
    if (thumbs > 1) {
      const before = await c.ev(`document.querySelector('main img')?.src`);
      await click(`document.querySelectorAll('[role=group][aria-label="عکس‌های دیگر"] button')[1]`);
      const after = await c.ev(`document.querySelector('main img')?.src`);
      check("Gallery thumbnail swaps the main photo", before !== after, { before, after });
      check("Gallery thumbnail exposes aria-pressed", await c.ev(`document.querySelectorAll('[role=group][aria-label="عکس‌های دیگر"] button')[1].getAttribute('aria-pressed')==='true'`));
    } else record("interactive", "Gallery thumbnails", "warn", "part has a single photo");

    const buy = await c.ev(`(()=>{const a=[...document.querySelectorAll('main a')].find(a=>a.textContent.includes('خرید'));return a?{t:a.target,r:a.rel,h:a.host}:null})()`);
    check("Buy link opens a new tab with noopener noreferrer", buy && buy.t === "_blank" && /noopener/.test(buy.r) && /noreferrer/.test(buy.r), buy);

    // Add to my list: state change, status text, header badge count.
    const badgeBefore = await c.ev(`document.querySelector('header a[href="/list"]')?.getAttribute('aria-label')`);
    await click(`window.__a.find('به لیست من','button')`);
    const added = await waitFor(`document.querySelector('[role=status]')?.textContent.trim()`);
    const badgeAfter = await c.ev(`document.querySelector('header a[href="/list"]')?.getAttribute('aria-label')`);
    check("Add to list confirms with a status message", !!added, added);
    check("Header list badge count updates", badgeAfter !== badgeBefore && /۱/.test(badgeAfter ?? ""), { badgeBefore, badgeAfter });

    // Quantity calculator.
    const q0 = await c.ev(`document.querySelector('input[aria-label="تعداد"]')?.value`);
    await click(`document.querySelector('button[aria-label="یکی بیشتر"]')`);
    const q1 = await c.ev(`document.querySelector('input[aria-label="تعداد"]')?.value`);
    check("Quantity '+' increments", q0 !== q1, { q0, q1 });
    await click(`document.querySelector('button[aria-label="یکی کمتر"]')`);
    check("Quantity '-' decrements back", (await c.ev(`document.querySelector('input[aria-label="تعداد"]')?.value`)) === q0);
    await click(`document.querySelector('input[aria-label="تعداد"]')`);
    await c.ev(`document.querySelector('input[aria-label="تعداد"]').select()`);
    await type("۲۵");
    check("Quantity accepts typed Persian digits", /۲۵|25/.test(await c.ev(`document.querySelector('input[aria-label="تعداد"]').value`)));
    const preset = await c.ev(`(()=>{const b=[...document.querySelectorAll('section button[aria-pressed]')].find(b=>b.textContent.trim().length);return b?b.textContent.trim():null})()`);
    if (preset) {
      await click(`[...document.querySelectorAll('section button[aria-pressed]')].find(b=>b.getAttribute('aria-pressed')==='false')`);
      check("Quantity preset toggles aria-pressed", (await c.ev(`document.querySelectorAll('section button[aria-pressed=true]').length`)) >= 1);
    }

    // Click-out and the row actions: every offer row has one link to the shop's page
    // (new tab, noopener noreferrer), and the row buttons are evenly spaced, equally tall and aligned at every width.
    const geometry = `(()=>{const rows=[...document.querySelectorAll('table tbody tr')];const out=rows.map(r=>{const buy=r.querySelector('a[data-offer-link]');const sheet=[...r.querySelectorAll('a[href^=http]')].find(a=>a!==buy);const b=buy?.getBoundingClientRect();const s=sheet?.getBoundingClientRect();return {buy:!!buy,ok:!!buy&&buy.target==='_blank'&&/noopener/.test(buy.rel)&&/noreferrer/.test(buy.rel)&&/^https?:/.test(buy.href),w:b?Math.round(b.width):0,h:b?Math.round(b.height):0,left:b?Math.round(b.left):0,sheetH:s?Math.round(s.height):null,gap:s&&b?Math.round(Math.min(Math.abs(s.left-b.right),Math.abs(b.left-s.right))):null,overlap:!!(s&&b)&&!(s.right<=b.left||b.right<=s.left)}});return {rows:rows.length,noLink:out.filter(o=>!o.ok).length,withSheet:out.filter(o=>o.sheetH!=null).length,tightGap:out.filter(o=>o.gap!=null&&o.gap<8).length,unequalHeight:out.filter(o=>o.sheetH!=null&&o.sheetH!==o.h).length,overlap:out.filter(o=>o.overlap).length,buyLeftEdges:new Set(out.map(o=>o.left)).size,buyWidths:new Set(out.map(o=>o.w)).size,small:out.filter(o=>o.h<40).length}})()`;
    for (const vp of VIEWPORTS) {
      await setVp(vp);
      await new Promise((r) => setTimeout(r, 400));
      const g = await c.ev(geometry);
      const wide = vp.width >= 1024; // below the laptop width the rows sit on a grid; their buy buttons are checked for spacing and height
      check(`Offer rows: one click-out link each, 8px+ between buttons, equal heights${wide ? ", aligned column" : ""} (${vp.name ?? vp.width})`,
        g.rows > 0 && g.noLink === 0 && g.tightGap === 0 && g.unequalHeight === 0 && g.overlap === 0 && g.small === 0 && (!wide || (g.buyLeftEdges === 1 && g.buyWidths === 1)), g);
    }
    await setVp(VIEWPORTS[2]);
    // Quantity and offers are one list: a quantity above 1 turns the price cell into the total for that quantity
    // (with the per-piece price under it) and the "cheapest" sort into a sort by that total; flagged rows never get one.
    await click(`[...document.querySelectorAll('[role=group][aria-label="تعدادهای آماده"] button')].find(b=>b.textContent.trim()==='۱۰')`);
    const tot = await c.ev(`(()=>{const fa=(t)=>Number((t||'').replace(/[۰-۹]/g,d=>'۰۱۲۳۴۵۶۷۸۹'.indexOf(d)).replace(/[^0-9]/g,''));const rows=[...document.querySelectorAll('table tbody tr')];const quoted=rows.filter(r=>!r.querySelector('s')&&r.children[2]&&r.children[2].textContent.includes('هر عدد')&&!r.children[2].textContent.includes('کافی نیست'));const totals=quoted.map(r=>fa(r.children[2].querySelector('.num')?.textContent));return {rows:rows.length,quoted:quoted.length,totals:totals.slice(0,6),sorted:totals.every((t,i)=>i===0||totals[i-1]<=t),cheapestOnFirst:quoted.length>0&&quoted[0]===rows[0]&&rows[0].textContent.includes('ارزان‌ترین'),cheapestCount:rows.filter(r=>r.textContent.includes('ارزان‌ترین')).length,sortLabel:document.querySelector('section[aria-labelledby=offers-h] [role=combobox]')?.textContent.trim(),flaggedWithTotal:rows.filter(r=>r.querySelector('s')&&(r.textContent.includes('ارزان‌ترین')||r.children[2].textContent.includes('هر عدد'))).length,oldCalc:document.querySelectorAll('[data-quote-list]').length}})()`);
    check("Quantity 10 shows totals in the offers list, sorted by total, cheapest on the first row only", tot.quoted > 0 && tot.sorted && tot.totals[0] > 0 && tot.cheapestOnFirst && tot.cheapestCount === 1 && /۱۰/.test(tot.sortLabel ?? "") && tot.flaggedWithTotal === 0 && tot.oldCalc === 0, tot);
    await click(`[...document.querySelectorAll('[role=group][aria-label="تعدادهای آماده"] button')].find(b=>b.textContent.trim()==='۱')`);

    // Price spread chart: lanes per class, one tab stop, 24px targets, arrow keys, readout, Escape.
    const chart = await c.ev(`(()=>{const s=document.getElementById('spread-h')?.closest('section');if(!s)return null;const b=[...s.querySelectorAll('button')];return {dots:b.length,stops:b.filter(x=>x.tabIndex===0).length,small:b.filter(x=>{const r=x.getBoundingClientRect();return r.width<24||r.height<24}).length,lanes:s.querySelectorAll('[role=group] > div.mb-2').length,noLabel:b.filter(x=>!x.getAttribute('aria-label')).length}})()`);
    if (chart) {
      check("Spread chart: dots are buttons with an accessible name, 24px targets, one tab stop", chart.dots >= 3 && chart.noLabel === 0 && chart.small === 0 && chart.stops === 1, chart);
      // The idle text is read before the first dot is focused (focusing a dot fills the readout).
      const idle = await c.ev(`document.getElementById('spread-h').closest('section').querySelector('[aria-live]').textContent`);
      await c.ev(`document.getElementById('spread-h').closest('section').querySelector('button').focus()`);
      await press("ArrowLeft");
      const moved = await c.ev(`(()=>{const s=document.getElementById('spread-h').closest('section');return {label:document.activeElement.getAttribute('aria-label'),readout:s.querySelector('[aria-live]').textContent,pressed:document.activeElement.getAttribute('aria-pressed')}})()`);
      check("Spread chart: arrow key moves focus and the readout names the shop and price", !!moved.label && moved.pressed === "true" && moved.readout !== idle && /تومان/.test(moved.readout), moved);
      await press("Escape");
      check("Spread chart: Escape clears the readout", (await c.ev(`document.getElementById('spread-h').closest('section').querySelector('[aria-live]').textContent`)) === idle);
    } else record("interactive", "Price spread chart", "warn", "part has fewer than three prices or a spread under 5%");

    // Offers table: filters, sort dropdown, out-of-stock checkbox.
    const rowsAll = await c.ev(`document.querySelectorAll('#offers-h ~ div table tbody tr, #offers-h ~ * tbody tr').length||document.querySelectorAll('table tbody tr').length`);
    await click(`[...document.querySelectorAll('[role=group][aria-label="اصالت"] button')].find(b=>b.textContent.includes('اصل'))`);
    const rowsOrig = await c.ev(`document.querySelectorAll('table tbody tr').length`);
    check("Offers filter 'original' narrows the table", rowsOrig > 0 && rowsOrig < rowsAll, { rowsAll, rowsOrig });
    await click(`[...document.querySelectorAll('[role=group][aria-label="اصالت"] button')].find(b=>b.textContent.includes('همه'))`);
    await click(`document.querySelector('section[aria-labelledby=offers-h] [role=combobox]')`);
    const oo = await waitFor(`document.querySelectorAll('[role=option]').length||0`);
    check("Offers sort dropdown opens with 3 options", oo === 3, oo);
    await press("ArrowDown");
    await press("Enter");
    check("Offers sort dropdown applies a new order", await c.ev(`document.querySelector('section[aria-labelledby=offers-h] [role=combobox]').textContent.trim()!=='ارزان‌ترین هر عدد'`));
    const hasOut = await c.ev(`!!document.querySelector('section[aria-labelledby=offers-h] input[type=checkbox]')`);
    if (hasOut) {
      const n0 = await c.ev(`document.querySelectorAll('table tbody tr').length`);
      await click(`document.querySelector('section[aria-labelledby=offers-h] input[type=checkbox]')`);
      const n1 = await c.ev(`document.querySelectorAll('table tbody tr').length`);
      check("'Out of stock too' checkbox adds rows", n1 > n0, { n0, n1 });
    }
    // Flagged prices are never the cheapest.
    await go("/part/chip%3A555%3ADIP"); // a page with flagged prices in the 2026-12-20 snapshot (5 of 29 offers); keys change when grouping changes
    const flagged = await c.ev(`(()=>{const rows=[...document.querySelectorAll('table tbody tr')];const bad=rows.filter(r=>r.textContent.includes('مشکوک')&&r.textContent.includes('ارزان‌ترین'));return {flaggedRows:rows.filter(r=>r.textContent.includes('مشکوک')).length,flaggedCheapest:bad.length}})()`);
    check("Flagged prices are never labelled cheapest (page has flagged rows)", flagged.flaggedRows > 0 && flagged.flaggedCheapest === 0, flagged);

    // ---- My list & pasted BOM ----------------------------------------------------------------------
    await go("/list");
    const listItems = await c.ev(`document.querySelectorAll('ul.divide-y > li').length`);
    check("My list shows the part added earlier", listItems >= 1, listItems);
    const tabs = await c.ev(`[...document.querySelectorAll('[role=tab]')].map(t=>t.getAttribute('aria-selected'))`);
    check("List tabs expose aria-selected", tabs.length === 3 && tabs.includes("true"), tabs);
    await click(`document.querySelector('ul.divide-y button[aria-label="یکی بیشتر"]')`);
    check("My list stepper changes the quantity", /۲|2/.test(await c.ev(`document.querySelector('ul.divide-y input[aria-label="تعداد"]')?.value`)));
    await click(`[...document.querySelectorAll('button')].find(b=>b.textContent.includes('محاسبهٔ ارزان‌ترین خرید'))`);
    const planned = await waitFor(`document.querySelector('section[aria-label="جمع خرید"]')?.textContent.trim()`, 8000);
    check("Building the optimal order renders a plan with a total", !!planned, planned);
    const csvEscaped = await c.ev(`(async()=>{
      let blobText=''; const orig=URL.createObjectURL; URL.createObjectURL=b=>{blobText=b; return 'blob:x'};
      const btn=[...document.querySelectorAll('button')].find(b=>b.textContent.includes('CSV')||b.textContent.includes('دانلود'));
      if(!btn) return {skipped:true};
      btn.click(); await new Promise(r=>setTimeout(r,300)); URL.createObjectURL=orig;
      const text = blobText && blobText.text ? await blobText.text() : '';
      const cells=text.split(/\\r?\\n/).flatMap(l=>l.split(','));
      return {rows:text.split(/\\r?\\n/).length, bad:cells.filter(c=>/^["']?[=+\\-@]/.test(c)&&!/^["']?[+-]?\\d/.test(c)).slice(0,3)};
    })()`);
    if (csvEscaped.skipped) record("interactive", "CSV export", "warn", "no export button found");
    else check("CSV export escapes formula cells (=,+,-,@)", csvEscaped.bad.length === 0, csvEscaped);
    await click(`document.querySelector('ul.divide-y button[aria-label="حذف از لیست"]')`);
    check("Removing a line empties the list", (await waitFor(`document.body.textContent.includes('لیست شما خالی است')`)) !== false);

    await go("/bom");
    check("/bom redirects to the paste tab of /list", (await url()) === "/list?mode=paste", await url());
    const submitDisabled = await c.ev(`document.getElementById('bom-text').closest('form').querySelector('button[type=submit]')?.disabled`);
    check("Empty BOM: submit is disabled (prevent, don't scold)", submitDisabled === true);
    const req = await c.ev(`(()=>{const l=document.querySelector('label[for=bom-text]');const t=document.getElementById('bom-text');return {star:!!l?.querySelector('[aria-hidden=true]'),sr:/الزامی/.test(l?.textContent||''),aria:t?.getAttribute('aria-required'),noValidate:t?.closest('form')?.noValidate}})()`);
    check("Required BOM field: red * (aria-hidden), 'الزامی' for screen readers, aria-required, noValidate", req.star && req.sr && req.aria === "true" && req.noValidate, req);
    await click(`document.querySelector('button.rounded-full[type=button]')`);
    check("BOM example button fills the textarea", (await c.ev(`document.getElementById('bom-text').value.length`)) > 5);
    await click(`document.getElementById('bom-text').closest('form').querySelector('button[type=submit]')`);
    const bomPlan = await waitFor(`document.querySelector('section[aria-label="جمع خرید"]')?.textContent.trim()`, 10000);
    check("Pasted BOM builds a plan", !!bomPlan, bomPlan);
    // Over the 100-line cap: a Persian error, never English or a raw code.
    await c.ev(`(()=>{const t=document.getElementById('bom-text');const set=Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set;set.call(t,Array.from({length:301},(_,i)=>'NE555').join('\\n'));t.dispatchEvent(new Event('input',{bubbles:true}))})()`);
    await click(`document.getElementById('bom-text').closest('form').querySelector('button[type=submit]')`);
    const err = await waitFor(`document.getElementById('bom-text').closest('form').querySelector('[role=alert]')?.textContent.trim()`, 8000);
    check("Over-limit BOM names the real cause (the 300-row cap) in Persian, not a connection error", !!err && !/[A-Za-z]{4,}/.test(err) && /۳۰۰/.test(err) && !/اتصال/.test(err), err);

    // 404 and error states.
    await go("/nothing-here");
    check("404 offers a way forward (link to search/home)", await c.ev(`!![...document.querySelectorAll('main a')].find(a=>a.getAttribute('href')==='/')`));
    await go("/part/does-not-exist");
    check("Unknown part key shows the 404 page", await c.ev(`document.querySelector('h1')?.textContent.includes('پیدا نشد')`));

    // Reduced motion.
    await c.send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] });
    await go("/search?q=LM2596");
    const dur = await c.ev(`(()=>{const ds=[...document.querySelectorAll('a,button')].slice(0,80).map(e=>parseFloat(getComputedStyle(e).transitionDuration)||0);return Math.max(...ds)})()`);
    check("prefers-reduced-motion removes transitions", dur <= 0.001, dur);
    await c.send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "no-preference" }] });

    // ---- Upload a BOM file (docs/specs/2026-12-18-excel-bom-import-spec.md, section 7) ---------------------------
    const LIST = `ul[aria-label="ردیف‌های لیست"]`;
    const setFile = async (file) => {
      const { root } = await c.send("DOM.getDocument", { depth: 0 });
      const { nodeId } = await c.send("DOM.querySelector", { nodeId: root.nodeId, selector: "input[type=file]" });
      await c.send("DOM.setFileInputFiles", { files: [file], nodeId });
      const ok = await waitFor(`!!document.querySelector('#up-cols-h')||!!document.querySelector('section[aria-labelledby=up-file-h] [role=alert]')`, 9000);
      await sleep(300);
      return ok;
    };
    const uploadFile = async (file) => {
      await go("/list?mode=upload");
      return setFile(file);
    };
    const upload = (id, lang = "en") => uploadFile(fixtureFile(id, lang));
    const alertText = () => c.ev(`document.querySelector('section[aria-labelledby=up-file-h] [role=alert]')?.textContent.trim()||''`);
    const lineCount = () => c.ev(`document.querySelectorAll('${LIST} > li').length`);
    const buildDisabled = () => c.ev(`[...document.querySelectorAll('button')].find(b=>b.textContent.includes('محاسبهٔ ارزان‌ترین خرید'))?.disabled`);
    // Options live in a popup: scrolling them into view moves the page under it, so click where they already are.
    const pickOption = async (text) => {
      await waitFor(`document.querySelectorAll('[role=option]').length`, 3000);
      await sleep(400);
      const b = await c.ev(`(()=>{const e=window.__a.find(${JSON.stringify(text)},'[role=option]');if(!e)return null;e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect();const p=document.querySelector('[role=listbox]')?.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2,popup:p&&[Math.round(p.top),Math.round(p.bottom)],vh:innerHeight}})()`);
      lastHit = `option ${text}: ` + JSON.stringify(b) + ` options=${await c.ev("document.querySelectorAll('[role=option]').length")}`;
      if (!b) return false;
      await c.send("Input.dispatchMouseEvent", { type: "mouseMoved", x: b.x, y: b.y });
      await sleep(250);
      await mouse(b.x, b.y);
      await sleep(400);
      return true;
    };
    const uploadJourney = async (vpName) => {
      const tag = ` (${vpName})`;
      consoleErrors.length = 0;
      await go("/list?mode=upload");
      check("Upload: the tab is selected, the file field is labelled and sample links exist" + tag,
        await c.ev(`(()=>{const t=[...document.querySelectorAll('[role=tab]')].find(b=>b.textContent.includes('بارگذاری فایل'));const i=document.querySelector('input[type=file]');return !!t&&t.getAttribute('aria-selected')==='true'&&!!i&&!!document.querySelector('label[for="'+i.id+'"]')&&!!document.querySelector('a[href="/bom-template.xlsx"]')&&!!document.querySelector('a[href="/bom-template.csv"]')})()`));
      // a Persian sheet with title rows
      const loaded = await upload("H-02", "fa");
      const want = fixtureEntry("H-02", "fa").expect.lines.length;
      check("Upload: a file is read and the columns step takes focus" + tag, loaded && (await c.ev(`document.activeElement?.id==='up-cols-h'`)));
      const got = await lineCount();
      check("Upload: every expected line is listed" + tag, got === want, { got, want });
      check("Upload: each column has a role dropdown" + tag, (await c.ev(`document.querySelectorAll('section[aria-labelledby=up-cols-h] [role=combobox]').length`)) >= 5);
      consoleErrors.length = 0;
      reportStatic(`Upload (file loaded) @ ${vpName}`, await c.ev(STATIC_AUDIT));
      await shot(`upload-loaded-${vpName}.png`);
      // change a column role: the file is read again with the override
      await click(`[...document.querySelectorAll('section[aria-labelledby=up-cols-h] [role=combobox]')].find(b=>b.textContent.replace('▼','').trim()==='تعداد')`);
      await pickOption('نادیده بگیر');
      const flagged = await waitFor(`document.body.textContent.includes('تعداد نوشته نشده')`, 6000);
      check("Upload: changing a column role re-reads the file (ignored quantity column flags every line)" + tag, !!flagged && (await lineCount()) === want);
      // edit, remove, boards
      await upload("H-02", "fa");
      await click(`document.querySelector('${LIST} input[id^="up-q-"]')`);
      await c.ev(`document.querySelector('${LIST} input[id^="up-q-"]').select()`);
      await type("۷");
      check("Upload: a quantity can be typed in Persian digits" + tag, (await c.ev(`document.querySelector('${LIST} input[id^="up-q-"]').value`)) === "۷");
      await click(`document.querySelector('${LIST} button[aria-label^="حذف ردیف"]')`);
      check("Upload: a line can be removed" + tag, (await lineCount()) === want - 1);
      await click(`document.querySelector('button[aria-label="یکی بیشتر"]')`);
      check("Upload: the boards multiplier shows on the lines" + tag, await c.ev(`document.body.textContent.includes('بُرد =')`));
      // build the order
      await upload("F-01", "en");
      await click(`[...document.querySelectorAll('button')].find(b=>b.textContent.includes('محاسبهٔ ارزان‌ترین خرید'))`);
      const plan = await waitFor(`document.querySelector('section[aria-label="جمع خرید"]')?.textContent.trim()`, 20000);
      check("Upload: the order is built from the file and names it" + tag, !!plan && (await c.ev(`document.body.textContent.includes('از فایل')`)), plan);
      // lines that need fixing block the build until fixed or removed
      await upload("Q-05", "en");
      check("Upload: lines with bad quantities disable the build and say why" + tag, (await buildDisabled()) === true && /نیاز به اصلاح/.test(await c.ev(`document.querySelector('[role=alert]')?.textContent||''`)));
      for (let i = 0; i < 12 && (await buildDisabled()); i++) {
        await click(`document.querySelector('${LIST} li:has([aria-invalid=true]) button[aria-label^="حذف ردیف"]')`);
      }
      check("Upload: removing the bad lines enables the build" + tag, (await buildDisabled()) === false);
      // refusals are in Persian, never a code
      for (const [id, word] of [["F-06", "رمزدار"], ["F-11", "پشتیبانی نمی‌شود"], ["F-03", "خالی"], ["F-07", "ایمن نیست"], ["F-05", "خراب"]]) {
        await upload(id, "en");
        const t = await alertText();
        check(`Upload: ${id} is refused in Persian` + tag, t.includes(word) && !/import_|[A-Za-z]{5,}/.test(t), t);
      }
      // a long list is one order; a list beyond the cap is refused in Persian
      const csvOf = (n) => "qty,part\r\n" + Array.from({ length: n }, (_, i) => `1,PART${1000 + i}X`).join("\r\n") + "\r\n";
      const big = path.join(os.tmpdir(), "lahim-audit-250.csv");
      fs.writeFileSync(big, csvOf(250));
      await uploadFile(big);
      check("Upload: a 250-line list is read in full and can be built" + tag, (await lineCount()) === 250 && (await buildDisabled()) === false);
      const huge = path.join(os.tmpdir(), "lahim-audit-320.csv");
      fs.writeFileSync(huge, csvOf(320));
      await uploadFile(huge);
      const hugeText = await alertText();
      check("Upload: a list over 300 lines is refused in Persian with the real limit" + tag, /۳۰۰/.test(hugeText) && !/import_|[A-Za-z]{5,}/.test(hugeText), hugeText);
      // no part column: the columns stay so the person can choose one
      const odd = path.join(os.tmpdir(), "lahim-audit-odd.csv");
      fs.writeFileSync(odd, "alpha,beta,gamma\r\nfoo,bar,baz\r\n");
      await uploadFile(odd);
      check("Upload: with no part column the columns are still shown with a warning" + tag, (await c.ev(`document.querySelectorAll('section[aria-labelledby=up-cols-h] [role=combobox]').length`)) >= 3 && (await c.ev(`document.body.textContent.includes('ستونی برای شمارهٔ قطعه پیدا نشد')`)));
      await click(`[...document.querySelectorAll('section[aria-labelledby=up-cols-h] [role=combobox]')].find(b=>/نقش ستون/.test(b.getAttribute('aria-label')||''))`);
      await pickOption('شمارهٔ قطعه');
      check("Upload: choosing the part column produces lines" + tag, !!(await waitFor(`document.querySelectorAll('${LIST} > li').length>0`, 6000)));
    };
    await setVp(VIEWPORTS[2]);
    await uploadJourney("desktop");

    // ---- Phone ----------------------------------------------------------------------------------------
    await setVp(VIEWPORTS[0]);
    await go("/search?q=LM2596");
    const rows = await c.ev(`(()=>{const h=innerHeight;return [...document.querySelectorAll('ol[aria-label="قطعه‌ها"] > li')].filter(li=>{const b=li.getBoundingClientRect();return b.top>=0&&b.bottom<=h}).length})()`);
    check("Phone results: four full rows above the fold (contract)", rows >= 4, rows);
    const header = await c.ev(`(()=>{const h=document.querySelector('header');const items=[...h.querySelectorAll('a,button,input')].filter(window.__a.vis).map(e=>e.getBoundingClientRect());return {height:Math.round(h.getBoundingClientRect().height),rowsTop:new Set(items.map(b=>Math.round(b.top/10))).size}})()`);
    check("Phone header fits one row", header.rowsTop <= 2 && header.height <= 70, header);
    // Filter sheet: opens, locks scroll, Escape closes, focus returns, choosing a facet closes it.
    await click(`document.querySelector('button.lg\\\\:hidden')`);
    const sheet = await c.ev(`({open:!!document.querySelector('[role=dialog][aria-modal=true]'),lock:getComputedStyle(document.body).overflow==='hidden'})`);
    check("Filter sheet opens as a modal dialog and locks page scroll", sheet.open && sheet.lock, sheet);
    await press("Escape");
    check("Escape closes the filter sheet", await c.ev(`!document.querySelector('[role=dialog]')`));
    const sheetFocus = await c.ev(`document.activeElement?.tagName`);
    record("interactive", "Focus returns to the filters button after closing the sheet", sheetFocus === "BUTTON" ? true : "warn", sheetFocus === "BUTTON" ? "" : `focus is on ${sheetFocus}`);
    check("Page scroll is restored after the sheet closes", await c.ev(`getComputedStyle(document.body).overflow!=='hidden'`));
    await click(`document.querySelector('button.lg\\\\:hidden')`);
    await click(`document.querySelector('[role=dialog] a')`);
    check("Choosing a facet in the sheet applies it and closes the sheet", (await waitFor(`/category=|form=|package=|shop=|in_stock=|original_only=/.test(location.search)&&!document.querySelector('[role=dialog]')`)) !== false, await url());
    // Phone sort dropdown.
    await go("/search?q=LM2596");
    await click(`document.querySelector('main [role=combobox]')`);
    const po = await waitFor(`document.querySelectorAll('[role=option]').length||0`);
    check("Phone sort dropdown options are 44px tall", po === 3 && (await c.ev(`[...document.querySelectorAll('[role=option]')].every(o=>o.getBoundingClientRect().height>=43.5)`)), po);
    await press("Escape");
    // Phone: part page order = photo, name, price, facts; BackLink present.
    await go(PART);
    check("Phone part page: BackLink present and 44px tall", await c.ev(`(()=>{const a=document.querySelector('main a[href^="/search"]');return !!a&&a.getBoundingClientRect().height>=43.5})()`));
    await shot("part-390-final.png");

    await setVp(VIEWPORTS[0]);
    await uploadJourney("phone");

    console.log(`\n=== Network and console during the run ===`);
    const uniqueFailed = [...new Set(failedReqs)];
    const unexpected = uniqueFailed.filter((r) => !/\/api\/img\?|\/nothing-here|\/part\/does-not-exist|\/_next\/image|\/favicon\.ico|\/api\/bom/.test(r));
    record("network", "No unexpected 4xx/5xx responses", unexpected.length === 0, unexpected.slice(0, 6).join(" ; "));
    const imgFails = uniqueFailed.filter((r) => /\/api\/img\?/.test(r));
    if (imgFails.length) record("network", "Dead shop images degrade to the drawn outline (502 on /api/img)", "warn", `${imgFails.length} image(s): ${imgFails.slice(0, 2).join(" ; ")}`);

    c.close();
    browser.close();
  } finally {
    chrome.kill("SIGKILL");
  }

  const total = results.length;
  const summary = { date: new Date().toISOString(), base: BASE, total, passed: results.filter((r) => r.ok === true).length, warned, failed, results };
  fs.writeFileSync(path.join(OUT, "ui-ux-audit.json"), JSON.stringify(summary, null, 2));
  console.log(`\n========================================\nChecks: ${total}   Passed: ${summary.passed}   Warnings: ${warned}   Failed: ${failed}\nReport: ${path.join(OUT, "ui-ux-audit.json")}\n========================================`);
  process.exit(failed ? 1 : 0);
}

main().catch((e) => {
  console.error("Audit script fatal error:", e);
  process.exit(1);
});
