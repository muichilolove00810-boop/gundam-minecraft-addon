# 테스트 게임(test_instance)을 Fabric 으로 바로 연다: python source/play_test.py [소환할 기체 id]    런처 없이 오프라인으로 실행하고, 게임은 이 스크립트가 끝나도 계속 켜져 있다
import json, os, sys, subprocess, shutil
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\', '/'); G = P+'/test_instance'; MC = os.environ['APPDATA'].replace('\\', '/')+'/.minecraft'; VER = '26.3'; F = 'fabric-loader-0.20.1-26.3'; W = G+'/saves/nu_test/datapacks/zz_once'
shutil.rmtree(W, ignore_errors=True)
if len(sys.argv) > 1:      # 들어가면 한 번만 소환하는 임시 데이터팩
    def w(p, s): p = f'{W}/{p}'; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf8', newline='\n').write(s)
    shutil.copytree(P+'/nu_gundam_datapack', W, ignore=lambda d, n: [x for x in n if x != 'pack.mcmeta']); u = sys.argv[1]
    w('data/minecraft/tags/function/load.json', '{"values":["zz_once:load"]}'); w('data/minecraft/tags/function/tick.json', '{"values":["zz_once:tick"]}'); w('data/zz_once/function/load.mcfunction', 'scoreboard objectives add zz_once dummy\nscoreboard players set #t zz_once 0\n')
    w('data/zz_once/function/tick.mcfunction', f'execute if entity @a if score #t zz_once matches ..60 run scoreboard players add #t zz_once 1\n'+''.join(f'execute if score #t zz_once matches 60 as @a[limit=1] at @s positioned ~{i*24} ~ ~ run function ms:summon/{x}\n' for i, x in enumerate(u.split(',')))+f'execute if score #t zz_once matches 60 run say {u} 소환\n')
j = json.load(open(f'{MC}/versions/{VER}/{VER}.json', encoding='utf8')); f = json.load(open(f'{MC}/versions/{F}/{F}.json', encoding='utf8')); cp = []
for l in f['libraries']: g, a, v = l['name'].split(':')[:3]; cp.append(f"{MC}/libraries/{g.replace('.', '/')}/{a}/{v}/{a}-{v}.jar")
cp = [c if os.path.exists(c) else f'{G}/loader/{os.path.basename(c)}' for c in cp]; miss = [c for c in cp if not os.path.exists(c)]; assert not miss, miss; have = {tuple(l['name'].split(':')[:2]) for l in f['libraries']}
for l in j['libraries']:
    ok = 'rules' not in l
    for x in l.get('rules', []):
        if x.get('os', {}).get('name') in (None, 'windows'): ok = x['action'] == 'allow'
    n = l['name'].split(':')
    if ok and 'artifact' in l.get('downloads', {}) and (len(n) > 3 or tuple(n[:2]) not in have):
        q = f"{MC}/libraries/{l['downloads']['artifact']['path']}"; os.path.exists(q) and cp.append(q)
cp.append(f'{MC}/versions/{VER}/{VER}.jar'); c = j['javaVersion']['component']; J = f'C:/Program Files (x86)/Minecraft Launcher/runtime/{c}/windows-x64/{c}/bin/javaw.exe'; U = json.load(open(G+'/usercache.json', encoding='utf8'))[0]
a = [J, '-Xss1M', '-Xms1G', '-Xmx4G', '-XX:+UseCompactObjectHeaders', '-XX:+UseStringDeduplication', '-XX:+UseZGC', '--enable-native-access=ALL-UNNAMED', '--add-exports', 'java.base/jdk.internal.misc=ALL-UNNAMED', '-cp', ';'.join(cp), f['mainClass'],
     '--username', U['name'], '--version', F, '--gameDir', G, '--assetsDir', MC+'/assets', '--assetIndex', j['assetIndex']['id'], '--uuid', U['uuid'].replace('-', ''), '--accessToken', '0', '--versionType', 'release', '--width', '1280', '--height', '720', '--quickPlaySingleplayer', 'nu_test']
p = subprocess.Popen(a, cwd=G, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x00000008 | 0x00000200); print('PID', p.pid)
