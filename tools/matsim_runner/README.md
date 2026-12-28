# MATSim Runner

This directory contains the local MATSim runtime wrapper for the project.

The runner uses MATSim as a Maven dependency instead of modifying MATSim source code. It targets the official `org.matsim:matsim:2025.0` release and the MATSim Maven repository:

```xml
<repository>
  <id>matsim</id>
  <url>https://repo.matsim.org/repository/matsim/</url>
</repository>
```

Build and runtime entry point:

```powershell
.\scripts\run_matsim_runtime.ps1 -CheckRuntime
.\scripts\run_matsim_runtime.ps1 -CheckRuntime -SkipBuild
.\scripts\run_matsim_runtime.ps1 -ConfigPath .\path\to\config.xml
```

Use `-SkipBuild` after the shaded runner jar already exists. This avoids re-invoking Maven in restricted-network sessions.

The script uses `JAVA_HOME` if it is already set. Otherwise it falls back to the local PyCharm JBR path recorded in the project status:

```text
D:\PyCharm 2025.2.5\jbr
```

Local Maven is expected at:

```text
tools\maven\apache-maven-3.9.11
```

The Maven directory and runner build outputs are ignored by git.

MATSim `2026.0` was tested first, but it is compiled for a newer Java class-file level than the currently available JBR 21. The runner is therefore pinned to `2025.0` until a local JDK 25 runtime is installed or the main scenario requires a different version.

The shaded jar excludes ImageIO SPI service descriptors from third-party geospatial/image dependencies. Without this filter, JBR 21 can fail during MATSim startup while initializing optional JAI image providers.
