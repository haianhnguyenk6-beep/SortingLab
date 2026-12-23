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
$deadline = (Get-Date).AddSeconds(110)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 2
    $proc = Find-ReportWindow
    if (!$proc) { continue }
    try {
        $window = [System.Windows.Automation.AutomationElement]::FromHandle($proc.MainWindowHandle)
        $buttons = $window.FindAll([System.Windows.Automation.TreeScope]::Descendants, $condition)
        $refresh = @($buttons | Where-Object {
            $_.Current.IsEnabled -and !$_.Current.IsOffscreen -and
            $_.Current.Name.Trim() -in @('Refresh','Refresh data','Làm mới','Làm mới dữ liệu')
        })
        if ($refresh.Count -eq 1) {
            $action = $refresh[0].GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
            $action.Invoke()
            Write-Output 'Refresh requested. Check the report for completion or prompts.'
            exit 0
        }
    } catch [System.Windows.Automation.ElementNotAvailableException] { continue }
}
Write-Warning 'No unique Refresh button found. Select Home > Refresh in the generated report.'
exit 1
