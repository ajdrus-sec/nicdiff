# Take one snapshot per run. Refuse to overwrite the previous one.
[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string]$Path
)

$ErrorActionPreference = 'Stop'
$addresses = Get-NetIPAddress -AddressFamily IPv4
$defaults = Get-NetRoute -AddressFamily IPv4 |
    Where-Object DestinationPrefix -eq '0.0.0.0/0'
$servers = Get-DnsClientServerAddress -AddressFamily IPv4

$rows = foreach ($nic in Get-NetAdapter | Where-Object Status -eq 'Up') {
    $id = $nic.ifIndex
    $ips = @($addresses |
        Where-Object { $_.InterfaceIndex -eq $id -and $_.AddressState -eq 'Preferred' } |
        ForEach-Object { "$($_.IPAddress)/$($_.PrefixLength)" })
    $routes = @($defaults | Where-Object InterfaceIndex -eq $id |
        Select-Object -ExpandProperty NextHop)
    $dns = @($servers | Where-Object InterfaceIndex -eq $id |
        Select-Object -ExpandProperty ServerAddresses | Where-Object { $_ })

    [pscustomobject]@{
        id = [string]$nic.InterfaceGuid
        name = $nic.Name
        addresses = $ips
        gateways = $routes
        dns = $dns
    }
}

[pscustomobject]@{
    host = $env:COMPUTERNAME
    captured = [DateTime]::UtcNow.ToString('o')
    interfaces = @($rows)
} | ConvertTo-Json -Depth 5 | Out-File -LiteralPath $Path -Encoding utf8 -NoClobber
