/*
 * Shared harness for the console tests.
 *
 * The console is a single static file with no framework, so the only honest way
 * to test it is to run it in a DOM. jsdom does that without downloading a
 * browser, and the canvas counters let us assert that charts actually painted
 * rather than just that a function was called.
 */
import { JSDOM } from "jsdom";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
export const CONSOLE_PATH = join(HERE, "..", "..", "web", "console.html");
export const HTML = readFileSync(CONSOLE_PATH, "utf8");

const noop = () => {};

/* Every canvas 2d call is counted per canvas id, so a test can prove that
   drawBars actually issued fillRects instead of silently bailing out. */
function makeCanvasStub(calls) {
  return function stub(id) {
    const c = (calls[id] = calls[id] || { arc: 0, fill: 0, stroke: 0, fillRect: 0, fillText: 0, texts: [] });
    return new Proxy(
      {
        setTransform: noop,
        clearRect: noop,
        beginPath: noop,
        closePath: noop,
        moveTo: noop,
        lineTo: noop,
        arc: () => c.arc++,
        fill: () => c.fill++,
        stroke: () => c.stroke++,
        fillRect: () => c.fillRect++,
        strokeRect: () => c.fillRect++,
        save: noop,
        restore: noop,
        lineCap: noop,
        textBaseline: noop,
        createLinearGradient: () => ({ addColorStop: noop }),
        fillText: (t) => {
          c.fillText++;
          c.texts.push(String(t));
        },
      },
      {
        get: (t, k) => (k in t ? t[k] : undefined),
        set: (t, k, v) => {
          t[k] = v;
          return true;
        },
      }
    );
  };
}

/**
 * Boot console.html in jsdom.
 * @param {object} opts
 * @param {object} [opts.store]  backing object for localStorage, share it across
 *                               boots to simulate a page reload
 * @param {boolean} [opts.injectFetch] expose the host's fetch to the page
 */
export function boot(opts = {}) {
  const store = opts.store || {};
  const calls = {};

  const dom = new JSDOM(HTML, {
    runScripts: "dangerously",
    pretendToBeVisual: true,
    url: "https://gpowerluv.github.io/AgriLedger-Feed-a-Home-Commerce-Layer-/console.html",
    beforeParse(w) {
      w.devicePixelRatio = 2;
      w.HTMLCanvasElement.prototype.getContext = function () {
        return makeCanvasStub(calls)(this.id || "anon");
      };
      Object.defineProperty(w.HTMLElement.prototype, "clientWidth", { get: () => 360, configurable: true });
      Object.defineProperty(w.HTMLElement.prototype, "clientHeight", { get: () => 150, configurable: true });
      w.HTMLElement.prototype.getBoundingClientRect = () => ({
        width: 360, height: 150, top: 0, left: 0, right: 360, bottom: 150,
      });
      w.URL.createObjectURL = () => "blob:stub";
      w.URL.revokeObjectURL = noop;
      w.HTMLAnchorElement.prototype.click = noop;
      w.navigator.clipboard = { writeText: () => Promise.resolve() };

      /* jsdom ships its own localStorage (real one, url-scoped). Replace it with
         a plain object when the test wants to swap the page while keeping data. */
      Object.defineProperty(w, "localStorage", {
        configurable: true,
        value: {
          getItem: (k) => (k in store ? store[k] : null),
          setItem: (k, v) => {
            store[k] = String(v);
          },
          removeItem: (k) => {
            delete store[k];
          },
          clear: () => {
            Object.keys(store).forEach((k) => delete store[k]);
          },
        },
      });

      if (opts.injectFetch) w.fetch = (...args) => fetch(...args);
    },
  });

  const win = dom.window;
  const doc = win.document;
  const errs = [];
  win.addEventListener("error", (e) => errs.push(String((e.error && e.error.stack) || e.message)));
  win.addEventListener("unhandledrejection", (e) => errs.push("unhandled: " + e.reason));

  const g = (id) => doc.getElementById(id);
  const txt = (id) => g(id).textContent.trim();
  const click = (id) => g(id).dispatchEvent(new win.MouseEvent("click", { bubbles: true }));
  const submit = (id) => g(id).dispatchEvent(new win.Event("submit", { bubbles: true, cancelable: true }));
  const tab = (name) => doc.querySelector(`.tab[data-tab="${name}"]`).dispatchEvent(new win.MouseEvent("click", { bubbles: true }));
  const rows = () => g("tableWrap").querySelectorAll("tbody tr").length;
  const logLines = () => g("log").children.length;
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const settled = (ms = 500) => wait(ms);

  return { win, doc, errs, g, txt, click, submit, tab, rows, logLines, wait, settled, calls, store };
}

/** Tiny reporter: prints aligned PASS/FAIL lines and sets an honest exit code. */
export function reporter(title) {
  let pass = 0;
  let fail = 0;
  console.log(`\n${title}`);
  return {
    ok(name, cond, detail) {
      const extra = detail === undefined || detail === "" ? "" : String(detail).slice(0, 60);
      if (cond) {
        pass++;
        console.log("  PASS  " + name.padEnd(46) + extra);
      } else {
        fail++;
        console.log("  FAIL  " + name.padEnd(46) + extra);
      }
      return !!cond;
    },
    done() {
      console.log(`\n${pass}/${pass + fail} passed\n`);
      process.exit(fail ? 1 : 0);
    },
  };
}
