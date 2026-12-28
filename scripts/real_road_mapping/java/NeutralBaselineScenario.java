import org.matsim.application.MATSimApplication;
import org.matsim.api.core.v01.Id;
import org.matsim.api.core.v01.events.*;
import org.matsim.api.core.v01.events.handler.*;
import org.matsim.api.core.v01.network.Link;
import org.matsim.api.core.v01.network.Network;
import org.matsim.vehicles.Vehicle;
import org.matsim.core.controler.AbstractModule;
import org.matsim.core.controler.Controler;
import org.matsim.core.controler.events.IterationEndsEvent;
import org.matsim.core.controler.listener.IterationEndsListener;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.HashSet;

public class NeutralBaselineScenario extends OpenBerlinB123Scenario {
    public static void main(String[] args) {
        MATSimApplication.execute(NeutralBaselineScenario.class, args);
    }

    @Override
    protected void prepareControler(Controler controler) {
        super.prepareControler(controler);
        CarActivity activity = new CarActivity(controler.getScenario().getNetwork(),
            Path.of(controler.getConfig().controller().getOutputDirectory(), "executed_car_activity.csv"),
            controler.getScenario().getTransitVehicles().getVehicles().keySet());
        controler.addOverridingModule(new AbstractModule() {
            @Override public void install() {
                addEventHandlerBinding().toInstance(activity);
                addControlerListenerBinding().toInstance(activity);
            }
        });
    }

    static final class CarActivity implements VehicleEntersTrafficEventHandler,
        VehicleLeavesTrafficEventHandler, LinkEnterEventHandler, LinkLeaveEventHandler, PersonStuckEventHandler,
        IterationEndsListener {
        final Network network;
        final Path output;
        final Set<Id<Vehicle>> transitVehicles;
        final Set<Id<org.matsim.api.core.v01.population.Person>> transitDrivers = new HashSet<>();
        final Map<Id<Vehicle>, Trip> active = new HashMap<>();
        int started, completed, stuckCar, stuckAll;
        double distance, completedTime;

        CarActivity(Network network, Path output, Set<Id<Vehicle>> transitVehicles) {
            this.network = network; this.output = output; this.transitVehicles = transitVehicles;
        }

        static final class Trip {
            final double start;
            Id<Link> link;
            double position;
            Trip(double start, Id<Link> link, double position) {
                this.start = start; this.link = link; this.position = position;
            }
        }

        @Override public void reset(int iteration) {
            active.clear(); started = 0; completed = 0; stuckCar = 0; stuckAll = 0;
            transitDrivers.clear();
            distance = 0; completedTime = 0;
        }

        @Override public void handleEvent(VehicleEntersTrafficEvent event) {
            if (transitVehicles.contains(event.getVehicleId())) {
                transitDrivers.add(event.getPersonId());
                return;
            }
            if ("car".equals(event.getNetworkMode())) {
                active.put(event.getVehicleId(), new Trip(event.getTime(), event.getLinkId(),
                    event.getRelativePositionOnLink()));
                started++;
            }
        }

        @Override public void handleEvent(LinkEnterEvent event) {
            Trip trip = active.get(event.getVehicleId());
            if (trip != null && !event.getLinkId().equals(trip.link)) {
                trip.link = event.getLinkId(); trip.position = 0;
            }
        }

        @Override public void handleEvent(LinkLeaveEvent event) {
            Trip trip = active.get(event.getVehicleId());
            if (trip != null) {
                distance += network.getLinks().get(event.getLinkId()).getLength() * (1 - trip.position);
                trip.link = null; trip.position = 0;
            }
        }

        @Override public void handleEvent(VehicleLeavesTrafficEvent event) {
            Trip trip = active.remove(event.getVehicleId());
            if (trip != null) {
                if (trip.link != null) {
                    distance += network.getLinks().get(event.getLinkId()).getLength()
                        * (event.getRelativePositionOnLink() - trip.position);
                }
                completedTime += event.getTime() - trip.start;
                completed++;
            }
        }

        @Override public void handleEvent(PersonStuckEvent event) {
            stuckAll++;
            if ("car".equals(event.getLegMode()) && !transitDrivers.contains(event.getPersonId())) { stuckCar++; }
        }

        @Override public void notifyIterationEnds(IterationEndsEvent event) {
            try {
                if (!Files.exists(output)) {
                    Files.writeString(output, "iteration,started_car_episodes,ended_car_episodes,"
                        + "active_car_episodes_at_end,executed_car_km,ended_car_time_s,mean_ended_car_time_s,"
                        + "car_stuck_events,all_stuck_events\n");
                }
                Files.writeString(output, String.format(Locale.ROOT, "%d,%d,%d,%d,%.9f,%.9f,%.9f,%d,%d%n",
                    event.getIteration(), started, completed, active.size(), distance / 1000,
                    completedTime, completed == 0 ? Double.NaN : completedTime / completed, stuckCar, stuckAll),
                    StandardOpenOption.APPEND);
            } catch (IOException e) { throw new UncheckedIOException(e); }
        }
    }
}
