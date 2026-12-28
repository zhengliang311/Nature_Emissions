#!/usr/bin/env python3
"""Stage 7 — General-Purpose Shardable, Resume-Safe Parallel SUMO Panel Runner."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

for _env_k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_env_k, "1")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage7_controllers as s7


def parse_seeds(spec: str) -> list[int]:
    out: list[int] = []
    for tok in spec.split(","):
        tok = tok.strip()
        if not tok:
            continue
        if "-" in tok and not tok.startswith("-"):
            a, b = tok.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(tok))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--sumo-bin", required=True)
    ap.add_argument("--corridor-root", default="04_simulation_assets/sumo/berlin_mitte_corridors_100pct")
    ap.add_argument("--corridors", required=True, help="Comma-separated corridor IDs")
    ap.add_argument("--strategies", required=True, help="Comma-separated strategy names")
    ap.add_argument("--seeds", default="1001-1005", help="e.g. 1001,1002,1003 or 1001-1020")
    ap.add_argument("--scales", default="1.0")
    ap.add_argument("--penetrations", default="1.0")
    ap.add_argument("--fleet-profiles", default="berlin_2022_official")
    ap.add_argument("--compliances", default="1.0")
    ap.add_argument("--react-lag-s", type=float, default=0.0)
    ap.add_argument("--speed-noise-sd", type=float, default=0.0)
    ap.add_argument("--score-movestar", action="store_true")
    ap.add_argument("--track-grid-kw", action="store_true", default=True)
    ap.add_argument("--no-cleanup-xml", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--shard-index", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=1)
    ap.add_argument("--output-dir", required=True, help="Relative to repo-root or absolute")
    ap.add_argument("--tag", default="stage7_panel")
    ap.add_argument("--mpc-steps", type=int, default=12)
    ap.add_argument("--mpc-dt", type=float, default=1.0)
    ap.add_argument("--mpc-stride-s", type=float, default=2.0)
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    os.environ["NATURE_EMISSIONS_REPO"] = str(repo)
    os.environ["SUMO_BIN"] = str(args.sumo_bin)
    croot = Path(args.corridor_root)
    if not croot.is_absolute():
        croot = (repo / croot).resolve()

    out_root = Path(args.output_dir)
    if not out_root.is_absolute():
        out_root = (repo / out_root).resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    cids = [x.strip() for x in args.corridors.split(",") if x.strip()]
    strats = [x.strip() for x in args.strategies.split(",") if x.strip()]
    seeds = parse_seeds(args.seeds)
    scales = [float(x.strip()) for x in args.scales.split(",") if x.strip()]
    pens = [float(x.strip()) for x in args.penetrations.split(",") if x.strip()]
    fleets = [x.strip() for x in args.fleet_profiles.split(",") if x.strip()]
    comps = [float(x.strip()) for x in args.compliances.split(",") if x.strip()]

    # Verify frozen Stage 1.2 integrity up front
    s7.load_frozen_stage1_2(repo)

    all_jobs: list[dict] = []
    seen_dirs: set[str] = set()
    for cid in cids:
        mp = croot / cid / "corridor_manifest.json"
        mdata = json.loads(mp.read_text(encoding="utf-8"))
        cman = mdata.get("extraction", mdata)
        for fl in fleets:
            for sc in scales:
                sc_tag = f"sc{int(round(sc * 100)):03d}"
                for p in pens:
                    for cp in comps:
                        for st in strats:
                            peff = 1.0 if st == "no_eco" else p
                            ceff = 1.0 if st == "no_eco" else cp
                            for sd in seeds:
                                rdir = str(
                                    out_root
                                    / cid
                                    / fl
                                    / sc_tag
                                    / f"p{int(round(peff*100)):03d}_c{int(round(ceff*100)):03d}"
                                    / st
                                    / f"seed_{sd}"
                                )
                                if rdir in seen_dirs:
                                    continue
                                seen_dirs.add(rdir)
                                all_jobs.append({
                                    "repo_root": str(repo),
                                    "sumo_bin": str(args.sumo_bin),
                                    "corridor_id": cid,
                                    "sentinel": cid,
                                    "demand_scale": sc,
                                    "fleet_profile": fl,
                                    "strategy": st,
                                    "seed": sd,
                                    "penetration": peff,
                                    "compliance": ceff,
                                    "react_lag_s": 0.0 if st == "no_eco" else args.react_lag_s,
                                    "speed_noise_sd": 0.0 if st == "no_eco" else args.speed_noise_sd,
                                    "begin": 23400.0,
                                    "eval_begin": 25200.0,
                                    "end": 28800.0,
                                    "step_length": 0.5,
                                    "sumocfg": cman["sumocfg"],
                                    "controlled_edges": cman["controlled_edges"],
                                    "output_dir": rdir,
                                    "score_movestar": args.score_movestar,
                                    "track_grid_kw": args.track_grid_kw,
                                    "cleanup_xml": not args.no_cleanup_xml,
                                    "force": args.force,
                                    "mpc_steps": args.mpc_steps,
                                    "mpc_dt": args.mpc_dt,
                                    "mpc_stride_s": args.mpc_stride_s,
                                })

    my_jobs = [j for idx, j in enumerate(all_jobs) if idx % args.num_shards == args.shard_index]
    print(
        f"[{args.tag}] shard {args.shard_index}/{args.num_shards}: "
        f"{len(my_jobs)}/{len(all_jobs)} runs | workers={args.workers} | out={out_root}",
        flush=True,
    )

    t0 = time.monotonic()
    results = []
    n_cached = 0
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(s7.run_single_stage7, j): j for j in my_jobs}
        for i, fut in enumerate(as_completed(futs), 1):
            rec = fut.result()
            if rec["status"] == "cached":
                n_cached += 1
            r = rec["result"]
            results.append(r)
            pt = r["partition"]
            ms_str = ""
            if r.get("movestar_1hz"):
                ms_str = f" ms={r['movestar_1hz']['co2_kg']:.1f}kg"
            print(
                f"[{i:04d}/{len(my_jobs):04d}] {r['corridor_id']} {r['fleet_profile'][:10]} "
                f"sc={r['demand_scale']:.2f} p={r['penetration']:.2f} c={r['compliance']:.2f} "
                f"{r['strategy']:19s} s={r['seed']} ({rec['status'][:3]}) | "
                f"w={r['wall_s']:5.1f}s mic={pt['co2_micro_kg']:6.2f} wh={pt['co2_whole_kg']:7.2f} "
                f"we={r['waiting_end']:3d} col={r['collisions']} tp={r['teleports']} lk={r['leakage']}{ms_str}",
                flush=True,
            )

    summary = {
        "stage": "stage7_ns_hardcore_panel",
        "tag": args.tag,
        "shard_index": args.shard_index,
        "num_shards": args.num_shards,
        "total_jobs_all_shards": len(all_jobs),
        "n_runs": len(results),
        "n_cached": n_cached,
        "elapsed_s": round(time.monotonic() - t0, 2),
        "total_collisions": sum(r["collisions"] for r in results),
        "total_teleports": sum(r["teleports"] for r in results),
        "total_leakage": sum(r["leakage"] for r in results),
        "runs": results,
    }
    sname = (
        f"panel_summary_shard{args.shard_index:02d}_of_{args.num_shards:02d}.json"
        if args.num_shards > 1
        else "panel_summary.json"
    )
    sp = out_root / sname
    tmp = out_root / (sname + ".tmp")
    tmp.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    os.replace(tmp, sp)
    print(f"DONE [{args.tag}] wrote {sp} ({len(results)} runs, elapsed={summary['elapsed_s']}s, leak={summary['total_leakage']})", flush=True)


if __name__ == "__main__":
    main()
