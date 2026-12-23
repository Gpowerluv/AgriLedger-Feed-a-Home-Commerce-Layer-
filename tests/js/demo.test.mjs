/*
 * The console in demo mode: the path a visitor on GitHub Pages actually uses.
 * Drives real clicks on real DOM, against the in-browser store.
 */
import { boot, reporter } from "./harness.mjs";

const { ok, done } = reporter("console.html · demo store");

/* ---------------------------------------------------------------- session 1 */
const A = boot();
const { txt, g, click, submit, tab, rows, logLines, wait, calls, doc } = A;

await wait(80);
ok("boots in demo mode", /demo/i.test(txt("statusPill")), txt("statusPill"));
ok("bar chart painted on boot", calls.cvBars && calls.cvBars.fillText > 0, JSON.stringify(calls.cvBars));
ok("gauge painted on boot", calls.cvGauge && calls.cvGauge.arc > 0, JSON.stringify(calls.cvGauge));

await wait(420);
ok("seeds a trade on boot", txt("kFarms") === "1" && txt("kOrders") === "1", `${txt("kFarms")} farms, ${txt("kOrders")} orders`);
ok("GMV reflects the seeded order", /70/.test(txt("kGmv")), txt("kGmv"));
ok("fee is 3,500", /3,500/.test(txt("kFee")), txt("kFee"));
ok("available kg dropped to 300", /300/.test(txt("kKg")), txt("kKg"));
ok("orders table has a row", rows() === 1, rows());

click("seedBtn");
await wait(360);
ok("seed button adds another trade", txt("kFarms") === "2" && txt("kOrders") === "2", `${txt("kFarms")} farms, ${txt("kOrders")} orders`);
ok("bar chart draws bars", calls.cvBars.fillRect >= 2, calls.cvBars.fillRect);
ok("donut draws an arc", calls.cvDonut.arc > 0, calls.cvDonut.arc);

const fundBtn = g("tableWrap").querySelector("[data-esc='funded']");
ok("row offers Fund", !!fundBtn);
fundBtn.dispatchEvent(new A.win.MouseEvent("click", { bubbles: true }));
await wait(240);
ok("escrow moved to funded", /funded/.test(g("tableWrap").textContent));
ok("funding mints a test reference", /PSK_TEST_[0-9A-F]{12}/.test(g("tableWrap").textContent), "");
ok("the reference says it is a test", /PSK_TEST_/.test(g("tableWrap").textContent), "");

const relBtn = g("tableWrap").querySelector("[data-esc='released']");
ok("row now offers Release", !!relBtn);
relBtn.dispatchEvent(new A.win.MouseEvent("click", { bubbles: true }));
await wait(240);
ok("escrow moved to released", /released/.test(g("tableWrap").textContent));

tab("lots");
await wait(80);
ok("lots tab renders", /Cassava/.test(g("tableWrap").textContent));
tab("farms");
await wait(80);
ok("farms tab renders", /Oka Cluster/.test(g("tableWrap").textContent));

doc.querySelector('.chip[data-moist="23"]').dispatchEvent(new A.win.MouseEvent("click", { bubbles: true }));
ok("moisture chip sets the field", g("tMoist").value === "23", g("tMoist").value);
submit("teleForm");
await wait(280);
ok("telemetry logs high risk", /high/i.test(g("log").textContent), g("log").lastChild.textContent.slice(0, 44));
ok("gauge shows 23", /23\.0%/.test(txt("gaugeNote")), txt("gaugeNote"));
tab("telemetry");
await wait(80);
ok("telemetry tab lists the reading", /23\.0%/.test(g("tableWrap").textContent));

tab("orders");
click("seedBtn");
await wait(340);
g("oKg").value = "99999";
submit("orderForm");
await wait(280);
const toastTxt = doc.querySelector(".toast") ? doc.querySelector(".toast").textContent : "";
ok("oversized order rejected", /exceeds/i.test(g("log").textContent + toastTxt));

click("seedBtn");
await wait(340);
click("fundAllBtn");
await wait(340);
ok("bulk fund works", doc.querySelectorAll("[data-esc='released']").length > 0);
click("releaseAllBtn");
await wait(340);
ok("bulk release works", /released/.test(g("tableWrap").textContent));

click("exportBtn");
await wait(80);
click("copyBtn");
await wait(80);
click("tabExport");
await wait(80);
ok("exports do not throw", A.errs.length === 0, A.errs.slice(0, 2).join(" | "));

click("clearBtn");
await wait(60);
ok("clear log keeps one line", logLines() === 1, logLines());

click("healthBtn");
await wait(160);
ok("health check logs ok", /health check ok/i.test(g("log").textContent));

g("apiBase").value = "https://no-such-api.invalid";
click("connectBtn");
await wait(420);
ok("unreachable API degrades to a status", /off|unreachable|error/i.test(txt("statusPill")), txt("statusPill"));

click("demoBtn");
await wait(200);
ok("back to demo mode", /demo/i.test(txt("statusPill")), txt("statusPill"));
ok("no uncaught errors in session 1", A.errs.length === 0, A.errs.slice(0, 3).join(" | "));

/* ------------------------------------------------- session 2 · persistence */
const shared = {};
const B = boot({ store: shared });
await wait(460);
ok("session 2 seeds itself", B.txt("kFarms") === "1", B.txt("kFarms"));
ok("state written to localStorage", !!shared["agriledger.console.v1"], Object.keys(shared).join(","));

B.tab("farms");
await wait(80);
ok("farm starts unverified", /unverified/.test(B.g("tableWrap").textContent));
const vbtn = B.g("tableWrap").querySelector("[data-verify]");
ok("a Verify button exists", !!vbtn, vbtn && vbtn.textContent);
vbtn.dispatchEvent(new B.win.MouseEvent("click", { bubbles: true }));
await wait(280);
ok("farm becomes verified", /verified/.test(B.g("tableWrap").textContent) && !/unverified/.test(B.g("tableWrap").textContent));
ok("button flips to Unverify", /Unverify/.test(B.g("tableWrap").textContent));

B.tab("orders");
await wait(80);
const rowCount = B.rows();
B.g("filterBox").value = "zzzz";
B.g("filterBox").dispatchEvent(new B.win.Event("input", { bubbles: true }));
await wait(60);
ok("filter hides rows", B.rows() === 0, `${rowCount} → 0`);
ok("filter explains itself", /match that filter/i.test(B.g("tableWrap").textContent), B.g("tableWrap").textContent.slice(0, 40));
B.g("filterBox").value = "benin";
B.g("filterBox").dispatchEvent(new B.win.Event("input", { bubbles: true }));
await wait(60);
ok("filter matches the buyer", B.rows() === 1, "1 row");

B.click("seedBtn");
await wait(380);
ok("two trades before a reload", B.txt("kFarms") === "2", B.txt("kFarms"));

/* ---------------------------------------------------- session 3 · reload */
const C = boot({ store: shared });
await wait(520);
ok("reload restores the workspace", C.txt("kFarms") === "2", C.txt("kFarms"));
ok("reload does not seed a third trade", C.txt("kOrders") === "2", C.txt("kOrders"));
C.tab("farms");
await wait(80);
ok("verification survived the reload", /verified/.test(C.g("tableWrap").textContent));

C.click("resetDataBtn");
await wait(520);
ok("reset wipes and re-seeds", C.txt("kFarms") === "1" && C.txt("kOrders") === "1", `${C.txt("kFarms")}/${C.txt("kOrders")}`);
const stored = JSON.parse(shared["agriledger.console.v1"] || "{}");
ok("storage reflects the reset", stored.db && stored.db.farms.length === 1, stored.db && `${stored.db.farms.length} farms`);

/* --------------------------------------------- session 4 · corrupt storage */
const D = boot({ store: { "agriledger.console.v1": "{not json" } });
await wait(480);
ok("corrupt storage recovers", D.txt("kFarms") === "1", D.txt("kFarms"));
ok("no uncaught errors anywhere", [A, B, C, D].every((s) => s.errs.length === 0),
  [A, B, C, D].flatMap((s) => s.errs).slice(0, 2).join(" | "));

done();
