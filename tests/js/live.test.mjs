/*
 * The console in live mode, driven against a real FastAPI server over real HTTP.
 *
 * Everything here crosses the wire: the forms the operator fills in, the
 * responses the API returns, the numbers the charts draw. Demo mode was well
 * covered; this is the half that a paying cold hub would actually use.
 *
 * Needs an API to talk to:
 *   uvicorn api.main:app --port 8010 &
 *   BASE_URL=http://127.0.0.1:8010 node live.test.mjs
 *
 * Without BASE_URL the file reports SKIP and exits 0, so `npm test` still works
 * on a laptop with no server running.
 */
import { boot, reporter } from "./harness.mjs";

const BASE = (process.env.BASE_URL || "").replace(/\/+$/, "");

if (!BASE) {
  console.log("\nconsole.html · live API — SKIP (set BASE_URL to run)\n");
  process.exit(0);
}

const { ok, done } = reporter(`console.html · live API (${BASE})`);

/* Server truth, read independently of the page, so a passing assertion means
   the UI and the API agree rather than the UI agreeing with itself. */
const api = async (method, path, body) => {
  const res = await fetch(BASE + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  const txt = await res.text();
  return { status: res.status, data: txt ? JSON.parse(txt) : null };
};
const farmCount = async () => (await api("GET", "/farms/")).data.length;
const orderCount = async () => (await api("GET", "/orders/")).data.length;
const summary = async () => (await api("GET", "/analytics/summary")).data;
const money = (n) => "₦" + Math.round(n).toLocaleString("en-US");

const S = boot({ injectFetch: true });
const { txt, g, click, submit, tab, wait, doc } = S;

await wait(520);                              // let the demo seed settle
ok("starts in demo mode", /demo/i.test(txt("statusPill")), txt("statusPill"));

/* a demo telemetry reading exists before we go live, so the switch is testable */
S.doc.querySelector('.chip[data-moist="23"]').dispatchEvent(new S.win.MouseEvent("click", { bubbles: true }));
submit("teleForm");
await wait(300);

const farmsBefore = await farmCount();
const ordersBefore = await orderCount();

g("apiBase").value = BASE;
click("connectBtn");
await wait(900);

ok("connects to the live API", /live/i.test(txt("statusPill")), txt("statusPill"));
ok("live mode does not seed the server", (await farmCount()) === farmsBefore, `${farmsBefore} → ${await farmCount()}`);
ok("KPI strip mirrors the server", txt("kFarms") === String(farmsBefore), `${txt("kFarms")} vs ${farmsBefore}`);

tab("telemetry");
await wait(80);
ok("no demo telemetry leaks into live", !/23\.0%/.test(g("tableWrap").textContent), g("tableWrap").textContent.slice(0, 40));

/* ---------------------------------------------------- register a co-op live */
tab("orders");
g("fName").value = "Live Test Co-op";
g("fState").value = "Ondo";
g("fArea").value = "Irele";
g("fPhone").value = "+2348000000077";
submit("farmForm");
await wait(700);
ok("farm reaches the API", (await farmCount()) === farmsBefore + 1, `${farmsBefore} → ${await farmCount()}`);
const farm = (await api("GET", "/farms/")).data.find((f) => f.name === "Live Test Co-op");
ok("farm fields survived the wire", !!farm && farm.location_state === "Ondo" && farm.verified === false, farm && farm.cluster_area);

/* ------------------------------------------------------- publish a lot live */
g("lFarm").value = farm.id;
g("lCrop").value = "Yam";
g("lKg").value = "400";
g("lPrice").value = "480";
g("lMoist").value = "12";
submit("listingForm");
await wait(700);
const listing = (await api("GET", "/listings/")).data.find((l) => l.farm_id === farm.id);
ok("lot reaches the API", !!listing && listing.crop_type === "Yam", listing && `${listing.crop_type} ${listing.quantity_kg}kg`);
ok("lot is priced as typed", !!listing && listing.unit_price_ngn === 480, listing && listing.unit_price_ngn);

/* ---------------------------------------------------------- place an order */
const gmvBefore = (await summary()).gross_gmv_ngn;
g("oListing").value = listing.id;
g("oBuyer").value = "Live Cold Hub";
g("oType").value = "cold_hub";
g("oKg").value = "150";
submit("orderForm");
await wait(800);

const order = (await api("GET", "/orders/")).data.find((o) => o.listing_id === listing.id);
ok("order reaches the API", !!order && order.quantity_kg === 150, order && `${order.quantity_kg}kg`);
ok("API fee is 5% of gross", !!order && order.platform_fee_ngn === 150 * 480 * 0.05, order && order.platform_fee_ngn);
ok("API order starts pending", !!order && order.escrow_status === "pending", order && order.escrow_status);

const after = await summary();
ok("server GMV grew by the order", Math.round(after.gross_gmv_ngn - gmvBefore) === 72000, `${gmvBefore} → ${after.gross_gmv_ngn}`);
ok("console GMV matches the server", /72/.test(txt("kGmv")), `${txt("kGmv")} vs ${money(after.gross_gmv_ngn)}`);
ok("console fee matches the server", /3,600|3\.6/.test(txt("kFee")), txt("kFee"));
ok("orders table shows the new order", /Live Cold Hub/.test(g("tableWrap").textContent), "");

/* --------------------------------------------------- escrow, end to end */
const fundBtn = g("tableWrap").querySelector("[data-esc='funded']");
ok("live row offers Fund", !!fundBtn);
fundBtn.dispatchEvent(new S.win.MouseEvent("click", { bubbles: true }));
await wait(700);
const funded = (await api("GET", `/orders/`)).data.find((o) => o.id === order.id);
ok("PATCH escrow reached the API", funded.escrow_status === "funded", funded.escrow_status);

/* ------------------------------------------------- verification, end to end */
tab("farms");
await wait(80);
const vbtn = [...g("tableWrap").querySelectorAll("[data-verify]")]
  .find((b) => b.getAttribute("data-to") === "true");
ok("live farm row offers Verify", !!vbtn);
vbtn.dispatchEvent(new S.win.MouseEvent("click", { bubbles: true }));
await wait(700);
const verified = (await api("GET", `/farms/${farm.id}`)).data;
ok("PATCH verification reached the API", verified.verified === true, verified.verified);

/* ------------------------------------------- rejection paths over the wire */
g("oKg").value = "999999";
submit("orderForm");
await wait(700);
ok("oversized order is refused by the API", /exceeds/i.test(g("log").textContent), g("log").lastChild.textContent.slice(0, 46));

/* ------------------------------------------------------------- back to demo */
click("demoBtn");
await wait(300);
ok("returns to demo mode", /demo/i.test(txt("statusPill")), txt("statusPill"));
ok("demo store was not polluted by live data", !/Live Cold Hub/.test(g("tableWrap").textContent) && !/Live Test Co-op/.test(g("tableWrap").textContent), "");

ok("no uncaught errors", S.errs.length === 0, S.errs.slice(0, 3).join(" | "));
done();
