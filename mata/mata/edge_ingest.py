"""MATA — Edge Ingest: olah data/edge_feed.jsonl (Jalur G/B) -> cache dashboard.

Sumber live data.inaproc.id diblokir WAF utk IP datacenter; data resmi masuk
lewat push browser user (edge_collect.py --push / spse_collect.py --push).
Ingest ini mengubah item feed terbaru jadi cache yang dibaca panel:
- URL berisi /dashboard-api/*  -> inaproc_cache.json (raw 4-endpoint)
- URL berisi spse.inaproc.id   -> spse_cache.json (packages)
Dipanggil otomatis oleh run.py loop tiap siklus; aman dijalankan manual.
"""
import json, os, time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED = os.path.join(BASE, "data", "edge_feed.jsonl")
INAPROC = os.path.join(BASE, "data", "inaproc_cache.json")
SPSE = os.path.join(BASE, "data", "spse_cache.json")

def _last_items(max_n=50):
    try:
        lines = open(FEED, encoding="utf-8").read().splitlines()
    except OSError:
        return []
    return [json.loads(l) for l in lines[-max_n:] if l.strip()]

def ingest():
    n = {"inaproc": 0, "spse": 0}
    for it in _last_items():
        url = (it.get("url") or "")
        body = it.get("body")
        if not isinstance(body, dict):
            continue
        if "dashboard-api" in url and "realisasi" in url or "rup" in url:
            try:
                c = json.load(open(INAPROC))
            except Exception:
                c = {"raw": {}}
            raw = c.setdefault("raw", {})
            key = url.split("/dashboard-api/")[-1].split("?")[0]
            raw[key] = body
            c["fetched_at"] = time.time()
            c["tahun"] = body.get("tahun", c.get("tahun", 2026))
            tmp = INAPROC + ".tmp"
            json.dump(c, open(tmp, "w"), ensure_ascii=False)
            os.replace(tmp, INAPROC)
            n["inaproc"] += 1
        elif "spse.inaproc.id" in url:
            rows = body if isinstance(body, list) else body.get("data") or body.get("packages") or []
            if isinstance(rows, dict) and rows.get("aaData"):
                rows = rows["aaData"]
            if not isinstance(rows, list) or not rows:
                continue
            data = {
                "slug": "acehtengahkab",
                "source": url,
                "fetched_at": time.time(),
                "scope": "edge push browser user (Jalur G)",
                "packages": rows,
                "tender": [p for p in rows if isinstance(p, dict) and p.get("jenis") == "tender"],
                "nontender": [p for p in rows if isinstance(p, dict) and p.get("jenis") != "tender"],
                "count": len(rows),
                "stale": False,
            }
            tmp = SPSE + ".tmp"
            json.dump(data, open(tmp, "w"), ensure_ascii=False)
            os.replace(tmp, SPSE)
            n["spse"] += 1
    return n

if __name__ == "__main__":
    print(json.dumps(ingest()))
