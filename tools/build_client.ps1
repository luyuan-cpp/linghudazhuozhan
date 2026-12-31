param(
    [ValidateSet("Windows64", "WebGL", "VerifyOnly")]
    [string]$Target = "Windows64",
    [string]$UnityPath = "",
    [ValidateSet("dao_q", "coc_cartoon", "native")]
    [string]$DefaultTheme,
    [ValidateSet("landscape", "portrait", "both")]
    [string]$Orientation,
    [switch]$SkipArtSync
)
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$clientDir = Join-Path $root "client"
$logDir = Join-Path $root ".local\logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

$themeArgs = @()
if ($DefaultTheme) { $themeArgs += @("-DefaultTheme", $DefaultTheme) }
if ($Orientation) { $themeArgs += @("-Orientation", $Orientation) }
python (Join-Path $root "tools/build_theme_packs.py") @themeArgs
if ($LASTEXITCODE -ne 0) { throw "Theme staging failed. Check approvals and city mapping." }

if (-not $SkipArtSync) {
    Write-Output "[1/3] Syncing art & verifying <4MiB CDN boot package..."
    python (Join-Path $root "tools\sync_art_to_unity.py")
    if ($LASTEXITCODE -ne 0) { throw "sync_art_to_unity.py failed" }
    python (Join-Path $root "tools\build_cdn_bundles.py")
    if ($LASTEXITCODE -ne 0) { throw "build_cdn_bundles.py failed" }
}

if ([string]::IsNullOrWhiteSpace($UnityPath) -and -not [string]::IsNullOrWhiteSpace($env:UNITY_EDITOR_EXE) -and (Test-Path $env:UNITY_EDITOR_EXE)) {
    $UnityPath = $env:UNITY_EDITOR_EXE
}

if ([string]::IsNullOrWhiteSpace($UnityPath)) {
    $roots = New-Object System.Collections.Generic.List[string]
    $hubSecondary = Join-Path $env:APPDATA "UnityHub\secondaryInstallPath.json"
    if (Test-Path $hubSecondary) {
        try {
            $sec = (Get-Content $hubSecondary -Raw | ConvertFrom-Json)
            if ($sec -is [string] -and (Test-Path $sec)) { $roots.Add($sec) }
        } catch {}
    }
    if (-not [string]::IsNullOrWhiteSpace($env:UNITY_HUB_EDITORS_DIR)) { $roots.Add($env:UNITY_HUB_EDITORS_DIR) }
    $roots.Add((Join-Path $env:ProgramFiles "Unity\Hub\Editor"))
    foreach ($d in Get-PSDrive -PSProvider FileSystem) {
        $roots.Add((Join-Path $d.Root "Unity\Hub\Editor"))
    }
    $found = @()
    foreach ($r in ($roots | Select-Object -Unique)) {
        if (-not (Test-Path $r)) { continue }
        foreach ($dir in Get-ChildItem -Path $r -Directory -ErrorAction SilentlyContinue) {
            $exe = Join-Path $dir.FullName "Editor\Unity.exe"
            if (Test-Path $exe) { $found += [PSCustomObject]@{ Name = $dir.Name; Exe = $exe } }
        }
    }
    $pick = ($found | Where-Object { $_.Name -like "7000.*" } | Sort-Object Name -Descending | Select-Object -First 1)
    if (-not $pick) { $pick = ($found | Sort-Object Name -Descending | Select-Object -First 1) }
    if ($pick) { $UnityPath = $pick.Exe }
}

if ([string]::IsNullOrWhiteSpace($UnityPath) -or -not (Test-Path $UnityPath)) {
    throw "Unity Editor not found. Set UNITY_EDITOR_EXE or pass -UnityPath <path-to-Unity.exe>."
}

$method = switch ($Target) {
    "Windows64"  { "Linghu.Editor.LinghuSceneAndVerifyBuilder.BuildWindows64" }
    "WebGL"      { "Linghu.Editor.LinghuSceneAndVerifyBuilder.BuildWebGL" }
    "VerifyOnly" { "Linghu.Editor.LinghuSceneAndVerifyBuilder.BuildAndVerifyBatch" }
}
$logFile = Join-Path $logDir "unity_build_$Target.log"
Write-Output "[2/3] Running Unity ($UnityPath) -> $method ..."
$editorArgs = @(
    "-batchmode", "-nographics", "-quit",
    "-projectPath", ("`"" + $clientDir + "`""),
    "-executeMethod", $method,
    "-logFile", ("`"" + $logFile + "`"")
)
if ($Target -eq "WebGL") { $editorArgs += @("-buildTarget", "WebGL") }
if ($Target -eq "Windows64") { $editorArgs += @("-buildTarget", "Win64") }
$proc = Start-Process -FilePath $UnityPath -WindowStyle Hidden -ArgumentList $editorArgs -Wait -PassThru

Write-Output "[3/3] Unity exited with code $($proc.ExitCode). Log: $logFile"
$reportPath = Join-Path $clientDir "IntegrationReports\unity_batch_verification.json"
if (Test-Path $reportPath) {
    Get-Content $reportPath
}
if ($proc.ExitCode -ne 0) {
    Write-Output "--- Last 60 log lines ---"
    Get-Content $logFile -Tail 60
    exit $proc.ExitCode
}
if ($Target -eq "WebGL") {
    $webDir = Join-Path $root ".local/build/webgl"
    python (Join-Path $root "tools/verify_webgl.py") --source $webDir --publish-local
    if ($LASTEXITCODE -ne 0) { throw "WebGL distribution validation failed. See .local/webgl_report.json." }
}
if ($Target -eq "Windows64") {
    $outExe = Join-Path $root ".local\build\windows64\LinghuDazhuozhan.exe"
    if (-not (Test-Path $outExe)) { throw "Expected executable missing: $outExe" }
    $info = Get-Item $outExe
    Write-Output "BUILD_WIN64_OK exe=$($info.FullName) bytes=$($info.Length)"
}
