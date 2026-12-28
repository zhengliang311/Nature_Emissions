param(
    [string]$JavaHome = $env:JAVA_HOME,
    [string]$JavaExe = $env:MATSIM_JAVA,
    [string]$JavacExe = $env:MATSIM_JAVAC,
    [string]$JarPath = "04_simulation_assets\matsim\open_berlin\repo\matsim-berlin-6.4-v6.0-350-g04d23cd.jar",
    [string]$SourcePath = "scripts\real_road_mapping\java\OpenBerlinB123Scenario.java",
    [string]$ClassesDir = "04_simulation_assets\matsim\open_berlin\cache\b123_wrapper_classes"
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($JavaHome)) {
    $localJavaHome = "D:\PyCharm 2025.2.5\jbr"
    if (Test-Path $localJavaHome) {
        $JavaHome = $localJavaHome
    }
}

if ([string]::IsNullOrWhiteSpace($JavacExe) -and -not [string]::IsNullOrWhiteSpace($JavaHome)) {
    $JavacExe = Join-Path $JavaHome "bin\javac.exe"
}
if ([string]::IsNullOrWhiteSpace($JavaExe) -and -not [string]::IsNullOrWhiteSpace($JavaHome)) {
    $JavaExe = Join-Path $JavaHome "bin\java.exe"
}

if ([string]::IsNullOrWhiteSpace($JavacExe) -or !(Test-Path $JavacExe)) {
    $javacCommand = Get-Command javac.exe -ErrorAction SilentlyContinue
    if (!$javacCommand) {
        $javacCommand = Get-Command javac -ErrorAction SilentlyContinue
    }
    if ($javacCommand) {
        $JavacExe = $javacCommand.Source
    }
}
if ([string]::IsNullOrWhiteSpace($JavaExe) -or !(Test-Path $JavaExe)) {
    $javaCommand = Get-Command java.exe -ErrorAction SilentlyContinue
    if (!$javaCommand) {
        $javaCommand = Get-Command java -ErrorAction SilentlyContinue
    }
    if ($javaCommand) {
        $JavaExe = $javaCommand.Source
    }
}

$javac = $JavacExe
$java = $JavaExe

if (!(Test-Path $javac)) {
    throw "Missing javac: $javac"
}
if (!(Test-Path $java)) {
    throw "Missing java: $java"
}
if (!(Test-Path $JarPath)) {
    throw "Missing Open Berlin jar: $JarPath"
}
if (!(Test-Path $SourcePath)) {
    throw "Missing wrapper source: $SourcePath"
}

New-Item -ItemType Directory -Force -Path $ClassesDir | Out-Null
$previousErrorActionPreference = $ErrorActionPreference
$ErrorActionPreference = "Continue"
$javacOutput = & $javac -cp $JarPath -d $ClassesDir $SourcePath 2>&1
$javacExitCode = $LASTEXITCODE
$ErrorActionPreference = $previousErrorActionPreference
if ($javacOutput) {
    $javacOutput | ForEach-Object { Write-Host $_ }
}
if ($javacExitCode -ne 0) {
    throw "javac failed with exit code $javacExitCode"
}

Write-Host "compiled=$ClassesDir"
Write-Host "help command:"
Write-Host "& `"$java`" -cp `"$ClassesDir;$JarPath`" OpenBerlinB123Scenario --help"
exit 0
