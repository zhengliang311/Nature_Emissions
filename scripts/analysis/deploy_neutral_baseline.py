"""Transfer one neutral-baseline job from 311linux to a compute node."""

import argparse
import json
import os
import shlex
from pathlib import Path

import paramiko


ROOT = Path(__file__).resolve().parents[2]
CENTRAL = ROOT.parents[1]
ARCHIVE = CENTRAL / "raw_archive/local/05_experiment_runs"
JAVA_NAME = "zulu21.52.203-ca-jdk21.0.12.1-linux_x64"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--user", required=True)
    parser.add_argument("--node-root", required=True)
    parser.add_argument("--python", required=True)
    parser.add_argument("--record-dir", type=Path, required=True)
    args = parser.parse_args()
    args.record_dir.mkdir(parents=True, exist_ok=True)
    client = paramiko.SSHClient()
    client.load_system_host_keys()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(args.host, port=args.port, username=args.user,
                   password=os.environ["NATURE_NODE_PASSWORD"], timeout=30,
                   look_for_keys=False, allow_agent=False)
    sftp = client.open_sftp()
    node = Path(args.node_root)
    bootstrap = f"from pathlib import Path; Path({str(node)!r}).mkdir(parents=True, exist_ok=True)"
    _, stdout, stderr = client.exec_command(args.python + " -c " + shlex.quote(bootstrap))
    error = stderr.read().decode()
    if stdout.channel.recv_exit_status():
        raise RuntimeError(error)

    files = []
    for relative in ("scripts/analysis/run_neutral_baseline_convergence.py",
                     "scripts/real_road_mapping/run_open_berlin_b123_primary_correction.py",
                     "scripts/real_road_mapping/java/OpenBerlinB123Scenario.java",
                     "scripts/real_road_mapping/java/NeutralBaselineScenario.java",
                     "04_simulation_assets/matsim/open_berlin/repo/matsim-berlin-6.4-v6.0-350-g04d23cd.jar"):
        files.append((ROOT / relative, node / relative))
    source = ARCHIVE / "phase2_matsim_open_berlin_smoke/open_berlin_v6p4_1pct_0it"
    for name in ("network", "plans", "facilities", "counts", "transitSchedule", "transitVehicles"):
        filename = f"berlin-v6.4.output_{name}.xml.gz"
        files.append((source / filename, node / "inputs" / filename))
    files.append((ROOT / "04_simulation_assets/matsim/open_berlin/repo/input/v6.4/berlin-v6.4-vehicleTypes.xml",
                  node / "inputs/berlin-v6.4-vehicleTypes.xml"))
    files.append((ARCHIVE / "phase3_real_road_b123_primary_correction_v1/B3_20it_uncorrected_baseline/berlin-v6.4.output_config.xml",
                  node / "inputs/neutral_source_config_full.xml"))
    files.append((CENTRAL / "runtime" / (JAVA_NAME + ".tar.gz"), node / "runtime" / (JAVA_NAME + ".tar.gz")))
    directories = sorted({str(p.parent) for _, p in files})
    preparation = "from pathlib import Path\n" + "\n".join(f"Path({d!r}).mkdir(parents=True, exist_ok=True)" for d in directories)
    _, stdout, stderr = client.exec_command(args.python + " -c " + shlex.quote(preparation))
    error = stderr.read().decode()
    if stdout.channel.recv_exit_status():
        raise RuntimeError(error)
    receipt = []
    for source, destination in files:
        print(f"Transferring {source.name}: {source.stat().st_size} bytes", flush=True)
        sftp.put(str(source), str(destination))
        receipt.append({"source": str(source), "destination": str(destination),
                        "bytes": sftp.stat(str(destination)).st_size})
    (args.record_dir / "node_input_transfer.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    sftp.close()
    client.close()
    print("Input transfer complete; job not started.", flush=True)


if __name__ == "__main__":
    main()
