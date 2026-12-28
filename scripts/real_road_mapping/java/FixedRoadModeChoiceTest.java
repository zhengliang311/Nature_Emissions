import org.matsim.api.core.v01.Id;
import org.matsim.api.core.v01.Scenario;
import org.matsim.api.core.v01.Coord;
import org.matsim.api.core.v01.population.Leg;
import org.matsim.api.core.v01.population.Person;
import org.matsim.api.core.v01.population.Plan;
import org.matsim.core.config.ConfigUtils;
import org.matsim.core.population.PopulationUtils;
import org.matsim.core.population.routes.NetworkRoute;
import org.matsim.core.population.routes.RouteUtils;
import org.matsim.core.router.TripStructureUtils;
import org.matsim.core.scenario.ScenarioUtils;
import org.matsim.core.router.util.TravelTime;
import org.matsim.core.utils.timing.TimeInterpretation;
import org.matsim.vehicles.VehicleUtils;

import java.util.List;
import java.util.Map;
import com.google.inject.AbstractModule;
import com.google.inject.Guice;
import com.google.inject.TypeLiteral;

public class FixedRoadModeChoiceTest {
    static Plan trip(Person person, String mode, String middle) {
        Plan plan = PopulationUtils.createPlan(person);
        var home = PopulationUtils.createActivityFromLinkId("home", Id.createLinkId("a"));
        home.setEndTime(28800);
        plan.addActivity(home);
        Leg leg = PopulationUtils.createLeg(mode);
        TripStructureUtils.setRoutingMode(leg, mode);
        NetworkRoute route = RouteUtils.createLinkNetworkRouteImpl(Id.createLinkId("a"), Id.createLinkId("c"));
        route.setLinkIds(Id.createLinkId("a"), List.of(Id.createLinkId(middle)), Id.createLinkId("c"));
        route.setDistance(300);
        route.setTravelTime(100);
        route.setVehicleId(Id.createVehicleId(mode));
        leg.setRoute(route);
        leg.setDepartureTime(28800);
        leg.setTravelTime(100);
        plan.addLeg(leg);
        plan.addActivity(PopulationUtils.createActivityFromLinkId("work", Id.createLinkId("c")));
        return plan;
    }

    static void require(boolean result, String message) {
        if (!result) throw new AssertionError(message);
    }

    static String middle(Plan plan) {
        return ((NetworkRoute) TripStructureUtils.getLegs(plan).get(0).getRoute()).getLinkIds().get(0).toString();
    }

    public static void main(String[] args) {
        Scenario scenario = ScenarioUtils.createScenario(ConfigUtils.createConfig());
        var network = scenario.getNetwork();
        var from = network.getFactory().createNode(Id.createNodeId("from"), new Coord(0, 0));
        var to = network.getFactory().createNode(Id.createNodeId("to"), new Coord(100, 0));
        network.addNode(from);
        network.addNode(to);
        for (String id : List.of("a", "b", "c", "detour", "bike_first", "bike_detour", "car_return_detour")) {
            var link = network.getFactory().createLink(Id.createLinkId(id), from, to);
            link.setLength(100);
            link.setFreespeed(20);
            network.addLink(link);
        }
        for (String mode : List.of("car", "bike")) {
            var type = VehicleUtils.createVehicleType(Id.create(mode, org.matsim.vehicles.VehicleType.class));
            type.setMaximumVelocity(mode.equals("car") ? 10 : 5);
            scenario.getVehicles().addVehicleType(type);
            scenario.getVehicles().addVehicle(VehicleUtils.createVehicle(Id.createVehicleId(mode), type));
        }
        Map<String, TravelTime> times = Map.of("car", (link, time, person, vehicle) -> 4,
                                               "bike", (link, time, person, vehicle) -> 8);
        Person person = scenario.getPopulation().getFactory().createPerson(Id.createPersonId("one"));
        Plan initial = trip(person, "car", "b");
        person.addPlan(initial);
        person.setSelectedPlan(initial);
        scenario.getPopulation().addPerson(person);
        var injector = Guice.createInjector(new AbstractModule() {
            @Override protected void configure() {
                binder().requireExplicitBindings();
                bind(Scenario.class).toInstance(scenario);
                bind(new TypeLiteral<Map<String, TravelTime>>() {}).toInstance(times);
                bind(RestrictedBehaviorScenario.RoadPathMemory.class);
            }
        });
        var memory = injector.getInstance(RestrictedBehaviorScenario.RoadPathMemory.class);
        var otherStrategyMemory = injector.getInstance(RestrictedBehaviorScenario.RoadPathMemory.class);
        require(memory == otherStrategyMemory, "All mode-choice strategy registrations must share path memory");
        Plan unchanged = trip(person, "car", "detour");
        restore(memory, unchanged, scenario);
        require(middle(unchanged).equals("b"), "Unchanged car path must be retained");
        require(TripStructureUtils.getActivities(unchanged,
            TripStructureUtils.StageActivityHandling.ExcludeStageActivities).get(0).getEndTime().seconds() == 28800,
            "Main activity time must be retained");
        require(TripStructureUtils.getLegs(unchanged).get(0).getTravelTime().seconds() == 4,
            "Leg travel time must be recomputed on the fixed interior path");
        require(TripStructureUtils.getLegs(unchanged).get(0).getRoute().getTravelTime().seconds() == 14,
            "Route metadata must include the native end-link convention");
        Plan firstBike = trip(person, "bike", "bike_first");
        restore(memory, firstBike, scenario);
        require(middle(firstBike).equals("bike_first"), "First new mode keeps its native generated path");
        Plan repeatedBike = trip(person, "bike", "bike_detour");
        restore(otherStrategyMemory, repeatedBike, scenario);
        require(middle(repeatedBike).equals("bike_first"), "Repeated new mode must not acquire route innovation");
        require(TripStructureUtils.getLegs(repeatedBike).get(0).getTravelTime().seconds() == 8,
            "A network-routed teleported mode must retain a defined mode-specific time");
        require(TripStructureUtils.getLegs(repeatedBike).get(0).getRoute().getTravelTime().seconds() == 28,
            "End-link time must respect the mode vehicle's maximum velocity");
        Plan backToCar = trip(person, "car", "car_return_detour");
        restore(memory, backToCar, scenario);
        require(middle(backToCar).equals("b"), "Return to the initial mode must reuse its initial path");
        require(middle(initial).equals("b"), "Saved initial plan must not be mutated");
        System.out.println("Fixed road mode-choice tests passed");
    }

    static void restore(RestrictedBehaviorScenario.RoadPathMemory memory, Plan plan, Scenario scenario) {
        var trip = TripStructureUtils.getTrips(plan).get(0);
        memory.restoreRoads(plan.getPerson(), 0, RestrictedBehaviorScenario.RoadPathMemory.mode(trip),
            trip.getTripElements(), 28800, TimeInterpretation.create(scenario.getConfig()));
    }
}
