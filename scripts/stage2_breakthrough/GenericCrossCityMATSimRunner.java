import org.matsim.api.core.v01.Id;
import org.matsim.api.core.v01.Scenario;
import org.matsim.api.core.v01.events.*;
import org.matsim.api.core.v01.events.handler.*;
import org.matsim.api.core.v01.network.Link;
import org.matsim.api.core.v01.network.Network;
import org.matsim.api.core.v01.population.*;
import org.matsim.core.config.Config;
import org.matsim.core.config.ConfigUtils;
import org.matsim.core.config.groups.*;
import org.matsim.core.controler.AbstractModule;
import org.matsim.core.controler.Controler;
import org.matsim.core.controler.OutputDirectoryHierarchy;
import org.matsim.core.controler.events.IterationEndsEvent;
import org.matsim.core.controler.listener.IterationEndsListener;
import org.matsim.core.replanning.strategies.DefaultPlanStrategiesModule;
import org.matsim.core.router.AnalysisMainModeIdentifier;
import org.matsim.core.scenario.ScenarioUtils;
import org.matsim.vehicles.Vehicle;

import java.io.BufferedWriter;
import java.io.IOException;
import java.io.OutputStreamWriter;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;
import java.util.zip.GZIPOutputStream;

/**
 * Stage 4.4 Cross-City Dual-Channel MATSim Runner (Leipzig v1.3 1pct & Los Angeles WSC v1.1 1pct).
 * Uses identical MATSim core + R[01]D[01]M[01] switches + FinalLinkAndPtMetrics schema as Berlin.
 */
public class GenericCrossCityMATSimRunner {

    private static Map<String, String> parseArgs(String[] args) {
        Map<String, String> map = new HashMap<>();
        for (int i = 0; i < args.length; i++) {
            if (args[i].startsWith("--") && i + 1 < args.length) {
                map.put(args[i].substring(2), args[i + 1]);
                i++;
            }
        }
        return map;
    }

    private static double guessTypicalDuration(String actType) {
        int idx = actType.lastIndexOf('_');
        if (idx > 0) {
            try {
                double sec = Double.parseDouble(actType.substring(idx + 1));
                if (sec >= 600 && sec <= 86400) return sec;
            } catch (NumberFormatException ignored) {}
        }
        String low = actType.toLowerCase(Locale.ROOT);
        if (low.contains("home")) return 12 * 3600.0;
        if (low.contains("work") || low.contains("educ")) return 8 * 3600.0;
        return 3600.0;
    }

    public static void main(String[] args) {
        Map<String, String> opt = parseArgs(args);
        String networkFile = opt.get("network");
        String plansFile = opt.get("plans");
        String vehiclesFile = opt.getOrDefault("vehicles", "");
        String transitSchedule = opt.getOrDefault("transit-schedule", "");
        String transitVehicles = opt.getOrDefault("transit-vehicles", "");
        String changeEvents = opt.getOrDefault("change-events", "");
        String combo = opt.getOrDefault("behavior-combination", "R1D1M1");
        String outputDir = opt.get("output");
        double sampleFactor = Double.parseDouble(opt.getOrDefault("sample-factor", "0.01"));
        int iterations = Integer.parseInt(opt.getOrDefault("iterations", "20"));
        long seed = Long.parseLong(opt.getOrDefault("seed", "1001"));
        int threads = Integer.parseInt(opt.getOrDefault("threads", "3"));
        boolean usePt = Boolean.parseBoolean(opt.getOrDefault("use-pt", "true"));
        boolean savePlans = Boolean.parseBoolean(opt.getOrDefault("save-plans", "false"));
        double ptAsc = Double.parseDouble(opt.getOrDefault("pt-asc", "-0.6"));
        double carAsc = Double.parseDouble(opt.getOrDefault("car-asc", "-0.2"));
        String crs = opt.getOrDefault("crs", "EPSG:25832");

        if (!combo.matches("R[01]D[01]M[01]")) {
            throw new IllegalArgumentException("Expected R0D0M0..R1D1M1, got " + combo);
        }

        Config config = ConfigUtils.createConfig();
        config.global().setCoordinateSystem(crs);
        config.global().setRandomSeed(seed);
        config.global().setNumberOfThreads(threads);
        config.network().setInputFile(networkFile);
        config.plans().setInputFile(plansFile);
        if (!vehiclesFile.isEmpty()) {
            config.vehicles().setVehiclesFile(vehiclesFile);
        }
        if (usePt && !transitSchedule.isEmpty() && !transitVehicles.isEmpty()) {
            config.transit().setUseTransit(true);
            config.transit().setTransitScheduleFile(transitSchedule);
            config.transit().setVehiclesFile(transitVehicles);
        } else {
            config.transit().setUseTransit(false);
        }
        if (!changeEvents.isEmpty()) {
            config.network().setTimeVariantNetwork(true);
            config.network().setChangeEventsInputFile(changeEvents);
        }

        config.controller().setOutputDirectory(outputDir);
        config.controller().setFirstIteration(0);
        config.controller().setLastIteration(iterations);
        config.controller().setOverwriteFileSetting(OutputDirectoryHierarchy.OverwriteFileSetting.deleteDirectoryIfExists);
        config.controller().setWriteEventsInterval(0);
        config.controller().setWritePlansInterval(savePlans ? Math.max(1, iterations) : 0);
        config.controller().setDumpDataAtEnd(savePlans);
        config.vspExperimental().setVspDefaultsCheckingLevel(VspExperimentalConfigGroup.VspDefaultsCheckingLevel.warn);

        config.qsim().setNumberOfThreads(threads);
        config.qsim().setFlowCapFactor(sampleFactor);
        config.qsim().setStorageCapFactor(Math.min(1.0, sampleFactor * 2.5));
        config.qsim().setStartTime(0.0);
        config.qsim().setEndTime(30 * 3600.0);
        config.qsim().setMainModes(List.of("car"));
        config.qsim().setVehiclesSource(QSimConfigGroup.VehiclesSource.defaultVehicle);
        config.qsim().setLinkDynamics(QSimConfigGroup.LinkDynamics.PassingQ);
        config.qsim().setTrafficDynamics(QSimConfigGroup.TrafficDynamics.kinematicWaves);

        // Configure standard teleported non-car modes + car network routing
        config.routing().setNetworkModes(List.of("car"));
        config.routing().setAccessEgressType(RoutingConfigGroup.AccessEgressType.none);
        Map<String, Double> teleSpeeds = Map.of(
            "walk", 1.25, "bike", 3.8, "ride", 8.5, "ride_taxi", 8.5,
            "ride_school_bus", 7.5, "freight", 11.0, "pt", 6.2
        );
        for (var e : teleSpeeds.entrySet()) {
            if ("pt".equals(e.getKey()) && config.transit().isUseTransit()) continue;
            RoutingConfigGroup.TeleportedModeParams tp = new RoutingConfigGroup.TeleportedModeParams(e.getKey());
            tp.setTeleportedModeSpeed(e.getValue());
            tp.setBeelineDistanceFactor(1.3);
            config.routing().addModeRoutingParams(tp);
        }

        // Load scenario first to auto-register every activity type, mode & subpopulation present in population
        Scenario scenario = ScenarioUtils.loadScenario(config);
        // Zero-leakage single-plan restriction whenever D or M is disabled:
        // prevents ChangeExpBeta from resurrecting a prior-mode or prior-departure-time warmup plan.
        if (combo.charAt(3) == '0' || combo.charAt(5) == '0') {
            int prunedAgents = 0;
            for (Person p : scenario.getPopulation().getPersons().values()) {
                Plan sel = p.getSelectedPlan();
                if (sel == null && !p.getPlans().isEmpty()) {
                    sel = p.getPlans().get(0);
                    p.setSelectedPlan(sel);
                }
                if (sel != null && p.getPlans().size() > 1) {
                    p.getPlans().clear();
                    p.addPlan(sel);
                    p.setSelectedPlan(sel);
                    prunedAgents++;
                }
            }
            System.out.println("[GenericCrossCityMATSimRunner] Zero-leakage single-plan prune active for combo="
                + combo + " (prunedAgents=" + prunedAgents + ")");
        }
        Set<String> actTypes = new HashSet<>();
        Set<String> observedModes = new HashSet<>(List.of("car", "pt", "walk", "bike", "ride"));
        Set<String> subpops = new LinkedHashSet<>();
        subpops.add(null);
        for (Person p : scenario.getPopulation().getPersons().values()) {
            Object sp = p.getAttributes().getAttribute("subpopulation");
            if (sp != null && !sp.toString().isEmpty()) {
                subpops.add(sp.toString());
            }
            for (Plan plan : p.getPlans()) {
                for (PlanElement pe : plan.getPlanElements()) {
                    if (pe instanceof Activity act) {
                        actTypes.add(act.getType());
                    } else if (pe instanceof Leg leg) {
                        if (leg.getMode() != null && !leg.getMode().isEmpty()) {
                            observedModes.add(leg.getMode());
                        }
                    }
                }
            }
        }
        // Ensure every non-car, non-pt observed mode has teleported routing params
        for (String m : observedModes) {
            if ("car".equals(m) || ("pt".equals(m) && config.transit().isUseTransit())) continue;
            if (!config.routing().getModeRoutingParams().containsKey(m)) {
                RoutingConfigGroup.TeleportedModeParams tp = new RoutingConfigGroup.TeleportedModeParams(m);
                tp.setTeleportedModeSpeed(6.5);
                tp.setBeelineDistanceFactor(1.3);
                config.routing().addModeRoutingParams(tp);
            }
        }
        for (String at : actTypes) {
            if (at.contains("interaction")) continue;
            ScoringConfigGroup.ActivityParams ap = new ScoringConfigGroup.ActivityParams(at);
            ap.setTypicalDuration(guessTypicalDuration(at));
            config.scoring().addActivityParams(ap);
        }
        for (String m : observedModes) {
            ScoringConfigGroup.ModeParams mp = new ScoringConfigGroup.ModeParams(m);
            if ("car".equals(m)) {
                mp.setConstant(carAsc);
                mp.setMarginalUtilityOfTraveling(-6.0);
                mp.setMonetaryDistanceRate(-0.0002);
            } else if ("pt".equals(m)) {
                mp.setConstant(ptAsc);
                mp.setMarginalUtilityOfTraveling(-6.0);
                mp.setMonetaryDistanceRate(-0.0001);
            } else if ("bike".equals(m)) {
                mp.setConstant(-1.5);
                mp.setMarginalUtilityOfTraveling(-6.0);
            } else if ("walk".equals(m)) {
                mp.setConstant(0.0);
                mp.setMarginalUtilityOfTraveling(-6.0);
            } else {
                mp.setConstant(-0.5);
                mp.setMarginalUtilityOfTraveling(-6.0);
            }
            config.scoring().addModeParams(mp);
        }

        // Replanning strategies strictly governed by R[01]D[01]M[01], registered for every subpopulation
        config.replanning().setMaxAgentPlanMemorySize(5);
        config.replanning().setFractionOfIterationsToDisableInnovation(0.8);
        if (combo.charAt(3) == '1') {
            config.timeAllocationMutator().setMutationRange(1800.0);
        }
        if (combo.charAt(5) == '1') {
            List<String> chainModes = new ArrayList<>(List.of("car"));
            List<String> allModes = new ArrayList<>(List.of("car", "walk", "bike"));
            if (observedModes.contains("pt")) allModes.add("pt");
            config.subtourModeChoice().setModes(allModes.toArray(new String[0]));
            config.subtourModeChoice().setChainBasedModes(chainModes.toArray(new String[0]));
        }
        for (String sp : subpops) {
            ReplanningConfigGroup.StrategySettings sel = new ReplanningConfigGroup.StrategySettings();
            sel.setStrategyName(DefaultPlanStrategiesModule.DefaultSelector.ChangeExpBeta.toString());
            sel.setWeight(0.7);
            if (sp != null) sel.setSubpopulation(sp);
            config.replanning().addStrategySettings(sel);

            if (combo.charAt(1) == '1') {
                ReplanningConfigGroup.StrategySettings rr = new ReplanningConfigGroup.StrategySettings();
                rr.setStrategyName(DefaultPlanStrategiesModule.DefaultStrategy.ReRoute.toString());
                rr.setWeight(0.15);
                if (sp != null) rr.setSubpopulation(sp);
                config.replanning().addStrategySettings(rr);
            }
            if (combo.charAt(3) == '1') {
                ReplanningConfigGroup.StrategySettings tm = new ReplanningConfigGroup.StrategySettings();
                tm.setStrategyName(DefaultPlanStrategiesModule.DefaultStrategy.TimeAllocationMutator.toString());
                tm.setWeight(0.10);
                if (sp != null) tm.setSubpopulation(sp);
                config.replanning().addStrategySettings(tm);
            }
            if (combo.charAt(5) == '1') {
                ReplanningConfigGroup.StrategySettings mc = new ReplanningConfigGroup.StrategySettings();
                mc.setStrategyName(DefaultPlanStrategiesModule.DefaultStrategy.SubtourModeChoice.toString());
                mc.setWeight(0.15);
                if (sp != null) mc.setSubpopulation(sp);
                config.replanning().addStrategySettings(mc);
            }
        }

        Controler controler = new Controler(scenario);
        Set<Id<Vehicle>> ptVehs = scenario.getTransitVehicles() != null
            ? scenario.getTransitVehicles().getVehicles().keySet()
            : Collections.emptySet();
        CoupledOfficialRestrictedScenario.FinalLinkAndPtMetrics metrics =
            new CoupledOfficialRestrictedScenario.FinalLinkAndPtMetrics(
                scenario.getNetwork(), Path.of(outputDir), iterations, ptVehs, combo
            );
        controler.addOverridingModule(new AbstractModule() {
            @Override public void install() {
                addEventHandlerBinding().toInstance(metrics);
                addControlerListenerBinding().toInstance(metrics);
                bind(AnalysisMainModeIdentifier.class).toInstance(tripElements -> {
                    List<String> modes = new ArrayList<>();
                    for (PlanElement pe : tripElements) {
                        if (pe instanceof Leg leg && leg.getMode() != null && !leg.getMode().isEmpty()) {
                            modes.add(leg.getMode());
                        }
                    }
                    if (modes.isEmpty()) return "walk";
                    for (String priority : List.of("pt", "car", "freight", "ride_taxi", "ride", "ride_school_bus", "bike")) {
                        if (modes.contains(priority)) return priority;
                    }
                    for (String m : modes) {
                        if (!m.contains("walk") && !m.contains("access_egress")) return m;
                    }
                    return modes.get(0);
                });
            }
        });
        controler.run();
    }
}
