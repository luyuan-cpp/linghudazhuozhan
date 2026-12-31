param(
    [switch]$SmokeTest,
    [ValidateRange(0,65535)][int]$WebPort = 0
)
$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$binDir = Join-Path $root ".local\bin"
$dataDir = Join-Path $root ".local\data"
New-Item -ItemType Directory -Force -Path $binDir, $dataDir | Out-Null

$battleBin = Join-Path $binDir "lh-battle.exe"
$lobbyBin = Join-Path $binDir "lh-lobby.exe"
$stateFile = Join-Path $dataDir "lh_lobby_state.json"
if ($SmokeTest) { $stateFile = Join-Path $dataDir ("smoke-" + [Guid]::NewGuid().ToString("N") + ".json") }
if ($WebPort -and !(Test-Path (Join-Path $root "client/Builds/WebGL/index.html"))) {
    throw "Build WebGL before starting the local Web player."
}
$ports = @(19480,19500)
if ($WebPort) {
    if ($WebPort -in $ports) { throw "WebPort conflicts with a game server." }
    $ports += $WebPort
}
$active = [Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
foreach ($ep in $active) {
    if ($ep.Port -in $ports) { throw "Port $($ep.Port) is already in use. No existing process was stopped." }
}

Write-Output "[1/3] Building lh-battle..."
Push-Location (Join-Path $root "server-battle")
try {
    go build -o $battleBin .\cmd\lh-battle
    if ($LASTEXITCODE) { throw "Battle build failed" }
} finally { Pop-Location }

Write-Output "[2/3] Building lh-lobby..."
Push-Location (Join-Path $root "server-platform\go\lh_lobby")
try {
    go build -o $lobbyBin .\cmd\lh-lobby
    if ($LASTEXITCODE) { throw "Lobby build failed" }
} finally { Pop-Location }

if (-not $env:LH_SHARED_SECRET) {
    $env:LH_SHARED_SECRET = "dev-linghudazhuozhan-shared-secret-local-only"
}
$env:LH_ENV = "development"
$env:GAME_AUTH_MODE = "sandbox"
$env:GAME_PAY_MODE = "sandbox"
$env:GAME_AD_MODE = "sandbox"
$env:LH_BATTLE_ADDR = "127.0.0.1:19500"
$env:LH_LOBBY_ADDR = "127.0.0.1:19480"
$env:LH_PUBLIC_SELF_URL = "http://127.0.0.1:19480"
$env:LH_BATTLE_INTERNAL_URL = "http://127.0.0.1:19500"
$env:LH_BATTLE_PUBLIC_WS_URL = "ws://127.0.0.1:19500"
$env:LH_STATE_FILE = $stateFile

Write-Output "[3/3] Starting lh-battle (:19500) and lh-lobby (:19480) with atomic persistence at $stateFile ..."
$owned = @()
try {
    $owned += Start-Process -FilePath $battleBin -PassThru -WindowStyle Hidden
    $owned += Start-Process -FilePath $lobbyBin -PassThru -WindowStyle Hidden
    if ($WebPort) {
        $hostScript = Join-Path $root "tools/verify_webgl.py"
        $owned += Start-Process -FilePath "python" -ArgumentList @("`"$hostScript`"", "--serve", "$WebPort") -WindowStyle Hidden -PassThru
    }
    foreach ($port in $ports) {
        $endpoint = "http://127.0.0.1:$port/"
        if ($port -ne $WebPort) { $endpoint += "healthz" }
        $ready = $false
        for ($i = 0; $i -lt 40; $i++) {
            if ($owned.HasExited -contains $true) { throw "A local process exited before it was ready." }
            try {
                $ready = (Invoke-WebRequest -UseBasicParsing -Uri $endpoint -TimeoutSec 2).StatusCode -eq 200
            } catch { $ready = $false }
            if ($ready) { break }
            Start-Sleep -Milliseconds 200
        }
        if (!$ready) { throw "No response from $endpoint" }
        Write-Output "READY $endpoint"
    }
    Write-Output "SANDBOX_OK pid=$($owned.Id -join ',')"
    if (!$SmokeTest) {
        Write-Output "Press Ctrl+C to stop the local sandbox."
        while ($owned.HasExited -notcontains $true) { Start-Sleep -Seconds 1 }
        throw "A local process exited unexpectedly."
    }
} finally {
    foreach ($child in $owned) {
        if (!$child.HasExited) { Stop-Process -InputObject $child -ErrorAction SilentlyContinue }
    }
}
