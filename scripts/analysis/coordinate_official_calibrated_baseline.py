"""Run the published calibration continuation on GPU1 and archive it on 311linux."""

import argparse
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path, PurePosixPath

import paramiko

import coordinate_neutral_baseline as observer
from prepare_official_calibrated_inputs import FILES


ROOT = Path(__file__).resolve().parents[2]
NODE = PurePosixPath("/data/erzhu419/Nature_Emissions_confirmatory_20261004")
PYTHON = "/home/erzhu419/.conda/envs/offline-sumo/bin/python"
JAVA_NAME = "zulu21.52.203-ca-jdk21.0.12.1-linux_x64"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--record-dir", type=Path, required=True)
    parser.add_argument("--iterations", type=int, default=0)
    parser.add_argument("--seed", type=int, default=4711)
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    args.record_dir.mkdir(parents=True, exist_ok=True)
    observer.RECORD = args.record_dir
    client = paramiko.SSHClient()
    client.load_system_host_keys()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect("<REDACTED_INTERNAL_SSH_HOST>", port=22916, username="erzhu419",
                   password=os.environ["NATURE_NODE_PASSWORD"], timeout=30,
                   look_for_keys=False, allow_agent=False)
    client.get_transport().set_keepalive(30)
    sftp = client.open_sftp()
    node_inputs = NODE / "inputs/official_calibrated_1pct_013"
    node_output = NODE / "05_experiment_runs" / args.record_dir.name
    files = [(args.input_dir / name, node_inputs / name) for name in FILES]
    for rel in ("scripts/analysis/run_official_calibrated_baseline.py",
                "scripts/real_road_mapping/java/OfficialCalibratedBaselineScenario.java",
                "scripts/real_road_mapping/java/NeutralBaselineScenario.java",
                "scripts/real_road_mapping/java/OpenBerlinB123Scenario.java",
                "scripts/real_road_mapping/run_open_berlin_b123_primary_correction.py"):
        files.append((ROOT / rel, NODE / rel))
    directories = sorted({str(p.parent) for _, p in files} | {str(node_output)})
    preparation = "from pathlib import Path\n" + "\n".join(
        f"Path({d!r}).mkdir(parents=True, exist_ok=True)" for d in directories)
    _, out, err = client.exec_command(PYTHON + " -c " + shlex.quote(preparation), timeout=60)
    error = err.read().decode()
    if out.channel.recv_exit_status():
        raise RuntimeError(error)
    receipt = []
    for source, target in files:
        if source.name in FILES:
            try:
                reuse = sftp.stat(str(target)).st_size == source.stat().st_size
            except FileNotFoundError:
                reuse = False
        else:
            reuse = False
        if not reuse:
            sftp.put(str(source), str(target))
        receipt.append({"source": str(source), "target": str(target),
                        "bytes": sftp.stat(str(target)).st_size,
                        "action": "reused_same_size" if reuse else "transferred"})
        print(f"Prepared {source.name}: {receipt[-1]['action']}", flush=True)
    (args.record_dir / "node_input_transfer.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    bootstrap = f'''
import json,subprocess
from pathlib import Path
output=Path({str(node_output)!r})
if (output/'node_launch.json').exists():
    raise ValueError('The official baseline already has a launch; observe it instead')
command=[{PYTHON!r},{str(NODE / 'scripts/analysis/run_official_calibrated_baseline.py')!r},
 '--input-dir',{str(node_inputs)!r},'--output-dir',str(output),
 '--java-home',{str(NODE / 'runtime' / JAVA_NAME)!r},
 '--iterations',{str(args.iterations)!r},'--seed',{str(args.seed)!r},'--threads',{str(args.threads)!r}]
with (output/'runner.log').open('w') as log:
    process=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
launch={{'pid':process.pid,'command':command,'role':'Official calibrated endpoint neutral continuation'}}
(output/'node_launch.json').write_text(json.dumps(launch,indent=2))
print(json.dumps(launch),flush=True)
'''
    try:
        with sftp.open(str(node_output / "node_launch.json")) as handle:
            launch = handle.read().decode()
    except FileNotFoundError:
        _, out, err = client.exec_command(PYTHON + " -c " + shlex.quote(bootstrap), timeout=90)
        launch, error = out.read().decode(), err.read().decode()
        if out.channel.recv_exit_status():
            raise RuntimeError(error)
    (args.record_dir / "node_launch.json").write_text(launch, encoding="utf-8")
    print(launch, flush=True)
    live = args.record_dir / "live_diagnostics"
    live.mkdir(exist_ok=True)
    while True:
        for name in ("executed_car_activity.csv", "013.modestats.csv", "013.scorestats.csv"):
            try:
                sftp.get(str(node_output / "simulation" / name), str(live / name))
            except FileNotFoundError:
                pass
        try:
            sftp.get(str(node_output / "completion.json"), str(args.record_dir / "node_completion.json"))
            break
        except FileNotFoundError:
            time.sleep(60)
    observer.collect_tree(sftp, node_output, args.record_dir / "collected_run")
    sftp.close()
    client.close()
    result = json.loads((args.record_dir / "node_completion.json").read_text())
    if result["exit_code"] == 0 and args.iterations >= 200:
        subprocess.run([sys.executable, str(ROOT / "scripts/analysis/analyze_neutral_baseline_convergence.py"),
                        "--simulation-dir", str(args.record_dir / "collected_run/simulation"),
                        "--output-dir", str(args.record_dir / "analysis"), "--activity-scope", "road_car",
                        "--run-id", "013"], check=True)
    (args.record_dir / "collection_complete.json").write_text(json.dumps({
        "completion": result, "collected_to": str(args.record_dir / "collected_run")}, indent=2), encoding="utf-8")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
