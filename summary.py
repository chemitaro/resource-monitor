import json
from collections import defaultdict


def encode(state, row, t, db):
    b, c, d = [state.get(k) or {} for k in "bcd"]
    rows = c.get("rows", [])
    consumers = defaultdict(lambda: dict(tokens=0, e=None))
    unknown = total = 0
    for r in rows:
        if r["t"] < t - 604800:
            continue
        key = r["project"], r["role"], r["issue"]
        item = consumers[key]
        item["tokens"] += r["tokens"]
        total += r["tokens"]
        if "unknown" in key[:2]:
            unknown += r["tokens"]
        if r["e"] != None:
            item["e"] = (item["e"] or 0) + r["e"]
    top = [
        dict(project=k[0], role=k[1], issue=k[2], **v)
        for k, v in sorted(consumers.items(), key=lambda pair: -pair[1]["tokens"])
    ]
    prs = d.get("prs", [])
    overlap, observed = db.execute(
        "select sum(overlap),sum(observed) from coverage where t>?", (t - 604800,)
    ).fetchone()
    missing = {}
    for k, interval in dict(a=10, b=60, c=300, d=900).items():
        count = db.execute(
            "select count(distinct t/?) from successes where stream=? and t>=?",
            (interval, k, t - 604800),
        ).fetchone()[0]
        missing[k] = round(max(0, 1 - count * interval / 604800), 4)
    result = dict(
        version=1,
        period=[t - 604800, t],
        generated_at=t,
        asof={k: state.get(k + "_at") for k in "bcd"},
        provider_windows={
            k: {x: y for x, y in v.items() if x not in ("points", "rates")}
            for k, v in c.get("windows", {}).items()
        },
        host={
            k: row.get(k)
            for k in (
                "cpu",
                "free",
                "swap",
                "pressure",
                "gpu",
                "cpu_temp",
                "temp",
                "watts",
            )
        },
        agents=len(b["agents"]) if b.get("agents") != None else None,
        gemini=[b.get("busy"), b.get("capacity")],
        dot=[b.get("running"), b.get("completed")],
        overlap_pressure_seconds=overlap if observed else None,
        observed_seconds=observed,
        human_tasks=d.get("human"),
        unknown_share=round(unknown / total, 4) if total else None,
        missing_share=missing,
    )
    if (g := b.get("gemini")) is not None:
        result["gemini_24h"] = {k: g.get(k) for k in ("peak", "limit_seconds")}
        result["gemini_7d"] = {
            k: g.get(k)
            for k in ("requests", "attempts", "sent", "not_sent", "unknown", "human")
        }
        result["gemini_partial"] = g.get("partial")
    if (relay := b.get("relay")) is not None:
        result["dot_log"] = {
            k: relay.get(k)
            for k in ("requests", "completed", "open", "week", "partial")
        }
    n = min(6, len(top))
    p = min(6, len(prs))
    while True:
        result.update(
            top_consumers=top[:n],
            recent_merged_prs=[
                {k: r[k] for k in ("repo", "number", "merged")} for r in prs[:p]
            ],
            omitted=dict(consumers=len(top) - n, prs=len(prs) - p),
        )
        raw = json.dumps(
            result, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).encode()
        if len(raw) <= 2048:
            return raw
        if not n + p:
            return raw if len(raw) <= 4096 else None
        if n >= p:
            n -= 1
        else:
            p -= 1
