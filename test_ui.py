import json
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
            {"/live", "/data", "/history"},
        )
        self.assertIn('u.port = "47800"; u.pathname = "/todos"', PAGE)

    def test_no_private_paths_or_addresses(self):
        self.assertNotRegex(PAGE, r"/(?:Users|Volumes|home)/|\b\d{1,3}(\.\d{1,3}){3}\b")

# A tiny DOM so the page script can render synthetic /data in node; text and attributes are read back.
SHIM = r"""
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
const ids = {};
globalThis.document = {
  hidden: false, documentElement: { dataset: {} },
  getElementById: (id) => ids[id] || (ids[id] = new Node("div")),
  createElement: (t) => new Node(t), createElementNS: (_, t) => new Node(t), createTextNode: (t) => new Text(t),
  addEventListener() {},
};
Object.assign(globalThis, { innerWidth: 1200, innerHeight: 800, addEventListener() {}, setInterval() {}, matchMedia: () => ({ matches: false }), localStorage: { getItem: () => null, setItem() {} }, location: { href: "http://example.test/" } });
const DATA = JSON.parse(process.argv[2]);
globalThis.fetch = async (path) => ({ ok: true, json: async () => path === "/data" ? DATA : [] });
const src = require("fs").readFileSync(process.argv[1], "utf8");
eval(src.slice(src.indexOf("<script>") + 8, src.lastIndexOf("</script>")));
setTimeout(() => {
  const polys = (n) => n.tag === "polyline" ? [n.attrs.points] : n.kids.flatMap(polys);
  const text = (id) => ids[id].textContent;
  const open = (id) => { const b = ids[id].kids.find((k) => k.tag === "button" && k.on.click); if (!b) return ""; b.on.click(); return text("sheet-body"); };
  console.log(JSON.stringify({ gemini: text("card-gemini"), dot: text("card-dot"), burn: text("card-burn"), agents: text("card-agents"), orca: text("card-orca"),
    burnLines: polys(ids["card-burn"]).length, burnPoly: polys(ids["card-burn"]), gemPoly: polys(ids["card-gemini"]),
    burnDots: (function f(n) { return (n.tag === "circle" && n.attrs.class === "dot" ? [n.attrs.cx] : []).concat(n.kids.flatMap(f)); })(ids["card-burn"]),
    geminiSheet: open("card-gemini"), burnSheet: open("card-burn") }));
}, 50);
"""


def render(data):
    out = subprocess.run(
        ["node", "-e", SHIM, str(Path(__file__).resolve().parent / "index.html"), json.dumps(data)],
        capture_output=True, text=True, timeout=30,
    )
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


def window(points, carry=None, remaining=50):
    t = time.time()
    w = {"points": points, "reset": t + 3 * 86400, "remaining": remaining, "asof": t - 600, "speed": 1.2}
    if carry is not None:
        w["carry"] = carry
    return w


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class SyntheticData(unittest.TestCase):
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
        self.assertIn("作業 5分", r["gemini"])
        self.assertIn("TIMEOUT 2", r["geminiSheet"])
        self.assertIn("本人の確認が必要", r["geminiSheet"])
        self.assertIn("不明 1", r["gemini"])
        # Step occupancy rebuilt from intervals reaches three overlapping requests.
        ys = {float(p.split(",")[1]) for p in r["gemPoly"][0].split()}
        self.assertEqual(len(ys), 4)

    def test_gemini_and_relay_missing_are_shown_as_missing(self):
        r = render(self.base(gemini=None, relay=None))
        self.assertIn("依頼の記録：欠測", r["gemini"])
        self.assertIn("relay の記録：欠測", r["dot"])
        self.assertIn("1 / 6 枠", r["gemini"])

    def test_back_to_back_requests_do_not_draw_a_false_peak(self):
        t = time.time()
        g = {"peak": 1, "intervals": [[t - 7200, t - 3600], [t - 3600, t - 1800]]}
        r = render(self.base(gemini=g))
        ys = {float(p.split(",")[1]) for p in r["gemPoly"][0].split()}
        self.assertEqual(len(ys), 2)

    def test_missing_gemini_counts_are_missing_and_kept_apart(self):
        g = {"peak": 0, "intervals": [], "attempts": None, "sent": None, "not_sent": 1, "unknown": None, "human": 0}
        r = render(self.base(gemini=g))
        self.assertIn("送信の準備（7日・依頼数）欠測", r["gemini"])
        self.assertIn("送信済み 欠測", r["gemini"])
        self.assertNotIn("—", r["gemini"])
        self.assertNotRegex(r["gemini"], r"送信済み \S+ / ")
        self.assertIn("送信の準備（依頼数）欠測", r["geminiSheet"])

    def test_relay_card(self):
        relay = {"requests": 12, "completed": 10, "open": 2, "week": False, "partial": False,
                 "products": [{"project": "alpha", "requests": 7, "completed": 6}]}
        r = render(self.base(relay=relay))
        self.assertIn("週次 不明（relay のログに時刻なし", r["dot"])
        self.assertIn("未完了の記録 2", r["dot"])
        self.assertIn("alpha", r["dot"])
        self.assertIn("処理時間・同時数・トークンは不明", r["dot"])
        relay["week"] = True
        self.assertIn("直近7日", render(self.base(relay=relay))["dot"])

    def test_relay_unknown_project_is_named_unresolved(self):
        relay = {"requests": 3, "completed": 1, "open": 2, "week": False,
                 "products": [{"project": "unknown", "requests": 3, "completed": 1}]}
        r = render(self.base(relay=relay))
        self.assertIn("プロジェクト未確定（unknown）", r["dot"])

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
        self.assertIn("最新の実測", r["burn"])
        # Steps (a held value, then a vertical drop) and a hold to now past the last real observation.
        xy = [tuple(map(float, p.split(","))) for p in r["burnPoly"][0].split()]
        self.assertEqual(len(xy), 2 * len(pts))
        self.assertTrue(all(xy[i][0] == xy[i + 1][0] for i in range(1, len(xy) - 1, 2)))
        self.assertEqual(xy[-1][1], xy[-2][1])
        self.assertGreater(xy[-1][0], float(r["burnDots"][0]))
        self.assertAlmostEqual(xy[-2][0], float(r["burnDots"][0]), places=0)
        self.assertIn("最大24時間", r["burnSheet"])

    def test_orca_statuses_are_listed_verbatim(self):
        counts = {"working": 2, "monitoring": 1, "done": 196, "failed": 1, "zz-new-state": 0}
        r = render(self.base(orca={"counts": counts, "partial": False, "missing": 0}))
        for k, v in counts.items():
            self.assertIn(f"{k}{v}件", r["orca"])
        self.assertNotIn("一部取得", r["orca"])
        self.assertNotIn("状態欠測", r["orca"])
        for own in ("稼働", "確認不能", "合計 ", "作業中", "完了"):
            self.assertNotIn(own, r["orca"])
        # Order follows the source, not a local classification.
        pos = [r["orca"].index(f"{k}{v}件") for k, v in counts.items()]
        self.assertEqual(pos, sorted(pos))

    def test_orca_missing_partial_and_unlisted(self):
        self.assertIn("欠測", render(self.base(orca=None))["orca"])
        self.assertIn("欠測", render(self.base())["orca"])
        r = render(self.base(orca={"counts": {"working": 1}, "partial": True, "missing": 3}))
        self.assertIn("一部取得", r["orca"])
        self.assertIn("状態欠測 3件", r["orca"])
        self.assertIn("対象外", render(self.base(orca={"counts": {}, "listed": False}))["orca"])

    def test_agent_rows_show_status_verbatim_and_keep_project_and_tokens(self):
        t = time.time()
        agents = [
            {"vendor": "anthropic", "project": "alpha", "ids": ["s1"], "started": t - 600, "status": "monitoring"},
            {"vendor": "openai", "project": "beta", "ids": [], "started": t - 60, "status": None},
            {"vendor": "openai", "project": "gamma", "ids": [], "started": t - 60, "status": "done", "listed": False},
        ]
        d = self.base(agents=agents, unconfirmed=1)
        d["c"]["rows"] = [{"sid": "s1", "t": t - 60, "project": "alpha", "vendor": "anthropic", "role": "-", "issue": "-",
                           "tokens": 1500, "e": 0.5, "a": 0.1}]
        r = render(d)
        a = r["agents"]
        self.assertIn("直近120秒", a)
        self.assertIn("open", a)
        self.assertIn("alpha monitoring", a)
        self.assertIn("beta 状態欠測", a)
        self.assertIn("gamma 対象外", a)
        self.assertNotIn("稼働中", a)
        self.assertIn("1,500 トークン", a)
        self.assertNotIn("利用記録と未照合", a.split("beta")[0])
        self.assertNotIn("done", a)


if __name__ == "__main__":
    unittest.main()
