param(
  [int]$X, [int]$Y, [int]$W, [int]$H, [string]$Path
)
Add-Type -MemberDefinition '[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern bool SetProcessDPIAware();' -Name Native -Namespace Win32Helper
[Win32Helper.Native]::SetProcessDPIAware() | Out-Null
Add-Type -AssemblyName System.Drawing
if ($W -le 0 -or $H -le 0) { exit 1 }
$bmp = New-Object System.Drawing.Bitmap $W, $H
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($X, $Y, 0, 0, $bmp.Size)
$bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$bmp.Dispose()
