#!/usr/bin/env python3
"""Find newly announced CVEs worth a blog post.

  cve_watch.py --pick          print the best unposted candidate as JSON, or NONE
  cve_watch.py --mark CVE-ID   remember a CVE as handled (posted or skipped)
  cve_watch.py --list          show every current candidate with its score

A CVE qualifies when it was just added to CISA's Known Exploited
Vulnerabilities catalog, or NVD rates it critical (CVSS >= 9.0) and it hits
software a lot of people run. Everything else is noise for a personal blog.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
# Kept in the repo so cloud runs (fresh checkout each time) remember it.
STATE = Path(__file__).resolve().parent / "cve_state.json"
KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
NVD_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"
UA = {"User-Agent": "majdrezik.com-blog-cve-watch"}

LOOKBACK_HOURS = 36
MAX_CVE_POSTS_PER_DAY = 2

# Software with a big enough install base that a critical bug is news.
WATCHLIST = [
    "microsoft", "windows", "exchange server", "sharepoint", "azure", "intune", "outlook",
    "google", "chrome", "android", "apple", "ios", "macos", "safari", "webkit",
    "linux kernel", "openssh", "openssl", "glibc", "sudo", "systemd", "curl", "xz",
    "kubernetes", "docker", "containerd", "runc", "helm", "istio", "envoy", "argo",
    "jenkins", "gitlab", "github", "teamcity", "bitbucket", "jira", "confluence", "atlassian",
    "aws ", "amazon web services", "gcp", "google cloud", "oracle", "vmware", "esxi", "vcenter", "citrix",
    "netscaler", "fortinet", "fortigate", "fortios", "fortimanager", "fortianalyzer",
    "palo alto", "pan-os", "cisco", "juniper", "ivanti", "f5", "big-ip", "sonicwall",
    "checkpoint", "check point", "zyxel", "apache", "tomcat", "struts", "log4j", "kafka",
    "nginx", "redis", "postgres", "mysql", "mongodb", "elasticsearch", "grafana",
    "terraform", "hashicorp vault", "hashicorp", "nodejs", "node.js", "npm", "cpython",
    "pypi", "php-fpm", "wordpress core", "drupal", "spring framework", "spring boot", "ruby on rails",
    "django", "next.js", "react server components", "openai", "anthropic", "langchain", "ollama", "hugging face", "mlflow",
    "nvidia", "cuda", "veeam", "sap netweaver", "salesforce", "okta", "cloudflare", "zoom workplace",
    "firefox", "mozilla", "samba", "isc bind", "exim", "postfix", "moveit", "solarwinds",
]


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"handled": [], "posts": {}}


def save_state(state: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2))


def posted_in_repo() -> set[str]:
    ids = set()
    for meta in (ROOT / "assets/blogs").glob("*/meta.json"):
        cve = json.loads(meta.read_text()).get("cve")
        if cve:
            ids.add(cve.upper())
    return ids


NOISE = re.compile(r"plugin for wordpress|theme for wordpress|wordpress plugin|router|camera|\bnvr\b|\bdvr\b", re.I)


def on_watchlist(text: str) -> bool:
    # Only the subject of the description names the product; later words are
    # usually incidental (a WordPress plugin "running on Apache and PHP").
    low = " ".join(text.lower().split()[:14])
    if NOISE.search(low):
        return False
    return any(re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", low) for w in WATCHLIST)


def kev_candidates(since: dt.date) -> list[dict]:
    data = requests.get(KEV_URL, headers=UA, timeout=30).json()
    out = []
    for v in data["vulnerabilities"]:
        if dt.date.fromisoformat(v["dateAdded"]) < since:
            continue
        text = f"{v['vendorProject']} {v['product']}"
        out.append({
            "cve": v["cveID"],
            "source": "CISA KEV",
            "title": v.get("vulnerabilityName", ""),
            "vendor": v["vendorProject"],
            "product": v["product"],
            "summary": v.get("shortDescription", ""),
            "ransomware": v.get("knownRansomwareCampaignUse", "Unknown"),
            "date": v["dateAdded"],
            "exploited": True,
            "popular": on_watchlist(text),
            "cvss": None,
            "refs": [f"https://nvd.nist.gov/vuln/detail/{v['cveID']}",
                     "https://www.cisa.gov/known-exploited-vulnerabilities-catalog"],
        })
    return out


def nvd_candidates(start: dt.datetime, end: dt.datetime) -> list[dict]:
    fmt = "%Y-%m-%dT%H:%M:%S.000Z"
    resp = requests.get(NVD_URL, headers=UA, timeout=60, params={
        "pubStartDate": start.strftime(fmt), "pubEndDate": end.strftime(fmt), "cvssV3Severity": "CRITICAL"})
    resp.raise_for_status()
    out = []
    for item in resp.json().get("vulnerabilities", []):
        c = item["cve"]
        desc = next((d["value"] for d in c["descriptions"] if d["lang"] == "en"), "")
        score = None
        for key in ("cvssMetricV31", "cvssMetricV40", "cvssMetricV30"):
            for m in c.get("metrics", {}).get(key, []):
                score = max(score or 0, m["cvssData"]["baseScore"])
        if not on_watchlist(desc):
            continue
        out.append({
            "cve": c["id"],
            "source": "NVD",
            "title": desc.split(". ")[0][:140],
            "vendor": "",
            "product": "",
            "summary": desc,
            "ransomware": "Unknown",
            "date": c["published"][:10],
            "exploited": False,
            "popular": True,
            "cvss": score,
            "refs": [f"https://nvd.nist.gov/vuln/detail/{c['id']}"]
                    + [r["url"] for r in c.get("references", [])[:4]],
        })
    return out


def score(c: dict) -> float:
    s = 0.0
    s += 50 if c["exploited"] else 0
    s += 30 if c["popular"] else 0
    s += (c["cvss"] or 8.0) * 2
    s += 10 if c["ransomware"] == "Known" else 0
    return s


def candidates() -> list[dict]:
    now = dt.datetime.now(dt.timezone.utc)
    since = now - dt.timedelta(hours=LOOKBACK_HOURS)
    found: dict[str, dict] = {}
    errors = []
    for fetch in (lambda: kev_candidates(since.date()), lambda: nvd_candidates(since, now)):
        try:
            for c in fetch():
                prev = found.get(c["cve"])
                if prev:  # same CVE in both feeds: keep KEV facts, add the NVD score
                    prev["cvss"] = prev["cvss"] or c["cvss"]
                    prev["refs"] = list(dict.fromkeys(prev["refs"] + c["refs"]))
                    prev["summary"] = prev["summary"] or c["summary"]
                else:
                    found[c["cve"]] = c
        except Exception as exc:  # one feed down should not block the other
            errors.append(str(exc))
    if errors and not found:
        raise SystemExit("feeds failed: " + "; ".join(errors))
    for c in found.values():
        c["score"] = score(c)
    # Old KEV additions of obscure products are not worth a post on their own.
    keep = [c for c in found.values() if c["popular"] or (c["exploited"] and (c["cvss"] or 0) >= 9)]
    return sorted(keep, key=lambda c: (c["score"], c["date"]), reverse=True)


def main(argv: list[str]) -> int:
    state = load_state()
    if argv[:1] == ["--mark"] and len(argv) == 2:
        cve = argv[1].upper()
        if cve not in state["handled"]:
            state["handled"].append(cve)
        today = dt.date.today().isoformat()
        if "--skipped" not in argv:
            state["posts"][today] = state["posts"].get(today, 0) + 1
        state["handled"] = state["handled"][-2000:]
        save_state(state)
        print(f"marked {cve}")
        return 0

    done = set(state["handled"]) | posted_in_repo()
    fresh = [c for c in candidates() if c["cve"].upper() not in done]
    if argv[:1] == ["--list"]:
        for c in fresh:
            print(f"{c['score']:5.1f} {c['cve']:18} {c['source']:8} cvss={c['cvss']} {c['vendor']} {c['product']} {c['title'][:70]}")
        return 0
    if argv[:1] == ["--pick"]:
        today = dt.date.today().isoformat()
        if state["posts"].get(today, 0) >= MAX_CVE_POSTS_PER_DAY or not fresh:
            print("NONE")
            return 0
        print(json.dumps(fresh[0], indent=2))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
