"""Start the prepared GPU1 baseline and collect only this new run to 311linux."""

import argparse
import json
import os
import shlex
import stat
import subprocess
import time
from pathlib import Path, PurePosixPath

import paramiko


ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / "05_experiment_runs/phase7_neutral_baseline_convergence_20261004"
NODE = PurePosixPath("/data/erzhu419/Nature_Emissions_confirmatory_20261004")
PYTHON = "/home/erzhu419/.conda/envs/offline-sumo/bin/python"
JAVA_NAME = "zulu21.52.203-ca-jdk21.0.12.1-linux_x64"


def collect_tree(sftp, source, destination):
    destination.mkdir(parents=True, exist_ok=True)
    for entry in sftp.listdir_attr(str(source)):
        remote, local = source / entry.filename, destination / entry.filename
        if stat.S_ISDIR(entry.st_mode):
            collect_tree(sftp, remote, local)
        else:
            sftp.get(str(remote), str(local))
            print(f"Collected {local.relative_to(RECORD)} ({entry.st_size} bytes)", flush=True)


def main():
    global RECORD
    parser = argparse.ArgumentParser()
    parser.add_argument("--record-dir", type=Path, default=RECORD)
    parser.add_argument("--seed", type=int, default=1001)
    args = parser.parse_args()
    RECORD = args.record_dir
    transfer_pid = json.loads((RECORD / "transfer_process.json").read_text())["pid"]
    while not (RECORD / "node_input_transfer.json").exists():
        if not Path(f"/proc/{transfer_pid}").exists():
            raise RuntimeError("Input transfer ended without a receipt; inspect transfer.log")
        time.sleep(30)
    client = paramiko.SSHClient()
    client.load_system_host_keys()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect("<REDACTED_INTERNAL_SSH_HOST>", port=22916, username="erzhu419",
                   password=os.environ["NATURE_NODE_PASSWORD"], timeout=30,
                   look_for_keys=False, allow_agent=False)
    client.get_transport().set_keepalive(30)
    sftp = client.open_sftp()
    node_output = NODE / f"05_experiment_runs/neutral_B3_100it_seed{args.seed}_full_config"
    bootstrap = f'''
import json, subprocess
from pathlib import Path
node = Path({str(NODE)!r})
runtime = node / "runtime"
java = runtime / {JAVA_NAME!r}
if not java.exists():
    subprocess.run(["tar", "-xzf", str(runtime / {JAVA_NAME + '.tar.gz'!r}), "-C", str(runtime)], check=True)
output = Path({str(node_output)!r})
output.mkdir(parents=True, exist_ok=True)
if (output / "node_launch.json").exists():
    raise RuntimeError("This baseline has already been launched; observe it instead of resubmitting")
version = subprocess.run([str(java / "bin/java"), "-version"], capture_output=True, text=True)
(output / "java_version.log").write_text(version.stdout + version.stderr)
version.check_returncode()
command = [{PYTHON!r}, str(node / "scripts/analysis/run_neutral_baseline_convergence.py"),
           "--input-dir", str(node / "inputs"), "--source-config", str(node / "inputs/neutral_source_config_full.xml"),
           "--java-home", str(java), "--output-dir", str(output), "--iterations", "100", "--seed", {str(args.seed)!r}, "--threads", "8"]
with (output / "runner.log").open("w") as log:
    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
record = {{"pid": process.pid, "command": command, "output": str(output)}}
(output / "node_launch.json").write_text(json.dumps(record, indent=2))
print(json.dumps(record), flush=True)
'''
    try:
        with sftp.open(str(node_output / "node_launch.json")) as handle:
            output = handle.read().decode()
        print("Resuming collection of the existing node run", flush=True)
    except FileNotFoundError:
        for relative in ("scripts/analysis/run_neutral_baseline_convergence.py",
                         "scripts/real_road_mapping/java/NeutralBaselineScenario.java"):
            sftp.put(str(ROOT / relative), str(NODE / relative))
        _, stdout, stderr = client.exec_command(PYTHON + " -c " + shlex.quote(bootstrap), timeout=90)
        output, error = stdout.read().decode(), stderr.read().decode()
        if stdout.channel.recv_exit_status():
            raise RuntimeError(error)
    (RECORD / "node_launch.json").write_text(output, encoding="utf-8")
    print(output, flush=True)
    live = RECORD / "live_diagnostics"
    live.mkdir(exist_ok=True)
    completion = node_output / "completion.json"
    while True:
        for name in ("executed_car_activity.csv", "berlin-v6.4.modestats.csv", "berlin-v6.4.scorestats.csv"):
            try:
                remote = str(node_output / "simulation" / name)
                sftp.stat(remote)
                sftp.get(remote, str(live / name))
            except FileNotFoundError:
                pass
        try:
            sftp.stat(str(completion))
            sftp.get(str(completion), str(RECORD / "node_completion.json"))
            break
        except FileNotFoundError:
            time.sleep(60)
    collected = RECORD / "collected_run"
    try:
        sftp.stat(str(node_output / "simulation"))
    except FileNotFoundError:
        pass
    else:
        collect_tree(sftp, node_output / "simulation", collected / "simulation")
    for name in ("node_launch.json", "java_version.log", "run_manifest.json", "completion.json",
                 "compile.log", "runner.log", "matsim.log"):
        sftp.get(str(node_output / name), str(collected / name))
    sftp.close(); client.close()
    result = json.loads((RECORD / "node_completion.json").read_text())
    if result["exit_code"] == 0:
        manifest = json.loads((collected / "run_manifest.json").read_text())
        scope = "road_car" if manifest.get("activity_scope") == "road_car_excluding_transit_vehicles" else "network_mode_car"
        subprocess.run([str(Path(os.sys.executable)), str(ROOT / "scripts/analysis/analyze_neutral_baseline_convergence.py"),
                        "--simulation-dir", str(collected / "simulation"), "--output-dir", str(RECORD / "analysis"),
                        "--activity-scope", scope], check=True)
    print(json.dumps({"node_completion": result, "collected_to": str(collected)}), flush=True)


if __name__ == "__main__":
    main()
