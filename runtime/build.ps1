param(
    [Parameter(Mandatory = $true)]
    [string]$GameDirectory,
    [Parameter(Mandatory = $true)]
    [string]$OutputDirectory
)

$ErrorActionPreference = 'Stop'
$game = (Resolve-Path -LiteralPath $GameDirectory).Path
$managed = Join-Path $game 'RainWorld_Data/Managed'
$core = Join-Path $game 'BepInEx/core'
$mods = Join-Path $game 'RainWorld_Data/StreamingAssets/mods'
$slugbase = Get-ChildItem -LiteralPath $mods -Directory | ForEach-Object {
    $metadata = Join-Path $_.FullName 'modinfo.json'
    try {
        $info = Get-Content -LiteralPath $metadata -Raw | ConvertFrom-Json
    } catch {
        return
    }
    if ($info.id -eq 'slime-cubed.slugbase' -and [string]$info.version -like '2.*') {
        Get-ChildItem -Path (Join-Path $_.FullName 'newest/plugins/SlugBase.dll'),
            (Join-Path $_.FullName 'plugins/SlugBase.dll'),
            (Join-Path $_.FullName 'v*/plugins/SlugBase.dll') -File -ErrorAction SilentlyContinue
    }
} | Select-Object -First 1
if (-not $slugbase) {
    throw 'Install SlugBase 2 in the Rain World mods directory before compiling.'
}

$compiler = Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
$references = @(
    (Join-Path $core 'BepInEx.dll'),
    (Join-Path $core '0Harmony.dll'),
    (Join-Path $managed 'netstandard.dll'),
    (Join-Path $managed 'Assembly-CSharp.dll'),
    (Join-Path $managed 'UnityEngine.dll'),
    (Join-Path $managed 'UnityEngine.CoreModule.dll'),
    $slugbase.FullName
)
foreach ($file in @($compiler) + $references) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
        throw "Required build file not found: $file"
    }
}

$target = Join-Path ([IO.Path]::GetFullPath($OutputDirectory)) 'sccreator.creature-runtime'
$plugins = Join-Path $target 'plugins'
New-Item -Path $plugins -ItemType Directory -Force | Out-Null
$options = $references | ForEach-Object { "/reference:$_" }
$output = Join-Path $plugins 'SccCreatureRuntime.dll'
$sources = @('CreatureRuntime.cs', 'SlugcatCosmetics.cs', 'WingFlight.cs',
    'DressMySlugcatCompatibility.cs', 'WingcatCompatibility.cs', 'LizardTraversal.cs',
    'FancyWings.cs', 'WingArtwork.cs') | ForEach-Object {
    Join-Path $PSScriptRoot $_
}
& $compiler /nologo /target:library "/out:$output" @options @sources
if ($LASTEXITCODE -ne 0) {
    throw 'Creature Runtime compilation failed.'
}
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'modinfo.json') -Destination $target
Write-Output $target
