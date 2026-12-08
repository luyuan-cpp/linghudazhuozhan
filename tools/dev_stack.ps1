$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$binDir = Join-Path $root ".local\bin"
$dataDir = Join-Path $root ".local\data"
New-Item -ItemType Directory -Force -Path $binDir, $dataDir | Out-Null

$battleBin = Join-Path $binDir "lh-battle.exe"
$lobbyBin = Join-Path $binDir "lh-lobby.exe"
$stateFile = Join-Path $dataDir "lh_lobby_state.json"

Write-Output "[1/3] Building lh-battle..."
Push-Location (Join-Path $root "server-battle")
go build -o $battleBin .\cmd\lh-battle
Pop-Location

Write-Output "[2/3] Building lh-lobby..."
Push-Location (Join-Path $root "server-platform\go\lh_lobby")
go build -o $lobbyBin .\cmd\lh-lobby
Pop-Location

if (-not $env:LH_SHARED_SECRET) {
    $env:LH_SHARED_SECRET = "dev-linghudazhuozhan-shared-secret-local-only"
}
$env:LH_BATTLE_ADDR = ":19500"
$env:LH_LOBBY_ADDR = ":19480"
$env:LH_BATTLE_INTERNAL_URL = "http://127.0.0.1:19500"
$env:LH_BATTLE_PUBLIC_WS_URL = "ws://127.0.0.1:19500"
$env:LH_STATE_FILE = $stateFile

Write-Output "[3/3] Starting lh-battle (:19500) and lh-lobby (:19480) with atomic persistence at $stateFile ..."
$pBattle = Start-Process -FilePath $battleBin -PassThru -NoNewWindow
$pLobby = Start-Process -FilePath $lobbyBin -PassThru -NoNewWindow
Write-Output "RUNNING: lh-battle PID=$($pBattle.Id), lh-lobby PID=$($pLobby.Id). Press Ctrl+C to stop."
try {
    Wait-Process -Id $pBattle.Id, $pLobby.Id
} finally {
    Stop-Process -Id $pBattle.Id, $pLobby.Id -Force -ErrorAction SilentlyContinue
}
