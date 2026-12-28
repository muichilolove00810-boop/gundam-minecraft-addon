# 건담 설치를 골라 마인크래프트 런처 열기: open.ps1 -Which neo | java
# 런처 설정(launcher_profiles.json)에 그 설치가 없으면 넣고, 가장 최근에 쓴 설치로 표시한 뒤 런처를 연다.
# 처음 고치기 전에 launcher_profiles.json.gundam_bak 으로 한 번 백업한다.
param([ValidateSet('neo', 'java')][string]$Which = 'neo', [switch]$NoLaunch)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$mc = Join-Path $env:APPDATA '.minecraft'
$file = Join-Path $mc 'launcher_profiles.json'
$exe = 'C:\Program Files (x86)\Minecraft Launcher\MinecraftLauncher.exe'
$P = @{
    neo  = @{ id = 'gundam_create'; name = '건담 Create (1.21.1 NeoForge)'; ver = 'neoforge-21.1.268'; dir = Join-Path $root 'create_instance' }
    java = @{ id = 'gundam_java263'; name = '건담 26.3 (Fabric)'; ver = 'fabric-loader-0.20.1-26.3'; dir = Join-Path $root 'java_instance' }
}[$Which]
try {
    if (-not (Test-Path "$file.gundam_bak")) { Copy-Item $file "$file.gundam_bak" }
    $j = Get-Content $file -Raw -Encoding UTF8 | ConvertFrom-Json
    $now = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ss.fffZ')
    $pr = $j.profiles.PSObject.Properties[$P.id]
    if (-not $pr) {
        $o = [pscustomobject]@{ name = $P.name; type = 'custom'; lastVersionId = $P.ver; gameDir = $P.dir; icon = 'Furnace'; javaArgs = '-Xmx4G -XX:+UnlockExperimentalVMOptions -XX:+UseG1GC'; created = $now; lastUsed = $now }
        $j.profiles | Add-Member -NotePropertyName $P.id -NotePropertyValue $o
    } else {
        $v = $pr.Value; $v.lastVersionId = $P.ver; $v.gameDir = $P.dir
        if ($v.PSObject.Properties['lastUsed']) { $v.lastUsed = $now } else { $v | Add-Member -NotePropertyName lastUsed -NotePropertyValue $now }
    }
    [IO.File]::WriteAllText($file, ($j | ConvertTo-Json -Depth 30), (New-Object Text.UTF8Encoding $false))
} catch {
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.MessageBox]::Show("런처 설정을 고치지 못했습니다. 런처만 엽니다.`n$($_.Exception.Message)", '건담') | Out-Null
}
if (-not $NoLaunch) { Start-Process $exe }
