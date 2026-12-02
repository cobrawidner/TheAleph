# Run one SUBSTRATA Blender batch at below-normal priority on the GPU, then wait for it.
# Usage:  powershell -File render.ps1 <script.py> [category|slug ...]
param([Parameter(Mandatory = $true)][string]$Script, [Parameter(ValueFromRemainingArguments = $true)][string[]]$Items)
$blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$log = Join-Path $env:TEMP "substrata_render.log"
$argList = @("--background", "--factory-startup", "--python", (Join-Path $here $Script), "--") + $Items
$p = Start-Process -FilePath $blender -ArgumentList $argList -PassThru -NoNewWindow -RedirectStandardOutput $log -RedirectStandardError "$log.err"
try { $p.PriorityClass = "BelowNormal" } catch {}
$p.WaitForExit()
Get-Content $log | Select-String -Pattern "RENDER DEVICE|RENDERED|Error|Traceback"
exit $p.ExitCode
