import collections, json, math, os, sqlite3, threading, time, sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import psutil, plistlib, subprocess

ROOT = Path(os.getenv("MONITOR_STATE", Path.home() / ".local/state/resource-monitor"))
DB = ROOT / "monitor.db"
ring = collections.deque(maxlen=600)
state = {}
requests = collections.deque(maxlen=10000)
duration = {10: 604800, 300: 7776000, 86400: 31536000}


def connect(path):
    db = sqlite3.connect(path, timeout=20)
    db.execute("pragma journal_mode=wal")
    db.executescript("""
    create table if not exists samples(step integer,t integer,data text,primary key(step,t));
    create table if not exists activity(t integer primary key,slots integer,agents integer);
    create table if not exists successes(stream text,t integer);
    create table if not exists coverage(t integer primary key,overlap integer,observed integer);
    create table if not exists views(t integer,ms real);
    """)
    return db


def core_types():
    try:
        tree = plistlib.loads(
            subprocess.check_output(
                ["ioreg", "-l", "-p", "IODeviceTree", "-r", "-n", "cpus", "-a"],
                timeout=3,
            )
        )
        nodes = tree[0]["IORegistryEntryChildren"]
        types = {x["logical-cpu-id"]: x["cluster-type"][:1].decode() for x in nodes}
        return [types[i] for i in range(len(types))]
    except (
        OSError,
        subprocess.SubprocessError,
        KeyError,
        ValueError,
        IndexError,
        TypeError,
    ):
        return []


def aggregate(rows):
    out = {}
    for key in dict.fromkeys(k for row in rows for k in row):
        if key in ("t", "seconds", "overlap", "observed", "pressure_seconds"):
            continue
        if key == "cores":
            samples = [r for r in rows if r.get("cores")]
            if samples and len({len(r["cores"]) for r in samples}) == 1:
                weights = [r.get("core_seconds", r.get("seconds", 1)) for r in samples]
                out["core_seconds"] = sum(weights)
                out["cores"] = [
                    round(sum(v * w for v, w in zip(core, weights)) / sum(weights), 1)
                    for core in zip(*(r["cores"] for r in samples))
                ]
            continue
        if key == "core_seconds":
            continue
        if key.endswith("_max"):
            continue
        values = [r[key] for r in rows if r.get(key) != None]
        out[key] = (
            round(
                sum(r[key] * r.get("seconds", 1) for r in rows if r.get(key) != None)
                / sum(r.get("seconds", 1) for r in rows if r.get(key) != None),
                3,
            )
            if values
            else None
        )
        out[key + "_max"] = max(
            [r.get(key + "_max", r.get(key)) for r in rows if r.get(key) != None],
            default=None,
        )
    out["seconds"] = sum(r.get("seconds", 1) for r in rows)
    out["pressure_seconds"] = sum(
        r.get("pressure_seconds", r.get("pressure") or 0) for r in rows
    )
    return out


def record(db, t, row):
    def save(step, at, data):
        db.execute(
            "insert or replace into samples values(?,?,?)", (step, at, json.dumps(data))
        )

    save(10, t, row)
    for step in (300, 86400):
        if t % step < 10:
            start = t - t % step - step
            rows = [
                json.loads(x)
                for (x,) in db.execute(
                    "select data from samples where step=? and t>=? and t<?",
                    (10 if step == 300 else 300, start, start + step),
                )
            ]
            if rows:
                save(step, start, aggregate(rows))
    if t % 3600 < 10:
        for step, ttl in duration.items():
            db.execute("delete from samples where step=? and t<?", (step, t - ttl))
        for table in ("successes", "coverage"):
            db.execute(f"delete from {table} where t<?", (t - 604800,))
        db.execute("delete from views where t<?", (t - 604800,))
        db.execute("delete from activity where t<?", (t - 604800,))
    db.commit()


def history(db, hours, now):
    step = (
        300
        if hours > 1
        and db.execute("select 1 from samples where step=300 limit 1").fetchone()
        else 10
    )
    rows = []
    for t, data in db.execute(
        "select t,data from samples where step=? and t>=? order by t",
        (step, now - hours * 3600),
    ):
        if rows and t - rows[-1]["t"] > step * 1.6:
            rows.append(dict(t=t - step, gap=True))
        rows.append(dict(t=t, **json.loads(data)))
    # Show the incomplete five-minute bucket immediately after collection.
    if step == 300:
        since = max(now - now % 300, now - hours * 3600)
        for t, data in db.execute(
            "select t,data from samples where step=10 and t>=? order by t", (since,)
        ):
            if rows and t - rows[-1]["t"] > (480 if rows[-1]["t"] < since else 16):
                rows.append(dict(t=t - 10, gap=True))
            rows.append(dict(t=t, **json.loads(data)))
    if len(rows) < 800:
        return rows
    size = math.ceil(len(rows) / 800)
    result = []
    for i in range(0, len(rows), size):
        block = rows[i : i + size]
        if any(r.get("gap") for r in block):
            result.append(dict(t=block[0]["t"], gap=True))
        else:
            result.append(dict(aggregate(block), t=block[0]["t"]))
    return result


def trial(db, now):
    samples, cpu, rss, seconds = db.execute(
        """select count(*),round(sum(json_extract(data,'$.used'))*100/sum(json_extract(data,'$.elapsed')),3),max(json_extract(data,'$.rss')),sum(json_extract(data,'$.elapsed')) from samples where step=10 and t>?""",
        (now - 86400,),
    ).fetchone()
    steady_cpu, steady_seconds = db.execute(
        """select round(100*sum(json_extract(data,'$.used'))/sum(json_extract(data,'$.elapsed')),3),sum(json_extract(data,'$.elapsed')) from samples where step=10 and t>? and json_extract(data,'$.initial')=0""",
        (now - 86400,),
    ).fetchone()
    ms = sorted(
        x for (x,) in db.execute("select ms from views where t>?", (now - 86400,))
    )
    return dict(
        samples=samples,
        steady_cpu=steady_cpu,
        steady_seconds=steady_seconds,
        cpu=cpu,
        rss=rss,
        seconds=seconds,
        views=len(ms),
        p95=ms[math.ceil(0.95 * len(ms)) - 1] if ms else None,
    )


def transfer(body, accepted):
    import gzip

    if len(body) > 4096 and "gzip" in (
        item.strip().lower() for item in accepted.split(",")
    ):
        return gzip.compress(body, compresslevel=1), "gzip"
    return body, None


def serve(host):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            start = time.monotonic()
            if self.path == "/":
                page = Path(__file__).with_name("index.html")
                body = (
                    page.read_bytes()
                    if page.exists()
                    else b'<a href="/summary.json">summary.json</a>'
                )
            elif self.path == "/summary.json" and (ROOT / "summary.json").exists():
                body = (ROOT / "summary.json").read_bytes()
            elif self.path == "/live":
                body = json.dumps(list(ring)[-60:]).encode()
            elif self.path == "/agents":
                from activity import read_activity

                card = read_activity((state.get("c") or {}).get("windows", {}))
                if card["at"] is None:
                    # Let the visible page retain its last successful observation time.
                    return self.send_error(503)
                body = json.dumps(card, ensure_ascii=False).encode()
            elif self.path == "/data":
                body = json.dumps(state, ensure_ascii=False).encode()
            elif self.path in ["/history/" + str(h) for h in (1, 6, 24, 168, 720)]:
                db = sqlite3.connect(DB)
                body = json.dumps(
                    history(db, int(self.path.split("/")[-1]), int(time.time()))
                ).encode()
                db.close()
            else:
                return self.send_error(404)
            body, encoding = transfer(body, self.headers.get("Accept-Encoding", ""))
            self.send_response(200)
            self.send_header("Vary", "Accept-Encoding")
            if encoding:
                self.send_header("Content-Encoding", encoding)
            self.send_header(
                "Content-Type",
                ("text/html" if self.path == "/" else "application/json")
                + "; charset=utf-8",
            )
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            requests.append(
                (int(time.time()), round((time.monotonic() - start) * 1000, 3))
            )

    while True:
        try:
            ThreadingHTTPServer(
                (host, int(os.getenv("MONITOR_PORT", "8792"))), Handler
            ).serve_forever()
        except OSError:
            print("bind failed", file=sys.stderr, flush=True)
            time.sleep(30)


def worker(key, interval, fn):
    while True:
        start = time.monotonic()
        try:
            state[key] = fn()
            state[key + "_at"] = int(time.time())
        except Exception as e:
            print(key, type(e).__name__, file=sys.stderr, flush=True)
            state[key] = None
        time.sleep(max(1, interval - time.monotonic() + start))


def run():
    import sensors, summary, usage, activity, delivery

    os.umask(0o077)
    ROOT.mkdir(parents=True, exist_ok=True)
    db = connect(DB)
    jobs = [
        ("d", 600, delivery.collect),
        ("b", 60, activity.collect),
        ("sensor", 10, sensors.slow),
        ("c", 300, usage.collect),
    ]
    for args in jobs:
        threading.Thread(target=worker, args=args, daemon=True).start()
    addresses = ["127.0.0.1"]
    if ip := os.getenv("MONITOR_ADDRESS"):
        import ipaddress

        if ipaddress.ip_address(ip).is_unspecified:
            raise ValueError("explicit address required")
        addresses.append(ip)
    for ip in addresses:
        threading.Thread(target=serve, args=(ip,), daemon=True).start()
    last = time.monotonic()
    cpu = sum(os.times()[:4])
    initial = True
    tick = 0
    peak = 0
    seen = {}
    state["core_types"] = core_types()
    state["memory_gib"] = psutil.virtual_memory().total / 2**30
    psutil.cpu_percent(percpu=True)
    psutil.cpu_percent()
    while True:
        start = time.monotonic()
        t = int(time.time())
        load = psutil.cpu_percent()
        if not ring or t - ring[-1]["t"] > 2:
            load = None
        b = state.get("b") or {}
        valid = b.get("agents") != None and 0 <= t - state.get("b_at", 0) < 60
        pressure = sensors.pressure()
        slow = state.get("sensor") if t - state.get("sensor_at", 0) < 15 else None
        memory = psutil.virtual_memory()
        ring.append(
            dict(
                t=t,
                cpu=load,
                pressure=pressure,
                observed=int(valid and pressure != None),
                overlap=int(bool(valid and pressure and len(b["agents"]) >= 2)),
                memory=memory.percent,
                free=round(memory.available / 2**30, 2),
                swap=round(psutil.swap_memory().used / 2**30, 3),
                **(slow or dict(gpu=None, cpu_temp=None, temp=None, watts=None)),
            )
        )
        peak = max(peak, psutil.Process().memory_info().rss)
        if t // 10 != tick:
            tick = t // 10
            used = sum(os.times()[:4])
            block = [r for r in ring if 0 <= t - r["t"] < 10]
            row = aggregate(block)
            cores = psutil.cpu_percent(percpu=True)
            if len(block) >= 9 and all(r["cpu"] is not None for r in block):
                row["cores"] = cores
            db.execute(
                "insert or replace into coverage values(?,?,?)",
                (
                    t,
                    sum(r["overlap"] for r in block),
                    sum(r["observed"] for r in block),
                ),
            )
            for k in "abcd":
                at = t if k == "a" else state.get(k + "_at")
                if at and seen.get(k) != at:
                    db.execute("insert into successes values(?,?)", (k, at))
                    seen[k] = at
            row.update(
                initial=int(initial),
                used=used - cpu,
                elapsed=start - last,
                collector=round(100 * (used - cpu) / max(0.01, start - last), 3),
                rss=round(peak / 2**20, 2),
            )
            initial = not all(state.get(k + "_at") for k in "bcd")
            last, cpu = start, used
            peak = 0
            while requests:
                db.execute("insert into views values(?,?)", requests.popleft())
            record(db, t, row)
            if tick % 6 == 0 or "trial" not in state:
                b = state.get("b") or {}
                db.execute(
                    "insert or replace into activity values(?,?,?)",
                    (
                        t,
                        None,  # Slot history comes from queue events.
                        len(b["agents"]) if b.get("agents") != None else None,
                    ),
                )
                db.commit()
                state["trial"] = trial(db, t)
                tmp = ROOT / "summary.tmp"
                raw = summary.encode(state, row, t, db)
                if raw:
                    tmp.write_bytes(raw)
                    tmp.replace(ROOT / "summary.json")
        time.sleep(max(0, 1 - time.monotonic() + start))


if __name__ == "__main__":
    run()
