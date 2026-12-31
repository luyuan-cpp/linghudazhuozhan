param(
    [string]$Prompt,
    [string]$PromptFile,
    [Parameter(Mandatory=$true)][string]$Output,
    [string[]]$Reference = @(),
    [string]$Size = '1024x1024',
    [ValidateSet('auto','transparent','opaque')][string]$Background = 'transparent',
    [ValidateSet('gpt-image-2.6-sunburst')][string]$Model = 'gpt-image-2.6-sunburst',
    [ValidateSet('max')][string]$Quality = 'max',
    [switch]$ForceCodexFallback,
    [int]$CodexTimeoutSec = 600
)
$ErrorActionPreference = 'Stop'
if (!$ForceCodexFallback) { throw 'Pass -ForceCodexFallback. This project only supports the local CLI.' }
$cliArgs = @((Join-Path $PSScriptRoot 'invoke_image_api.py'), '--force-codex',
    '--output', $Output, '--size', $Size, '--background', $Background,
    '--model', $Model, '--quality', $Quality, '--timeout', $CodexTimeoutSec)
if ($Prompt) { $cliArgs += @('--prompt', $Prompt) }
if ($PromptFile) { $cliArgs += @('--prompt-file', $PromptFile) }
foreach ($image in $Reference) { $cliArgs += @('--reference', $image) }
if (Get-Command python -ErrorAction SilentlyContinue) { & python @cliArgs }
else { & python3 @cliArgs }
exit $LASTEXITCODE
