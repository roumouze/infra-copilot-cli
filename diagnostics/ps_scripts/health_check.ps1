# Collects Windows system health metrics and outputs a single JSON object.
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = "SilentlyContinue"

# OS & Host info
$os = Get-CimInstance Win32_OperatingSystem
$cpu = Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average

$totalRamGB = [math]::Round($os.TotalVisibleMemorySize / 1MB, 2)
$freeRamGB  = [math]::Round($os.FreePhysicalMemory / 1MB, 2)
$usedRamGB  = [math]::Round($totalRamGB - $freeRamGB, 2)
$ramPercent = if ($totalRamGB -gt 0) { [math]::Round(($usedRamGB / $totalRamGB) * 100, 1) } else { 0 }

# Logical Disks (Fixed drives only: DriveType = 3)
$disks = @(Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" | ForEach-Object {
    $sizeGB = [math]::Round($_.Size / 1GB, 2)
    $freeGB = [math]::Round($_.FreeSpace / 1GB, 2)
    $usedPct = if ($sizeGB -gt 0) { [math]::Round((($sizeGB - $freeGB) / $sizeGB) * 100, 1) } else { 0 }
    [PSCustomObject]@{
        drive        = $_.DeviceID
        size_gb      = $sizeGB
        free_gb      = $freeGB
        used_percent = $usedPct
    }
})

# Automatic services currently stopped (top 10)
$stoppedServices = @(Get-CimInstance Win32_Service -Filter "StartMode='Auto' AND State!='Running'" |
    Select-Object -First 10 Name, DisplayName, State | ForEach-Object {
        [PSCustomObject]@{
            name         = $_.Name
            display_name = $_.DisplayName
            state        = $_.State
        }
    })

# Recent System Event Log Errors (Level 1=Critical, 2=Error)
$recentErrors = @(Get-WinEvent -FilterHashtable @{ LogName = 'System'; Level = 1,2 } -MaxEvents 8 | ForEach-Object {
    [PSCustomObject]@{
        time     = $_.TimeCreated.ToString("yyyy-MM-dd HH:mm:ss")
        id       = $_.Id
        provider = $_.ProviderName
        message  = ($_.Message -replace "\r?\n", " ").Substring(0, [math]::Min(140, $_.Message.Length))
    }
})

$result = [PSCustomObject]@{
    hostname         = $env:COMPUTERNAME
    os_name          = $os.Caption.Trim()
    uptime_hours     = [math]::Round(((Get-Date) - $os.LastBootUpTime).TotalHours, 1)
    cpu_percent      = if ($null -ne $cpu.Average) { [math]::Round($cpu.Average, 1) } else { 0 }
    ram_used_gb      = $usedRamGB
    ram_total_gb     = $totalRamGB
    ram_percent      = $ramPercent
    disks            = $disks
    stopped_services = $stoppedServices
    recent_errors    = $recentErrors
}

$result | ConvertTo-Json -Depth 4 -Compress