# Windows only. Preview by default. No persistent settings or download commands.
param([switch]$Launch)
$ErrorActionPreference = 'Stop'
$exe = (Get-ItemProperty -LiteralPath 'HKCU:\Software\Valve\Steam' -Name SteamExe).SteamExe
if (!$exe -or !(Test-Path -LiteralPath $exe -PathType Leaf) -or
    [IO.Path]::GetFileName($exe) -ne 'steam.exe') { throw 'Steam executable not found.' }
$signature = Get-AuthenticodeSignature -LiteralPath $exe
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'CN="?Valve Corp(oration)?[.,"]') {
    throw 'Cannot verify Valve signature. Use the normal Steam shortcut.'
}
$params = @('-console', '+set_var', '@ForceContentServerType', 'CDN',
            '+set_var', '@ForceContentServer', 'dl.steam.clngaa.com')
Write-Output "$exe $($params -join ' ')"
if (!$Launch) { Write-Output 'Preview only. No launch.'; return }
if (Get-Process -Name steam -ErrorAction SilentlyContinue) { throw 'Exit Steam completely first.' }
Write-Warning 'Steam may resume downloads automatically. Exit and restart normally to undo.'
Start-Process -FilePath $exe -ArgumentList $params -WorkingDirectory (Split-Path -Parent $exe) -WindowStyle Normal
