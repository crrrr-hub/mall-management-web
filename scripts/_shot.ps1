$exe = @(
  "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
  "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
  "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $exe) { Write-Host 'NO_BROWSER'; exit 1 }
Write-Host $exe
$shot = 'd:\cr\92shopsystem\scripts\_mall_home.png'
if (Test-Path $shot) { Remove-Item $shot -Force }
& $exe --headless=new --disable-gpu --hide-scrollbars --window-size=1600,1100 --virtual-time-budget=9000 --screenshot="$shot" "http://127.0.0.1:8000/mall"
Start-Sleep -Seconds 2
Write-Host ("EXISTS " + (Test-Path $shot))
