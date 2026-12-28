import tempfile
import unittest
import csv
import subprocess
import sys
from pathlib import Path

from run_official_calibrated_baseline import audit_preparation


class OfficialCalibrationPreparationTests(unittest.TestCase):
    def compare(self, after):
        source = ('<config><module name="replanning"><parameterset type="strategysettings">'
                  '<param name="strategyName" value="SubtourModeChoice"/>'
                  '<param name="weight" value="0.3333333333333333"/></parameterset></module>'
                  '<module name="scoring"><param name="constant" value="0.38709756406728074"/>'
                  '</module><module name="global"><param name="randomSeed" value="4711"/>'
                  '</module></config>')
        with tempfile.TemporaryDirectory() as directory:
            first, second = Path(directory) / "source.xml", Path(directory) / "executed.xml"
            first.write_text(source)
            second.write_text(after(source))
            return audit_preparation(first, second)

    def test_runtime_seed_does_not_change_calibration(self):
        self.assertTrue(self.compare(lambda s: s.replace('value="4711"', 'value="1001"'))["calibration_preserved"])

    def test_duplicate_strategy_is_detected(self):
        def duplicate(s):
            setting = s[s.index("<parameterset"):s.index("</parameterset>") + len("</parameterset>")]
            return s.replace("</parameterset>", "</parameterset>" + setting, 1)
        result = self.compare(duplicate)
        self.assertEqual(result["changed_source_modules"], ["replanning"])

    def test_changed_utility_is_detected(self):
        result = self.compare(lambda s: s.replace("0.38709756406728074", "-0.487593225702316"))
        self.assertEqual(result["changed_source_modules"], ["scoring"])

    def test_terminal_analysis_accepts_official_and_existing_run_ids(self):
        script = Path(__file__).with_name("analyze_neutral_baseline_convergence.py")
        for run_id in ("013", "berlin-v6.4"):
            with self.subTest(run_id=run_id), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / f"{run_id}.output_config_reduced.xml").write_text(
                    '<config><module name="controller"><param name="lastIteration" value="200"/></module>'
                    '<module name="replanning"><param name="fractionOfIterationsToDisableInnovation" '
                    'value="0.9"/></module></config>')
                activity_keys = ("executed_car_km", "mean_ended_car_time_s", "started_car_episodes",
                                 "ended_car_episodes", "active_car_episodes_at_end", "car_stuck_events",
                                 "all_stuck_events")
                for name, fields, separator in (
                    ("executed_car_activity.csv", activity_keys, ","),
                    (f"{run_id}.modestats.csv", ("car",), ";"),
                    (f"{run_id}.scorestats.csv", ("executed",), ";"),
                ):
                    with (root / name).open("w", newline="") as handle:
                        writer = csv.writer(handle, delimiter=separator)
                        writer.writerow(("iteration", *fields))
                        writer.writerows((i, *([1] * len(fields))) for i in range(181, 201))
                args = [sys.executable, str(script), "--simulation-dir", str(root),
                        "--output-dir", str(root / "analysis"), "--activity-scope", "road_car"]
                if run_id == "013":
                    args.extend(("--run-id", run_id))
                outcome = subprocess.run(args, capture_output=True, text=True)
                self.assertEqual(outcome.returncode, 0, outcome.stderr)


if __name__ == "__main__":
    unittest.main()
