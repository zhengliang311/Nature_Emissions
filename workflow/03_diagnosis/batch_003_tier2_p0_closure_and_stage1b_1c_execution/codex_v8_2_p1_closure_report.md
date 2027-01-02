**All three findings are closed.** The full accounting suite passed with matching SUMO and libsumo 1.25.0.

| Finding | Fix | Regression |
|---|---|---|
| P1-01 | Replaced the provisional sibling transfer with the actual mean-speed sample during emergency clipping. | PASS |
| P1-02 | Restored missing warmup registration on ordinary edges through `zero_entry_drop`, preserving zero-sum sibling transfers. | PASS |
| P2-01 | Applied the short-exit correction to direct terminal overshoots without subtracting virtual-lane mass. | PASS |

All three new regressions failed against the original observer and passed after correction.

### Verification

```text
pytest -q scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py
156 passed in 271.07s (0:04:31)
Exit code 0
```

- SUMO, libsumo, netconvert and emissionsDrivingCycle — **1.25.0**
- Python 3.10 AST compatibility — **PASS**, both files, using Python 3.13.12 with `feature_version=(3, 10)`.
- `git diff --check` — **PASS**
- Thresholds, event counters, traffic physics, `catchment_sha256` and `ACCOUNTING_VERSION` — **unchanged**.

### Exact diff against `7cb971c`

| File | Insertions | Deletions |
|---|---:|---:|
| [v8_2_catchment_observer_and_runner.py](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py) | 27 | 7 |
| [test_v8_2_accounting.py](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py) | 99 | 15 |
| **Total** | **126** | **22** |

<details>
<summary>Exact observer patch</summary>

```diff
diff --git a/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py b/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py
index 66eaa10..8db089f 100644
--- a/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py
+++ b/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py
@@ -1460,0 +1461,3 @@ class LiveLedger:
+            if not reminder:
+                self.zero_entry_drop[name].add(lane, *rates, dt=dt)
+                continue
@@ -1463,2 +1466 @@ class LiveLedger:
-            if reminder:
-                delta.add(reminder, *rates, dt=-dt)
+            delta.add(reminder, *rates, dt=-dt)
@@ -1506 +1508 @@ class LiveLedger:
-        if t < self.start or edge not in self.net["split_edges"]:
+        if t < self.start:
@@ -1509,0 +1512,2 @@ class LiveLedger:
+        if edge not in self.net["split_edges"]:
+            return None
@@ -1833 +1837,3 @@ class LiveLedger:
-        for (vid, t, lane, rates, duration, native, mean, *_), mean_rates in self._stop_rates(tmp, entries):
+        for (vid, t, lane, rates, duration, native, reminder, mean, *_), mean_rates in self._stop_rates(tmp, entries):
+            if reminder:
+                self._transfer_teleport(self.windows(t), [(lane, self.dt)], mean_rates, mean, reminder)
@@ -1853 +1859,2 @@ class LiveLedger:
-        missing = stay.previous.lane if stay.previous.missing_reminder else None
+        reminder = stay.previous.teleport_reminder
+        missing = stay.previous.lane if stay.previous.missing_reminder or reminder == "" else None
@@ -1855,0 +1863,6 @@ class LiveLedger:
+        if reminder:
+            # Undo the provisional physical share. Only the actual upstream
+            # reminder can transfer the full mean-speed sample on a clipped tick.
+            self._transfer_teleport(self.windows(t), stay.parts, [-r for r in stay.rates], 0., reminder)
+            if upstream != stay.previous.lane:
+                reminder = None
@@ -1880 +1893 @@ class LiveLedger:
-            entries.append((vid, t, upstream, stay.rates, duration, stay.speed_without_traci,
+            entries.append((vid, t, upstream, stay.rates, duration, stay.speed_without_traci, reminder,
@@ -1967 +1980,8 @@ class LiveLedger:
-                    if previous.teleport_reminder is not None:
+                    # A direct arrival can exit the lane without a second segment.
+                    # Below NUMERICAL_EPS there is no sample to take from a sibling.
+                    if (len(parts) == 1 and speed * self.dt > remaining_lane and 0. < dt < .001
+                            and not previous.missing_reminder):
+                        for name in self.windows(t):
+                            self.short_exit_drop[name].add(last, *rates, dt=dt)
+                        previous = None
+                    elif previous.teleport_reminder is not None:
```

</details>

<details>
<summary>Exact regression-test patch</summary>

```diff
diff --git a/scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py b/scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py
index f6ebde4..589a104 100644
--- a/scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py
+++ b/scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py
@@ -1847,2 +1847,4 @@
-@pytest.mark.parametrize("blocked,terminal", [(False, False), (True, False), (False, True)])
-def test_live_collision_motion_absence_and_reinsertion(scenario, tmp_path, blocked, terminal):
+@pytest.mark.parametrize("blocked,terminal,start", [
+    (False, False, 0.), (True, False, 0.), (False, True, 0.), (True, False, 2.),
+])
+def test_live_collision_motion_absence_and_reinsertion(scenario, tmp_path, blocked, terminal, start):
@@ -1862 +1864 @@
-    cfg = dict(scenario, begin_s=0., scoring_start_s=0., scoring_end_s=6., clearance_end_s=10.,
+    cfg = dict(scenario, begin_s=0., scoring_start_s=start, scoring_end_s=6., clearance_end_s=10.,
@@ -1864,0 +1867 @@
+    assert "out" not in net["split_edges"]
@@ -1867 +1869,0 @@
-        initial = v8._stats(sim.simulation)
@@ -1869,0 +1872,2 @@
+            if k * .5 == start:
+                initial = v8._stats(sim.simulation)
@@ -1900 +1904,2 @@
-        assert service["collisions_total"] == service["teleports_total"] == 1
+        assert initial["collisions_total"] == initial["teleports_total"] == int(start > 0.)
+        assert service["collisions_total"] == service["teleports_total"] == int(start == 0.)
@@ -1903 +1908,70 @@
-        assert window["reconciliation"]["within_0_2_percent_v2"]
+        rec = window["reconciliation"]
+        assert "teleport_lane_delta" not in rec
+        if start and name == "complete_clearance":
+            # Only the probe was active when the vehicle entered out virtually.
+            assert not rec["within_0_2_percent_v1"]
+            restored = sum(mass for t, mass in ticks.items() if t > 6.) * 1e-6
+            assert rec["zero_time_lane_entries"]["co2_kg"] == pytest.approx(restored)
+        assert rec["within_0_2_percent_v2"]
+
+
+def test_live_teleport_reminder_on_downstream_emergency_stop(scenario, tmp_path):
+    # Only out_1 reaches the short red approach, but out_0 owns the reminder.
+    (tmp_path / "e.xml").write_text(
+        '<edges><edge id="in" from="W" to="S"/><edge id="out" from="S" to="E" numLanes="2" length="7"/>'
+        '<edge id="short" from="E" to="J" length="0.73"/><edge id="far" from="J" to="N"/></edges>')
+    (tmp_path / "c.xml").write_text(
+        '<connections><connection from="in" to="out" fromLane="0" toLane="1"/>'
+        '<connection from="out" to="short" fromLane="1" toLane="0"/>'
+        '<connection from="short" to="far" fromLane="0" toLane="0"/></connections>')
+    subprocess.run(["netconvert", "-n", "n.xml", "-e", "e.xml", "-x", "c.xml", "--no-internal-links",
+                    "-o", "test.net.xml"], cwd=tmp_path, check=True, capture_output=True)
+    (tmp_path / "routes.xml").write_text(
+        '<routes><route id="r" edges="in out short far"/><vehicle id="lead" depart="0" departPos="50" route="r"/>'
+        '<vehicle id="v" depart="0" departPos="40.005" route="r"/></routes>')
+    cfg = dict(scenario, begin_s=0., scoring_start_s=0., scoring_end_s=1.5, clearance_end_s=2., step_length=.5)
+    net = v8.build_frozen_catchment(cfg["net_xml"], {"short"})
+    sim, tc = v8._start(cfg, tmp_path, net["split_edges"])
+    try:
+        ledger = v8.LiveLedger(cfg, net, tc)
+        initial = v8._stats(sim.simulation)
+        sim.trafficlight.setRedYellowGreenState("J", "r")
+        for k in range(4):
+            if k == 1:
+                sim.vehicle.setSpeed("lead", 0.)
+                sim.vehicle.setSpeedMode("v", 0)
+                sim.vehicle.setSpeed("v", 5.)
+            if k == 2:
+                sim.vehicle.setSpeedMode("v", 16)
+                sim.vehicle.setSpeed("v", 12.)
+            if k == 3:
+                sim.vehicle.setSpeedMode("v", 31)
+                sim.vehicle.setSpeed("v", -1.)
+            sim.simulationStep()
+            car = ledger.step(sim, k * .5, set())["v"]
+            if k == 1:
+                assert (car.lane, car.teleport_reminder) == ("out_1", "out_0")
+            if k == 2:
+                assert (car.lane, car.pos, car.speed) == ("short_0", .73, 0.)
+                fixed = v8._stats(sim.simulation)
+        final = v8._stats(sim.simulation)
+    finally:
+        sim.close()
+    ledger.finish_trips(tmp_path / "trips.xml", None)
+    assert ledger.tripinfo_conservation["within_0_2_percent"]
+    for name, snap, end in zip(v8.WINDOWS, (fixed, final), (1.5, 2.)):
+        path = tmp_path / (name + ".xml")
+        window = ledger.window(name, initial, snap, end, path, cfg["_cohort_due_count"])
+        service = window["service_ledger"]
+        assert service["collisions_total"] == service["teleports_total"] == 1
+        raw = {}
+        v8.read_edge_emissions(path, net, split_lane_totals=raw)
+        live = ledger.live[name].by_split_lane
+        assert live["out_0"][0] == 0.
+        assert raw["out_0"][0] > live["out_1"][0] > 0.
+        rec = window["reconciliation"]
+        assert rec["emergency_stop_meandata_audit"]["entry_ticks"] == 1
+        delta = rec["teleport_lane_delta"]
+        assert [delta["out_1"][key] for key in v8.XML_FIELDS] == pytest.approx(raw["out_0"])
+        assert delta["out_1"] == {key: -value for key, value in delta["out_0"].items()}
+        assert rec["within_0_2_percent_v2"]
@@ -1907,0 +1982 @@
+    ("short_arrival", 5.01),
@@ -1922,0 +1998 @@
+    direct = case in ("arrival", "short_arrival")
@@ -1927 +2003 @@
-    elif case == "arrival":
+    elif direct:
@@ -1929,2 +2005,3 @@
-        route, arrival = "in out", 'arrivalPos="12"'
-        block = ('<vehicle id="block" type="zero" depart="0" departLane="0" departPos="160">'
+        route, arrival = "in out", 'arrivalPos="12"' if case == "arrival" else 'arrivalPos="max"'
+        pos = 160 if case == "arrival" else 4
+        block = (f'<vehicle id="block" type="zero" depart="0" departLane="0" departPos="{pos}">'
@@ -1953 +2030 @@
-                if blocked:
+                if blocked or case == "short_arrival":
@@ -1968,0 +2046 @@
+                assert cars["v"].teleport_reminder == "out_0"
@@ -1974 +2052 @@
-            if case == "arrival" and k == 2:
+            if direct and k == 2:
@@ -2007,4 +2085,10 @@
-        assert ("submillisecond_lane_exits" in rec) == (case == "short_exit")
-        delta = rec["teleport_lane_delta"]
-        assert delta["out_1"] == {key: -value for key, value in delta["out_0"].items()}
-        assert delta["out_1"]["electricity_abs" if case == "electric" else "CO2_abs"] > 0.
+        assert ("submillisecond_lane_exits" in rec) == (case in ("short_exit", "short_arrival"))
+        if case == "short_arrival":
+            # The final 0.01 m at 16 m/s takes 0.000625 s. Neither detector samples it.
+            assert "teleport_lane_delta" not in rec
+            assert live["out_1"][0] > 0.
+            assert ledger.short_exit_drop[name].by_split_lane["out_1"][:5] == pytest.approx(live["out_1"][:5])
+        else:
+            delta = rec["teleport_lane_delta"]
+            assert delta["out_1"] == {key: -value for key, value in delta["out_0"].items()}
+            assert delta["out_1"]["electricity_abs" if case == "electric" else "CO2_abs"] > 0.
```

</details>

Only the two whitelisted files were modified. Changes remain uncommitted. The original Munich production scenario was not rerun.

