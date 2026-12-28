"""Deploy the selected-plan human check and collect its output directly to 311linux."""

import argparse
import json
import os
import shlex
import time
from pathlib import Path, PurePosixPath

import paramiko

import coordinate_neutral_baseline as observer


ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / "05_experiment_runs/phase7_behavior_restriction_check_20261004"
NODE = PurePosixPath("/data/erzhu419/Nature_Emissions_confirmatory_20261004")
PYTHON = "/home/erzhu419/.conda/envs/offline-sumo/bin/python"
JAVA_NAME = "zulu21.52.203-ca-jdk21.0.12.1-linux_x64"


def main():
    global RECORD
    parser = argparse.ArgumentParser()
    parser.add_argument("--combination", choices=tuple(f"R{r}D{d}M{m}" for r in (0, 1)
                                                       for d in (0, 1) for m in (0, 1)), default="R1D0M0")
    parser.add_argument("--record-dir", type=Path, default=RECORD)
    args = parser.parse_args()
    RECORD = args.record_dir
    RECORD.mkdir(parents=True, exist_ok=True)
    initial_dir = ROOT / "05_experiment_runs/phase7_neutral_baseline_convergence_20261004"
    validation = json.loads((initial_dir / "selected_self_check/plan_restriction_comparison.json").read_text())
    if not validation["restrictions_hold"]:
        raise ValueError("The common selected-plan input check failed")
    client = paramiko.SSHClient()
    client.load_system_host_keys()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect("<REDACTED_INTERNAL_SSH_HOST>", port=22916, username="erzhu419",
                   password=os.environ["NATURE_NODE_PASSWORD"], timeout=30,
                   look_for_keys=False, allow_agent=False)
    client.get_transport().set_keepalive(30)
    sftp = client.open_sftp()
    # Distinct records also provide distinct node outputs for a corrected retry.
    node_output = NODE / "05_experiment_runs" / RECORD.name
    previous_launch = RECORD / "node_launch.json"
    if previous_launch.exists():
        command = json.loads(previous_launch.read_text())["command"]
        node_output = PurePosixPath(command[command.index("--output-dir") + 1])
    try:
        with sftp.open(str(node_output / "node_launch.json")) as handle:
            launch = handle.read().decode()
        print("Resuming collection of the existing selected-plan check", flush=True)
    except FileNotFoundError:
        for relative in ("scripts/analysis/run_behavior_restriction_check.py",
                         "scripts/analysis/compare_behavior_plan_restrictions.py",
                         "scripts/real_road_mapping/java/RestrictedBehaviorScenario.java"):
            with sftp.open(str(NODE / relative), "wb") as handle:
                handle.write((ROOT / relative).read_bytes())
        initial = initial_dir / "selected_plan_initialization_prototype/selected_plan_population.xml.gz"
        target = NODE / "inputs/selected_plan_population.xml.gz"
        try:
            existing_bytes = sftp.stat(str(target)).st_size
        except FileNotFoundError:
            existing_bytes = None
        # This coordinator's prototype input was already transferred for the M0 checks.
        if existing_bytes is None:
            sftp.put(str(initial), str(target))
        elif existing_bytes != initial.stat().st_size:
            raise ValueError("The existing prototype selected-plan input has a different size")
        (RECORD / "selected_plan_transfer.json").write_text(json.dumps({
            "source": str(initial), "destination": str(target), "bytes": sftp.stat(str(target)).st_size,
        }, indent=2), encoding="utf-8")
        bootstrap = f'''
import json,subprocess
from pathlib import Path
root=Path({str(NODE)!r})
output=Path({str(node_output)!r})
output.mkdir(parents=True,exist_ok=True)
if (output/'node_launch.json').exists():
    raise ValueError('Observe the existing check instead of resubmitting')
command=[{PYTHON!r},str(root/'scripts/analysis/run_behavior_restriction_check.py'),
 '--input-dir',str(root/'inputs'),'--source-config',str(root/'inputs/neutral_source_config_full.xml'),
 '--selected-plans',str(root/'inputs/selected_plan_population.xml.gz'),
 '--java-home',str(root/'runtime/{JAVA_NAME}'),'--output-dir',str(output),
 '--iterations','3','--threads','4','--seed','1001','--combination',{args.combination!r}]
with (output/'runner.log').open('w') as log:
    process=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
record={{'pid':process.pid,'command':command,'purpose':'Selected-plan human restriction check: {args.combination}'}}
(output/'node_launch.json').write_text(json.dumps(record,indent=2))
print(json.dumps(record),flush=True)
'''
        _, out, err = client.exec_command(PYTHON + " -c " + shlex.quote(bootstrap), timeout=90)
        launch, error = out.read().decode(), err.read().decode()
        if out.channel.recv_exit_status():
            raise RuntimeError(error)
    (RECORD / "node_launch.json").write_text(launch, encoding="utf-8")
    print(launch, flush=True)
    live = RECORD / "live_diagnostics"
    live.mkdir(exist_ok=True)
    while True:
        for name in ("executed_car_activity.csv", "berlin-v6.4.modestats.csv"):
            try:
                remote = str(node_output / "simulation" / name)
                sftp.stat(remote)
                sftp.get(remote, str(live / name))
            except FileNotFoundError:
                pass
        try:
            sftp.stat(str(node_output / "completion.json"))
            sftp.get(str(node_output / "completion.json"), str(RECORD / "node_completion.json"))
            try:
                summary = str(node_output / "plan_restriction_comparison.json")
                sftp.stat(summary)
                sftp.get(summary, str(RECORD / "plan_restriction_comparison.json"))
            except FileNotFoundError:
                pass
            break
        except FileNotFoundError:
            time.sleep(60)
    observer.RECORD = RECORD
    collected = RECORD / "collected_run"
    observer.collect_tree(sftp, node_output, collected)
    sftp.close()
    client.close()
    print(json.dumps({"completion": json.loads((RECORD / "node_completion.json").read_text()),
                      "collected_to": str(collected)}), flush=True)


if __name__ == "__main__":
    main()
