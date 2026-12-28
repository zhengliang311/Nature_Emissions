import org.matsim.application.MATSimApplication;
import org.matsim.contrib.bicycle.BicycleConfigGroup;
import org.matsim.contrib.emissions.utils.EmissionsConfigGroup;
import org.matsim.core.config.Config;
import org.matsim.core.config.ConfigUtils;
import org.matsim.core.controler.AbstractModule;
import org.matsim.core.controler.Controler;
import org.matsim.run.OpenBerlinScenario;
import org.matsim.simwrapper.SimWrapperConfigGroup;

import java.nio.file.Path;

public class OfficialCalibratedBaselineScenario extends OpenBerlinScenario {
    public static void main(String[] args) {
        MATSimApplication.execute(OfficialCalibratedBaselineScenario.class, args);
    }

    @Override
    protected Config prepareConfig(Config config) {
        // The published full output config already contains the calibrated preparation.
        ConfigUtils.addOrGetModule(config, SimWrapperConfigGroup.class);
        ConfigUtils.addOrGetModule(config, BicycleConfigGroup.class);
        ConfigUtils.addOrGetModule(config, EmissionsConfigGroup.class);
        return config;
    }

    @Override
    protected void prepareControler(Controler controler) {
        super.prepareControler(controler);
        NeutralBaselineScenario.CarActivity activity = new NeutralBaselineScenario.CarActivity(
            controler.getScenario().getNetwork(),
            Path.of(controler.getConfig().controller().getOutputDirectory(), "executed_car_activity.csv"),
            controler.getScenario().getTransitVehicles().getVehicles().keySet());
        controler.addOverridingModule(new AbstractModule() {
            @Override public void install() {
                addEventHandlerBinding().toInstance(activity);
                addControlerListenerBinding().toInstance(activity);
            }
        });
    }
}
