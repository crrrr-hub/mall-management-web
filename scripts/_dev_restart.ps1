$conn = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if ($conn) {
    $conn | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
}
Start-Sleep -Seconds 1
Start-Process -FilePath python -ArgumentList "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000" -WorkingDirectory "d:\cr\92shopsystem" -WindowStyle Hidden
Start-Sleep -Seconds 4
$paths = @("/mall", "/mall/list", "/mall/list?cate=1&kw=%E5%B0%8F%E7%B1%B3&sort=sales", "/mall/goods/1", "/mall/goods/99999", "/mall/login", "/mall/register", "/mall/cart", "/mall/checkout", "/mall/orders", "/api/address?user_id=1", "/api/order/1")
foreach ($p in $paths) {
    try {
        $r = Invoke-WebRequest -Uri ("http://127.0.0.1:8000" + $p) -UseBasicParsing -TimeoutSec 8
        Write-Output ($r.StatusCode.ToString() + "  " + $p)
    }
    catch {
        Write-Output ("ERR  " + $p + "  " + $_.Exception.Message)
    }
}
