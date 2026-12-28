import org.matsim.application.MATSimApplication;
import org.matsim.core.config.Config;
import org.matsim.core.config.groups.ReplanningConfigGroup;
import org.matsim.core.config.groups.ScoringConfigGroup;
import org.matsim.core.replanning.strategies.DefaultPlanStrategiesModule;
import org.matsim.run.OpenBerlinScenario;
import picocli.CommandLine;

import java.util.ArrayList;
import java.util.List;

@CommandLine.Command(
    header = ":: Open Berlin B1/B2/B3 Behavior Wrapper ::",
    mixinStandardHelpOptions = true,
    showDefaultValues = true
)
public class OpenBerlinB123Scenario extends OpenBerlinScenario {

    @CommandLine.Option(
        names = "--behavior-variant",
        description = "Behavior ablation variant: B1 route only, B2 route plus departure time, B3 full behavior.",
        defaultValue = "B3"
    )
    private String behaviorVariant;

    @CommandLine.Option(
        names = "--mode-choice-weight-scale",
        description = "Multiplier for person SubtourModeChoice replanning weight. This changes search frequency, not calibrated demand-management strength.",
        defaultValue = "1.0"
    )
    private double modeChoiceWeightScale;

    @CommandLine.Option(
        names = "--car-mode-constant-offset",
        description = "Utility offset added to the car mode constant after Open Berlin config preparation. Negative values proxy parking/access/pricing cost.",
        defaultValue = "0.0"
    )
    private double carModeConstantOffset;

    public static void main(String[] args) {
        MATSimApplication.execute(OpenBerlinB123Scenario.class, args);
    }

    @Override
    protected Config prepareConfig(Config config) {
        Config prepared = super.prepareConfig(config);
        applyBehaviorAblation(prepared, behaviorVariant, modeChoiceWeightScale);
        applyCarCostProxy(prepared, carModeConstantOffset);
        return prepared;
    }

    private static void applyBehaviorAblation(Config config, String behaviorVariant, double modeChoiceWeightScale) {
        String variant = behaviorVariant.trim().toUpperCase();
        if (!List.of("B1", "B2", "B3").contains(variant)) {
            throw new IllegalArgumentException("Unsupported behavior variant: " + behaviorVariant);
        }
        if (modeChoiceWeightScale < 0.0) {
            throw new IllegalArgumentException("mode-choice-weight-scale must be non-negative: " + modeChoiceWeightScale);
        }

        List<ReplanningConfigGroup.StrategySettings> strategies =
            new ArrayList<>(config.replanning().getStrategySettings());
        config.replanning().clearStrategySettings();

        for (ReplanningConfigGroup.StrategySettings strategy : strategies) {
            if (keepStrategy(strategy, variant, modeChoiceWeightScale)) {
                scaleModeChoiceWeight(strategy, variant, modeChoiceWeightScale);
                config.replanning().addStrategySettings(strategy);
            }
        }
    }

    private static boolean keepStrategy(ReplanningConfigGroup.StrategySettings strategy, String variant, double modeChoiceWeightScale) {
        String subpopulation = strategy.getSubpopulation();
        String name = strategy.getStrategyName();

        if (!"person".equals(subpopulation)) {
            return true;
        }
        String timeAllocation = DefaultPlanStrategiesModule.DefaultStrategy.TimeAllocationMutator.toString();
        String subtourModeChoice = DefaultPlanStrategiesModule.DefaultStrategy.SubtourModeChoice.toString();
        if ("B1".equals(variant)) {
            return !timeAllocation.equals(name) && !subtourModeChoice.equals(name);
        }
        if ("B2".equals(variant)) {
            return !subtourModeChoice.equals(name);
        }
        if (subtourModeChoice.equals(name) && modeChoiceWeightScale == 0.0) {
            return false;
        }
        return true;
    }

    private static void scaleModeChoiceWeight(
        ReplanningConfigGroup.StrategySettings strategy,
        String variant,
        double modeChoiceWeightScale
    ) {
        if (!"B3".equals(variant)) {
            return;
        }
        if (!"person".equals(strategy.getSubpopulation())) {
            return;
        }
        String subtourModeChoice = DefaultPlanStrategiesModule.DefaultStrategy.SubtourModeChoice.toString();
        if (!subtourModeChoice.equals(strategy.getStrategyName())) {
            return;
        }
        strategy.setWeight(strategy.getWeight() * modeChoiceWeightScale);
    }

    private static void applyCarCostProxy(Config config, double carModeConstantOffset) {
        if (carModeConstantOffset == 0.0) {
            return;
        }
        ScoringConfigGroup.ModeParams car = config.scoring().getOrCreateModeParams("car");
        car.setConstant(car.getConstant() + carModeConstantOffset);
    }
}
