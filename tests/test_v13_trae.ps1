# T20261130-002 收口实测：重启后对 Trae 用 v1.3 窗口选择逻辑发测试口令，验证不再粘悬浮球
# fail-closed：验证不过不回车
$ErrorActionPreference = 'Stop'
$bus = 'C:\Users\Apple\AgentBus'
$log = Join-Path $bus ("punch-log\v13trae-{0:yyyyMMdd-HHmmss}.log" -f (Get-Date))
function Log($m) { ("[{0:HH:mm:ss}] {1}" -f (Get-Date), $m) | Tee-Object -FilePath $log -Append }

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class V13T {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr lp);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, System.Text.StringBuilder sb, int n);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L; public int T; public int R; public int B; }
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [StructLayout(LayoutKind.Sequential)]
  public struct KEYBDINPUT { public ushort wVk; public ushort wScan; public uint dwFlags; public uint time; public IntPtr dwExtraInfo; }
  [StructLayout(LayoutKind.Sequential)]
  public struct MOUSEINPUT { public int dx; public int dy; public uint mouseData; public uint dwFlags; public uint time; public IntPtr dwExtraInfo; }
  [StructLayout(LayoutKind.Explicit)]
  public struct InputUnion { [FieldOffset(0)] public KEYBDINPUT ki; [FieldOffset(0)] public MOUSEINPUT mi; }
  [StructLayout(LayoutKind.Sequential)]
  public struct INPUT { public uint type; public InputUnion U; }
  [DllImport("user32.dll", SetLastError = true)] static extern uint SendInput(uint n, INPUT[] inputs, int size);
  const uint KEYEVENTF_KEYUP = 0x0002; const uint KEYEVENTF_UNICODE = 0x0004; const uint INPUT_KEYBOARD = 1;

  public static System.Collections.Generic.List<IntPtr> TopWindows(uint pid) {
    var list = new System.Collections.Generic.List<IntPtr>();
    EnumWindows(delegate(IntPtr h, IntPtr l) {
      uint p; GetWindowThreadProcessId(h, out p);
      if (p == pid && IsWindowVisible(h)) list.Add(h);
      return true;
    }, IntPtr.Zero);
    return list;
  }
  public static string Title(IntPtr h) { var sb = new System.Text.StringBuilder(256); GetWindowText(h, sb, 256); return sb.ToString(); }
  public static long Area(IntPtr h) { RECT r; if (!GetWindowRect(h, out r)) return 0; return (long)(r.R - r.L) * (long)(r.B - r.T); }
  public static uint TypeSegment(string s) {
    var inputs = new INPUT[s.Length * 2]; int i = 0;
    foreach (char c in s) {
      inputs[i].type = INPUT_KEYBOARD; inputs[i].U.ki.wVk = 0; inputs[i].U.ki.wScan = c; inputs[i].U.ki.dwFlags = KEYEVENTF_UNICODE; i++;
      inputs[i].type = INPUT_KEYBOARD; inputs[i].U.ki.wVk = 0; inputs[i].U.ki.wScan = c; inputs[i].U.ki.dwFlags = KEYEVENTF_UNICODE | KEYEVENTF_KEYUP; i++;
    }
    return SendInput((uint)inputs.Length, inputs, Marshal.SizeOf(typeof(INPUT)));
  }
}
"@

$phrase = '打卡器v1.3链路测试，收到请忽略'
$p = Get-Process -Name 'Trae CN' -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $p) { Log 'Trae 进程未运行，实测中止'; exit 1 }
Log ("实测开始 PID={0}" -f $p.Id)

# v1.3 窗口选择（与 bus-punch.ps1 同逻辑）
$mainHwnd = [IntPtr]::Zero; $bestArea = 0; $picked = ''
foreach ($h in [V13T]::TopWindows([uint32]$p.Id)) {
  $ttl = [V13T]::Title($h); $ar = [V13T]::Area($h)
  Log ("候选 HWND={0} 标题='{1}' 面积={2}" -f $h, $ttl, $ar)
  if ($ttl -eq 'Trae CN') { continue }
  if ($ar -lt 300000) { continue }
  if ($ar -gt $bestArea) { $bestArea = $ar; $mainHwnd = $h; $picked = $ttl }
}
if ($mainHwnd -eq [IntPtr]::Zero) { Log 'FAIL-CLOSED：v1.3 过滤无主窗命中'; exit 2 }
Log ("选中主窗 HWND={0} 标题='{1}'" -f $mainHwnd, $picked)

[V13T]::SetForegroundWindow($mainHwnd) | Out-Null
Start-Sleep -Milliseconds 800
$root = [System.Windows.Automation.AutomationElement]::FromHandle($mainHwnd)
$all = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
Log ("AX 树元素数={0}" -f $all.Count)

$inputEl = $null
foreach ($ct in @([System.Windows.Automation.ControlType]::Edit, [System.Windows.Automation.ControlType]::Document)) {
  $cond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, $ct)
  $found = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond)
  for ($i = $found.Count - 1; $i -ge 0; $i--) { try { if ($found[$i].Current.IsKeyboardFocusable) { $inputEl = $found[$i]; break } } catch {} }
  if ($inputEl) { break }
}
if (-not $inputEl) { Log 'FAIL-CLOSED：无输入元素'; exit 2 }
try { $inputEl.SetFocus() } catch { Log ("SetFocus 失败: {0}" -f $_.Exception.Message); exit 2 }
Start-Sleep -Milliseconds 500

$segLen = 60
for ($off = 0; $off -lt $phrase.Length; $off += $segLen) {
  $len = [Math]::Min($segLen, $phrase.Length - $off)
  $null = [V13T]::TypeSegment($phrase.Substring($off, $len))
  Start-Sleep -Milliseconds 200
}
Log '键入完成'
Start-Sleep -Milliseconds 800

$verified = $false
try { $vp = $inputEl.Current.ValuePattern; if ($vp -and $vp.Current.Value) { $verified = $vp.Current.Value.Contains('收到请忽略') } } catch {}
if (-not $verified) {
  $txtCond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, [System.Windows.Automation.ControlType]::Text)
  $texts = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $txtCond)
  for ($i = 0; $i -lt $texts.Count; $i++) { try { if ($texts[$i].Current.Name -and $texts[$i].Current.Name.Contains('收到请忽略')) { $verified = $true; break } } catch {} }
}
if (-not $verified) { Log 'FAIL-CLOSED：上屏验证未过，不回车'; exit 2 }
Log '上屏验证 PASS'
[System.Windows.Forms.SendKeys]::SendWait('{ENTER}')
Start-Sleep -Milliseconds 600
Log 'SENT —— v1.3 链路实测通过（窗口选择修复+键入+发送全通）'
exit 0
