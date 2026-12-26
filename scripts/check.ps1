# Windows PowerShell 5.1+. Read-only, no controller access required.
$ErrorActionPreference = 'Stop'
$wired = @(Get-NetAdapter -Physical | Where-Object {
    $_.Status -eq 'Up' -and $_.InterfaceType -eq 6
})
if (!$wired.Count) { Write-Warning 'No active physical Ethernet adapter detected. Check Get-NetAdapter.' }
foreach ($nic in $wired) {
    $id = $nic.ifIndex
    $dns = @(Get-DnsClientServerAddress -InterfaceIndex $id | ForEach-Object { $_.ServerAddresses } | Where-Object { $_ })
    $v6 = @(Get-NetIPAddress -InterfaceIndex $id -AddressFamily IPv6 -ErrorAction SilentlyContinue |
        Where-Object { $_.AddressState -eq 'Preferred' -and $_.IPAddress -match '^[23]' })
    $route = @(Get-NetRoute -InterfaceIndex $id -DestinationPrefix '::/0' -ErrorAction SilentlyContinue)
    [pscustomobject]@{
        Ethernet = $nic.Name
        Link = $nic.LinkSpeed
        DNS = $dns -join ', '
        MatchesObservedDNS = [bool]($dns -contains '10.6.6.6' -or $dns -contains '10.5.5.5')
        GlobalIPv6Address = [bool]$v6.Count
        IPv6DefaultRoute = [bool]$route.Count
    } | Format-List
}
foreach ($domain in 'dl.steam.clngaa.com','xz.pphimalayanrt.com') {
    foreach ($kind in 'A','AAAA') {
        try {
            $answers = @(Resolve-DnsName -Name $domain -Type $kind -DnsOnly -QuickTimeout |
                Where-Object { $_.Type -eq $kind } | ForEach-Object { $_.IPAddress })
            Write-Output "$domain $kind $($answers -join ', ')"
        } catch { Write-Warning "$domain $kind lookup failed" }
    }
}
Write-Output 'System DNS results may reflect TUN or fake IPs. Verify actual downloads separately.'
