package org.natureemissions.matsim;

import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

import org.matsim.api.core.v01.Scenario;
import org.matsim.core.config.Config;
import org.matsim.core.config.ConfigUtils;
import org.matsim.core.controler.Controler;
import org.matsim.core.scenario.ScenarioUtils;

public final class RunMatsimConfig {
    private RunMatsimConfig() {
    }

    public static void main(String[] args) {
        if (args.length == 1 && "--check-runtime".equals(args[0])) {
            String version = Controler.class.getPackage().getImplementationVersion();
            System.out.println("MATSim runtime available. Implementation version: " + valueOrUnknown(version));
            return;
        }

        if (args.length != 1 || "--help".equals(args[0]) || "-h".equals(args[0])) {
            printUsage();
            return;
        }

        Path configPath = Paths.get(args[0]).toAbsolutePath().normalize();
        if (!Files.isRegularFile(configPath)) {
            throw new IllegalArgumentException("Config file does not exist: " + configPath);
        }

        System.out.println("Loading MATSim config: " + configPath);
        Config config = ConfigUtils.loadConfig(configPath.toString());
        Scenario scenario = ScenarioUtils.loadScenario(config);
        Controler controler = new Controler(scenario);
        controler.run();
    }

    private static String valueOrUnknown(String value) {
        return value == null || value.isBlank() ? "unknown" : value;
    }

    private static void printUsage() {
        System.out.println("Usage:");
        System.out.println("  java -jar matsim-runner-0.1.0.jar --check-runtime");
        System.out.println("  java -jar matsim-runner-0.1.0.jar <path-to-matsim-config.xml>");
    }
}
