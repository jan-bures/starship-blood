# Renders a whole film shot and makes a video of it: shot.ps1 SHOT [-from 1 -to 98] [-spp 160] [-hold 8 -step 32] [-net net.bin]
# hold: how many light paths share one look at a material; 1 for close polished steel, which sparkles otherwise. step is a multiple of it.
# Runs in the folder of film.exe; the materials of the shot need their programs first (build.sh all gen/mat/NAME.blood).
param([string]$shot, [int]$from = 1, [int]$to = 0, [int]$spp = 160, [int]$hold = 8, [int]$step = 32, [string]$net = 'net.bin', [string]$film = "$PWD\..\starship-render", [string]$out = "$PWD\shots", [string]$node = 'node', [string]$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe', [int]$part = 400, [switch]$video)
$ErrorActionPreference = 'Continue'; New-Item -ItemType Directory -Force "$out\$shot" | Out-Null; $env:CYC = "$film\flight\cyc.py"; $cyc = "$film\flight\out\cyc\$shot"
if (!$to) { $to = @((Get-Content "$cyc\meta.json" -Raw | ConvertFrom-Json).frames.PSObject.Properties).Count }
# long shots in parts, so that the files fit in memory
for ($a = $from; $a -le $to; $a += $part) {
    $b = [Math]::Min($a + $part - 1, $to); $n = "$out\$shot\p$a"; $last = "$out\$shot\f_{0}.pam" -f (10000 + $b)
    if (Test-Path $last) { continue }
    $list = ($a..$b) -join ','; $own = @(); if (!(Test-Path ("$cyc\env_{0:d4}.hdr" -f $a))) { $own = '--env', "$n.env" }
    & $node tools\media.mjs "$film\flight" $shot --only $list --dst "$n.air" @own 2>&1 | Select-String 'failed|Error' | % { "$($_.Line)" }
    & $blender -b "$film\blend\build\film.blend" -P tools\export_film.py -- $cyc --only $list --force --dst $n 2>&1 | Select-String 'BENCH|Error' | % { "$($_.Line)" }
    $h = (Get-FileHash "$n.blood").Hash; $g = Get-ChildItem gen\mat\*.blood | ? { (Get-FileHash $_.FullName).Hash -eq $h -and (Test-Path "gen\$($_.BaseName).spv") } | select -First 1
    if (!$g) { "$shot`: materials without programs, see $n.blood"; exit 1 }
    .\film.exe "$n.star" "gen\$($g.BaseName)" "$out\$shot" f 1920 1080 $spp 0 pfm=0 depth=12 split=1 "step=$step" "hold=$hold" limit=3 blur=0.5 rounds=32 "net=$net" "air=$n.air" "data=$film\flight" 2>&1 | Select-String 'frame|card|scene|file' | % { "$($_.Line)" }
    Remove-Item "$n.star", "$n.air", "$n.blood"; if (Test-Path "$n.env") { Remove-Item -Recurse "$n.env" }
}
if ($video) { ffmpeg -y -v error -framerate 24 -start_number (10000 + $from) -i "$out\$shot\f_%05d.pam" -vf format=yuv420p -c:v libx264 -preset slow -crf 15 -movflags +faststart -color_primaries bt709 -color_trc bt709 -colorspace bt709 "$out\$shot.mp4" }
'done'
