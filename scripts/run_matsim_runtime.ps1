param(
    [string]$ConfigPath = "",
    [string]$WorkDir = "",
    [string]$MavenHome = "",
    [switch]$BuildOnly,
    [switch]$CheckRuntime,
    [switch]$SkipBuild
)

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = (Resolve-Path (Join-Path $scriptDir "..")).Path
$runnerDir = Join-Path $root "tools\matsim_runner"
$pom = Join-Path $runnerDir "pom.xml"
$jar = Join-Path $runnerDir "target\matsim-runner-0.1.0.jar"

$defaultJavaHome = "D:\PyCharm 2025.2.5\jbr"
if (-not $env:JAVA_HOME) {
    $env:JAVA_HOME = $defaultJavaHome
}

$javaExe = Join-Path $env:JAVA_HOME "bin\java.exe"
if (-not (Test-Path -LiteralPath $javaExe)) {
    throw "java.exe not found. Set JAVA_HOME or install a JDK. Tried: $javaExe"
}

$env:Path = (Join-Path $env:JAVA_HOME "bin") + [System.IO.Path]::PathSeparator + $env:Path

$mavenCandidates = New-Object System.Collections.Generic.List[string]
if ($MavenHome) {
    $mavenCandidates.Add((Join-Path $MavenHome "bin\mvn.cmd"))
}
$mavenCandidates.Add((Join-Path $root "tools\maven\apache-maven-3.9.11\bin\mvn.cmd"))

$pathMaven = Get-Command mvn -ErrorAction SilentlyContinue
if ($pathMaven) {
    $mavenCandidates.Add($pathMaven.Source)
}

$mvn = $null
foreach ($candidate in $mavenCandidates) {
    if ($candidate -and (Test-Path -LiteralPath $candidate)) {
        $mvn = $candidate
        break
    }
}

if (-not $SkipBuild) {
    if (-not $mvn) {
        throw "Maven not found. Expected local Maven at tools\maven\apache-maven-3.9.11 or pass -MavenHome."
    }

    & $mvn -f $pom -DskipTests package
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}

if ($BuildOnly) {
    exit 0
}

if (-not (Test-Path -LiteralPath $jar)) {
    throw "Runner jar was not produced: $jar"
}

if ($CheckRuntime) {
    & $javaExe -jar $jar --check-runtime
    exit $LASTEXITCODE
}

if (-not $ConfigPath) {
    throw "ConfigPath is required unless -BuildOnly or -CheckRuntime is used."
}

$resolvedConfig = (Resolve-Path -LiteralPath $ConfigPath).Path
if ($WorkDir) {
    $resolvedWorkDir = (Resolve-Path -LiteralPath $WorkDir).Path
} else {
    $resolvedWorkDir = $root
}

Push-Location $resolvedWorkDir
try {
    & $javaExe -jar $jar $resolvedConfig
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
