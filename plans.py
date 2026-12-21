"""Read plan labels only. Never retain the CLI response."""

import json, os, re, subprocess
import jobcpu
from datetime import date
from pathlib import Path
import yaml


def label(value):
    return (
        value.lower()
        if isinstance(value, str) and re.fullmatch("[A-Za-z0-9 _.-]{1,40}", value)
        else None
    )


def detect(vendor, folder):
    try:
        if vendor == "codex":
            recent = sorted(
                folder.glob("*/*/*/*.jsonl"),
                key=lambda f: f.stat().st_mtime,
                reverse=True,
            )
            for path in recent[:5]:
                with path.open("rb") as f:
                    f.seek(max(0, path.stat().st_size - 2**20))
                    for line in reversed(f.readlines()):
                        if (
                            b'"token_count"' not in line[:200]
                            or b'"plan_type"' not in line
                        ):
                            continue
                        try:
                            d = json.loads(line)
                        except ValueError:
                            continue
                        if (
                            d.get("type") == "event_msg"
                            and d["payload"].get("type") == "token_count"
                        ):
                            plan = label(
                                (d["payload"].get("rate_limits") or {}).get("plan_type")
                            )
                            if plan:
                                return plan
            return None
        cmd = (
            ["claude", "auth", "status", "--json"]
            if vendor == "claude"
            else ["agy", "usage", "--json"]
        )
        data = json.loads(
            jobcpu.check_output(cmd, stderr=subprocess.DEVNULL, timeout=10)
        )
        if vendor == "claude":
            return label(data.get("subscriptionType"))
        info = data.get("command", {}).get("data", {})
        return label(info.get("plan_name") or info.get("subscription_tier"))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        return None


def prices(vendor, plan):
    if not plan or not os.getenv("MONITOR_PROJECT"):
        return []
    provider = {"codex": "openai", "claude": "anthropic", "antigravity": "google"}[
        vendor
    ]
    source = (
        Path(os.environ["MONITOR_PROJECT"])
        / "content/knowledge/shared/model-intel/providers"
        / f"{provider}.yaml"
    )
    try:
        records = yaml.safe_load(source.read_text())["plans"]
        key = plan.lower().replace(" ", "-").removeprefix("google-")
        return [
            r["price_usd_month"]
            for r in records
            if re.fullmatch(re.escape(key) + r"(-\d+)?", r["id"].split(".")[-1])
            and str(r["review_by"]) >= date.today().isoformat()
        ]
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError):
        return []


def resolve(vendor, plan, config, offers):
    fallback = config.get("monthly")
    unique = len(offers) == 1 and (vendor, plan) not in [
        ("codex", "pro"),
        ("claude", "max"),
    ]
    mismatch = bool(plan and config.get("plan") and plan != config["plan"]) or bool(
        offers and fallback and fallback not in offers
    )
    return plan, offers[0] if unique else fallback, mismatch


_labels = {}


def cached_label(provider, folder, now, read=detect):
    key = (provider, folder)
    if key not in _labels or not 0 <= now - _labels[key][0] < 3600:
        _labels[key] = (now, read(provider, folder))
    return _labels[key][1]
