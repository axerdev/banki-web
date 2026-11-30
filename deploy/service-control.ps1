param([Parameter(Mandatory=$true)][ValidateSet('start','stop','restart')][string]$Action)
$ErrorActionPreference = 'Stop'
try {
    $service = Get-Service -Name 'BankiWeb'
    if ($Action -in @('stop','restart')) {
        Stop-Service -InputObject $service
        $service.WaitForStatus('Stopped', [TimeSpan]::FromSeconds(60))
    }
    if ($Action -in @('start','restart')) {
        Start-Service -InputObject $service
        $service.WaitForStatus('Running', [TimeSpan]::FromSeconds(60))
    }
} catch {
    Write-Error $_ -ErrorAction Continue
    exit 1
}
