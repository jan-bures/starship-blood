# Builds the bake for Windows and runs it with the graphics card: card.ps1 arguments of tools...
Set-Location "$env:USERPROFILE\bloodweb-card"
$t = if ($env:BLOOD_TOOLS) { $env:BLOOD_TOOLS } else { "$env:USERPROFILE\starship-bench\retina\.tools" } # folder with blood, llvm and vksdk
$env:PATH = "$t\blood\bin;$t\llvm\bin;$t\vksdk\Bin;$env:PATH"; $env:BLOOD_CC = "$t\llvm\bin\clang.exe"
$k = 'C:\Program Files (x86)\Windows Kits\10\Lib\10.0.26100.0'; $env:LIB = "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC\14.51.36231\lib\x64;$k\ucrt\x64;$k\um\x64"
foreach ($f in Get-ChildItem build\rays\*.comp) { $o = [IO.Path]::ChangeExtension($f.FullName, '.spv'); & glslang --quiet -V -g0 --target-env vulkan1.3 -o $o $f.FullName; if ($LASTEXITCODE) { "failed: $($f.Name)"; exit 1 }; & spirv-val --target-env vulkan1.3 --scalar-block-layout $o; if ($LASTEXITCODE) { "invalid: $($f.Name)"; exit 1 } }
$b = Get-Date; & blood --all-errors --color never build tools.main -o build\tools.exe 2>&1 | % { "$_" } | select -First 60; if ($LASTEXITCODE) { exit 1 }
"built in $([int]((Get-Date) - $b).TotalSeconds) s"
if ($args.Count) { $b = Get-Date; & .\build\tools.exe @args 2>&1 | % { "$_" }; "finished in $([int]((Get-Date) - $b).TotalSeconds) s"; exit $LASTEXITCODE }
