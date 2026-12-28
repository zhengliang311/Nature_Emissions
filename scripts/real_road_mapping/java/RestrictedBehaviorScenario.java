import org.matsim.api.core.v01.Scenario;
import org.matsim.api.core.v01.Id;
import org.matsim.api.core.v01.network.Link;
import org.matsim.api.core.v01.population.Person;
import org.matsim.api.core.v01.population.Plan;
import org.matsim.api.core.v01.population.Leg;
import org.matsim.api.core.v01.population.PlanElement;
import org.matsim.application.MATSimApplication;
import org.matsim.core.config.Config;
import org.matsim.core.controler.AbstractModule;
import org.matsim.core.controler.Controler;
import org.matsim.core.population.algorithms.PermissibleModesCalculator;
import org.matsim.core.population.routes.NetworkRoute;
import org.matsim.core.replanning.PlanStrategy;
import org.matsim.core.replanning.PlanStrategyImpl;
import org.matsim.core.replanning.modules.AbstractMultithreadedModule;
import org.matsim.core.replanning.modules.SubtourModeChoice;
import org.matsim.core.replanning.selectors.RandomPlanSelector;
import org.matsim.core.replanning.strategies.DefaultPlanStrategiesModule;
import org.matsim.core.router.TripRouter;
import org.matsim.core.router.PlanRouter;
import org.matsim.core.router.TripStructureUtils;
import org.matsim.core.router.util.TravelTime;
import org.matsim.core.utils.timing.TimeInterpretation;
import org.matsim.core.utils.timing.TimeTracker;
import org.matsim.facilities.FacilitiesUtils;
import jakarta.inject.Inject;
import jakarta.inject.Provider;
import jakarta.inject.Singleton;
import picocli.CommandLine;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class RestrictedBehaviorScenario extends NeutralBaselineScenario {
    @CommandLine.Option(names = "--behavior-combination", required = true)
    private String combination;

    public static void main(String[] args) {
        MATSimApplication.execute(RestrictedBehaviorScenario.class, args);
    }

    @Override
    protected Config prepareConfig(Config config) {
        if (!combination.matches("R[01]D[01]M[01]")) {
            throw new IllegalArgumentException("Expected R0D0M0 through R1D1M1");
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
                    bind(RoadPathMemory.class);
                    addPlanStrategyBinding(DefaultPlanStrategiesModule.DefaultStrategy.SubtourModeChoice.toString())
                        .toProvider(FixedRoadModeChoice.class);
                }
            });
        }
    }

    public static final class FixedRoadModeChoice implements Provider<PlanStrategy> {
        @Inject Config config;
        @Inject Provider<TripRouter> routers;
        @Inject PermissibleModesCalculator permissibleModes;
        @Inject TimeInterpretation timeInterpretation;
        @Inject RoadPathMemory memory;

        @Override public PlanStrategy get() {
            var builder = new PlanStrategyImpl.Builder(new RandomPlanSelector<Plan, Person>());
            builder.addStrategyModule(new SubtourModeChoice(config.global(), config.subtourModeChoice(), permissibleModes));
            builder.addStrategyModule(new AbstractMultithreadedModule(config.global()) {
                @Override public org.matsim.core.population.algorithms.PlanAlgorithm getPlanAlgoInstance() {
                    TripRouter router = routers.get();
                    return plan -> memory.route(plan, router, timeInterpretation);
                }
            });
            return builder.build();
        }
    }

    // Freeze each trip/mode's road geometry, including a return to an earlier mode.
    // Timetable/generic routes remain time-dependent; a new mode first uses the native router.
    // All registered mode-choice strategies in the controller share this memory.
    @Singleton
    static final class RoadPathMemory {
        record RoadPath(String legMode, Id<Link> start, List<Id<Link>> links, Id<Link> end, double distance) {
            static RoadPath of(org.matsim.api.core.v01.population.Leg leg) {
                NetworkRoute route = (NetworkRoute) leg.getRoute();
                return new RoadPath(leg.getMode(), route.getStartLinkId(), List.copyOf(route.getLinkIds()),
                    route.getEndLinkId(), route.getDistance());
            }
        }
        final Map<Id<Person>, List<Map<String, List<RoadPath>>>> paths = new HashMap<>();
        final Scenario scenario;
        final Map<String, TravelTime> travelTimes;

        @Inject RoadPathMemory(Scenario scenario, Map<String, TravelTime> travelTimes) {
            this.scenario = scenario;
            this.travelTimes = travelTimes;
            for (Person person : scenario.getPopulation().getPersons().values()) {
                List<Map<String, List<RoadPath>>> trips = new ArrayList<>();
                for (var trip : TripStructureUtils.getTrips(person.getSelectedPlan())) {
                    Map<String, List<RoadPath>> modes = new HashMap<>();
                    modes.put(mode(trip), roadPaths(trip));
                    trips.add(modes);
                }
                paths.put(person.getId(), trips);
            }
        }

        static String mode(TripStructureUtils.Trip trip) {
            return TripStructureUtils.getRoutingModeIdentifier().identifyMainMode(trip.getTripElements());
        }

        static List<RoadPath> roadPaths(TripStructureUtils.Trip trip) {
            return trip.getLegsOnly().stream().filter(leg -> leg.getRoute() instanceof NetworkRoute)
                .map(RoadPath::of).toList();
        }

        void route(Plan plan, TripRouter router, TimeInterpretation interpretation) {
            var trips = TripStructureUtils.getTrips(plan);
            var stored = paths.get(plan.getPerson().getId());
            if (trips.size() != stored.size()) {
                throw new IllegalStateException("Mode choice changed the main trip count: " + plan.getPerson().getId());
            }
            TimeTracker clock = new TimeTracker(interpretation);
            for (int i = 0; i < trips.size(); i++) {
                var trip = trips.get(i);
                clock.addActivity(trip.getOriginActivity());
                String mode = mode(trip);
                var routed = router.calcRoute(mode,
                    FacilitiesUtils.toFacility(trip.getOriginActivity(), scenario.getActivityFacilities()),
                    FacilitiesUtils.toFacility(trip.getDestinationActivity(), scenario.getActivityFacilities()),
                    clock.getTime().seconds(), plan.getPerson(), trip.getTripAttributes());
                PlanRouter.putVehicleFromOldTripIntoNewTripIfMeaningful(trip, routed);
                restoreRoads(plan.getPerson(), i, mode, routed, clock.getTime().seconds(), interpretation);
                TripRouter.insertTrip(plan, trip.getOriginActivity(), routed, trip.getDestinationActivity());
                clock.addElements(routed);
            }
        }

        void restoreRoads(Person person, int tripIndex, String mode, List<? extends PlanElement> elements,
                          double departureTime, TimeInterpretation interpretation) {
            var roads = TripStructureUtils.getLegs(elements).stream()
                .filter(leg -> leg.getRoute() instanceof NetworkRoute).toList();
            var previous = paths.get(person.getId()).get(tripIndex)
                .putIfAbsent(mode, roads.stream().map(RoadPath::of).toList());
            if (previous == null || previous.isEmpty()) return;
            if (previous.size() != roads.size()) {
                throw new IllegalStateException("A previously used mode changed its road-leg structure");
            }
            for (int j = 0; j < roads.size(); j++) {
                var leg = roads.get(j);
                var path = previous.get(j);
                if (!path.legMode().equals(leg.getMode())) {
                    throw new IllegalStateException("A previously used mode changed its road-leg mode");
                }
                NetworkRoute route = (NetworkRoute) leg.getRoute();
                route.setLinkIds(path.start(), path.links(), path.end());
                route.setDistance(path.distance());
                route.setTravelCost(Double.NaN);
            }
            TimeTracker clock = new TimeTracker(interpretation);
            clock.setTime(departureTime);
            for (var element : elements) {
                if (element instanceof Leg leg) {
                    leg.setDepartureTime(clock.getTime().seconds());
                    if (leg.getRoute() instanceof NetworkRoute road) {
                        retime(person, leg, road, clock.getTime().seconds());
                    }
                }
                clock.addElement(element);
            }
        }

        void retime(Person person, Leg leg, NetworkRoute route, double departureTime) {
            var vehicle = scenario.getVehicles().getVehicles().get(route.getVehicleId());
            TravelTime travelTime = travelTimes.get(leg.getMode());
            if (travelTime == null || vehicle == null) {
                throw new IllegalStateException("Native network-mode time/vehicle binding is missing: " + leg.getMode());
            }
            double time = departureTime;
            for (Id<Link> id : route.getLinkIds()) {
                time += travelTime.getLinkTravelTime(scenario.getNetwork().getLinks().get(id), time, person, vehicle);
            }
            // Match the configured access/egress router: interior time on the leg,
            // plus full free-flow end-link time in the route metadata, integer seconds.
            double endTime = 0;
            if (!route.getStartLinkId().equals(route.getEndLinkId()) || !route.getLinkIds().isEmpty()) {
                Link end = scenario.getNetwork().getLinks().get(route.getEndLinkId());
                endTime = end.getLength() / Math.min(vehicle.getType().getMaximumVelocity(), end.getFreespeed());
            }
            leg.setTravelTime((int) (time - departureTime));
            route.setTravelTime((int) (time - departureTime + endTime));
        }
    }

    @Override
    protected void prepareScenario(Scenario scenario) {
        super.prepareScenario(scenario);
        for (var person : scenario.getPopulation().getPersons().values()) {
            if (person.getPlans().size() != 1 || person.getSelectedPlan() == null) {
                throw new IllegalArgumentException("One common selected initial plan is required: " + person.getId());
            }
        }
    }
}
