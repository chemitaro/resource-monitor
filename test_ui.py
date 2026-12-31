import json
import math
import re
import shutil
import subprocess
import time
import unittest
from pathlib import Path

PAGE = (Path(__file__).resolve().parent / "index.html").read_text()


class DashboardPage(unittest.TestCase):
    def test_page_is_self_contained(self):
        self.assertNotRegex(
            PAGE, r"<(script|link|img|iframe)[^>]+(src|href)=[\"']?(https?:)?//"
        )
        self.assertNotIn("@import", PAGE)
        hosts = set(re.findall(r"https?://([\w.-]+)", PAGE))
        self.assertLessEqual(hosts, {"www.w3.org", "github.com"})

    def test_values_are_not_parsed_as_markup(self):
        for sink in (
            "innerHTML",
            "outerHTML",
            "insertAdjacentHTML",
            "document.write",
            "eval(",
            "new Function",
        ):
            self.assertNotIn(sink, PAGE)

    def test_reads_only_the_monitor_endpoints(self):
        self.assertEqual(
            set(re.findall(r"get\(`?\"?(/[a-z]+)", PAGE)),
            {"/live", "/data", "/history", "/agents", "/reservations"},
        )
        self.assertIn('u.port = "47800"; u.pathname = "/todos"', PAGE)

    def test_no_private_paths_or_addresses(self):
        self.assertNotRegex(PAGE, r"/(?:Users|Volumes|home)/|\b\d{1,3}(\.\d{1,3}){3}\b")

# A tiny DOM so the page script can render synthetic /data in node; text and attributes are read back.
DOM = r"""
class Node {
  constructor(tag) { this.tag = tag; this.kids = []; this.attrs = {}; this.style = { setProperty() {} }; this.dataset = {}; this._text = ""; this.on = {}; this.clientWidth = 600; }
  append(...k) { for (const x of k) this.kids.push(x instanceof Node ? x : new Text(String(x))); }
  replaceChildren() { this.kids = []; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  removeAttribute(k) { delete this.attrs[k]; }
  addEventListener(ev, fn) { this.on[ev] = fn; }
  set textContent(v) { this.kids = []; this._text = String(v); }
  get textContent() { return this._text + this.kids.map((k) => k.textContent).join(""); }
  showModal() { this.open = true; }
  getBoundingClientRect() { return { left: 0, width: 600 }; }
}
class Text extends Node { constructor(t) { super("#text"); this._text = t; } }
globalThis.Node = Node;
const ids = {}, docOn = {}, intervals = [], fetched = [];
const CFG = JSON.parse(process.argv[3] || "{}");
const store = CFG.store || {};
if (Number.isFinite(CFG.now)) Date.now = () => CFG.now * 1000;
globalThis.document = {
  hidden: !!CFG.hidden, documentElement: { dataset: {} },
  getElementById: (id) => ids[id] || (ids[id] = new Node("div")),
  createElement: (t) => new Node(t), createElementNS: (_, t) => new Node(t), createTextNode: (t) => new Text(t),
  addEventListener(ev, fn) { docOn[ev] = fn; },
};
Object.assign(globalThis, { innerWidth: 1200, innerHeight: 800, addEventListener() {}, setInterval(fn, ms) { intervals.push([ms, fn]); }, matchMedia: () => ({ matches: false }), localStorage: { getItem: (k) => { if (CFG.noStore) throw new Error("blocked"); return k in store ? store[k] : null; }, setItem(k, v) { if (CFG.noStore) throw new Error("blocked"); store[k] = String(v); } }, location: { href: "http://example.test/" } });
const DATA = JSON.parse(process.argv[2]);
// /agents answers are taken in order from CFG.agents: {body, delay} or {fail: true, delay}.
const plan = Array.isArray(CFG.agents) ? CFG.agents.slice() : [];
globalThis.fetch = async (path) => {
  fetched.push(path);
  if (path === "/data" && CFG.offline) return { ok: false, status: 503 };
  // /reservations: CFG.reservations {body} or nothing (unreadable); /reservations/finished: CFG.finished.
  if (path.startsWith("/reservations")) {
    const body = path === "/reservations" ? CFG.reservations : CFG.finished;
    return body ? { ok: true, json: async () => body } : { ok: false, status: 503 };
  }
  if (path !== "/agents") return { ok: true, json: async () => path === "/data" ? DATA : [] };
  const step = plan.shift();
  if (!step) throw new Error("no answer");
  await new Promise((res) => setTimeout(res, step.delay || 0));
  if (step.fail) return { ok: false, status: 502, json: async () => ({}) };
  return { ok: true, json: async () => step.body };
};
const src = require("fs").readFileSync(process.argv[1], "utf8");
eval(src.slice(src.indexOf("<script>") + 8, src.lastIndexOf("</script>")));
const cls = (n, c) => (n.attrs.class === c ? [n] : []).concat(n.kids.flatMap((k) => cls(k, c)));
"""

SHIM = DOM + r"""
// Later steps: "click:<i>" presses row i's title, "fold:<i>" its fold mark, "sum:<i>" its folded count, "all" the heading's switch, "tick" runs the 10-second timer, "hide" hides the page, "visible" fires the return-to-page handler.
for (const [i, how] of (CFG.after || []).entries()) setTimeout(() => {
  if (how.startsWith("click:")) { cls(cls(ids["card-orca"], "orow")[+how.slice(6)], "orow__title")[0].on.click(); }
  else if (/^(fold|sum):/.test(how)) { const [c, i] = how.split(":"); cls(cls(ids["card-orca"], "orow")[+i], "o" + c)[0].on.click(); }
  else if (how === "all") cls(ids["card-orca"], "linkbtn")[0].on.click();
  else if (how === "data") { Object.assign(DATA, CFG.next || {}); for (const [ms, fn] of intervals) if (ms === 30000) fn(); }
  else if (how === "hide") document.hidden = true;
  else if (how === "visible") { document.hidden = false; docOn.visibilitychange(); }
  else if (how === "queue") cls(ids.tiles, "tile qtile")[0].on.click();
  else if (how === "tick5") { for (const [ms, fn] of intervals) if (ms === 5000) fn(); }
  else for (const [ms, fn] of intervals) if (ms === 10000) fn();
}, 5 + i);
setTimeout(() => {
  const polys = (n) => n.tag === "polyline" ? [n.attrs.points] : n.kids.flatMap(polys);
  const text = (id) => ids[id].textContent;
  const qt = cls(ids.tiles, "tile qtile")[0];
  const queue = { tag: qt.tag, head: cls(qt, "qtile__head")[0].textContent, held: cls(qt, "qtile__held")[0].textContent,
    lines: cls(qt, "qline").map((l) => ({ text: l.kids.map((k) => k.textContent).filter(Boolean).join(" "), mark: (cls(l, "qmark")[0] || { attrs: {} }).attrs["data-st"] || null,
      icon: cls(l, "ico").length > 0 })), rows: cls(document.getElementById("sheet-body"), "rows").map((u) => u.kids.map((li) => li.kids.map((k) => k.textContent))), fetches: fetched.filter((p) => p.startsWith("/reservations")) };
  // A compact list: card text, and per line its text, link targets, titles and whether a cost button is there.
  const all = (n) => [n].concat(n.kids.flatMap(all));
  const lines = (id, key) => ({ [key]: document.getElementById(id).textContent, [key + "Lines"]: cls(document.getElementById(id), "line").map((li) => ({ text: li.textContent,
    hrefs: all(li).filter((k) => k.tag === "a").map((k) => k.attrs.href), titles: all(li).map((k) => k.attrs.title).filter(Boolean),
    cost: cls(li, "linkbtn").map((k) => k.textContent), tone: (cls(li, "mark")[0] || { attrs: {} }).attrs["data-tone"] || null })) });
  const open = (id) => { const b = cls(ids[id], "more").find((k) => k.tag === "button" && k.on.click); if (!b) return ""; b.on.click(); return text("sheet-title") + "\n" + text("sheet-body"); };
  const gauge = cls(ids["card-speed"], "gauge")[0];
  const meter = gauge && { layers: gauge.kids.map((k) => k.attrs.class), label: gauge.attrs["aria-label"],
    trails: cls(gauge, "afterimage").map((k) => ({ style: k.attrs.style, sweep: "data-sweep" in k.attrs })),
    needles: cls(gauge, "needle").map((k) => ({ x: +k.kids[1].attrs.x2, y: +k.kids[1].attrs.y2, c: k.kids[1].attrs.stroke, sweep: "data-sweep" in k.attrs, from: k.attrs.style || null })),
    top: gauge.kids[gauge.kids.length - 1].kids.map((k) => k.attrs.class), lasting: cls(gauge, "lasting").map((k) => [k.attrs.points, k.attrs.fill]),
    rows: cls(ids["card-speed"], "speeds")[0].kids.map((li) => li.kids.map((k) => k.textContent)) };
  // Choose every period of the pies in turn; read the heading, both pies and the detail of each pie's first slice.
  const pies = () => {
    const select = ids["use-range"].kids[0], button = (id) => all(ids[id]).find((k) => k.tag === "button");
    const bars = () => all(ids["sheet-body"]).filter((k) => k.tag === "rect" && k.attrs.rx).length;
    const read = () => ({ sub: text("use-sub"), role: text("card-role"), repo: text("card-repo"),
      details: ["card-role", "card-repo"].map((id) => { const b = button(id); if (!b) return null; b.on.click(); return { title: text("sheet-title"), body: text("sheet-body"), bars: bars() }; }) });
    const out = { options: select.kids.map((k) => k.textContent), selected: select.kids.filter((k) => "selected" in k.attrs).map((k) => k.attrs.value), first: read() };
    for (const h of ["1", "6", "24", "168"]) { select.on.change({ target: { value: h } }); out[h] = read(); }
    out.global = ids["global-range"].textContent; out.calls = fetched.filter((p) => p.startsWith("/history")).length;
    return out;
  };
  console.log(JSON.stringify({ queue, meter, gemini: text("card-gemini"), dot: text("card-dot"), burn: text("card-burn"), orca: text("card-orca"), human: text("card-human"), speed: text("card-speed"),
    extSub: text("ext-sub"), weekSub: text("week-sub"), humanLinks: cls(ids["card-human"], "more").filter((k) => k.tag === "a").map((k) => k.attrs.href),
    orcaHead: cls(ids["card-orca"], "ohead").map((h) => h.kids.map((k) => k.textContent)),
    orcaStale: cls(ids["card-orca"], "upd").map((u) => "data-stale" in u.attrs),
    orcaRows: cls(ids["card-orca"], "orow").map((n) => { const mark = cls(n, "omark")[0];
      return { depth: n.attrs["data-depth"] || null, dim: "data-dim" in n.attrs, st: mark.attrs["data-st"], text: n.kids.filter((k) => k.attrs.class !== "odet" && k.attrs.class !== "ofold").map((k) => k.textContent).join(""),
        logo: mark.kids[0].kids.map((p) => p.attrs.fill), badge: mark.kids.length > 1,
        facts: cls(n, "orow__facts")[0].kids.map((k) => k.textContent), use: cls(n, "use").map((k) => [k.textContent, k.attrs.title]),
        title: (({ tag, attrs }) => ({ tag, type: attrs.type, expanded: attrs["aria-expanded"], controls: attrs["aria-controls"], key: attrs["data-key"] || null }))(cls(n, "orow__title")[0]),
        fold: cls(n, "ofold").map((k) => [k.tag, k.textContent, k.attrs["aria-expanded"], k.attrs["aria-label"]])[0] || null,
        sum: cls(n, "osum").map((k) => [k.tag, k.textContent, k.attrs["aria-expanded"]])[0] || null,
        panel: cls(n, "odet").map((d) => ({ id: d.attrs.id, hidden: "hidden" in d.attrs, last: n.kids[n.kids.length - 1] === d,
          items: Object.fromEntries(d.kids[0].kids.reduce((a, k, i, all) => k.tag === "dt" ? a.concat([[k.textContent, all[i + 1].textContent]]) : a, [])) }))[0] }; }),
    orcaMore: cls(ids["card-orca"], "omore").map((n) => n.textContent),
    orcaAll: cls(ids["card-orca"], "linkbtn").map((k) => k.textContent), store,
    agentFetches: fetched.filter((p) => p === "/agents").length,
    intervalsMs: intervals.map(([ms]) => ms),
    burnLines: polys(ids["card-burn"]).length, burnPoly: polys(ids["card-burn"]), gemPoly: polys(ids["card-gemini"]),
    burnDots: (function f(n) { return (n.tag === "circle" && n.attrs.class === "dot" ? [n.attrs.cx] : []).concat(n.kids.flatMap(f)); })(ids["card-burn"]),
    geminiSheet: open("card-gemini"), burnSheet: open("card-burn"), speedSheet: open("card-speed"), dotSheet: open("card-dot"), humanSheet: open("card-human"),
    ...lines("card-pr", "pr"), ...lines("streams", "streams"),
    prMore: cls(ids["card-pr"], "more").map((k) => k.textContent),
    prSheet: open("card-pr"), prSheetLines: lines("sheet-body", "x").xLines,
    prCost: (() => { const b = cls(ids["card-pr"], "linkbtn")[0]; if (!b) return ""; b.on.click(); return text("sheet-title") + "\n" + text("sheet-body"); })(),
    streamsSheet: open("streams"), pies: pies() }));
}, CFG.wait || 50);
"""


def render(data, script=SHIM, **cfg):
    out = subprocess.run(
        ["node", "-e", script, str(Path(__file__).resolve().parent / "index.html"), json.dumps(data), json.dumps(cfg)],
        capture_output=True, text=True, timeout=30,
    )
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


def speed_frames(data, times, *, offline=(), card="card-speed", hover_at=None):
    """Replay the same /data on one page. Run the registered refresh and drain its promises."""
    return render(data, now=times[0], times=times, offlineAt=offline, card=card, hoverAt=hover_at, script=DOM + r"""
(async () => {
  const frames = [], tick = intervals.find(([ms]) => ms === 30000)[1];
  for (const [i, t] of CFG.times.entries()) {
    if (i) { CFG.now = t; CFG.offline = CFG.offlineAt.includes(t); tick(); }
    await new Promise(resolve => setImmediate(resolve));
    const card = ids["card-speed"], gauge = cls(card, "gauge")[0];
    if (!i) cls(ids[CFG.card], "more")[0].on.click();
    const held = ids.tip.hidden ? "" : ids.tip.textContent;
    if (CFG.hoverAt) CFG.now = CFG.hoverAt;
    gauge.on.pointermove({clientX: 0, clientY: 0});
    frames.push({row: cls(card, "speeds")[0].kids[0].kids.map(n => n.textContent),
      dots: cls(ids["card-burn"], "dot").length,
      needles: cls(gauge, "needle").map(n => n.kids[1].attrs.stroke), trails: cls(gauge, "afterimage").length,
      label: gauge.attrs["aria-label"], sheet: ids["sheet-body"].textContent,
      held, tip: ids.tip.textContent, notice: ids.notices.textContent});
  }
  console.log(JSON.stringify(frames));
})();
""")


def window(points, carry=None, remaining=50):
    t = time.time()
    w = {"points": points, "reset": t + 3 * 86400, "remaining": remaining, "asof": t - 600, "speed": 1.2}
    if carry is not None:
        w["carry"] = carry
    return w


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class SyntheticData(unittest.TestCase):
    def test_dot_first_seen_buckets(self):
        t = int(time.time())
        relay = dict(open=2, requests=5, completed=3, traffic=dict(at=t, coverage=[[t-600,t]], events=[[t-60,2,1],[t,3,0]]))
        page = render(self.base(relay=relay))
        self.assertIn("↑ 5", page["dot"])
        self.assertIn("↓ 1", page["dot"])
        self.assertIn("初回観測", page["dotSheet"])

    def base(self, **b):
        t = time.time()
        bb = {"busy": 1, "capacity": 6}
        bb.update(b)
        return {"b": bb, "b_at": t, "c": {"rows": [], "windows": {}}, "c_at": t}

    def test_gemini_card_reads_event_based_fields(self):
        t = time.time()
        g = {"peak": 3, "limit_seconds": 0, "intervals": [[t - 7200, t - 3600], [t - 5000, None], [t - 4000, t - 3000]],
             "wait": 12, "work": 300, "release": 5, "attempts": 9, "sent": 7, "not_sent": 2, "unknown": 1, "human": 1,
             "failures": {"TIMEOUT": 2}, "requests": 8, "partial": True}
        r = render(self.base(gemini=g))
        self.assertIn("24時間の最大 3枠", r["gemini"])
        self.assertIn("一部欠測", r["gemini"])
        self.assertIn("作業の平均5分", r["geminiSheet"])
        self.assertIn("TIMEOUT 2", r["geminiSheet"])
        self.assertIn("本人の確認が必要", r["geminiSheet"])
        self.assertIn("送信不明（実行数）1", r["geminiSheet"])
        # Step occupancy rebuilt from intervals reaches three overlapping requests.
        ys = {float(p.split(",")[1]) for p in r["gemPoly"][0].split()}
        self.assertEqual(len(ys), 4)

    def test_gemini_and_relay_missing_are_shown_as_missing(self):
        r = render(self.base(gemini=None, relay=None))
        self.assertIn("依頼の記録：欠測", r["gemini"])
        self.assertIn("relay の記録：欠測", r["dot"])
        self.assertIn("1 / 6 枠", r["gemini"])

    def test_three_unreleased_slots_stay_at_three_at_right_edge(self):
        t = int(time.time())
        starts = [t - 900, t - 600, t - 300]
        for end in (None, t):
            g = {"peak": 3, "intervals": [[start, end] for start in starts]}
            r = render(self.base(gemini=g, busy=3 if end is None else 0))
            ys = [float(p.split(",")[1]) for p in r["gemPoly"][0].split()]
            self.assertEqual(len(set(ys)), 4)
            self.assertEqual(ys[-1], min(ys) if end is None else max(ys))

    def test_back_to_back_requests_do_not_draw_a_false_peak(self):
        t = time.time()
        g = {"peak": 1, "intervals": [[t - 7200, t - 3600], [t - 3600, t - 1800]]}
        r = render(self.base(gemini=g))
        ys = {float(p.split(",")[1]) for p in r["gemPoly"][0].split()}
        self.assertEqual(len(ys), 2)

    def test_missing_gemini_counts_are_missing_and_kept_apart(self):
        g = {"peak": 0, "intervals": [], "attempts": None, "sent": None, "not_sent": 1, "unknown": None, "human": 0}
        r = render(self.base(gemini=g))
        self.assertIn("送信の準備（依頼数）欠測", r["geminiSheet"])
        self.assertIn("送信済み（実行数）欠測", r["geminiSheet"])
        self.assertIn("未送信（実行数）1", r["geminiSheet"])
        self.assertIn("本人の確認が必要0", r["geminiSheet"])
        self.assertNotIn("—", r["gemini"])

    def test_relay_card(self):
        relay = {"requests": 12, "completed": 10, "open": 2, "week": False, "partial": False,
                 "products": [{"project": "alpha", "requests": 7, "completed": 6}]}
        r = render(self.base(relay=relay))
        self.assertIn("週次 不明（relay のログに時刻なし", r["dotSheet"])
        self.assertIn("未完了の記録2件", r["dotSheet"])
        self.assertIn("alpha", r["dotSheet"])
        self.assertIn("処理時間・同時数・トークンは不明", r["dotSheet"])
        relay["week"] = True
        self.assertIn("直近7日", render(self.base(relay=relay))["dotSheet"])

    def test_relay_unknown_project_is_named_unresolved(self):
        relay = {"requests": 3, "completed": 1, "open": 2, "week": False,
                 "products": [{"project": "unknown", "requests": 3, "completed": 1}]}
        r = render(self.base(relay=relay))
        self.assertIn("プロジェクト未確定（unknown）", r["dotSheet"])
        self.assertNotIn("unknown", r["dot"])

    def test_carried_window_bridges_gaps_but_others_break(self):
        t = time.time()
        pts = [[t - 8 * 3600, 60], [t - 7 * 3600, 58], [t - 3 * 3600, 55], [t - 3600, 50]]
        for carry, lines in ((True, 1), (None, 2)):
            d = self.base()
            d["c"]["windows"] = {"anthropic": window(pts, carry)}
            r = render(d)
            self.assertEqual(r["burnLines"], lines, carry)
        d = self.base()
        d["c"]["windows"] = {"anthropic": window(pts, True)}
        r = render(d)
        self.assertIn("最新の実測", r["burnSheet"])
        self.assertNotIn("最新の実測", r["burn"])
        # Steps (a held value, then a vertical drop) and a hold to now past the last real observation.
        xy = [tuple(map(float, p.split(","))) for p in r["burnPoly"][0].split()]
        self.assertEqual(len(xy), 2 * len(pts))
        self.assertTrue(all(xy[i][0] == xy[i + 1][0] for i in range(1, len(xy) - 1, 2)))
        self.assertEqual(xy[-1][1], xy[-2][1])
        self.assertGreater(xy[-1][0], float(r["burnDots"][0]))
        self.assertAlmostEqual(xy[-2][0], float(r["burnDots"][0]), places=0)
        self.assertIn("最大24時間", r["burnSheet"])

    def test_speed_notes_only_in_detail(self):
        for value, reason, note in [(1.2, None, "暫定"), (None, "reset", "リセット直後"), (None, "waiting", "記録待ち")]:
            d = self.base()
            w = window([], True)
            w.update(speed=value, provisional=value is not None, speed_reason=reason, plan="Max 20x", allowed_pct_day=16.7)
            d["c"]["windows"] = {"anthropic": w}
            r = render(d)
            self.assertEqual(r["meter"]["rows"], [["Anthropic", "記録待ち", "残り50%"]])
            for text in (note, "Max 20x", "許容16.7%/日"):
                self.assertIn(text, r["speedSheet"])
            self.assertNotIn("Max 20x", r["speed"])

    def meter(self, windows, **cfg):
        """windows: contract -> (r6, r12, overrides). Reset is 3 days away and 50% remains unless overridden."""
        d = self.base()
        d["c"]["windows"] = {k: self.rated(*v) for k, v in windows.items()}
        d["c_at"] -= cfg.pop("age", 0)
        return render(d, **cfg)["meter"]

    @staticmethod
    def rated(r6, r12, more=None):
        w = window([], True)
        w["rates"] = [dict(hours=h, speed=v, provisional=False, seconds=h * 3600) for h, v in ((6, r6), (12, r12)) if v is not None]
        w.update(more or {})
        return w

    @staticmethod
    def wedge(trail):
        """(start value, end value, opacity in % at each stop) of an afterimage."""
        style = trail["style"]
        start = float(re.search(r"from (-?[\d.]+)deg", style)[1])
        span = float(re.search(r"transparent ([\d.]+)deg\)$", style)[1])
        return (start + 90) / 72, (start + span + 90) / 72, [float(a) for a in re.findall(r"([\d.]+)%, transparent\)", style)]

    def test_afterimage_lies_on_the_side_the_needle_came_from(self):
        rising = self.wedge(self.meter({"codex": (1.4, 1.2)})["trails"][0])
        self.assertAlmostEqual(rising[0], 1.2, places=2)
        self.assertAlmostEqual(rising[1], 1.4, places=2)
        self.assertEqual(rising[2], sorted(rising[2]))
        self.assertEqual(rising[2][0], 0)
        falling = self.wedge(self.meter({"codex": (1.0, 1.2)})["trails"][0])
        self.assertAlmostEqual(falling[0], 1.0, places=2)
        self.assertAlmostEqual(falling[1], 1.2, places=2)
        self.assertEqual(falling[2], sorted(falling[2], reverse=True))
        self.assertEqual(falling[2][-1], 0)
        for r6, r12, shown in ((1.2, 1.2, 0), (0.299, 0.27, 0), (0.3, 0.27, 1), (2.6, 2.49, 0)):
            m = self.meter({"codex": (r6, r12)})
            self.assertEqual((len(m["trails"]), len(m["needles"])), (shown, 1))

    def test_afterimage_is_clamped_in_spread_and_scale_with_constant_opacity(self):
        lo, hi, alpha = self.wedge(self.meter({"codex": (1.6, 0.2)})["trails"][0])
        self.assertAlmostEqual(lo, 0.7, places=2)
        self.assertAlmostEqual(hi, 1.6, places=2)
        self.assertEqual(alpha[-1], 30)
        faint = self.wedge(self.meter({"codex": (1.24, 1.2)})["trails"][0])[2]
        self.assertEqual(max(faint), 30)
        # Beyond the scale: the needle rests on the end, the row keeps the real number.
        m = self.meter({"codex": (3.6, 3.1)})  # both ends rest on the end of the scale
        self.assertEqual((m["trails"], m["rows"][0][1]), ([], "3.60x 12h 3.10x"))
        self.assertAlmostEqual(m["needles"][0]["y"], 176, places=0)
        lo, hi, _ = self.wedge(self.meter({"codex": (3.0, 2.0)})["trails"][0])
        self.assertAlmostEqual(lo, 2.1, places=2)
        self.assertAlmostEqual(hi, 2.5, places=2)

    def test_every_needle_is_drawn_over_every_afterimage(self):
        m = self.meter({"antigravity": (1.0, 0.7), "codex": (2.2, 1.5), "claude": (0.6, 1.2)})
        self.assertEqual(m["layers"], ["chart", "afterimage", "afterimage", "afterimage", "chart needles"])
        self.assertEqual(m["top"], ["needle", "needle", "needle", "hub"])
        self.assertEqual([k["c"] for k in m["needles"]], ["var(--v-openai)", "var(--v-anthropic)", "var(--v-google)"])

    def test_short_and_independent_rates(self):
        part = [dict(hours=6, speed=1, provisional=False, seconds=21600),
                dict(hours=12, speed=0.5, provisional=True, seconds=28800)]
        m = self.meter({"codex": (None, None, {"rates": part})})
        self.assertEqual(m["rows"][0][1:], ["1.0x 12h 0.5x（短期）", "余裕あり"])
        self.assertEqual((len(m["needles"]), len(m["trails"])), (1, 1))
        for case, count, row in [
            ((None, 0.5), 0, ["— 12h 0.5x", "余裕あり"]),
            ((1.0, None), 1, ["1.0x", "—"]),
            ((None, None), 0, ["記録待ち", "残り50%"]),
            ((1.4, 1.2, {"remaining": 0}), 0, ["上限に到達", ""]),
        ]:
            m = self.meter({"codex": case})
            self.assertEqual((len(m["needles"]), m["trails"]), (count, []))
            self.assertEqual(m["rows"], [["OpenAI"] + row])

    def test_short_zero_and_missing_duration(self):
        rates = [dict(hours=h, speed=0, provisional=True, seconds=600) for h in (6, 12)]
        m = self.meter({"codex": (None, None, {"rates": rates})})
        self.assertEqual(m["rows"][0][1:], ["0.0x（短期） 12h 0.0x（短期）", "余裕あり"])
        self.assertEqual((len(m["needles"]), m["trails"]), (1, []))
        for r in rates:
            r.pop("seconds")
        self.assertEqual(self.meter({"codex": (None, None, {"rates": rates})})["needles"], [])

    def test_row_shows_both_averages_and_no_trend(self):
        r = self.meter({"codex": (2.2, 0.4), "claude": (0.84, 0.98)})
        self.assertEqual([row[1] for row in r["rows"]], ["2.2x 12h 0.4x", "0.8x 12h 1.0x"])  # true value although the gradient is clamped
        self.assertIn("針は直近6時間の平均、グラデーションの端は直近12時間の平均", r["label"])
        self.assertEqual(self.meter({"codex": (2.52, 2.5)})["rows"][0][1], "2.52x 12h 2.5x")
        for word in ("上昇", "低下", "横ばい", "↑ 急", "加速"):
            self.assertNotIn(word, PAGE)

    def test_lasting_speed_and_outlook_use_each_vendor_cap(self):
        t = time.time()
        half = {"reset": t + 3.5 * 86400, "remaining": 50}  # 40 points to 90% -> 0.8x, 50 points to 100% -> 1.0x
        m = self.meter({"codex": (0.9, 0.9, half), "claude": (0.7, 0.7, half), "antigravity": (0.9, 0.9, half)})
        self.assertEqual([r[2] for r in m["rows"]], ["約3.1日で90%", "余裕あり", "余裕あり"])
        for (points, fill), value, colour in zip(m["lasting"], (0.8, 0.8, 1.0), ("openai", "anthropic", "google")):
            x, y = map(float, points.split()[:2])
            self.assertEqual(fill, f"var(--v-{colour})")
            self.assertAlmostEqual(math.degrees(math.atan2(176 - y, 180 - x)) / 72, value, places=2)
        # Equal positions step outwards instead of hiding each other.
        self.assertEqual(len({points for points, _ in m["lasting"]}), 3)
        for remaining, speed, text in ((20, 1.4, "約12時間で90%"), (11.5, 2.0, "約1時間で90%"), (10.1, 2.0, "1時間未満で90%"), (8, 1.0, "90%に到達済み")):
            m = self.meter({"codex": (speed, speed, {"reset": t + 3.5 * 86400, "remaining": remaining})})
            self.assertEqual(m["rows"][0][2], text)
        # An unknown contract gets the stricter cap.
        m = self.meter({"work": (0.84, 0.84, half)})
        self.assertEqual(m["rows"][0][2], "約3.3日で90%")
        # The outlook follows the 12 h average even when the needle (6 h) says otherwise.
        m = self.meter({"codex": (1.2, 0.7, half), "claude": (0.6, 0.9, half)})
        self.assertEqual([(r[1], r[2]) for r in m["rows"]], [("1.2x 12h 0.7x", "余裕あり"), ("0.6x 12h 0.9x", "約3.1日で90%")])
        # The outlook compares real values even when both lie past the scale.
        m = self.meter({"antigravity": (3.0, 3.0, {"reset": t + 86400, "remaining": 90})})
        self.assertEqual(m["rows"][0][2], "余裕あり")
        self.assertAlmostEqual(float(m["lasting"][0][0].split()[1]), 176, places=0)

    def test_contract_vendors_precede_aliases_and_rows(self):
        from usage import window

        t = 1700000000
        reset = t + 302400
        # One point in 112 min = 0.9x. In 3.5 days this uses 45 of the remaining 50.
        w = window([(t - 6720, 49, reset), (t, 50, reset)], t)
        vendors = {"openai": "antigravity", "gemini": "codex", "east": "antigravity"}
        row = dict(contract="east", vendor="claude", t=t, project="sample", role="unknown",
                   issue="-", tokens=1, cache=0, a=None, e=None)
        c = dict(windows={k: w for k in vendors}, rows=[row], contract_vendors=vendors)
        page = render(dict(c=c, c_at=t), now=t)
        m = page["meter"]
        self.assertEqual([r[1] for r in m["rows"]], ["0.9x（短期） 12h 0.9x（短期）"] * 3)
        self.assertEqual([r[2] for r in m["rows"]], ["余裕あり", "約3.1日で90%", "余裕あり"])
        self.assertEqual([fill for _, fill in m["lasting"]],
                         ["var(--v-google)", "var(--v-openai)", "var(--v-google)"])
        self.assertEqual(page["speedSheet"].count("100%まで持つ速さ1.00x"), 2)
        self.assertIn("90%まで持つ速さ0.80x", page["speedSheet"])

    def test_alias_distinguishes_a_short_zero_from_no_rate(self):
        from usage import window

        t = 1700000000
        start = t - 900
        first = (t, 0, start + 604800)
        windows = {
            "east": window([(start - 1, 63, start), first], t, window_minutes=10080),
            "west": window([first], t, window_minutes=10080),
        }
        c = dict(windows=windows, rows=[], contract_vendors=dict.fromkeys(windows, "antigravity"))
        page = render(dict(c=c, c_at=t), now=t)
        m = page["meter"]
        self.assertEqual([r[1:] for r in m["rows"]], [
            ["0.0x（短期） 12h 0.0x（短期）", "余裕あり"], ["記録待ち", "残り100%"]])
        self.assertEqual(len(page["burnDots"]), 2)
        self.assertIn("Antigravity", page["burn"])
        self.assertIn("Antigravity", page["burnSheet"])
        self.assertEqual([n["c"] for n in m["needles"]], ["var(--v-google)"])
        self.assertEqual([fill for _, fill in m["lasting"]], ["var(--v-google)"] * 2)

    def test_legacy_windows_keep_row_and_name_fallbacks(self):
        t = 1700000000
        w = self.rated(0.9, 0.9, dict(reset=t + 302400, asof=t))
        row = dict(contract="east", vendor="antigravity", t=t, project="sample", role="unknown",
                   issue="-", tokens=1, cache=0, a=None, e=None)
        c = dict(windows={"east": w, "antigravity": w, "west": w}, rows=[row])
        m = render(dict(c=c, c_at=t), now=t)["meter"]
        self.assertEqual([r[2] for r in m["rows"]], ["余裕あり", "余裕あり", "約3.1日で90%"])
        self.assertEqual([fill for _, fill in m["lasting"]],
                         ["var(--v-google)", "var(--v-google)", "var(--s-other)"])

    def test_late_collection_greys_the_needle_and_shows_the_last_reading(self):
        fresh = self.meter({"codex": (1.4, 1.2)}, age=700)
        self.assertEqual((fresh["needles"][0]["c"], len(fresh["rows"][0])), ("var(--v-openai)", 3))
        m = self.meter({"codex": (1.4, 1.2)}, age=800)
        self.assertEqual(m["needles"][0]["c"], "var(--s-other)")
        self.assertIn("var(--s-other)", m["trails"][0]["style"])
        self.assertIn("最終記録 ", m["rows"][0][3])

    def test_same_snapshot_expires_at_each_last_reading_deadline(self):
        from usage import window

        t = 1700000000
        end = t + 3 * 86400
        w = window([(t-43200, 10, end), (t-21600, 12, end), (t, 15, end)], t+21599)
        data = dict(c=dict(at=t+21599, windows={"codex": w}, rows=[]), c_at=t+21599)
        frames = speed_frames(data, [t+s for s in (21599, 21600, 21601, 43199, 43200, 43201)])
        self.assertEqual([f["row"][1:3] for f in frames],
                         [["0.8x 12h 0.7x", "余裕あり"]] + [["— 12h 0.7x", "余裕あり"]] * 3
                         + [["記録待ち", "残り85%"]] * 2)
        self.assertEqual([len(f["needles"]) for f in frames], [1, 0, 0, 0, 0, 0])
        self.assertEqual([f["trails"] for f in frames], [1, 0, 0, 0, 0, 0])

    def test_open_details_and_tooltip_drop_expired_values_even_offline(self):
        from usage import window

        t = 1700000000
        end = t + 3 * 86400
        w = window([(t-300, 10, end), (t, 11, end)], t+21599)
        data = dict(c=dict(at=t+21599, windows={"codex": w}, rows=[]), c_at=t+21599)
        first, six, late, both, back = speed_frames(
            data, [t+21599, t+21600, t+22350, t+43200, t+43230],
            offline=[t+21600, t+22350, t+43200])
        self.assertIn("6時間20.16x 短期 5分", first["sheet"])
        self.assertIn("針 20.16x（短期）・5分", first["tip"])
        for f in (six, late, both, back):
            self.assertNotIn("6時間20.16x", f["sheet"])
            self.assertNotIn("針 20.16x", f["held"] + f["tip"])
            self.assertNotIn("OpenAI 20.16x", f["label"])
        self.assertIn("12時間20.16x 短期 5分", six["sheet"])
        self.assertIn("端 20.16x（短期）・5分", six["tip"])
        self.assertEqual(six["row"][1:], ["— 12h 20.16x（短期）", "約7時間で90%"])
        self.assertIn("最終記録", late["row"][3])
        self.assertIn("/data", both["notice"])
        self.assertEqual(back["notice"], "")
        for f in (both, back):
            self.assertEqual(f["row"][1:3], ["記録待ち", "残り89%"])
            self.assertNotIn("12時間20.16x", f["sheet"])
            self.assertNotIn("20.16x", f["held"] + f["tip"] + f["label"])

    def test_week_end_expires_saturation_and_rates_but_keeps_history(self):
        from usage import window

        t = 1700000000
        end = t + 30
        for used, expected in [(11, "1.7x（短期） 12h 1.7x（短期）"), (100, "上限に到達")]:
            w = window([(t-3600, used-1, end), (t, used, end)], t)
            data = dict(c=dict(at=t, windows={"codex": w}, rows=[]), c_at=t)
            for card in ("card-speed", "card-burn"):
                with self.subTest(used=used, card=card):
                    first, due, after = speed_frames(data, [end-1, end, end+1], card=card)
                    self.assertEqual(first["row"][1], expected)
                    self.assertIn("上限に到達" if used == 100 else "1.68x", first["sheet"])
                    for f in (due, after):
                        self.assertEqual(f["row"][1:], ["記録待ち", "残量 欠測"])
                        self.assertEqual((f["needles"], f["trails"], f["dots"]), ([], 0, 1))
                        self.assertNotRegex(f["tip"] + f["label"], r"上限に到達|1\.7x|余裕あり")
                        self.assertNotRegex(f["sheet"], r"上限に到達|1\.68x")

    def test_hover_and_collection_can_straddle_a_deadline(self):
        from usage import window

        t = 1700000000
        end = t + 3 * 86400
        w = window([(t-3600, 10, end), (t, 10, end)], t+21599)
        data = dict(c=dict(at=t+21599, windows={"codex": w}, rows=[]), c_at=t+21599)
        before, = speed_frames(data, [t+21599], hover_at=t+21600)
        self.assertEqual(before["row"][1:], ["0.0x（短期） 12h 0.0x（短期）", "余裕あり"])
        self.assertIn("針 — / 端 0.0x（短期）", before["tip"])
        data["c_at"] = t + 21601
        received, later, last = speed_frames(data, [t+21601, t+86399, t+86400])
        self.assertEqual(received["row"][1:], ["— 12h 0.0x（短期）", "余裕あり"])
        self.assertEqual(received["needles"], [])
        self.assertIn("最大24時間の平均0.00x", later["sheet"])
        self.assertIn("最大24時間の平均記録待ち", last["sheet"])
        self.assertNotIn("24時間0.00x", last["sheet"])
        self.assertEqual(last["row"][1:3], ["記録待ち", "残り90%"])

    def test_needle_sweeps_once_per_value(self):
        windows = {"codex": (1.4, 1.2), "claude": (0.5, 0.5)}
        first = self.meter(windows)
        self.assertEqual([k["sweep"] for k in first["needles"]], [True, False])
        self.assertEqual(first["needles"][0]["from"], "--from:-14.4deg")
        self.assertTrue(first["trails"][0]["sweep"])
        same = self.meter(windows, after=["data"])
        self.assertFalse(same["needles"][0]["sweep"] or same["trails"][0]["sweep"])
        moved = {"rows": [], "windows": {"codex": self.rated(1.4, 1.2), "claude": self.rated(0.9, 0.7)}}
        changed = self.meter(windows, after=["data"], next={"c": moved})
        self.assertEqual([k["sweep"] for k in changed["needles"]], [False, True])
        # Only the needle's own value counts: a change of the 12 h average alone does not move it.
        for pair, sweep in (((1.4, 1.1), False), ((1.401, 1.2), True)):
            m = self.meter(windows, after=["data"], next={"c": {"rows": [], "windows": {"codex": self.rated(*pair)}}})
            self.assertEqual(m["needles"][0]["sweep"], sweep)
        self.assertNotRegex(PAGE, r"(needle-sweep|afterimage-in)[^;}]*infinite")
        self.assertIn("@media (prefers-reduced-motion: no-preference) {\n  .needle[data-sweep]", PAGE)

    def test_week_legend_is_one_line_per_contract_and_notes_are_in_the_detail(self):
        t = time.time()
        d = self.base()
        w = window([[t - 3600, 60], [t - 600, 50]], True, remaining=0)
        w.update(plan="Max 20x", partial=True, mismatch=True, asof=t - 7200)
        d["c"]["windows"] = {"anthropic": w}
        r = render(d)
        legend = r["burn"][r["burn"].index("リセットAnthropic") + len("リセット"):]
        self.assertEqual(legend, "AnthropicMax 20x残 0% ・ リセットまで 3.0日注記・内訳")
        for note in ("飽和", "部分額", "据え置き", "観測", "設定と相違", "横軸"):
            self.assertNotIn(note, r["burn"])
            self.assertIn(note, r["burnSheet"])
        self.assertNotIn("設定と相違", r["speed"])
        self.assertTrue(r["weekSub"].startswith("観測 "))

    def test_gemini_card_keeps_only_the_key_numbers(self):
        t = time.time()
        g = {"peak": 4, "limit_seconds": 120, "intervals": [[t - 600, None]], "wait": 12, "work": 300, "release": 5,
             "attempts": 9, "sent": 7, "not_sent": 2, "unknown": 1, "human": 1, "requests": 8}
        r = render(self.base(busy=6, gemini=g))
        card = r["gemini"]
        self.assertTrue(card.startswith("Gemini Web の枠全体 6時間"), card)
        self.assertIn("6 / 6 枠24時間の最大 4枠上限到達 2分", card)
        for gone in ("段階", "送信", "開始待ち", "観測", "満杯"):
            self.assertNotIn(gone, card.replace("段階・7日の内訳", ""))
        sheet = r["geminiSheet"]
        self.assertIn("使用中6 / 6 枠（満杯）", sheet)
        self.assertIn("開始待ちの平均12秒", sheet)
        self.assertIn("依頼（通常実行のあるもの）8", sheet)
        self.assertIn("観測", sheet)
        self.assertIn("観測 ", r["extSub"])

    def test_dot_card_shows_counts_and_a_short_span_only(self):
        relay = {"requests": 12, "completed": 10, "open": 2, "week": False, "partial": True,
                 "products": [{"project": f"p{i}", "requests": 1, "completed": 1} for i in range(6)]}
        r = render(self.base(relay=relay))
        self.assertIn("未完了 2一部欠測", r["dot"])
        sheet = r["dotSheet"]
        for i in range(6):
            self.assertIn(f"p{i}", sheet)
        self.assertIn("プロダクト別（6件）", sheet)
        self.assertIn("記録の一部を読めず", sheet)
        self.assertIn("週次 不明", sheet)
        relay["products"] = []
        r = render(self.base(relay=relay))
        self.assertIn("プロダクト別の記録はありません", r["dotSheet"])

    def test_human_card_shows_total_and_four_chips_and_keeps_the_specdock_link(self):
        d = self.base()
        d.update(d={"human": {"total": 9, "overdue": 1, "soon": 2, "later": 3, "undated": 3, "oldest_seconds": 3 * 86400, "partial": 2}},
                 d_at=time.time() - 120)
        r = render(d)
        self.assertEqual(r["human"], "本人待ち9件期限切れ 124時間以内 2余裕あり 3期限なし 3一部欠測SpecDock の全件一覧詳細")
        self.assertEqual(r["humanLinks"], ["http://example.test:47800/todos"])
        sheet = r["humanSheet"]
        self.assertIn("最古3.0日（期限なしを含む全件の作成時刻が基準）", sheet)
        self.assertIn("2件のリポジトリを取得できず", sheet)
        self.assertIn("SpecDock の全件一覧", sheet)
        self.assertIn("本人待ち 2分前", r["extSub"])
        r = render(self.base())
        self.assertIn("収集を待っています", r["human"])
        self.assertEqual(r["humanLinks"], ["http://example.test:47800/todos"])

    def test_cards_carry_no_repeated_observation_time_or_standing_notes(self):
        r = render(self.base(relay={"requests": 1, "completed": 1, "open": 0, "week": True}), agents=[{"body": self.agents_body()}])
        for card in ("gemini", "dot", "human"):
            self.assertNotIn("観測", r[card])
        # Agent rows: the observation span stays in the closed details and the cost's title only.
        for row in r["orcaRows"]:
            self.assertNotIn("観測", row["text"])
        self.assertNotIn("題名を押すと", r["orca"])
        self.assertNotIn("ofoot", PAGE)

    def test_pie_legend_wraps_long_names_inside_the_card(self):
        self.assertIn(".legend .name { font-weight: 650; min-width: 0; overflow-wrap: anywhere; }", PAGE)
        btn = PAGE[PAGE.index(".legend button {"):][:120]
        self.assertIn("flex-wrap: wrap", btn)
        self.assertIn("min-width: 0", btn)
        self.assertIn('style: "flex:1 1 180px;min-width:0"', PAGE)

    # ---------- usage pies ----------
    def use_data(self):
        t = time.time()
        row = lambda tokens, **o: {"project": "alpha", "role": "implement", "issue": "-", "tokens": tokens, "cache": 0, "a": tokens / 100, "e": tokens / 1000, **o}
        d = self.base()
        d["c"].update(rows=[row(700, t=t // 3600 * 3600, missing=0), row(300, t=t - 3 * 86400, missing=0, role="specify", project="beta")],
                      short={"1": [], "6": [row(200)], "24": [row(400), row(50, a=None, e=None)]})
        return d

    def test_pies_follow_their_own_period_and_start_at_a_week(self):
        p = render(self.use_data())["pies"]
        self.assertEqual(p["options"], ["1週間", "24時間", "6時間", "1時間"])
        self.assertEqual(p["selected"], ["168"])
        self.assertEqual(p["first"], p["168"])
        for hours, total, label in (("168", "1,000", "1週間"), ("24", "450", "24時間"), ("6", "200", "6時間")):
            self.assertTrue(p[hours]["sub"].startswith(total + " トークン"), p[hours]["sub"])
            for card in ("role", "repo"):
                self.assertIn(total + "トークン", p[hours][card])
            for d in p[hours]["details"]:
                self.assertTrue(d["title"].endswith(f"（直近{label}）"), d["title"])
                # The hourly bars keep the slice's seven days.
                self.assertIn("1時間ごとのトークン（直近7日）", d["body"])
                self.assertEqual(d["bars"], 1)
        self.assertIn("トークン700", p["168"]["details"][0]["body"])
        self.assertIn("トークン200", p["6"]["details"][0]["body"])
        # An unpriced event is a partial sum, never zero.
        self.assertIn("$0.40（換算済み小計）", p["24"]["sub"])
        self.assertNotIn("小計", p["6"]["sub"])
        self.assertNotIn("使い道（直近7日）", PAGE)

    def test_pie_period_without_usage_differs_from_unknown(self):
        p = render(self.use_data())["pies"]
        self.assertEqual(p["1"]["sub"], "")
        for card in ("role", "repo"):
            self.assertIn("直近1時間の利用記録がありません。", p["1"][card])
        d = self.use_data()
        del d["c"]["short"]  # a server without the short windows
        p = render(d)["pies"]
        self.assertIn("利用量を取得できていません。", p["1"]["role"])
        self.assertNotIn("0", p["1"]["role"])
        self.assertIn("1,000", p["168"]["sub"])
        p = render(dict(d, c=None))["pies"]
        for hours in ("1", "168"):
            self.assertIn("利用量を取得できていません。", p[hours]["repo"])

    def agents_body(self, **o):
        t = time.time()
        rows = [
            {"status": "done", "vendor": "claude", "name": "coordinate", "project": "alpha", "model": "claude-opus-5-5", "effort": "high",
             "since": t - 7200, "depth": 0, "dim": False, "working": 2, "total": 3, "cost": {"tokens": 1500, "e": 0.5}},
            {"status": "working", "vendor": "codex", "name": "implement", "project": "alpha", "model": "gpt-6.3-astra", "effort": None,
             "since": t - 300, "depth": 1, "dim": False, "working": 0, "total": 0, "cost": {"tokens": 0, "e": 0}},
            {"status": "monitoring", "vendor": "claude", "name": "review", "project": "alpha", "model": None, "effort": "low", "since": None,
             "depth": 2, "dim": False, "working": 0, "total": 0, "cost": None, "more": 2},
            {"status": "blocked", "vendor": "gemini", "name": "specify", "project": "beta", "model": "pro", "effort": "",
             "since": t - 60, "depth": 0, "dim": True, "working": 0, "total": 0, "cost": {"tokens": 2000, "e": None}},
            {"status": "waiting", "vendor": "antigravity", "name": "", "project": "beta", "since": t - 30, "depth": 0},
            {"status": "live", "vendor": None, "name": "tabless", "project": "beta", "depth": 1, "cost": {"tokens": None, "e": 1.25}},
            {"status": "zz-new", "vendor": "zz-new", "name": "odd", "project": None, "depth": 0, "cost": "bad"},
        ]
        body = {"at": t - 5, "stale": False, "running": 3, "rows": rows}
        body.update(o)
        return body

    @staticmethod
    def hms(t):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        return datetime.fromtimestamp(t, ZoneInfo("Asia/Tokyo")).strftime("%H:%M:%S")

    def test_agents_heading_shows_running_groups_and_update_time(self):
        body = self.agents_body()
        r = render(self.base(), agents=[{"body": body}])
        self.assertEqual(r["orcaHead"], [["稼働中", "3組", f"更新 {self.hms(body['at'])}"]])
        self.assertEqual(r["orcaStale"], [False])
        for old in ("トークン 合計", "利用の小計", "working ＋ monitoring", "一部取得"):
            self.assertNotIn(old, r["orca"])

    def test_agents_rows_follow_the_server_order_and_marks(self):
        r = render(self.base(), agents=[{"body": self.agents_body()}])
        rows = r["orcaRows"]
        self.assertEqual([x["depth"] for x in rows], [None, "1", "2", None, None, "1", None])
        self.assertEqual([x["st"] for x in rows], ["done", "working", "monitoring", "blocked", "waiting", "live", "unknown"])
        # A done parent with dim=false stays full strength; only dim=true is faded.
        self.assertEqual([x["dim"] for x in rows], [False, False, False, True, False, False, False])
        self.assertEqual([x["badge"] for x in rows], [False, False, True, False, False, False, False])
        self.assertEqual(rows[0]["logo"], ["#D97757"])  # Claude, reused from orca-web
        self.assertEqual(rows[1]["logo"], ["currentColor"])  # Codex
        self.assertEqual(rows[3]["logo"], ["#3186FF"])  # Gemini
        self.assertEqual(rows[4]["logo"], ["#3587FF"])  # Antigravity
        self.assertEqual(rows[5]["logo"], ["none"])  # no vendor: dashed circle
        self.assertEqual(rows[6]["logo"], ["none", "currentColor"])  # other vendor
        t = [x["text"] for x in rows]
        self.assertTrue(t[0].startswith("完了coordinatealpha配下 2/3"), t[0])
        self.assertEqual(rows[0]["facts"], ["2.0時間", "claude-opus-5-5", "high", "1,500 · $E $0.50"])
        self.assertTrue(t[1].startswith("└作業中implement"), t[1])
        self.assertNotIn("alpha", t[1])  # project only on the group's top row
        self.assertNotIn("配下", t[1])
        self.assertIn("5分", rows[1]["facts"])
        self.assertIn("監視中review", t[2])
        self.assertEqual(rows[2]["facts"][0], "—")
        self.assertIn("許可待ちspecify", t[3])
        self.assertIn("入力待ち名前なし", t[4])
        self.assertIn("動作中tabless", t[5])
        self.assertIn("不明odd", t[6])
        self.assertEqual(r["orcaMore"], ["…ほか 2"])

    def test_agents_rows_show_raw_model_effort_and_server_cost(self):
        d = self.base()
        d["c"] = None  # the row cost comes only from /agents, not from /data
        r = render(d, agents=[{"body": self.agents_body()}])
        facts = [x["facts"] for x in r["orcaRows"]]
        # model and effort are Orca's raw values; each missing one is "—" on its own.
        self.assertEqual([f[1:3] for f in facts], [
            ["claude-opus-5-5", "high"], ["gpt-6.3-astra", "—"], ["—", "low"], ["pro", "—"], ["—", "—"], ["—", "—"], ["—", "—"]])
        # Own cost since start: 0 stays 0, null (whole, tokens or e alone) is "—".
        self.assertEqual([f[3] for f in facts], [
            "1,500 · $E $0.50", "0 · $E $0.00", "—", "2,000 · $E —", "—", "— · $E $1.25", "—"])
        self.assertIn("90日", r["orcaRows"][0]["use"][0][1])
        for gone in ("詳しく", "直近7日", "未取得"):
            self.assertNotIn(gone, r["orca"])
        self.assertNotIn("<details", PAGE)
        self.assertNotIn("r.ids", PAGE)
        self.assertNotIn("rowsOf().filter((x) => ids", PAGE)

    def detail_body(self):
        body = self.agents_body()
        rows = body["rows"]
        for i, r in enumerate(rows):
            r["key"] = f"k{i}"
        rows[0].update(cost={"tokens": 1500, "e": 0.5, "normal": 300, "cache": 1100, "output": 100},
                       hour={"tokens": 200, "e": 0.1}, groupCost={"tokens": 9000, "e": 3.0}, groupHour={"tokens": 0, "e": 0},
                       issue="item 245", bot="CTO", role="coordinate", reason="承認待ち")
        rows[1].update(hour=None, groupCost={"tokens": 1, "e": 1}, issue=None, bot="", role=None, reason=None)
        return body

    def test_agents_title_is_a_button_that_opens_details_right_below(self):
        r = render(self.base(), agents=[{"body": self.detail_body()}])
        rows = r["orcaRows"]
        for x in rows:
            # A native <button>, so click, tap, Enter and Space all toggle; closed by default.
            self.assertEqual((x["title"]["tag"], x["title"]["type"], x["title"]["expanded"]), ("button", "button", "false"))
            self.assertEqual(x["title"]["controls"], x["panel"]["id"])
            self.assertTrue(x["panel"]["hidden"])
            self.assertTrue(x["panel"]["last"])  # inside the row, right below it
        self.assertEqual(len({x["panel"]["id"] for x in rows}), len(rows))
        self.assertEqual(rows[0]["title"]["key"], "k0")
        self.assertTrue(rows[0]["text"].startswith("完了coordinatealpha配下 2/3"))
        lead, child = rows[0]["panel"]["items"], rows[1]["panel"]["items"]
        self.assertEqual(lead, {
            "本人の累計": "1,500 · $E $0.50（起動から・観測分・最大90日）", "本人の直近60分": "200 · $E $0.10",
            "組の合計": "9,000 · $E $3.00（統括＋配下・照合分）", "組の直近60分": "0 · $E $0.00",
            "トークンの内訳": "入力 300・キャッシュ 1,100・出力 100", "project": "alpha",
            "Issue": "item 245", "Bot": "CTO", "役割": "coordinate", "待ちの理由": "承認待ち"})
        # The group's totals only on a coordinator's row; missing values are "—", 0 stays 0.
        self.assertNotIn("組の合計", child)
        self.assertNotIn("組の直近60分", child)
        self.assertEqual([child[k] for k in ("本人の直近60分", "トークンの内訳", "Issue", "Bot", "役割", "待ちの理由")],
                         ["—", "入力 —・キャッシュ —・出力 —", "—", "—", "—", "—"])
        self.assertEqual(rows[2]["panel"]["items"]["トークンの内訳"], "—")

    def test_agents_details_toggle_and_stay_open_across_refresh(self):
        b = self.detail_body
        r = render(self.base(), agents=[{"body": b()}], after=["click:0"])
        self.assertEqual(r["orcaRows"][0]["title"]["expanded"], "true")
        self.assertFalse(r["orcaRows"][0]["panel"]["hidden"])
        self.assertTrue(r["orcaRows"][1]["panel"]["hidden"])
        r = render(self.base(), agents=[{"body": b()}], after=["click:0", "click:0"])
        self.assertEqual(r["orcaRows"][0]["title"]["expanded"], "false")
        self.assertTrue(r["orcaRows"][0]["panel"]["hidden"])
        # The 10-second refresh rebuilds the rows; the same key stays open, others stay closed.
        r = render(self.base(), agents=[{"body": b()}, {"body": b()}], after=["click:1", "tick"], wait=120)
        self.assertEqual(r["agentFetches"], 2)
        self.assertEqual([x["title"]["expanded"] for x in r["orcaRows"]], ["false", "true"] + ["false"] * 5)
        # Moved to another place in the list, still open by key.
        moved = b()
        moved["rows"].insert(0, moved["rows"].pop(1))
        r = render(self.base(), agents=[{"body": b()}, {"body": moved}], after=["click:1", "tick"], wait=120)
        self.assertEqual([x["title"]["key"] for x in r["orcaRows"] if x["title"]["expanded"] == "true"], ["k1"])
        # A row without a key opens, but is not kept across the refresh.
        nokey = self.agents_body()
        r = render(self.base(), agents=[{"body": nokey}, {"body": self.agents_body()}], after=["click:0", "tick"], wait=120)
        self.assertEqual({x["title"]["expanded"] for x in r["orcaRows"]}, {"false"})

    def test_agents_show_the_conversation_title_beside_orcas_name(self):
        body = self.agents_body()
        rows = body["rows"]
        rows[0].update(name="Alpha", subtitle="Home", bot="Alpha")   # a bot's home
        rows[1].update(name="Alpha", subtitle="another chat")        # a second chat of the same bot
        rows[3].update(name="a task", subtitle="a task")             # the same text is not repeated
        rows[4].update(subtitle="Home")                              # no name: still "no name"
        rows[5].update(subtitle=None)                                # orca-web without the field
        t = [x["text"] for x in render(self.base(), agents=[{"body": body}])["orcaRows"]]
        self.assertTrue(t[0].startswith("完了AlphaHome配下 2/3"), t[0])
        self.assertTrue(t[1].startswith("└作業中Alphaanother chat"), t[1])
        self.assertTrue(t[3].startswith("許可待ちa taskbeta"), t[3])
        self.assertTrue(t[4].startswith("入力待ち名前なしHome"), t[4])
        self.assertTrue(t[5].startswith("└動作中tabless"), t[5])
        self.assertIn(".orow__title .nm { flex: 0 1 auto;", PAGE)
        self.assertIn(".orow__title .sub, .orow__title .proj { flex: 0 99999 auto;", PAGE)

    def test_agents_phone_keeps_model_and_effort_and_hides_project(self):
        css = PAGE[PAGE.index("/* Phone: two lines."):]
        css = css[:css.index("\n}\n") + 3]
        self.assertIn(".orow__title .proj { display: none; }", css)
        self.assertNotIn(".model", css)
        self.assertNotIn(".effort", css)
        self.assertIn(".orow__facts { grid-column: 3 / -1; flex-wrap: wrap;", css)
        self.assertIn("text-overflow: ellipsis", PAGE[PAGE.index(".orow__title {"):][:200])

    FOLD = "resource-monitor-orca-folded"

    def fold_body(self, sizes=(0, 3, 25), **o):
        """Synthetic groups g0, g1, ... with the given numbers of members; the last group has two members that need someone."""
        rows = []
        for g, size in enumerate(sizes):
            rows.append({"key": f"g{g}", "name": f"lead {g}", "status": "working", "vendor": "claude", "depth": 0, "working": size, "total": size + 5})
            for i in range(size):
                rows.append({"key": f"g{g}m{i}", "name": f"member {g}-{i}", "status": "working", "vendor": "codex", "depth": 1 + i % 3, "dim": False})
        if sizes[-1] == 25:
            rows[-1].update(status="waiting")
            rows[-2].update(status="blocked")
            rows[-3].update(status="working", urgent=True)  # orca-web marks an open question
            rows[-4].update(status="monitoring")
            rows[-5].update(status="done", dim=True)        # a finished parent, shown for structure only
        body = {"at": time.time() - 5, "stale": False, "running": len(sizes), "rows": rows}
        body.update(o)
        return body

    def keys(self, r):
        return [x["title"]["key"] for x in r["orcaRows"]]

    def test_agents_list_everyone_at_first_and_mark_only_groups_with_members(self):
        r = render(self.base(), agents=[{"body": self.fold_body()}])
        self.assertEqual(len(r["orcaRows"]), 31)
        self.assertEqual(r["orcaMore"], [])
        rows = {x["title"]["key"]: x for x in r["orcaRows"]}
        self.assertIsNone(rows["g0"]["fold"])
        self.assertEqual(rows["g1"]["fold"], ["button", "▾", "true", "lead 1の配下"])
        self.assertEqual({k for k, x in rows.items() if x["fold"]}, {"g1", "g2"})
        self.assertFalse(any(x["sum"] for x in rows.values()))
        self.assertIn("配下 3/8", rows["g1"]["text"])
        self.assertEqual(r["orcaAll"], ["すべて畳む"])
        self.assertEqual(r["store"], {})

    def test_agents_folded_group_is_one_line_with_a_breakdown_and_keeps_urgent_rows(self):
        r = render(self.base(), agents=[{"body": self.fold_body()}], after=["fold:1"])
        self.assertEqual(self.keys(r)[:3], ["g0", "g1", "g2"])
        self.assertEqual(r["orcaRows"][1]["fold"][1:3], ["▸", "false"])
        self.assertEqual(r["orcaRows"][1]["sum"], ["button", "配下 3（作業中 3）", "false"])
        self.assertNotIn("3/8", r["orcaRows"][1]["text"])
        self.assertEqual(r["orcaRows"][1]["title"]["expanded"], "false")  # the details did not open
        r = render(self.base(), agents=[{"body": self.fold_body()}], after=["fold:5"])
        self.assertEqual(self.keys(r)[5:], ["g2", "g2m22", "g2m23", "g2m24"])
        self.assertEqual([x["st"] for x in r["orcaRows"][6:]], ["working", "blocked", "waiting"])
        self.assertEqual(r["orcaRows"][5]["sum"][1], "配下 24（作業中 22・待ち 2）")
        # Both the count and the mark open it again; the name still opens the details.
        for press in ("sum:5", "fold:5"):
            r = render(self.base(), agents=[{"body": self.fold_body()}], after=["fold:5", press])
            self.assertEqual(len(r["orcaRows"]), 31)
        r = render(self.base(), agents=[{"body": self.fold_body()}], after=["fold:5", "click:5"])
        self.assertEqual(len(r["orcaRows"]), 9)
        self.assertEqual(r["orcaRows"][5]["title"]["expanded"], "true")

    def test_agents_fold_all_and_open_all(self):
        r = render(self.base(), agents=[{"body": self.fold_body()}], after=["all"])
        self.assertEqual(self.keys(r), ["g0", "g1", "g2", "g2m22", "g2m23", "g2m24"])
        self.assertEqual(r["orcaAll"], ["すべて開く"])
        r = render(self.base(), agents=[{"body": self.fold_body()}], after=["all", "all"])
        self.assertEqual((len(r["orcaRows"]), r["orcaAll"]), (31, ["すべて畳む"]))
        # One group still open: the switch folds the rest.
        r = render(self.base(), agents=[{"body": self.fold_body()}], after=["fold:1"])
        self.assertEqual(r["orcaAll"], ["すべて畳む"])
        r = render(self.base(), agents=[{"body": self.fold_body((0, 0))}])
        self.assertEqual(r["orcaAll"], [])

    def test_agents_folds_survive_refresh_and_reload_and_new_members_only_raise_the_count(self):
        first, more = self.fold_body((3, 2)), self.fold_body((4, 2))
        r = render(self.base(), agents=[{"body": first}, {"body": more}], after=["fold:0", "tick"], wait=120)
        self.assertEqual(r["agentFetches"], 2)
        self.assertEqual(self.keys(r), ["g0", "g1", "g1m0", "g1m1"])
        self.assertEqual(r["orcaRows"][0]["sum"][1], "配下 4（作業中 4）")
        self.assertEqual(json.loads(r["store"][self.FOLD]), ["g0"])
        # A new page in the same browser.
        r = render(self.base(), agents=[{"body": more}], store=r["store"])
        self.assertEqual(self.keys(r), ["g0", "g1", "g1m0", "g1m1"])

    def test_agents_forget_folds_of_ended_groups_only_on_a_confirmed_answer(self):
        store = {self.FOLD: json.dumps(["g0", "gone"])}
        body = self.fold_body((3, 2))
        r = render(self.base(), agents=[{"body": body}], store=store)
        self.assertEqual(json.loads(r["store"][self.FOLD]), ["g0"])
        for unread in ({"fail": True}, {"body": dict(body, stale=True, rows=[])}):
            r = render(self.base(), agents=[unread], store=store)
            self.assertEqual(json.loads(r["store"][self.FOLD]), ["g0", "gone"])

    def test_agents_fold_without_usable_storage(self):
        for cfg in ({"noStore": True}, {"store": {self.FOLD: "{broken"}}, {"store": {self.FOLD: "7"}}):
            body = self.fold_body((3, 2))
            r = render(self.base(), agents=[{"body": body}, {"body": body}], after=["fold:0", "tick"], wait=120, **cfg)
            self.assertEqual(self.keys(r), ["g0", "g1", "g1m0", "g1m1"])

    def test_agents_older_orca_web_still_says_how_many_are_cut(self):
        body = self.fold_body((3,))
        body["rows"][-1]["more"] = 2
        self.assertEqual(render(self.base(), agents=[{"body": body}])["orcaMore"], ["…ほか 2"])
        r = render(self.base(), agents=[{"body": body}], after=["fold:0"])
        self.assertEqual(r["orcaRows"][0]["sum"][1], "配下 5（作業中 3・ほか 2）")
        self.assertEqual(r["orcaMore"], [])

    def test_agents_none_running(self):
        r = render(self.base(), agents=[{"body": {"at": time.time(), "stale": False, "running": 0, "rows": []}}])
        self.assertEqual(r["orcaHead"][0][1], "0組")
        self.assertIn("稼働中のエージェントはありません", r["orca"])
        self.assertEqual(r["orcaRows"], [])

    def test_agents_stale_is_unconfirmed_not_zero(self):
        at = time.time() - 300
        r = render(self.base(), agents=[{"body": {"at": at, "stale": True, "running": 0, "rows": []}}])
        self.assertEqual(r["orcaHead"], [["稼働中", "—", f"未確認・最終 {self.hms(at)}"]])
        self.assertEqual(r["orcaStale"], [True])
        self.assertNotIn("ありません", r["orca"])
        self.assertIn("読めていません", r["orca"])
        r = render(self.base(), agents=[{"body": {"at": None, "stale": True, "running": None, "rows": []}}])
        self.assertEqual(r["orcaHead"][0][1:], ["—", "未確認・最終 —"])

    def test_agents_failure_keeps_the_last_success_time(self):
        body = self.agents_body()
        r = render(self.base(), agents=[{"body": body}, {"fail": True}], after=["tick"])
        self.assertEqual(r["agentFetches"], 2)
        self.assertEqual(r["orcaHead"], [["稼働中", "—", f"未確認・最終 {self.hms(body['at'])}"]])
        self.assertEqual(len(r["orcaRows"]), 7)
        r = render(self.base(), agents=[{"fail": True}])
        self.assertEqual(r["orcaHead"], [["稼働中", "—", "未確認・最終 —"]])
        self.assertIn("読めていません", r["orca"])

    def test_agents_slow_answer_does_not_overwrite_a_newer_one(self):
        old = self.agents_body(running=9, at=time.time() - 60)
        new = {"at": time.time(), "stale": False, "running": 0, "rows": []}
        r = render(self.base(), agents=[{"body": old, "delay": 60}, {"body": new}], after=["tick"], wait=150)
        self.assertEqual(r["agentFetches"], 2)
        self.assertEqual(r["orcaHead"][0][1], "0組")
        r = render(self.base(), agents=[{"fail": True, "delay": 60}, {"body": new}], after=["tick"], wait=150)
        self.assertEqual(r["orcaHead"][0][1:], ["0組", f"更新 {self.hms(new['at'])}"])

    def test_agents_are_fetched_only_while_shown(self):
        body = self.agents_body()
        r = render(self.base(), hidden=True, agents=[{"body": body}], after=["tick"])
        self.assertIn(10000, r["intervalsMs"])
        self.assertEqual(r["agentFetches"], 0)
        self.assertIn("取得中", r["orca"])
        r = render(self.base(), hidden=True, agents=[{"body": body}], after=["tick", "visible"])
        self.assertEqual(r["agentFetches"], 1)
        self.assertEqual(r["orcaHead"][0][1], "3組")
        r = render(self.base(), agents=[{"body": body}, {"body": body}, {"body": body}], after=["tick", "hide", "tick"])
        self.assertEqual(r["agentFetches"], 2)

    def test_agents_ignore_the_old_data_orca_block(self):
        old = {"running": 5, "counts": {"working": 5}, "rows": [{"status": "working", "name": "from-data", "depth": 0}]}
        r = render(self.base(orca=old, agents=[{"vendor": "openai", "project": "x", "ids": [], "status": "working"}]), agents=[{"fail": True}])
        self.assertNotIn("from-data", r["orca"])
        self.assertEqual(r["orcaRows"], [])
        self.assertNotIn("b.orca", PAGE)
        self.assertNotIn("b.agents", PAGE)

    # ---------- heavy jobs (mac-reserve) ----------
    @staticmethod
    def heavy(running, waiting, **o):
        def job(i, seconds):
            return dict(repository="sample-app", worktree=f"task-{i}", kind="gate", cores=4, mem=5, docker=False, seconds=seconds)
        body = dict(at=time.time(), running=[job(i, 60) for i in range(running)], waiting=[job(i, 180) for i in range(waiting)],
                    budgets=dict(cores=dict(used=4, total=6), mem=dict(used=5, total=8), docker_mem=dict(used=0, total=7)))
        body.update(o)
        return body

    def test_heavy_tile_when_nothing_runs_or_waits(self):
        q = render(self.base(), reservations=self.heavy(0, 0))["queue"]
        self.assertEqual((q["tag"], q["head"]), ("button", "重い処理 ›実行中0順番待ち0"))
        self.assertEqual(q["held"], "使用中 4/6コア・5/8GB・Docker 0/7GB")
        self.assertEqual(q["lines"], [])

    def test_heavy_tile_lists_running_first_then_the_queue(self):
        body = self.heavy(2, 3)
        body["waiting"][0].update(docker=True, cores=None, mem=None)
        lines = render(self.base(), reservations=body)["queue"]["lines"]
        self.assertEqual([x["mark"] for x in lines], ["running"] * 2 + ["waiting"] * 3)
        self.assertEqual([x["icon"] for x in lines], [False] * 2 + [True] * 3)  # a different shape, not only a colour
        self.assertEqual(lines[0]["text"], "実行中 4コア 5GB 1分")
        self.assertEqual(lines[2]["text"], "順番待ち 1 — — D Docker 3分")
        self.assertEqual(lines[4]["text"], "順番待ち 3 4コア 5GB 3分")

    def test_heavy_tile_overflow_keeps_running_and_the_head_of_the_queue(self):
        # The shim's tile has three rows, so six cells in two columns.
        for running, waiting, r, w, more in ((3, 9, 3, 2, "+7件"), (9, 9, 4, 1, "+13件"), (0, 9, 0, 5, "+4件"), (9, 0, 5, 0, "+4件"), (1, 5, 1, 5, None)):
            lines = render(self.base(), reservations=self.heavy(running, waiting))["queue"]["lines"]
            marks = [x["mark"] for x in lines]
            self.assertEqual((marks.count("running"), marks.count("waiting")), (r, w))
            self.assertEqual(lines[-1]["text"] if None in marks else None, more)
            if w:
                self.assertTrue(lines[r]["text"].startswith("順番待ち 1 "), lines)

    def test_heavy_tile_names_the_work_only_in_one_column(self):
        one = render(self.base(), reservations=self.heavy(1, 1))["queue"]["lines"]
        self.assertTrue(one[1]["text"].endswith("sample-app · task-0"))
        two = render(self.base(), reservations=self.heavy(2, 2))["queue"]["lines"]
        self.assertFalse(any("task" in x["text"] for x in two))

    def test_heavy_failure_leaves_the_page_working(self):
        r = render(self.base(gemini=None), after=["queue"])
        self.assertEqual(r["queue"]["head"], "重い処理 ›実行中—順番待ち—")
        self.assertEqual(r["queue"]["held"], "取得できません")
        self.assertIn("依頼の記録：欠測", r["gemini"])

    def test_heavy_is_asked_every_5_seconds_only_while_shown(self):
        r = render(self.base(), hidden=True, reservations=self.heavy(0, 0), after=["tick5"])
        self.assertIn(5000, r["intervalsMs"])
        self.assertEqual(r["queue"]["fetches"], [])
        r = render(self.base(), reservations=self.heavy(0, 0), after=["tick5"])
        self.assertEqual(r["queue"]["fetches"], ["/reservations"] * 2)  # the finished jobs only with the modal

    def test_heavy_sheet_lists_everything(self):
        body = self.heavy(2, 7)
        body["running"][1].update(repository=None, worktree=None, kind=None, cores=None, mem=None, docker=None, seconds=None)
        body["waiting"][0].update(kind="owner", docker=True)
        body["waiting"][1].update(kind="full")
        body["waiting"][2].update(kind="night")
        done = [dict(repository="fix-a", worktree=None, kind="full", cores=2, cpu=2.6, mem=3, peak=3.4, wait=4, run=60, ok=False, over=["cpu", "mem"]),
                dict(repository="fix-b", worktree=None, kind="full", cores=2, cpu=None, mem=None, peak=None, wait=None, run=None, ok=True, over=[])]
        q = render(self.base(), reservations=body, finished=done, after=["queue"], wait=80)["queue"]
        self.assertEqual(q["fetches"].count("/reservations/finished"), 1)
        run, wait, end = q["rows"]
        self.assertEqual(run, [["実行中", "sample-app · task-0", "マージ前・4コア・5GB・1分"], ["実行中", "—", "—・—・—・—"]])
        self.assertEqual(len(wait), 7)
        self.assertEqual(wait[0], ["順番 1", "sample-app · task-0", "本人・4コア・5GB・Docker・3分"])
        self.assertTrue(wait[1][2].startswith("ふつう") and wait[2][2].startswith("夜間"))
        self.assertEqual(end[0], ["失敗", "fix-a", "予約より多い：CPU・メモリ", "ふつう・待ち 4秒・実行 1分", "CPU 予約 2コア → 実測 2.6コア / メモリ 予約 3GB → 実測 3.4GB"])
        self.assertEqual(end[1], ["成功", "fix-b", "ふつう・待ち —・実行 —", "CPU 予約 2コア → 実測 — / メモリ 予約 — → 実測 —"])

    def test_heavy_command_is_one_text_line_in_the_sheet_only(self):
        body = self.heavy(1, 2)
        full = "env A_TOKEN=*** /opt/bin/python -m pytest <b>x</b>"
        body["running"][0].update(command=full, short="python -m pytest <b>x</b>")
        body["waiting"][0].update(command="make a", short="make a")
        done = [dict(repository="fix-a", ok=True, over=[], command="make b", short="make b"), dict(repository="old", ok=True, over=[])]
        plain = render(self.base(), reservations=self.heavy(1, 2))["queue"]
        q = render(self.base(), reservations=body, finished=done, after=["queue"], wait=80)["queue"]
        self.assertEqual(q["lines"], plain["lines"])  # the card stays as it was
        run, wait, end = q["rows"]
        self.assertEqual(run[0][3:], ["python -m pytest <b>x</b>"])
        self.assertEqual([len(x) for x in wait], [4, 3])  # no placeholder without a command
        self.assertEqual((end[0][3], len(end[0]), len(end[1])), ("make b", 5, 4))

    # ---------- merged PRs ----------
    def pr_data(self, count, linked=True, failed=None, usage=True):
        t = time.time()
        prs = [{"repo": f"owner/repo-{i % 4}" if i else "owner/a-very-long-repository-name-for-the-phone", "number": 100 + i,
                "merged": t - 600 * (i + 1), "issues": [245 + i, 9] if i == 0 else [245 + i] if i % 2 == 0 else []} for i in range(count)]
        d = self.base()
        d.update(d={"prs": prs, "repositories": 15, "failed": failed or []}, d_at=t - 120)
        if usage:
            rows = [{"project": "a-very-long-repository-name-for-the-phone", "issue": "iss-00245", "tokens": 1500, "e": 0.5, "a": 1.0, "t": t - 3600, "role": "implement"}]
            d["c"]["rows"] = rows if linked else []
        else:
            d["c"] = None
        return d

    def test_pr_card_shows_count_repositories_and_the_latest_three_in_one_line_each(self):
        r = render(self.pr_data(30))
        self.assertTrue(r["pr"].startswith("30件5リポジトリ"), r["pr"])  # distinct repos among the PRs, not the 15 fetched
        self.assertEqual(len(r["prLines"]), 3)
        self.assertIn("全30件", r["prMore"])
        first, second = r["prLines"][0], r["prLines"][1]
        # Compact: the first Issue and "+N", the cost, a short time; the CI link is in the sheet only.
        self.assertRegex(first["text"], r"^a-very-long-repository-name-for-the-phone#100iss-00245 \+1\$E \$0\.50(\d{2}:\d{2}|\d{1,2}/\d{1,2})$")
        self.assertEqual(first["hrefs"], ["https://github.com/owner/a-very-long-repository-name-for-the-phone/pull/100"])
        self.assertIn("owner/a-very-long-repository-name-for-the-phone #100", first["titles"])  # full name in the title
        self.assertIn("iss-00245、iss-00009", first["titles"])
        self.assertTrue(any(re.fullmatch(r"\d{1,2}/\d{1,2} \d{2}:\d{2}", x) for x in first["titles"]), first["titles"])
        self.assertEqual(first["cost"], ["$E $0.50"])
        # No linked usage: no cost and no "none" label; the time is still there.
        self.assertEqual(second["cost"], [])
        self.assertNotIn("紐づく利用なし", r["pr"])
        self.assertNotIn("$E", second["text"])
        self.assertRegex(second["text"], r"(\d{2}:\d{2}|\d{1,2}/\d{1,2})$")
        for gone in ("観測", "取得できなかった", "取得の対象", "15リポジトリ"):
            self.assertNotIn(gone, r["pr"])

    def test_pr_sheet_lists_every_pr_and_keeps_the_fetch_target_apart(self):
        r = render(self.pr_data(30))
        self.assertTrue(r["prSheet"].startswith("直近のマージ済みPR（全30件）"), r["prSheet"][:40])
        self.assertEqual(len(r["prSheetLines"]), 30)
        self.assertEqual(len(r["prSheetLines"][0]["hrefs"]), 2)  # PR and CI
        self.assertIn("PR のあるリポジトリ5", r["prSheet"])
        self.assertIn("取得の対象15リポジトリ", r["prSheet"])
        self.assertIn("2分前", r["prSheet"])
        self.assertNotIn("紐づく利用なし", r["prSheet"])
        self.assertIn("iss-00245iss-00009", r["prSheet"])  # every Issue
        self.assertIn("CI", r["prSheet"])

    def test_pr_cost_opens_the_usage_detail(self):
        r = render(self.pr_data(3))
        self.assertTrue(r["prCost"].startswith("owner/a-very-long-repository-name-for-the-phone #100 の利用（直近7日）"), r["prCost"][:80])
        self.assertIn("1,500", r["prCost"])
        self.assertIn("ロール別", r["prCost"])

    def test_pr_card_with_few_unlinked_partial_and_missing_usage(self):
        r = render(self.pr_data(2, linked=False, failed=["owner/broken"]))
        self.assertEqual(len(r["prLines"]), 2)
        self.assertEqual([x["cost"] for x in r["prLines"]], [[], []])
        self.assertIn("全2件", r["prMore"])
        self.assertIn("一部欠測", r["pr"])
        self.assertIn("取得できなかったリポジトリowner/broken（対象外）", r["prSheet"])
        r = render(self.pr_data(2, usage=False))
        self.assertIn("費用 未取得", r["pr"])
        self.assertIn("利用量を取得できていないため", r["prSheet"])

    def test_pr_card_empty_waiting_and_failed(self):
        r = render(self.pr_data(0))
        self.assertIn("直近のマージ済みPRはありません", r["pr"])
        self.assertEqual(r["prLines"], [])
        self.assertEqual(r["prMore"], [])
        r = render(self.pr_data(0, failed=["owner/broken"]))
        self.assertIn("一部欠測", r["pr"])
        self.assertEqual(r["prMore"], ["全0件"])
        r = render(self.base())
        self.assertIn("収集を待っています", r["pr"])
        d = self.base()
        d["d"] = None
        self.assertIn("取得に失敗しました", render(d)["pr"])

    def test_pr_line_keeps_cost_and_time_readable_on_phones(self):
        css = PAGE[PAGE.index("/* Compact one-line rows"):]
        css = css[:css.index("/* Sheet")]
        self.assertIn(".line__id { display: flex; flex: 1 1 0; min-width: 5em;", css)
        self.assertIn(".line__id .repo { min-width: 0; overflow: hidden; text-overflow: ellipsis; }", css)
        self.assertIn(".line__end { display: flex; align-items: baseline; gap: 8px; margin-left: auto; white-space: nowrap;", css)
        self.assertIn("flex-wrap: wrap", css[css.index(".lines > li {"):][:80])

    # ---------- collection status ----------
    def test_streams_are_one_card_with_a_line_per_source_and_one_for_load(self):
        t = time.time()
        d = self.base()
        d.update(d_at=t - 3 * 3600, d={"prs": []}, trial={"cpu": 0.4, "steady_cpu": 0.4, "rss": 150.0, "p95": 12.0, "views": 9, "seconds": 3600, "samples": 60})
        d["c"] = None
        d["c_at"] = t - 900
        r = render(d)
        self.assertNotIn('id="streams"></div>', PAGE)
        lines = r["streamsLines"]
        self.assertEqual(len(lines), 5)
        self.assertEqual([x["tone"] for x in lines], [None, "ok", "danger", "warn", "danger"])
        self.assertEqual(lines[0]["text"], "—A　ホスト計測未取得")  # A: no live sample yet is missing, not a failure
        self.assertIn("要確認", lines[2]["text"])
        self.assertIn("遅延", lines[3]["text"])
        self.assertNotIn("正常", lines[1]["text"])
        self.assertEqual(lines[4]["text"], "✕計測器の負荷CPU 0.40% ・ RSS 150MiB")  # p95 only in the sheet
        self.assertFalse(any("p95" in x for x in lines[4]["titles"]))
        d["trial"] = {"cpu": 0.4, "steady_cpu": 0.4, "rss": 50.0, "p95": 900.0}
        self.assertEqual([x["tone"] for x in render(d)["streamsLines"]][-1], "danger")
        for gone in ("分ごと", "目標", "標本", "直近の取得に失敗", "p95"):
            self.assertNotIn(gone, r["streams"])
        sheet = r["streamsSheet"]
        for kept in ("1秒ごと", "5分ごと", "直近の取得に失敗", "目標 ≤1%", "目標 ≤100MiB", "目標 ≤200ms・9件", "60標本"):
            self.assertIn(kept, sheet)

    def test_streams_load_unmeasured_is_kept_apart(self):
        r = render(self.base())
        load = r["streamsLines"][-1]
        self.assertEqual((load["tone"], load["text"]), (None, "—計測器の負荷未測定"))
        self.assertIn("未測定です", r["streamsSheet"])
        d = self.base(); d["trial"] = {"cpu": None, "rss": None, "p95": None}
        load = render(d)["streamsLines"][-1]
        self.assertEqual((load["tone"], load["text"]), (None, "—計測器の負荷CPU — ・ RSS —"))

    def test_streams_load_judges_cpu_on_the_steady_value_only(self):
        d = self.base()
        d["trial"] = {"cpu": 1.41, "steady_cpu": 0.96, "steady_seconds": 3600, "rss": 50.0, "p95": 12.0}
        r = render(d)
        load = r["streamsLines"][-1]
        self.assertEqual((load["tone"], load["text"]), ("ok", "✓計測器の負荷CPU 0.96% ・ RSS 50MiB"))
        self.assertNotIn("1.41", r["streams"])
        self.assertIn("1.41%", r["streamsSheet"])  # the cumulative value stays in the sheet as a number
        d["trial"] = {"cpu": 0.96, "steady_cpu": 1.41, "rss": 50.0, "p95": 12.0}
        load = render(d)["streamsLines"][-1]
        self.assertEqual((load["tone"], load["text"]), ("danger", "✕計測器の負荷CPU 1.41% ・ RSS 50MiB"))
        d["trial"] = {"cpu": 1.41, "steady_cpu": None, "rss": 50.0, "p95": 12.0}
        r = render(d)
        load = r["streamsLines"][-1]
        self.assertEqual((load["tone"], load["text"]), (None, "—計測器の負荷CPU — ・ RSS 50MiB"))  # no fallback to the cumulative value
        self.assertIn("1.41%", r["streamsSheet"])
        d["trial"] = {"cpu": 0.5, "rss": 150.0, "p95": 12.0}
        self.assertEqual(render(d)["streamsLines"][-1]["tone"], "danger")

if __name__ == "__main__":
    unittest.main()
