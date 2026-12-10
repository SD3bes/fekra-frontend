# Fekra Tech Academy - weekly portal backup (Windows server)
#
# 1. In the portal: Security -> Automatic backups -> Create backup key. Paste it below.
# 2. Save this file as  C:\fekra\fekra-backup.ps1
# 3. Try it once in PowerShell:
#        powershell -ExecutionPolicy Bypass -File C:\fekra\fekra-backup.ps1
# 4. Run it every Sunday at 03:00 (one command, in PowerShell as Administrator):
#        schtasks /Create /SC WEEKLY /D SUN /ST 03:00 /TN "Fekra backup" /RU SYSTEM /TR "powershell -ExecutionPolicy Bypass -File C:\fekra\fekra-backup.ps1"
#
# Backups are saved in C:\fekra\backups as fekra-backup-YYYY-MM-DD.zip; the newest 52 (one year) are kept.
# The key can only download backups. Passwords are never included in a backup.

$Key  = 'PASTE-YOUR-BACKUP-KEY-HERE'
$Dir  = 'C:\fekra\backups'
$Keep = 52
$Api  = 'https://fekra-backend-roan.vercel.app/api/backup'

[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
New-Item -ItemType Directory -Force -Path $Dir | Out-Null
$File = Join-Path $Dir ('fekra-backup-{0:yyyy-MM-dd}.json' -f (Get-Date))

try {
    Invoke-WebRequest -Uri $Api -Headers @{ 'X-Backup-Key' = $Key } -OutFile $File -UseBasicParsing -TimeoutSec 180
    Compress-Archive -Path $File -DestinationPath ($File -replace '\.json$', '.zip') -Force
    Remove-Item $File
    Write-Output "Backup saved in $Dir"
} catch {
    if (Test-Path $File) { Remove-Item $File }
    Write-Error "Backup FAILED - check the key in this file, or create a new one in the portal. $_"
    exit 1
}

Get-ChildItem -Path $Dir -Filter 'fekra-backup-*.zip' | Sort-Object LastWriteTime -Descending | Select-Object -Skip $Keep | Remove-Item
