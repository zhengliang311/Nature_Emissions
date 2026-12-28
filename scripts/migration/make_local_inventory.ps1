param(
    [string]$ProjectRoot = "E:\papers\Nature_Emissions",
    [string]$OutDir = "99_archive\migration_311linux",
    [switch]$WithSha256
)

$ErrorActionPreference = "Stop"

$absProjectRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
$absOutDir = Join-Path $absProjectRoot $OutDir
New-Item -ItemType Directory -Force -Path $absOutDir | Out-Null

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"

$topDirs = Get-ChildItem -LiteralPath $absProjectRoot -Directory -Force | ForEach-Object {
    $bytes = (Get-ChildItem -LiteralPath $_.FullName -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
    [pscustomobject]@{
        name = $_.Name
        path = $_.FullName
        bytes = [int64]$bytes
        size_gb = [math]::Round($bytes / 1GB, 6)
    }
}

$topDirs |
    Sort-Object bytes -Descending |
    Export-Csv -NoTypeInformation -Encoding UTF8 -Path (Join-Path $absOutDir "local_top_directories_$timestamp.csv")

$files = Get-ChildItem -LiteralPath $absProjectRoot -Recurse -File -Force -ErrorAction SilentlyContinue | ForEach-Object {
    $rel = $_.FullName.Substring($absProjectRoot.Length).TrimStart("\")
    [pscustomobject]@{
        relative_path = $rel
        bytes = [int64]$_.Length
        last_write_time = $_.LastWriteTimeUtc.ToString("o")
    }
}

$files | Export-Csv -NoTypeInformation -Encoding UTF8 -Path (Join-Path $absOutDir "local_file_manifest_$timestamp.csv")

if ($WithSha256) {
    $hashRows = foreach ($file in Get-ChildItem -LiteralPath $absProjectRoot -Recurse -File -Force -ErrorAction SilentlyContinue) {
        $rel = $file.FullName.Substring($absProjectRoot.Length).TrimStart("\")
        $hash = Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256
        [pscustomobject]@{
            relative_path = $rel
            bytes = [int64]$file.Length
            sha256 = $hash.Hash.ToLowerInvariant()
        }
    }
    $hashRows | Export-Csv -NoTypeInformation -Encoding UTF8 -Path (Join-Path $absOutDir "local_sha256_manifest_$timestamp.csv")
}

$totalBytes = ($files | Measure-Object bytes -Sum).Sum
$summary = [pscustomobject]@{
    project_root = $absProjectRoot
    generated_at = (Get-Date).ToUniversalTime().ToString("o")
    file_count = ($files | Measure-Object).Count
    total_bytes = [int64]$totalBytes
    total_gb = [math]::Round($totalBytes / 1GB, 6)
    sha256_included = [bool]$WithSha256
}

$summary | ConvertTo-Json -Depth 3 | Set-Content -Encoding UTF8 -Path (Join-Path $absOutDir "local_inventory_summary_$timestamp.json")
$summary
