# 只读快查：两应用 AX 树现状 + 002 卡位置（不发送、不重启、不改卡）
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
foreach ($name in @('Trae CN', 'WorkBuddy-app')) {
  $p = Get-Process -Name $name -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
  if (-not $p) { Write-Host ("{0}: 进程不在" -f $name); continue }
  try {
    $root = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]$p.MainWindowHandle)
    $all = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
    $edit = 0; $btn = 0
    for ($i = 0; $i -lt $all.Count; $i++) {
      try {
        $ct = $all[$i].Current.ControlType.ProgrammaticName
        if ($ct -match 'Edit|Document') { $edit++ }
        if ($ct -match 'Button') { $btn++ }
      } catch {}
    }
    Write-Host ("{0}: pid={1} 全树={2} Edit/Doc={3} Button={4}" -f $name, $p.Id, $all.Count, $edit, $btn)
  } catch { Write-Host ("{0}: 枚举异常 {1}" -f $name, $_.Exception.Message) }
}
Get-ChildItem 'C:\Users\Apple\AgentBus\blocked\*.json' -ErrorAction SilentlyContinue | ForEach-Object { Write-Host ("blocked: " + $_.Name) }
Get-ChildItem 'C:\Users\Apple\AgentBus\done\T20261130-002.json' -ErrorAction SilentlyContinue | ForEach-Object { Write-Host ("done: " + $_.Name) }
