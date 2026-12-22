# Covers only the primary monitor in black. Esc or double-click closes it.
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -Namespace W -Name D -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();'
[void][W.D]::SetProcessDPIAware()
$f = New-Object Windows.Forms.Form
$f.Text = 'screen_off'
$f.FormBorderStyle = 'None'
$f.BackColor = [Drawing.Color]::Black
$f.StartPosition = 'Manual'
$f.Bounds = [Windows.Forms.Screen]::PrimaryScreen.Bounds
$f.TopMost = $true
$f.ShowInTaskbar = $true
$f.KeyPreview = $true
$f.Add_KeyDown({ if ($_.KeyCode -eq 'Escape') { $f.Close() } })
$f.Add_DoubleClick({ $f.Close() })
$f.Add_MouseEnter({ [Windows.Forms.Cursor]::Hide() })
$f.Add_MouseLeave({ [Windows.Forms.Cursor]::Show() })
[void]$f.ShowDialog()
