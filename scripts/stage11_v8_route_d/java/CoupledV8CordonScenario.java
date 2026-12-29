import com.fasterxml.jackson.databind.ObjectMapper;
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
import org.matsim.core.network.NetworkChangeEvent;
import org.matsim.core.network.NetworkUtils;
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
import java.util.*;
import java.util.zip.GZIPOutputStream;

/** Open Berlin 6.4 with the restricted behavior switches and final-iteration cordon observations. */
public class CoupledV8CordonScenario extends OfficialCalibratedBaselineScenario {
    @CommandLine.Option(names = "--behavior-combination", defaultValue = "R1D1M1")
    private String combination;

    @CommandLine.Option(names = "--nce-verify-links-file",
        description = "Additional link IDs to observe, one per line. All event links are always observed.")
    private Path verifyLinksFile;

    public static void main(String[] args) {
        MATSimApplication.execute(CoupledV8CordonScenario.class, args);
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
            combination, verifyLinksFile, controler.getConfig().network().isTimeVariantNetwork()
        );
        controler.addOverridingModule(new AbstractModule() {
            @Override public void install() {
                addEventHandlerBinding().toInstance(metrics);
                addControlerListenerBinding().toInstance(metrics);
            }
        });
    }

    static final class CordonEvents {
        static final double[] TIMES = {25199.0, 25201.0, 28799.0, 28801.0, 32400.0};
        record Target(double capacityVehH, double speedMps) {}
        final Map<String, Target> onset = new HashMap<>(), restoration = new HashMap<>();
        final Map<String, Link> observed = new TreeMap<>();
        final int networkLinkCount;
        final boolean timeVariantNetwork;

        CordonEvents(Network network, Path verifyLinksFile, boolean timeVariantNetwork) {
            this.networkLinkCount = network.getLinks().size();
            this.timeVariantNetwork = timeVariantNetwork;
            var events = new ArrayList<>(NetworkUtils.getNetworkChangeEvents(network));
            for (var event : events) {
                var capacity = event.getFlowCapacityChange();
                var speed = event.getFreespeedChange();
                var absolute = NetworkChangeEvent.ChangeType.ABSOLUTE_IN_SI_UNITS;
                if (capacity == null || speed == null || capacity.getType() != absolute
                        || speed.getType() != absolute || event.getLanesChange() != null
                        || (event.getStartTime() != 25200.0 && event.getStartTime() != 28800.0)) {
                    throw new IllegalArgumentException("Expected absolute cordon changes at 07:00 and 08:00");
                }
                var targets = event.getStartTime() == 25200.0 ? onset : restoration;
                Target target = new Target(capacity.getValue(), speed.getValue());
                for (Link link : event.getLinks()) {
                    String id = link.getId().toString();
                    if (targets.put(id, target) != null) {
                        throw new IllegalArgumentException("Duplicate change for " + id + " at " + event.getStartTime());
                    }
                    observed.put(id, link);
                }
                // V8 files specify veh/h. MATSim 6.4 parses absolute flowCapacity directly
                // as veh/s. Convert once before QSim, retaining the hourly targets above.
                event.setFlowCapacityChange(new NetworkChangeEvent.ChangeValue(absolute, target.capacityVehH() / 3600.0));
            }
            if (!events.isEmpty()) NetworkUtils.setNetworkChangeEvents(network, events);
            if (verifyLinksFile != null) {
                try {
                    for (String line : Files.readAllLines(verifyLinksFile)) {
                        String id = line.strip();
                        if (id.isEmpty()) continue;
                        Link link = network.getLinks().get(Id.createLinkId(id));
                        if (link == null) throw new IllegalArgumentException("Unknown check link " + id);
                        observed.put(id, link);
                    }
                } catch (IOException e) {
                    throw new UncheckedIOException(e);
                }
            }
            var controls = new TreeMap<String, Link>();
            Link fallback = null;
            for (Link link : network.getLinks().values()) {
                String id = link.getId().toString();
                if (observed.containsKey(id)) continue;
                if (fallback == null) fallback = link;
                if (link.getAllowedModes().contains("car")
                        && (controls.size() < 8 || id.compareTo(controls.lastKey()) < 0)) {
                    controls.put(id, link);
                    if (controls.size() > 8) controls.pollLastEntry();
                }
            }
            if (controls.isEmpty() && fallback != null) {
                controls.put(fallback.getId().toString(), fallback);
            }
            observed.putAll(controls);
        }

        private static double error(double actual, double expected) {
            return Math.abs(actual - expected) / Math.max(1e-12, Math.abs(expected));
        }

        void writeReadback(Path path) throws IOException {
            var links = new TreeMap<String, Object>();
            double maxRestorationError = 0.0;
            boolean activeOk = true, restorationOk = true;
            for (var entry : observed.entrySet()) {
                String id = entry.getKey();
                Link link = entry.getValue();
                double[] cap = new double[TIMES.length], speed = new double[TIMES.length];
                for (int i = 0; i < TIMES.length; ++i) {
                    double t = TIMES[i];
                    cap[i] = link.getFlowCapacityPerSec(t) * 3600.0;
                    speed[i] = link.getFreespeed(t);
                }
                boolean modified = onset.containsKey(id) || restoration.containsKey(id);
                Target base = new Target(cap[0], speed[0]);
                Target active = modified ? onset.get(id) : base;
                Target restored = modified ? restoration.get(id) : base;
                for (int i = 1; i <= 2; i++) {
                    activeOk &= active != null && error(cap[i], active.capacityVehH()) <= 1e-6
                            && error(speed[i], active.speedMps()) <= 1e-6;
                }
                restorationOk &= restored != null && error(restored.capacityVehH(), cap[0]) <= 1e-6
                        && error(restored.speedMps(), speed[0]) <= 1e-6;
                for (int i = 3; i <= 4; i++) {
                    maxRestorationError = Math.max(maxRestorationError,
                        Math.max(error(cap[i], cap[0]), error(speed[i], speed[0])));
                }
                links.put(id, Map.of("modified", modified, "capacity_veh_h", cap, "freespeed_mps", speed));
            }
            new ObjectMapper().writeValue(path.toFile(), Map.of(
                "times_s", TIMES, "links", links,
                "network_link_count", networkLinkCount, "time_variant_network", timeVariantNetwork,
                "active_0700_0800_applied_ok", activeOk,
                "exact_0800_restoration_ok", restorationOk && maxRestorationError <= 1e-6,
                "max_relative_restoration_error", maxRestorationError));
        }
    }

    static final class FinalLinkAndPtMetrics implements
            VehicleEntersTrafficEventHandler, VehicleLeavesTrafficEventHandler,
            LinkEnterEventHandler, LinkLeaveEventHandler, TransitDriverStartsEventHandler,
            PersonEntersVehicleEventHandler, PersonLeavesVehicleEventHandler,
            PersonDepartureEventHandler, PersonArrivalEventHandler, PersonStuckEventHandler,
            IterationEndsListener {

        static final int BINS = 144;
        static final class Bins {
            final double[] counts = new double[BINS];
            final double[] seconds = new double[BINS];

            // Fractional traversals distribute the link distance over [start, end).
            // Hourly totals below use the same partition as the 15-minute ledger.
            void add(double start, double end) {
                double t = Math.max(0.0, start);
                for (int bin = (int) (t / 900.0); bin < BINS && t < end; bin++) {
                    double next = Math.min(end, (bin + 1) * 900.0);
                    double overlap = next - t;
                    seconds[bin] += overlap;
                    counts[bin] += overlap / (end - start);
                    t = next;
                }
            }
        }
        record Entry(Id<Link> link, double time) {}
        final Network network;
        final Path outDir;
        final int lastIteration;
        final Set<Id<Vehicle>> transitVehicles;
        final String combination;
        final CordonEvents cordon;
        final Map<Id<Vehicle>, Entry> cars = new HashMap<>();
        final Map<Id<Link>, Bins> stats = new HashMap<>();
        final Set<Id<Person>> transitDrivers = new HashSet<>();
        final Map<String, Integer> modeLegs = new TreeMap<>(), completedLegs = new TreeMap<>();
        final Map<Id<Person>, Double> ptDepartures = new HashMap<>();
        final Map<Id<Vehicle>, Integer> passengers = new HashMap<>();
        final double[] ptPkm = new double[BINS];
        boolean activeIter;
        int stuckTotal, stuckCar, ptCompleted;
        double ptTravel;

        FinalLinkAndPtMetrics(Network network, Path outDir, int lastIteration,
                              Set<Id<Vehicle>> transitVehicles, String combination, Path verifyLinksFile,
                              boolean timeVariantNetwork) {
            this.network = network;
            this.outDir = outDir;
            this.lastIteration = lastIteration;
            this.transitVehicles = transitVehicles;
            this.combination = combination;
            this.cordon = new CordonEvents(network, verifyLinksFile, timeVariantNetwork);
        }

        @Override public void reset(int iteration) {
            activeIter = iteration == lastIteration;
            cars.clear();
            stats.clear();
            transitDrivers.clear();
            modeLegs.clear();
            completedLegs.clear();
            ptDepartures.clear();
            passengers.clear();
            Arrays.fill(ptPkm, 0.0);
            stuckTotal = stuckCar = ptCompleted = 0;
            ptTravel = 0.0;
        }

        @Override public void handleEvent(TransitDriverStartsEvent event) {
            if (activeIter) transitDrivers.add(event.getDriverId());
        }

        @Override public void handleEvent(VehicleEntersTrafficEvent event) {
            if (!activeIter) return;
            if (transitVehicles.contains(event.getVehicleId())) {
                transitDrivers.add(event.getPersonId());
            } else if ("car".equals(event.getNetworkMode())) {
                // A vehicle inserted at the downstream end has not traversed this link.
                cars.put(event.getVehicleId(), event.getRelativePositionOnLink() == 0.0
                        ? new Entry(event.getLinkId(), event.getTime()) : null);
            }
        }

        @Override public void handleEvent(PersonEntersVehicleEvent event) {
            if (activeIter && transitVehicles.contains(event.getVehicleId())
                    && !transitDrivers.contains(event.getPersonId())) {
                passengers.merge(event.getVehicleId(), 1, Integer::sum);
            }
        }

        @Override public void handleEvent(PersonLeavesVehicleEvent event) {
            if (activeIter && transitVehicles.contains(event.getVehicleId())
                    && !transitDrivers.contains(event.getPersonId())) {
                passengers.merge(event.getVehicleId(), -1, Integer::sum);
            }
        }

        @Override public void handleEvent(LinkEnterEvent event) {
            if (!activeIter) return;
            Id<Vehicle> vehicle = event.getVehicleId();
            if (cars.containsKey(vehicle)) {
                cars.put(vehicle, new Entry(event.getLinkId(), event.getTime()));
            } else if (passengers.containsKey(vehicle)) {
                int bin = (int) Math.floor(event.getTime() / 900.0);
                if (bin >= 0 && bin < BINS) {
                    ptPkm[bin] += passengers.get(vehicle) * network.getLinks().get(event.getLinkId()).getLength() / 1000.0;
                }
            }
        }

        private void finish(Entry entry, Id<Link> link, double end) {
            if (entry == null || !link.equals(entry.link())) return;
            stats.computeIfAbsent(link, k -> new Bins()).add(entry.time(), end);
        }

        @Override public void handleEvent(LinkLeaveEvent event) {
            if (activeIter && cars.containsKey(event.getVehicleId())) {
                finish(cars.put(event.getVehicleId(), null), event.getLinkId(), event.getTime());
            }
        }

        @Override public void handleEvent(VehicleLeavesTrafficEvent event) {
            if (!activeIter) return;
            Entry entry = cars.remove(event.getVehicleId());
            if (event.getRelativePositionOnLink() == 1.0) finish(entry, event.getLinkId(), event.getTime());
        }

        @Override public void handleEvent(PersonDepartureEvent event) {
            if (!activeIter || transitDrivers.contains(event.getPersonId())) return;
            modeLegs.merge(event.getLegMode(), 1, Integer::sum);
            if ("pt".equals(event.getLegMode())) ptDepartures.put(event.getPersonId(), event.getTime());
        }

        @Override public void handleEvent(PersonArrivalEvent event) {
            if (!activeIter || transitDrivers.contains(event.getPersonId())) return;
            completedLegs.merge(event.getLegMode(), 1, Integer::sum);
            if ("pt".equals(event.getLegMode())) {
                Double start = ptDepartures.remove(event.getPersonId());
                if (start != null) {
                    ptTravel += event.getTime() - start;
                    ptCompleted++;
                }
            }
        }

        @Override public void handleEvent(PersonStuckEvent event) {
            if (!activeIter) return;
            stuckTotal++;
            if ("car".equals(event.getLegMode()) && !transitDrivers.contains(event.getPersonId())) stuckCar++;
        }

        private BufferedWriter openCsv(String name, String time) throws IOException {
            var writer = new BufferedWriter(new OutputStreamWriter(
                new GZIPOutputStream(Files.newOutputStream(outDir.resolve(name))), StandardCharsets.UTF_8));
            writer.write("link_id," + time + ",count,sum_tt_s,length_m,freespeed_mps,capacity_veh_h\n");
            return writer;
        }

        private static void writeRow(BufferedWriter w, Link link, int bin, double time,
                                     double count, double seconds) throws IOException {
            w.write(link.getId() + "," + bin + "," + count + "," + seconds + "," + link.getLength()
                    + "," + link.getFreespeed(time) + "," + link.getFlowCapacityPerSec(time) * 3600.0 + "\n");
        }

        @Override public void notifyIterationEnds(IterationEndsEvent event) {
            if (!activeIter || event.getIteration() != lastIteration) return;
            try {
                cordon.writeReadback(outDir.resolve("nce_readback_verification.json"));
                int hourRows = 0, quarterRows = 0;
                try (var hourly = openCsv("final_link_hourly_car.csv.gz", "hour");
                     var quarters = openCsv("final_link_15min_car.csv.gz", "bin_15m")) {
                    for (var item : stats.entrySet()) {
                        Link link = network.getLinks().get(item.getKey());
                        Bins bins = item.getValue();
                        for (int hour = 0; hour < 36; hour++) {
                            double count = 0.0;
                            double seconds = 0.0;
                            for (int bin = hour * 4; bin < (hour + 1) * 4; bin++) {
                                if (bins.counts[bin] == 0) continue;
                                count += bins.counts[bin];
                                seconds += bins.seconds[bin];
                                writeRow(quarters, link, bin, bin * 900.0, bins.counts[bin], bins.seconds[bin]);
                                quarterRows++;
                            }
                            if (count == 0) continue;
                            writeRow(hourly, link, hour, hour * 3600.0, count, seconds);
                            hourRows++;
                        }
                    }
                }
                var uncompleted = new TreeMap<String, Integer>();
                modeLegs.forEach((mode, n) -> uncompleted.put(mode, n - completedLegs.getOrDefault(mode, 0)));
                var metrics = new LinkedHashMap<String, Object>();
                metrics.put("iteration", event.getIteration());
                metrics.put("behavior_combination", combination);
                metrics.put("n_link_hour_records", hourRows);
                metrics.put("n_link_15min_records", quarterRows);
                metrics.put("mode_legs", modeLegs);
                metrics.put("uncompleted_legs", uncompleted);
                metrics.put("stuck_events_total", stuckTotal);
                metrics.put("stuck_car_events", stuckCar);
                metrics.put("pt_completed_legs", ptCompleted);
                metrics.put("pt_total_travel_s", ptTravel);
                metrics.put("pt_pkm_15min", ptPkm);
                metrics.put("pt_total_pkm", Arrays.stream(ptPkm).sum());
                new ObjectMapper().writeValue(outDir.resolve("final_system_metrics.json").toFile(), metrics);
            } catch (IOException e) {
                throw new UncheckedIOException(e);
            }
        }
    }
}
