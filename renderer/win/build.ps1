param([string]$what = 'all', [string]$folder = 'starship-renderer')
$r = "$env:USERPROFILE\$folder"; $t = if ($env:BLOOD_TOOLS) { $env:BLOOD_TOOLS } else { "$env:USERPROFILE\starship-bench\retina\.tools" }; Set-Location $r # $t: folder with blood, llvm and vksdk
$env:PATH = "$t\blood\bin;$t\llvm\bin;$t\vksdk\Bin;$env:PATH"; $env:BLOOD_CC = "$t\llvm\bin\clang.exe"
$k = 'C:\Program Files (x86)\Windows Kits\10\Lib\10.0.26100.0'; $env:LIB = "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC\14.51.36231\lib\x64;$k\ucrt\x64;$k\um\x64"
if ($what -ne 'program') {
    # what is there with the same content stays: *.src keeps what a program was made from
    $todo = @(Get-ChildItem gen\*.rgen, gen\*.comp, gen\call\*.rcall | ? { $o = [IO.Path]::ChangeExtension($_.FullName, '.spv'); $k = [IO.Path]::ChangeExtension($_.FullName, '.src'); !(Test-Path $o) -or !(Test-Path $k) -or (Get-FileHash $k).Hash -ne (Get-FileHash $_.FullName).Hash })
    # twelve at a time
    $jobs = @(); foreach ($f in $todo) {
        while (@($jobs | ? { !$_.p.HasExited }).Count -ge 12) { Start-Sleep -Milliseconds 20 }
        $o = [IO.Path]::ChangeExtension($f.FullName, '.spv'); $p = Start-Process -PassThru -NoNewWindow -FilePath cmd.exe -ArgumentList "/c glslang --quiet -V -g0 --target-env vulkan1.3 -o $o $($f.FullName) && spirv-val --target-env vulkan1.3 --scalar-block-layout $o"; $null = $p.Handle; $jobs += @{ p = $p; f = $f }
    }
    foreach ($j in $jobs) { $j.p.WaitForExit(); if ($j.p.ExitCode) { "failed: $($j.f.Name)"; exit 1 }; Copy-Item $j.f.FullName ([IO.Path]::ChangeExtension($j.f.FullName, '.src')) }
    "$($todo.Count) shaders"
}
if ($what -ne 'shaders') {
    'Workspace { members: ["shade", "core", "vk", "film"] }' | Set-Content -Encoding ascii workspace.blood
    if (!(Test-Path package.lock) -and !(Test-Path film\package.lock)) { & blood pkg lock 2>&1 | % { "$_" } }
    & blood --all-errors --color never build film.main -o film.exe 2>&1 | % { "$_" } | select -First 90; if ($LASTEXITCODE) { exit 1 }
    & blood --all-errors --color never build shade.main -o gen\shade.exe 2>&1 | % { "$_" } | select -First 40; if ($LASTEXITCODE) { exit 1 }
}
'built'
