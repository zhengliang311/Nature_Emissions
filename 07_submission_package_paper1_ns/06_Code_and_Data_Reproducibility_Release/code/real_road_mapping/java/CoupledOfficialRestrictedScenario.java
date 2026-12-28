import org.matsim.api.core.v01.Id;
import org.matsim.api.core.v01.events.*;
import org.matsim.api.core.v01.events.handler.*;
import org.matsim.api.core.v01.network.Link;
import org.matsim.api.core.v01.network.Network;
import org.matsim.api.core.v01.population.Person;
import org.matsim.application.MATSimApplication;
import org.matsim.core.config.Config;
import org.matsim.core.controler.AbstractModule;
import org.matsim.core.controler.Controler;
import org.matsim.core.controler.events.IterationEndsEvent;
import org.matsim.core.controler.listener.IterationEndsListener;
import org.matsim.core.replanning.strategies.DefaultPlanStrategiesModule;
import org.matsim.vehicles.Vehicle;
import picocli.CommandLine;

import java.io.BufferedWriter;
import java.io.IOException;
import java.io.OutputStreamWriter;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.zip.GZIPOutputStream;

/**
 * Combined Stage 2+ MATSim Entrypoint:
 *  - Inherits OfficialCalibratedBaselineScenario (exact Open Berlin v6.4 config + pre-annealing restore + CarActivity).
 *  - Enforces verified RestrictedBehaviorScenario R[01]D[01]M[01] switches (F=R0D0M0, R=R1D0M0, A=R1D1M1, 8-combo Shapley).
 *  - Records last-iteration per-link hourly road-car counts & travel times (excluding transitVehicles)
 *    for exact unified HBEFA4.2 outside-corridor emissions & outer-loop demand convergence.
 *  - Supports native MATSim --config:network.timeVariantNetwork=true & --config:network.inputChangeEventsFile=...
 */
public class CoupledOfficialRestrictedScenario extends OfficialCalibratedBaselineScenario {
    @CommandLine.Option(names = "--behavior-combination", defaultValue = "R1D1M1")
    private String combination;

    public static void main(String[] args) {
        MATSimApplication.execute(CoupledOfficialRestrictedScenario.class, args);
    }

    @Override
    protected Config prepareConfig(Config config) {
        if (!combination.matches("R[01]D[01]M[01]")) {
            throw new IllegalArgumentException("Expected R0D0M0 through R1D1M1, got: " + combination);
        }
        Config prepared = super.prepareConfig(config);
        var settings = new ArrayList<>(prepared.replanning().getStrategySettings());
        prepared.replanning().clearStrategySettings();
        String selector = DefaultPlanStrategiesModule.DefaultSelector.ChangeExpBeta.toString();
        String routing = DefaultPlanStrategiesModule.DefaultStrategy.ReRoute.toString();
        String timing = DefaultPlanStrategiesModule.DefaultStrategy.TimeAllocationMutator.toString();
        String mode = DefaultPlanStrategiesModule.DefaultStrategy.SubtourModeChoice.toString();
        for (var setting : settings) {
            String name = setting.getStrategyName();
            boolean keep = selector.equals(name)
                || (combination.charAt(1) == '1' && routing.equals(name))
                || (combination.charAt(3) == '1' && "person".equals(setting.getSubpopulation())
                    && timing.equals(name))
                || (combination.charAt(5) == '1' && "person".equals(setting.getSubpopulation())
                    && mode.equals(name));
            if (keep) {
                prepared.replanning().addStrategySettings(setting);
            }
        }
        return prepared;
    }

    @Override
    protected void prepareControler(Controler controler) {
        super.prepareControler(controler);
        if (combination.charAt(1) == '0' && combination.charAt(5) == '1') {
            controler.addOverridingModule(new AbstractModule() {
                @Override public void install() {
                    bind(RestrictedBehaviorScenario.RoadPathMemory.class);
                    addPlanStrategyBinding(DefaultPlanStrategiesModule.DefaultStrategy.SubtourModeChoice.toString())
                        .toProvider(RestrictedBehaviorScenario.FixedRoadModeChoice.class);
                }
            });
        }
        FinalLinkAndPtMetrics metrics = new FinalLinkAndPtMetrics(
            controler.getScenario().getNetwork(),
            Path.of(controler.getConfig().controller().getOutputDirectory()),
            controler.getConfig().controller().getLastIteration(),
            controler.getScenario().getTransitVehicles().getVehicles().keySet(),
            combination
        );
        controler.addOverridingModule(new AbstractModule() {
            @Override public void install() {
                addEventHandlerBinding().toInstance(metrics);
                addControlerListenerBinding().toInstance(metrics);
            }
        });
    }

    static final class FinalLinkAndPtMetrics implements
            VehicleEntersTrafficEventHandler, VehicleLeavesTrafficEventHandler,
            LinkEnterEventHandler, LinkLeaveEventHandler,
            PersonDepartureEventHandler, PersonArrivalEventHandler,
            IterationEndsListener {

        final Network network;
        final Path outDir;
        final int lastIteration;
        final Set<Id<Vehicle>> transitVehicles;
        final String combination;

        boolean activeIter = false;
        final Set<Id<Vehicle>> trackedCars = new HashSet<>();
        final Set<Id<Person>> transitDrivers = new HashSet<>();
        final Map<Id<Vehicle>, Double> enterTime = new HashMap<>();
        final Map<Id<Vehicle>, Id<Link>> enterLink = new HashMap<>();
        final Map<String, double[]> linkHourStats = new HashMap<>(); // [count, sum_tt_s]
        final Map<String, Integer> modeLegs = new HashMap<>();
        final Map<Id<Person>, Double> ptDepTime = new HashMap<>();
        double totalPtTravelS = 0.0;
        int ptCompletedLegs = 0;

        FinalLinkAndPtMetrics(Network network, Path outDir, int lastIteration,
                              Set<Id<Vehicle>> transitVehicles, String combination) {
            this.network = network;
            this.outDir = outDir;
            this.lastIteration = lastIteration;
            this.transitVehicles = transitVehicles;
            this.combination = combination;
        }

        @Override public void reset(int iteration) {
            activeIter = (iteration == lastIteration);
            trackedCars.clear();
            transitDrivers.clear();
            enterTime.clear();
            enterLink.clear();
            linkHourStats.clear();
            modeLegs.clear();
            ptDepTime.clear();
            totalPtTravelS = 0.0;
            ptCompletedLegs = 0;
        }

        @Override public void handleEvent(VehicleEntersTrafficEvent event) {
            if (!activeIter) return;
            if (transitVehicles.contains(event.getVehicleId())) {
                transitDrivers.add(event.getPersonId());
                return;
            }
            if ("car".equals(event.getNetworkMode())) {
                trackedCars.add(event.getVehicleId());
            }
        }

        @Override public void handleEvent(LinkEnterEvent event) {
            if (!activeIter || !trackedCars.contains(event.getVehicleId())) return;
            enterTime.put(event.getVehicleId(), event.getTime());
            enterLink.put(event.getVehicleId(), event.getLinkId());
        }

        @Override public void handleEvent(LinkLeaveEvent event) {
            if (!activeIter || !trackedCars.contains(event.getVehicleId())) return;
            Double t0 = enterTime.remove(event.getVehicleId());
            Id<Link> l0 = enterLink.remove(event.getVehicleId());
            if (t0 != null && event.getLinkId().equals(l0)) {
                double tt = Math.max(0.1, event.getTime() - t0);
                int hr = Math.max(0, Math.min(35, (int) Math.floor(t0 / 3600.0)));
                String key = event.getLinkId().toString() + "\t" + hr;
                double[] st = linkHourStats.computeIfAbsent(key, k -> new double[2]);
                st[0] += 1.0;
                st[1] += tt;
            }
        }

        @Override public void handleEvent(VehicleLeavesTrafficEvent event) {
            if (!activeIter) return;
            trackedCars.remove(event.getVehicleId());
            enterTime.remove(event.getVehicleId());
            enterLink.remove(event.getVehicleId());
        }

        @Override public void handleEvent(PersonDepartureEvent event) {
            if (!activeIter || transitDrivers.contains(event.getPersonId())) return;
            String m = event.getLegMode();
            modeLegs.merge(m, 1, Integer::sum);
            if ("pt".equals(m)) {
                ptDepTime.put(event.getPersonId(), event.getTime());
            }
        }

        @Override public void handleEvent(PersonArrivalEvent event) {
            if (!activeIter || transitDrivers.contains(event.getPersonId())) return;
            if ("pt".equals(event.getLegMode())) {
                Double t0 = ptDepTime.remove(event.getPersonId());
                if (t0 != null) {
                    totalPtTravelS += Math.max(0.0, event.getTime() - t0);
                    ptCompletedLegs++;
                }
            }
        }

        @Override public void notifyIterationEnds(IterationEndsEvent event) {
            if (!activeIter) return;
            try {
                Path csvGz = outDir.resolve("final_link_hourly_car.csv.gz");
                try (BufferedWriter bw = new BufferedWriter(new OutputStreamWriter(
                        new GZIPOutputStream(Files.newOutputStream(csvGz)), StandardCharsets.UTF_8))) {
                    bw.write("link_id,hour,count,sum_tt_s,length_m,freespeed_mps,capacity_veh_h\n");
                    for (var entry : linkHourStats.entrySet()) {
                        String[] parts = entry.getKey().split("\t");
                        Link link = network.getLinks().get(Id.createLinkId(parts[0]));
                        if (link == null) continue;
                        double[] st = entry.getValue();
                        bw.write(String.format(Locale.ROOT, "%s,%s,%.0f,%.3f,%.3f,%.3f,%.2f\n",
                            parts[0], parts[1], st[0], st[1],
                            link.getLength(), link.getFreespeed(), link.getCapacity()));
                    }
                }
                StringBuilder sb = new StringBuilder();
                sb.append("{\n");
                sb.append("  \"iteration\": ").append(event.getIteration()).append(",\n");
                sb.append("  \"behavior_combination\": \"").append(combination).append("\",\n");
                sb.append("  \"n_link_hour_records\": ").append(linkHourStats.size()).append(",\n");
                sb.append("  \"pt_completed_legs\": ").append(ptCompletedLegs).append(",\n");
                sb.append("  \"pt_total_travel_s\": ").append(String.format(Locale.ROOT, "%.3f", totalPtTravelS)).append(",\n");
                sb.append("  \"mode_legs\": {");
                int idx = 0;
                for (var e : modeLegs.entrySet()) {
                    if (idx++ > 0) sb.append(", ");
                    sb.append("\"").append(e.getKey()).append("\": ").append(e.getValue());
                }
                sb.append("}\n}\n");
                Files.writeString(outDir.resolve("final_system_metrics.json"), sb.toString(), StandardCharsets.UTF_8);
            } catch (IOException e) {
                throw new UncheckedIOException(e);
            }
        }
    }
}
