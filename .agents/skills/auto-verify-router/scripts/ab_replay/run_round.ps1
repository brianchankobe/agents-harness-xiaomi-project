param($Round, $Apk, $List, $PerSessionSec = 420)
# 电脑进入现代待机（屏幕熄灭后）会冻结脚本、设备 logcat 继续写把日志轮转掉：本进程运行期间保持系统和屏幕唤醒
Add-Type -Namespace DV -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[void][DV.Power]::SetThreadExecutionState([uint32]"0x80000003")  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
# 需要先设置 DV_WORKDIR、DV_SERIAL、DV_DEVICE（以及可选的 DV_MARKERS、DV_COLD_AI）
Set-Location $PSScriptRoot
if ($Apk) { adb -s $env:DV_SERIAL install -r -d "$env:DV_WORKDIR\backup\$Apk"; python preflight.py $Round "$env:DV_WORKDIR\backup\$Apk" | Select-String '"same"|DepthController |init close  |touchExploration' }
$log = "$env:DV_WORKDIR\runs\$env:DV_DEVICE\run-$Round.log"
foreach ($s in $List.Split(",")) {
  $p = Start-Process python -ArgumentList "dv.py run $Round $s" -NoNewWindow -PassThru -RedirectStandardOutput "$log.$s.out" -RedirectStandardError "$log.$s.err"
  if (-not $p.WaitForExit($PerSessionSec * 1000)) { taskkill /T /F /PID $p.Id | Out-Null; "$s TIMEOUT(killed)"; adb -s $env:DV_SERIAL shell "input keyevent 3" }
  else { Get-Content "$log.$s.out" | Select-String "^\{'session'" | % Line }
}


