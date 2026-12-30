# 건담 서버 바로 접속: 다음에 게임이 켜지면 타이틀 화면에서 자동으로 서버에 접속하도록 표시한 뒤, 1.21.1 네오포지 설치로 런처를 연다
$root = Split-Path -Parent $PSScriptRoot
$cfg = Join-Path $root 'create_instance\config'
New-Item -ItemType Directory -Force $cfg | Out-Null
[IO.File]::WriteAllText((Join-Path $cfg 'nu_autojoin.txt'), 'substrate-playoffs.tun.ply.gg', (New-Object Text.UTF8Encoding $false))
& (Join-Path $PSScriptRoot 'open.ps1') -Which neo
