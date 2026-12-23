/*
 * Workspace switching: one console, several clusters.
 *
 * The console is not multi-tenant — the API has no auth. What this does is
 * scope the view over the ledger the API returned, and every assertion here
 * exists to prove the scope is real: the figures, the tables, the charts and
 * the form defaults all follow it, and the export still carries everything.
 */
import { boot, reporter } from "./harness.mjs";

const { ok, done } = reporter("console.html · cluster workspaces");

const S = boot();
const { txt, g, click, submit, tab, rows, wait, doc, calls } = S;

await wait(520);
ok("boots with a cluster selector", !!g("wsSelect"), "");
ok("seeds one cluster on boot", g("wsSelect").options.length === 2, `${g("wsSelect").options.length} options`);
ok("names the seeded cluster", /Benin City, Edo/.test(g("wsSelect").textContent), g("wsSelect").textContent.trim());
ok("starts on all clusters", g("wsSelect").value === "all", g("wsSelect").value);
ok("scope banner is hidden while unscoped", g("scopeBar").hidden === true, "");

/* two more seeds → three clusters, one trade each */
click("seedBtn");
await wait(420);
click("seedBtn");
await wait(420);

ok("three clusters after three seeds", g("wsSelect").options.length === 4, g("wsSelect").textContent.replace(/\s+/g, " ").trim());
ok("Ondo appears", /Irele, Ondo/.test(g("wsSelect").textContent), "");
ok("all-scope totals everything", txt("kFarms") === "3" && txt("kOrders") === "3", `${txt("kFarms")}/${txt("kOrders")}`);

/* ------------------------------------------------------------- scope to Ondo */
const before = { bars: calls.cvBars.fillRect, donut: calls.cvDonut.arc };
g("wsSelect").value = "Ondo|Irele";
g("wsSelect").dispatchEvent(new S.win.Event("change", { bubbles: true }));
await wait(120);

ok("scope banner appears", g("scopeBar").hidden === false, "");
ok("banner names the cluster", txt("scopeName") === "Irele, Ondo", txt("scopeName"));
ok("banner counts the cluster", /1 co-op, 1 lot, 1 order/.test(txt("scopeCounts")), txt("scopeCounts"));

ok("KPI farms is scoped", txt("kFarms") === "1", txt("kFarms"));
ok("KPI orders is scoped", txt("kOrders") === "1", txt("kOrders"));
ok("KPI GMV is the Ondo order", txt("kGmv") === "₦62k", `${txt("kGmv")} (150 kg × ₦410)`);
ok("KPI fee is the Ondo fee", txt("kFee") === "₦3,075", txt("kFee"));
ok("KPI kg is the Ondo balance", txt("kKg") === "270 kg", txt("kKg"));

ok("tables are scoped", rows() === 1 && /Ondo Fresh Hub/.test(g("tableWrap").textContent), rows());
ok("bars re-drew for the scope", calls.cvBars.fillRect > before.bars, `${before.bars} → ${calls.cvBars.fillRect}`);
ok("donut re-drew for the scope", calls.cvDonut.arc > before.donut, "");

tab("lots");
await wait(80);
ok("lots tab is scoped", /Yam/.test(g("tableWrap").textContent) && !/Cassava/.test(g("tableWrap").textContent), "");
tab("farms");
await wait(80);
ok("farms tab is scoped", /Irele Growers/.test(g("tableWrap").textContent) && !/Oka Cluster/.test(g("tableWrap").textContent), "");

ok("order form only offers scoped lots", g("oListing").options.length === 1, g("oListing").options.length);
ok("farm form defaults to the cluster", g("fState").value === "Ondo" && g("fArea").value === "Irele",
  `${g("fState").value}/${g("fArea").value}`);

/* ------------------------------------------------- an order placed while scoped */
tab("orders");
await wait(60);
g("oKg").value = "60";
submit("orderForm");
await wait(420);
ok("a new order lands inside the cluster", txt("kOrders") === "2", txt("kOrders"));
ok("the other clusters did not move", txt("kFarms") === "1", txt("kFarms"));

/* ------------------------------------------------------ export is not scoped */
let copied = "";
S.win.navigator.clipboard = { writeText: (t) => { copied = t; return Promise.resolve(); } };
click("copyBtn");
await wait(120);
const dump = JSON.parse(copied || "{}");
ok("export carries every cluster", dump.farms && dump.farms.length === 3, dump.farms && `${dump.farms.length} farms`);
ok("export records the scope you were in", dump.workspace && dump.workspace.scope === "Ondo|Irele",
  dump.workspace && dump.workspace.scope);

/* ------------------------------------------------------------- back to all */
click("scopeClear");
await wait(150);
ok("show-all clears the scope", txt("kFarms") === "3" && g("scopeBar").hidden === true, txt("kFarms"));

/* ------------------------------------------- the scope survives a page reload */
g("wsSelect").value = "Edo|Ekpoma";
g("wsSelect").dispatchEvent(new S.win.Event("change", { bubbles: true }));
await wait(120);
ok("scoped to Ekpoma", txt("kFarms") === "1" && /Ekpoma, Edo/.test(g("wsSelect").textContent), txt("kFarms"));
ok("Ekpoma is its own cluster", txt("kOrders") === "1" && g("scopeBar").hidden === false, txt("scopeName"));

const shared = S.store;
const R = boot({ store: shared });
await wait(560);
ok("reload restores the workspace", R.g("wsSelect").value === "Edo|Ekpoma", R.g("wsSelect").value);
ok("reload restores its figures", R.txt("kFarms") === "1" && R.g("scopeBar").hidden === false, R.txt("kFarms"));

/* --------------------------- resetting while scoped must not strand the view */
R.click("resetDataBtn");
await wait(560);
ok("reset falls back to all clusters", R.g("wsSelect").value === "all" && R.g("scopeBar").hidden === true, R.g("wsSelect").value);
ok("reset re-seeds one trade", R.txt("kFarms") === "1" && R.txt("kOrders") === "1", `${R.txt("kFarms")}/${R.txt("kOrders")}`);

ok("no uncaught errors", [S, R].every((s) => s.errs.length === 0), [S, R].flatMap((s) => s.errs).slice(0, 2).join(" | "));

done();
