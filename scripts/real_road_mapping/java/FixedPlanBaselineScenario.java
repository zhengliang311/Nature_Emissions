import org.matsim.api.core.v01.Scenario;
import org.matsim.application.MATSimApplication;
import org.matsim.core.config.Config;
import org.matsim.core.config.groups.ReplanningConfigGroup;
import org.matsim.core.replanning.strategies.DefaultPlanStrategiesModule;

import java.util.ArrayList;

public class FixedPlanBaselineScenario extends NeutralBaselineScenario {
    public static void main(String[] args) {
        MATSimApplication.execute(FixedPlanBaselineScenario.class, args);
    }

    @Override
    protected Config prepareConfig(Config config) {
        Config prepared = super.prepareConfig(config);
        var settings = new ArrayList<>(prepared.replanning().getStrategySettings());
        prepared.replanning().clearStrategySettings();
        String selector = DefaultPlanStrategiesModule.DefaultSelector.ChangeExpBeta.toString();
        for (ReplanningConfigGroup.StrategySettings strategy : settings) {
            if (selector.equals(strategy.getStrategyName())) {
                prepared.replanning().addStrategySettings(strategy);
            }
        }
        return prepared;
    }

    @Override
    protected void prepareScenario(Scenario scenario) {
        super.prepareScenario(scenario);
        for (var person : scenario.getPopulation().getPersons().values()) {
            if (person.getPlans().size() != 1 || person.getSelectedPlan() == null) {
                throw new IllegalArgumentException("Fixed plans require one common selected initial plan per person: "
                    + person.getId());
            }
        }
    }
}
