#!/usr/bin/env python3
"""Stage V7-0: Open-Access Empirical Dataset Discovery & Direct Download Verifier.
Zero emails, zero registration gates: verifies live direct-download URLs for
(1) UTD19 / multi-city urban loop-detector datasets (Figshare / Zenodo / Open Data),
(2) Real urban signalized-intersection vehicle trajectories (SinD, NGSIM, pNEUMA, CitySim/InD).
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request


def fetch_json(url: str, data: bytes | None = None, headers: dict[str, str] | None = None):
    hdrs = {"User-Agent": "Mozilla/5.0"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    print("=== 1. FIGSHARE SEARCH: UTD19 & Urban Traffic ===")
    for term in ["UTD19", "detectors_public.csv", "Lankershim trajectory"]:
        print(f"\n[Figshare query: {term}]")
        try:
            res = fetch_json(
                "https://api.figshare.com/v2/articles/search",
                data=json.dumps({"search_for": term, "page_size": 6}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            for a in res:
                aid = a["id"]
                det = fetch_json(f"https://api.figshare.com/v2/articles/{aid}")
                files = [(f["name"], round(f["size"] / 1e6, 2), f["download_url"]) for f in det.get("files", [])[:5]]
                print(f"  ID={aid} | {a['title'][:85]}")
                for fn, mb, u in files:
                    print(f"    -> {fn} ({mb} MB) {u}")
        except Exception as exc:
            print("  ERR:", exc)

    print("\n=== 2. ZENODO SEARCH: UTD19, Signalized Trajectories, Multi-City Loop Detectors ===")
    for q in [
        "UTD19",
        "Lankershim Peachtree NGSIM",
        "signalized intersection trajectory csv",
        "urban traffic detectors loop flow occupancy",
        "Monaco SUMO scenario MoST",
    ]:
        print(f"\n[Zenodo query: {q}]")
        try:
            url = "https://zenodo.org/api/records?" + urllib.parse.urlencode({"q": q, "size": 5})
            res = fetch_json(url)
            for h in res.get("hits", {}).get("hits", []):
                title = h.get("metadata", {}).get("title", "")[:85]
                fs = [(f["key"], round(f["size"] / 1e6, 2), f["links"]["self"]) for f in h.get("files", [])[:4]]
                print(f"  ID={h['id']} | {title}")
                for fn, mb, u in fs:
                    print(f"    -> {fn} ({mb} MB) {u}")
        except Exception as exc:
            print("  ERR:", exc)

    print("\n=== 3. DIRECT MUNICIPAL OPEN-DATA LOOP DETECTORS (Zurich, Paris, London, Madrid) ===")
    direct_checks = [
        ("Zurich MIV detectors", "https://data.stadt-zuerich.ch/api/3/action/package_show?id=sid_dav_verkehrszaehlung_miv_od2031"),
        ("Paris comptages routiers", "https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/comptages-routiers-permanents/records?limit=2"),
        ("SinD GitHub Data dir", "https://api.github.com/repos/SOTIF-AVLab/SinD/contents/Data"),
        ("TrafficGCN 40 cities", "https://api.github.com/repos/TrafficGCN/40_cities_osmnx_adjacency_matrices_for_graph_convolutional_networks/contents"),
    ]
    for name, url in direct_checks:
        try:
            d = fetch_json(url)
            if isinstance(d, dict) and "result" in d:
                res_list = [(r.get("name"), r.get("format"), r.get("url")) for r in d["result"].get("resources", [])[:4]]
                print(f"  OK {name}: {res_list}")
            elif isinstance(d, dict) and "results" in d:
                print(f"  OK {name}: total_count={d.get('total_count')}, sample keys={list(d['results'][0].keys())[:10] if d['results'] else []}")
            elif isinstance(d, list):
                print(f"  OK {name}: {[x.get('name') for x in d[:10]]}")
            else:
                print(f"  OK {name}: keys={list(d.keys())[:8]}")
        except Exception as exc:
            print(f"  FAIL {name}: {exc}")


if __name__ == "__main__":
    main()
