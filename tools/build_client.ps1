param(
    [ValidateSet("Windows64", "WebGL", "WebTown", "WebGLFull", "VerifyOnly", "CaptureUI")]
    [string]$Target = "Windows64",
    [string]$UnityPath = "",
    [ValidateSet("dao_q", "coc_cartoon", "native")]
    [string]$DefaultTheme,
    [ValidateSet("landscape", "portrait", "both")]
    [string]$Orientation,
    [string]$CityCdnBase = $env:LH_CITY_CDN_BASE,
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

if (-not $SkipArtSync -and $Target -ne "WebTown") {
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

if ($Target -in @("WebGL", "WebTown")) {
    Write-Output "Building playable WebGL town (4 MiB hard limit)..."
    $previousCdn = $env:LH_CITY_CDN_BASE
    try {
        $env:LH_CITY_CDN_BASE = $CityCdnBase
        python (Join-Path $root "tools/build_town.py") --unity $UnityPath
    } finally {
        $env:LH_CITY_CDN_BASE = $previousCdn
    }
    if ($LASTEXITCODE -ne 0) { throw "Town build failed. Check .local/town/build.log and the WebGL budget." }
    if ($Target -eq "WebTown") { return }
}

if ($Target -in @("WebGL", "WebGLFull")) {
    $fullArgs = @((Join-Path $root "tools/build_full.py"), "--unity", $UnityPath)
    if ($CityCdnBase) { $fullArgs += @("--cdn", $CityCdnBase) }
    python @fullArgs
    if ($LASTEXITCODE -ne 0) { throw "Split Unity build failed. Check .local/webcheck/split.log." }
    python (Join-Path $root "tools/verify_full.py")
    if ($LASTEXITCODE -ne 0) { throw "Feature archives did not match the source art." }
    $webDir = Join-Path $root ".local/webcheck/.local/build/webgl"
    python (Join-Path $root "tools/verify_webgl.py") --source $webDir --publish-full
    if ($LASTEXITCODE -ne 0) { throw "Full Unity client validation failed. See .local/webgl_full_report.json." }
    return
}

$method = switch ($Target) {
    "Windows64"  { "Linghu.Editor.LinghuSceneAndVerifyBuilder.BuildWindows64" }
    "VerifyOnly" { "Linghu.Editor.LinghuSceneAndVerifyBuilder.BuildAndVerifyBatch" }
    "CaptureUI"  { "Linghu.Editor.LinghuUi1to1FidelityCapture.CaptureAllBatch" }
}
$logFile = Join-Path $logDir "unity_build_$Target.log"
Write-Output "[2/3] Running Unity ($UnityPath) -> $method ..."
if ($Target -eq "CaptureUI") {
    # The capture method writes to a sibling art directory. Keep the source
    # art repository immutable, and never mix old screenshots into a new run.
    $reviewDir = Join-Path $root (".local/visual/" + [Guid]::NewGuid().ToString("N"))
    $projectCopy = Join-Path $reviewDir "client"
    New-Item -ItemType Directory -Path $projectCopy -Force | Out-Null
    foreach ($part in @("Assets", "Packages", "ProjectSettings", "global.json", "NuGet.Config")) {
        $source = Join-Path $clientDir $part
        if (Test-Path -LiteralPath $source) {
            Copy-Item -LiteralPath $source -Destination $projectCopy -Recurse -Force
        }
    }
    $clientDir = $projectCopy
    $logFile = Join-Path $reviewDir "capture.log"
}
$editorArgs = @(
    "-batchmode", "-quit",
    "-projectPath", ("`"" + $clientDir + "`""),
    "-executeMethod", $method,
    "-logFile", ("`"" + $logFile + "`"")
)
if ($Target -ne "CaptureUI") { $editorArgs += "-nographics" }
if ($Target -eq "CaptureUI") { $editorArgs += @("-buildTarget", "WebGL") }
if ($Target -eq "Windows64") { $editorArgs += @("-buildTarget", "Win64") }
# CaptureUI runs from an isolated copy. Pin the same build-time catalog for every target.
$oldCatalog = $env:LH_CITY_CATALOG
$oldCdn = $env:LH_CITY_CDN_BASE
try {
    $env:LH_CITY_CATALOG = (Resolve-Path (Join-Path $root "cdn-dist/themes/city_pack_catalog.json")).Path
    $env:LH_CITY_CDN_BASE = $CityCdnBase
    $proc = Start-Process -FilePath $UnityPath -WindowStyle Hidden -ArgumentList $editorArgs -PassThru
} finally {
    $env:LH_CITY_CATALOG = $oldCatalog
    $env:LH_CITY_CDN_BASE = $oldCdn
}
$proc.WaitForExit()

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
if ($Target -eq "CaptureUI") {
    python (Join-Path $root "tools/visual_scorecard.py") --base $reviewDir --out $reviewDir --strict
    if ($LASTEXITCODE -ne 0) { throw "Visual check failed. Review $reviewDir" }
    Write-Output "CAPTURE_UI_OK $reviewDir/compare.html"
}
if ($Target -eq "Windows64") {
    $outExe = Join-Path $root ".local\build\windows64\LinghuDazhuozhan.exe"
    if (-not (Test-Path $outExe)) { throw "Expected executable missing: $outExe" }
    $info = Get-Item $outExe
    Write-Output "BUILD_WIN64_OK exe=$($info.FullName) bytes=$($info.Length)"
}
