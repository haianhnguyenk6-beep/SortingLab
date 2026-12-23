$Project = $env:SORTINGLAB_PBIP
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$name = [IO.Path]::GetFileNameWithoutExtension($Project)
function Find-ReportWindow {
    Get-Process -Name PBIDesktop -ErrorAction SilentlyContinue | Where-Object {
        $_.MainWindowHandle -ne 0 -and $_.MainWindowTitle -match ("(?i)\b" + [regex]::Escape($name) + "\b")
    } | Select-Object -First 1
}
if (!(Find-ReportWindow)) {
    Write-Output 'Opening the generated project'
    Start-Process -FilePath $Project
}
$condition = [System.Windows.Automation.PropertyCondition]::new(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::Button)
$scope = [System.Windows.Automation.TreeScope]::Descendants
$groupFilter = [System.Windows.Automation.PropertyCondition]::new(
    [System.Windows.Automation.AutomationElement]::AutomationIdProperty, 'queriesGroup-group')
function Invoke-ReportRefresh($buttons, $labels) {
    foreach ($button in $buttons) {
        $info = $button.Current
        if (!$info.IsEnabled -or $info.IsOffscreen -or $info.Name.Trim() -notin $labels) { continue }
        $action = $null
        if (!$button.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$action)) { continue }
        # Skip the dropdown portion of a split ribbon command.
        $expand = $null
        if ($button.TryGetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern, [ref]$expand)) { continue }
        $action.Invoke()
        Write-Host ('Refresh requested via ' + $info.Name)
        return $true
    }
    return $false
}
$deadline = (Get-Date).AddSeconds(110)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 2
    $proc = Find-ReportWindow
    if (!$proc) { continue }
    try {
        $window = [System.Windows.Automation.AutomationElement]::FromHandle($proc.MainWindowHandle)
        $buttons = $window.FindAll($scope, $condition)
        if (Invoke-ReportRefresh $buttons @('Refresh now','Làm mới ngay')) { exit 0 }
        $labels = @('Refresh','Refresh data','Làm mới','Làm mới dữ liệu')
        foreach ($group in $window.FindAll($scope, $groupFilter)) {
            if (!$group.Current.IsOffscreen -and (Invoke-ReportRefresh ($group.FindAll($scope, $condition)) $labels)) { exit 0 }
        }
        $plain = @($buttons | Where-Object {
            $_.Current.IsEnabled -and !$_.Current.IsOffscreen -and $_.Current.Name.Trim() -in $labels
        })
        if ($plain.Count -eq 1 -and (Invoke-ReportRefresh $plain $labels)) { exit 0 }
    } catch [System.Windows.Automation.ElementNotAvailableException] { continue }
      catch [System.InvalidOperationException] { continue }
}
Write-Warning 'Refresh unavailable. Select Home > Refresh in the generated report.'
exit 1
