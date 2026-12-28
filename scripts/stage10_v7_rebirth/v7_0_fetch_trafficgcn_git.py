#!/usr/bin/env python3
"""Fetch & parse TrafficGCN 40-city OSMnx/UTD19 street-network topologies on 311linux
using pure-Python GitHub Tree API + raw.githubusercontent.com (zero git binary needed!)
and update V7_0_MULTICITY_EMPIRICAL_GROUNDING.json cleanly."""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

EMP_DIR = Path("/home/zhengliang/Nature_Emissions_Central/open_empirical_data")
OUT_DIR = EMP_DIR / "TrafficGCN_40cities_raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_JSON = EMP_DIR / "V7_0_MULTICITY_EMPIRICAL_GROUNDING.json"
REPO = "TrafficGCN/40_cities_osmnx_adjacency_matrices_for_graph_convolutional_networks"


def _get_json(url: str) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "NatureSustainabilityResearch/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    tree_data = None
    branch = "master"
    for br in ("master", "main"):
        try:
            tree_data = _get_json(f"https://api.github.com/repos/{REPO}/git/trees/{br}?recursive=1")
            branch = br
            break
        except Exception as exc:
            print(f"Branch {br} failed: {exc}", flush=True)
    if not tree_data:
        raise RuntimeError("Failed to fetch TrafficGCN tree from GitHub API")

    blobs = [x for x in tree_data.get("tree", []) if x.get("type") == "blob"]
    print(f"Found {len(blobs)} blobs on branch {branch}", flush=True)
    cities: dict[str, dict[str, Any]] = {}
    for b in blobs:
        p = str(b.get("path", ""))
        sz = int(b.get("size", 0))
        low = p.lower()
        if any(k in low for k in ("readme", "license", ".gitignore", ".png", ".jpg", ".pdf", ".ipynb")):
            continue
        if not (low.endswith(".csv") or low.endswith(".npy") or low.endswith(".npz") or low.endswith(".txt") or low.endswith(".json")):
            continue
        parts = p.split("/")
        cname = parts[0] if len(parts) > 1 else Path(p).stem
        if cname.lower() in ("data", "datasets", "cities", "adj", "adjacency", "matrices", "graphs") and len(parts) > 2:
            cname = parts[1]
        elif cname.lower() in ("data", "datasets", "cities", "adj", "adjacency", "matrices", "graphs"):
            cname = Path(p).stem
        rec = cities.setdefault(cname, {"files": [], "total_bytes": 0, "n_nodes": 0, "n_edges": 0, "mean_degree": 0.0})
        rec["files"].append(p)
        rec["total_bytes"] += sz

        # Download compact CSV/JSON adjacency/link files (<= 3 MB each) to compute exact graph topology
        if low.endswith(".csv") and sz <= 3_000_000 and rec["n_nodes"] == 0:
            local_f = OUT_DIR / p
            local_f.parent.mkdir(parents=True, exist_ok=True)
            if not local_f.exists() or local_f.stat().st_size == 0:
                raw_url = f"https://raw.githubusercontent.com/{REPO}/{branch}/" + urllib.parse.quote(p)
                try:
                    req = urllib.request.Request(raw_url, headers={"User-Agent": "NatureSustainabilityResearch/1.0"})
                    with urllib.request.urlopen(req, timeout=30) as resp:
                        local_f.write_bytes(resp.read())
                except Exception:
                    continue
            try:
                lines = [ln.strip() for ln in local_f.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
                if len(lines) >= 5:
                    first = lines[0].split(",")
                    n_cols = len(first)
                    if abs(len(lines) - n_cols) <= 2 and n_cols >= 5:
                        sr = 1 if not first[0].replace(".", "", 1).replace("-", "", 1).isdigit() else 0
                        sc = 1 if len(lines[sr].split(",")) > (len(lines) - sr) else 0
                        n = len(lines) - sr
                        deg_sum = 0
                        for ln in lines[sr:]:
                            vals = ln.split(",")[sc : sc + n]
                            deg_sum += sum(1 for v in vals if v not in ("0", "0.0", "", "0.00"))
                        rec["n_nodes"] = n
                        rec["n_edges"] = deg_sum
                        rec["mean_degree"] = round(deg_sum / max(n, 1), 3)
                    else:
                        rec["n_edges"] = max(0, len(lines) - 1)
            except Exception:
                pass

    summary = {
        "status": "ok" if len(cities) >= 10 else "partial",
        "source": f"https://github.com/{REPO}",
        "branch": branch,
        "n_cities": len(cities),
        "city_names": sorted(cities.keys()),
        "cities": {k: {kk: vv for kk, vv in v.items() if kk != "files"} for k, v in sorted(cities.items())},
    }
    data = json.loads(OUT_JSON.read_text(encoding="utf-8")) if OUT_JSON.exists() else {"schema": "v7_0_multicity_empirical_grounding_v1"}
    data["trafficgcn_40cities"] = summary
    OUT_JSON.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"UPDATED {OUT_JSON}: TrafficGCN n_cities={len(cities)}", flush=True)


if __name__ == "__main__":
    main()