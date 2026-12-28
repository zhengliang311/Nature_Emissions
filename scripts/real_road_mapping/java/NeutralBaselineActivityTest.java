import org.matsim.api.core.v01.Id;
import org.matsim.api.core.v01.events.*;
import org.matsim.api.core.v01.network.Network;
import org.matsim.core.network.NetworkUtils;
import org.matsim.vehicles.Vehicle;
import java.nio.file.Path;
import java.util.Set;

public class NeutralBaselineActivityTest {
    public static void main(String[] args) {
        Network network = NetworkUtils.createNetwork();
        var factory = network.getFactory();
        var a = factory.createNode(Id.createNodeId("a"), new org.matsim.api.core.v01.Coord(0, 0));
        var b = factory.createNode(Id.createNodeId("b"), new org.matsim.api.core.v01.Coord(100, 0));
        var c = factory.createNode(Id.createNodeId("c"), new org.matsim.api.core.v01.Coord(300, 0));
        network.addNode(a); network.addNode(b); network.addNode(c);
        var first = factory.createLink(Id.createLinkId("first"), a, b); first.setLength(100);
        var last = factory.createLink(Id.createLinkId("last"), b, c); last.setLength(200);
        network.addLink(first); network.addLink(last);
        var vehicle = Id.create("car1", Vehicle.class);
        var person = Id.createPersonId("p1");
        var transitVehicle = Id.create("transit1", Vehicle.class);
        var transitDriver = Id.createPersonId("driver1");
        var stats = new NeutralBaselineScenario.CarActivity(network, Path.of(args[0]), Set.of(transitVehicle));
        stats.handleEvent(new VehicleEntersTrafficEvent(0, transitDriver, first.getId(), transitVehicle, "car", 0));
        stats.handleEvent(new LinkLeaveEvent(2, transitVehicle, first.getId()));
        stats.handleEvent(new PersonStuckEvent(3, transitDriver, first.getId(), "car"));
        if (stats.started != 0 || stats.distance != 0 || stats.stuckCar != 0 || stats.stuckAll != 1) {
            throw new AssertionError("Transit vehicles using networkMode car contaminated road-car activity");
        }
        stats.reset(0);
        stats.handleEvent(new VehicleEntersTrafficEvent(0, person, first.getId(), vehicle, "car", 0.5));
        stats.handleEvent(new LinkEnterEvent(0, vehicle, first.getId()));
        stats.handleEvent(new LinkLeaveEvent(2, vehicle, first.getId()));
        stats.handleEvent(new LinkEnterEvent(2, vehicle, last.getId()));
        stats.handleEvent(new VehicleLeavesTrafficEvent(10, person, last.getId(), vehicle, "car", 0.25));
        if (stats.distance != 100 || stats.completedTime != 10 || stats.completed != 1) {
            throw new AssertionError("Partial origin/destination links were not measured correctly");
        }
        stats.handleEvent(new VehicleEntersTrafficEvent(20, person, first.getId(), vehicle, "car", 0));
        stats.handleEvent(new LinkLeaveEvent(22, vehicle, first.getId()));
        stats.handleEvent(new LinkEnterEvent(22, vehicle, last.getId()));
        stats.handleEvent(new LinkLeaveEvent(25, vehicle, last.getId()));
        stats.handleEvent(new VehicleLeavesTrafficEvent(25, person, last.getId(), vehicle, "car", 1));
        if (stats.distance != 400 || stats.started != 2 || stats.completed != 2 || stats.completedTime != 15) {
            throw new AssertionError("The final link was double counted or vehicle reuse was lost");
        }
        stats.reset(1);
        if (stats.distance != 0 || !stats.active.isEmpty() || stats.completed != 0) {
            throw new AssertionError("Iteration state was not reset");
        }
        System.out.println("PASS: transit exclusion, partial links, arrival accounting, vehicle reuse, iteration reset");
    }
}
