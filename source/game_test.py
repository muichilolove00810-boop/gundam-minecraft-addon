# 실제 게임 자동 점검: 임시 폴더에 별도 게임을 띄워 모든 기체를 소환 -> 탑승 -> 이동 -> 전 무장 발사 -> 변신/복귀 -> 하차 -> 제거하고 결과를 모은다
# python source/game_test.py [--only id,id] [--shots id,id:tf,id:cockpit] [--combat id,id (nu, sazabi 도 가능): 와이어 승하차, 조준, 무장별 실제 대미지, 밟기] [--kits: 제작법 전부를 자동 제작기로 만들어 보고 키트로 소환] [--space id,id: 우주로 올라가기, 무중력 이동, 행성·소행성 사진, 지상 복귀] [--limit 초] [--xmx 4G] [--keep]
# test_instance 는 월드 설정을 읽기만 한다. 켜져 있는 다른 게임은 건드리지 않는다. 끝나면 자기가 띄운 게임만 끈다
import json, os, sys, re, glob, shutil, subprocess, time, tempfile, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(HERE); MC = os.environ['APPDATA'].replace('\\', '/')+'/.minecraft'; VER = '26.3'
sys.path.insert(0, HERE); import classes as CLX, stats
sys.stdout.reconfigure(encoding='utf8')
ap = argparse.ArgumentParser(); ap.add_argument('--only', default=''); ap.add_argument('--shots', default=''); ap.add_argument('--combat', default=''); ap.add_argument('--kits', action='store_true'); ap.add_argument('--bundle', action='store_true'); ap.add_argument('--space', default=''); ap.add_argument('--sites', default='', help='우주시설 id,... : 가까이 가서 지어지는지'); ap.add_argument('--planets', default='all'); ap.add_argument('--keys', default='', help='진짜 키 입력으로 점검 (Fabric + test_keys.jar)'); ap.add_argument('--scene', default='', help='gear (소형 무장), id:equip (추가 장비), id:ntd, id:unit, id:unitkey, id:cloud, id:swap, id:psy'); ap.add_argument('--rate', default='80'); ap.add_argument('--mode', default='survival'); ap.add_argument('--limit', type=int, default=420); ap.add_argument('--xmx', default='4G'); ap.add_argument('--keep', action='store_true'); ap.add_argument('--out', default=P+'/screenshots/game'); A = ap.parse_args()
G = os.path.join(tempfile.gettempdir(), f'ms_game_test_{os.getpid()}').replace('\\', '/'); T = P+'/test_instance/saves/nu_test'; W = G+'/saves/t'
units = {}
for f in sorted(glob.glob(HERE+'/meta_orig/[a-z]*.json')): units.update({k: v for k, v in json.load(open(f, encoding='utf8')).items() if isinstance(v, dict) and v.get('cls')})
MATE = {v['form_of']: v for f in glob.glob(HERE+'/meta_orig/_forms_*.json') for v in json.load(open(f, encoding='utf8')).values()}      # 모습이 바뀌는 변신
ALT = bool(A.sites or A.combat or A.kits or A.space or A.scene or A.keys); only = [x for x in A.only.split(',') if x]; ids = only or list(units); D = P+'/nu_gundam_datapack/data'
# ---------- 점검 데이터팩 ----------
Z = W+'/datapacks/zz_test/data'
def w(p, s): p = f'{Z}/{p}'; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf8', newline='\n').write(s if s.endswith('\n') else s+'\n')
say = lambda t: f'tellraw @a {{"text":"ZZ|{t}"}}'
def steps(id):
    n = units[id]['cls']; root = f'@e[type=item_display,tag={n}_root,limit=1]'; fire = open(f'{D}/{n}/function/m/{id}/fire.mcfunction', encoding='utf8').read(); slots = [k for k in range(1, 6) if f'{n}_wpn matches {k}' in fire]; tf = 'tf/start' in fire; S = {}
    bad = lambda cond, what: f'execute {cond} run '+say(f'FAIL|{id}|{what}')
    pos = lambda v: f'execute as {root} store result score #{v}x zz run data get entity @s Pos[0] 100\nexecute as {root} store result score #{v}z zz run data get entity @s Pos[2] 100'
    move = lambda what: '\n'.join([pos('a'), f'execute as {root} at @s run function {n}:mech/go', pos('b'), 'scoreboard players set #m zz 0', 'execute unless score #ax zz = #bx zz run scoreboard players set #m zz 1', 'execute unless score #az zz = #bz zz run scoreboard players set #m zz 1', bad('if score #m zz matches 0', what)])
    def fired(k):      # 재사용 대기가 걸렸는지, 대기 없는 연사 무장은 탄이 나왔는지
        f = f'{D}/{n}/function/m/{id}/w{k}.mcfunction'; free = os.path.exists(f) and f'{n}_c{k} 0\n' in open(f, encoding='utf8').read()
        return bad(f'unless entity @e[tag={n}_shot,limit=1]' if free else f'unless score {root} {n}_c{k} matches 1..', f'무장 {k}')
    shoot = lambda k: f'scoreboard players set {root} {n}_c{k} 0\n'*(k < 6)+'\n'.join(f'scoreboard players set {root} {n}_{o} 0' for o in ('sp', 'sw', 'rk'))+f'\nscoreboard players set {root} {n}_wpn {k}\ntag @a add {n}_me\nexecute as {root} at @s run function {n}:m/{id}/fire\ntag @a remove {n}_me'
    S[1] = f'tp @a 0 151 0 0 0\nexecute as @a at @s run function ms:summon/{id}'
    dk_ = os.path.exists(f'{D}/{n}/function/m/{id}/deck.mcfunction') and 'nu_id' in open(f'{D}/{n}/function/m/{id}/deck.mcfunction', encoding='utf8').read().replace(n+'_id', 'nu_id')      # 어깨 위 받침이 있는 기체
    S[2] = '\n'.join([bad(f'unless entity {root}', '소환')]+[bad('unless entity @e[type=shulker,tag=ms_deck]', '받침')]*dk_+[ 'scoreboard players set #n zz 0', f'execute as {root} on passengers run scoreboard players add #n zz 1', bad(f'unless score #n zz matches {len(units[id]["parts"])}..', '부품 수'),
                      f'tag @a add {n}_try', f'execute as {root} run scoreboard players operation #id {n}_id = @s {n}_id', f'execute as {root} at @s run function {n}:pilot/mount', f'tag @a remove {n}_try'])
    S[4] = '\n'.join([bad(f'unless entity @a[tag=any_pilot,tag={n}_pilot]', '탑승'), bad(f'unless items entity @a hotbar.{slots[0]-1} *', '무장 아이템'), move('이동')])
    for k in slots: S[4] += '\n'+shoot(k)+'\n'+fired(k)
    if tf:      # 변신 동작 25틱을 한 틱에 몰아서 돌린다
        go = '\n'.join([f'execute as {root} at @s run function {n}:tf/morph']*25); idle = '\n'.join(f'scoreboard players set {root} {n}_{o} 0' for o in ('ft', 'tt'))+'\n'
        S[4] += '\n'+idle+shoot(7)+'\n'+go; S[5] = '\n'.join([bad(f'unless score {root} {n}_tf matches 1', '변신'), bad(f'unless score {root} {n}_tt matches 0', '변신 끝'), move('변신 이동')])
        if 2 in slots: S[5] += '\n'+shoot(2)+'\n'+bad(f'unless score {root} {n}_c2 matches 1..', '변신 무장')
        S[5] += '\n'+idle+shoot(7)+'\n'+go; S[6] = bad(f'unless score {root} {n}_tf matches 0', '복귀')+'\n'
    if id in MATE:      # 형태로 갈아입고, 모든 무장을 쏴 보고, 되돌아온다
        o = MATE[id]; tt_ = 68 if o.get('stages') else 24; go = '\n'.join([f'execute as {root} at @s run function {n}:form/tick with entity @s item.components."minecraft:custom_data"']*tt_); is_ = lambda i: f'if entity {root[:-1]},nbt={{item:{{components:{{"minecraft:custom_data":{{m:"{i}"}}}}}}}}]'
        model = lambda i, ps: '\n'.join(bad('as '+root+f' on passengers if entity @s[tag={n}_p_{p}] unless entity @s[nbt={{item:{{components:{{"minecraft:item_model":"ms:{i}/{p.lower()}"}}}}}}]', f'{i} 부품 {p}') for p in ps); fire2 = open(f'{D}/{n}/function/m/{o["id"]}/fire.mcfunction', encoding='utf8').read(); zero = f'scoreboard players set {root} {n}_tt 0\n'
        S[4] += '\n'+zero+shoot(7)+'\n'+bad(f'unless score {root} {n}_tt matches {tt_}', '형태 변신 시작')+'\n'+go; back = id; id2 = o['id']
        S[5] = '\n'.join([bad(is_(id2).replace('if ', 'unless ', 1), '형태 변신'), model(id2, o['parts']), bad(f'unless score {root} {n}_hx matches {stats.hp(o)*10}', '형태 체력'), bad('unless items entity @a hotbar.5 *', '형태 변신 아이템')])
        sh2 = lambda k: shoot(k).replace(f'm/{id}/', f'm/{id2}/')
        for k in range(1, 6):
            if f'{n}_wpn matches {k}' in fire2:
                f = f'{D}/{n}/function/m/{id2}/w{k}.mcfunction'; free = os.path.exists(f) and f'{n}_c{k} 0\n' in open(f, encoding='utf8').read(); S[5] += f'\nkill @e[tag={n}_shot]\n'+sh2(k)+'\n'+bad(f'unless entity @e[tag={n}_shot,limit=1]' if free else f'unless score {root} {n}_c{k} matches 1..', f'형태 무장 {k}')
        S[5] += '\n'+zero+sh2(7)+'\n'+go; S[6] = bad(is_(id).replace('if ', 'unless ', 1), '형태 복귀')+'\n'+model(id, units[id]['parts'])+'\n'+bad(f'unless score {root} {n}_hx matches {stats.hp(units[id])*10}', '복귀 체력')+'\n'
    S[6] = S.get(6, '')+'ride @a[limit=1] dismount'; S[8] = bad(f'if entity @a[tag={n}_pilot]', '하차')+'\ntp @a 0 151 0\nexecute as @a at @s run function ms:remove'; S[10] = bad('if entity @e[tag=ms_any]', '제거')+'\n'+bad('if entity @e[tag=ms_deck]', '받침 남음')+'\n'+bad('if entity @a[tag=any_pilot]', '하차 뒤 태그')+'\n'+bad(f'if entity @e[tag={n}_lift]', '승강기 남음')+'\nkill @e[type=!player]\nscoreboard players add #done zz 1\nscoreboard players add #i zz 1\nscoreboard players set #t zz 0'
    return S
shots = [x.split(':') for x in A.shots.split(',') if x]
def combat(id):
    if id in ('nu', 'sazabi'): n = {'nu': 'nu', 'sazabi': 'sz'}[id]; K = 1.; KD = dict(zip(range(1, 6), ('melee', *[{**stats.NU, **(stats.SZ if id == 'sazabi' else {})}[k] for k in ('rifle', 'bazooka', 'funnel', 'vulcan')]))); u = dict(id=id, h=22); fire = f'{n}:mech/fire'
    else: u = units[id]; n = u['cls']; K = CLX.info(HERE+'/meta_orig', n)[0]; KD = {int(s): (w[0] if isinstance(w, list) else {1: 'melee', 2: 'beam', 3: 'bz', 4: 'funnel', 5: 'vulcan'}[int(s)]) for s, w in u['w'].items()}; fire = f'{n}:m/{id}/fire'
    r = f'@e[type=item_display,tag={n}_root,limit=1]'; SE = (22.3 if K == 1 else CLX.info(HERE+'/meta_orig', n)[1]); Q = {}; h = '@e[tag=zzt,limit=1]'; pos = f'execute as @a store result score #py zz run data get entity @s Pos[1] 10'
    info = lambda t, v, want: f'tellraw @a [{{"text":"ZZ|INFO|{id}|{t}|"}},{{"score":{{"name":"{v}","objective":"zz"}}}},{{"text":"|{want}"}}]'
    Q[1] = f'difficulty easy\ntp @a 0 151 0 0 0\nexecute as @a at @s run function ms:summon/{id}'
    Q[5] = f'tag @a add {n}_try\nexecute as {r} run scoreboard players operation #id {n}_id = @s {n}_id\nexecute as {r} at @s run function {n}:pilot/lift_call\ntag @a remove {n}_try'
    Q[12] = 'execute unless entity @a[tag=%s_lifting] run ' % n+say(f'FAIL|{id}|와이어에 못 탐'); Q[35] = pos+'\n'+info('올라가는 중 높이(x10)', '#py', '1510 보다 높음')
    Q[75] = f'execute unless entity @a[tag={n}_pilot] run '+say(f'FAIL|{id}|와이어 탑승이 안 끝남')+f'\nexecute if entity @e[tag={n}_lift] run '+say(f'FAIL|{id}|승강기가 남음'); t = 80
    def put(z, x=0): return f'kill @e[tag=zzt]\nexecute at {r} rotated ~ 0 positioned ^{x:.2f} ^{-SE:.2f} ^{z:.2f} run summon husk ~ ~ ~ {{Tags:[zzt],NoAI:1b,Silent:1b,PersistenceRequired:1b,attributes:[{{id:"minecraft:max_health",base:1000}}],Health:1000f}}'
    look = f'execute as @a at @s anchored eyes facing entity {h} eyes run rotate @s ~ ~'; loss = f'scoreboard players set #h zz 1000\nexecute store result score #g zz run data get entity {h} Health 1\nscoreboard players operation #h zz -= #g zz'
    for s, k in sorted(KD.items()):
        near = k in ('melee', 'fist', 'whip', 'flame'); w8 = 70 if k == 'funnel' else 16
        Q[t] = put(9*K if near else 26); Q[t+2] = look; Q[t+14] = look+'\n'+(f'scoreboard players set {r} {n}_c{s} 0\n' if s < 5 or id != 'nu' else '')+f'scoreboard players set {r} {n}_wpn {s}\ntag @a add {n}_me\nexecute as {r} at @s run function {fire}\ntag @a remove {n}_me'
        if s == 2 and not near: Q[t+13] = f'execute store result score #a zz run scoreboard players get {r} {n}_ap\n'+info('조준 칸(아래를 볼 때 7 이상)', '#a', '7..12')
        Q[t+14+w8] = loss+'\n'+info(f'{s}번 {k} 대미지', '#h', stats.damage(u, k))+f'\nexecute if score #h zz matches ..0 run '+say(f'FAIL|{id}|{s}번 {k} 안 맞음'); t += 18+w8
    Q[t] = put(2.*K, 2.*K); Q[t+4] = f'execute as {r} at @s run function {n}:mech/step_l'; Q[t+5] = loss+'\n'+info('밟기', '#h', stats.damage(u, 'stomp'))+'\nexecute if score #h zz matches ..0 run '+say(f'FAIL|{id}|밟기 안 맞음')+'\nkill @e[tag=zzt]'; t += 8
    # 체력: 다른 기체를 앞에 세우고 1번, 2번 무장으로 때린다 -> 표적의 체력이 줄고 내 체력은 그대로 -> 표적 파괴
    m2, mid = ('nu', 'nu') if id == 'sazabi' else ('sz', 'sazabi'); r2 = f'@e[type=item_display,tag={m2}_root,limit=1]'; b, b2 = (f'@e[type=wandering_trader,tag={x}_body,limit=1]' for x in (n, m2)); bad = lambda c, x: f'execute {c} run '+say(f'FAIL|{id}|{x}')
    look2 = f'execute as @a at @s anchored eyes facing entity {b2} eyes run rotate @s ~ ~'; lost = lambda v, q, o: f'scoreboard players operation #{v} zz = {q} {o}_hx\nscoreboard players operation #{v} zz -= {q} {o}_hp'
    Q[t] = f'execute at {r} rotated ~ 0 positioned ^ ^{-SE:.2f} ^{9*K+4:.1f} rotated ~180 0 run function {m2}:spawn_here'
    Q[t+5] = '\n'.join(bad(f'unless score {q} {o}_hx matches {stats.hp(x)*10}', f'최대 체력 {w_}') for q, o, x, w_ in ((r, n, u, '나'), (r2, m2, dict(id=mid, h=22), '표적')))+'\n'+bad(f'unless entity {b}', '몸통 없음')+'\n'+bad(f'unless entity {b2}', '표적 몸통 없음'); t += 8
    for s in (1, 2):
        k = KD.get(s)
        if not k: continue
        Q[t] = f'scoreboard players operation {r2} {m2}_hp = {r2} {m2}_hx\n'+look2; Q[t+12] = look2+f'\nscoreboard players set {r} {n}_c{s} 0\nscoreboard players set {r} {n}_wpn {s}\ntag @a add {n}_me\nexecute as {r} at @s run function {fire}\ntag @a remove {n}_me'
        Q[t+30] = lost('h', r2, m2)+'\n'+info(f'기체끼리 {s}번 {k} 체력 감소(x10)', '#h', stats.damage(u, k)*10)+'\n'+bad('if score #h zz matches ..0', f'기체끼리 {s}번 안 맞음')+'\n'+lost('o', r, n)+'\n'+bad('unless score #o zz matches 0', '내 무기에 내가 맞음'); t += 34
    Q[t] = f'damage {b} 50 minecraft:mob_attack'; Q[t+2] = lost('o', r, n)+'\n'+info('피격 50 의 체력 감소(x10)', '#o', 500)+'\n'+bad('unless score #o zz matches 495..505', '피격'); Q[t+3] = f'scoreboard players set {r} {n}_hr 0'; Q[t+23] = lost('h', r, n)+'\n'+info('1초 회복 뒤 감소(x10)', '#h', '500 보다 작음')+'\n'+bad('unless score #h zz < #o zz', '회복 안 됨')
    Q[t+24] = f'scoreboard players set {r2} {m2}_hp 5\ndamage {b2} 100 minecraft:mob_attack'; Q[t+28] = '\n'.join(bad(f'if entity @e[tag={m2}_{x}]', '파괴 뒤 남음 '+x) for x in ('root', 'part', 'seat', 'body'))+f'\nkill @e[type=item]\n'+bad(f'unless entity @a[tag={n}_pilot]', '내 조종사가 내려짐'); t += 32
    Q[t] = 'ride @a[limit=1] dismount'; Q[t+6] = f'execute unless entity @a[tag={n}_lifting] run '+say(f'FAIL|{id}|와이어 하차 시작 안 됨'); Q[t+60] = pos+'\n'+info('내린 뒤 높이(x10)', '#py', '1510~1520')+f'\nexecute if entity @a[tag=any_pilot] run '+say(f'FAIL|{id}|하차 후 태그 남음')+f'\nexecute unless entity @e[type=interaction,tag={n}_seat] run '+say(f'FAIL|{id}|좌석 없음')
    Q[t+62] = f'gamemode survival @a\nscoreboard players set @a zz 0\ntag @a add {n}_try\nexecute as {r} run scoreboard players operation #id {n}_id = @s {n}_id\nexecute as {r} at @s run function {n}:pilot/mount\ntag @a remove {n}_try'
    Q[t+66] = bad(f'unless entity @a[tag={n}_pilot]', '다시 탑승')+f'\nscoreboard players set {r} {n}_hp 5\ndamage {b} 100 minecraft:mob_attack'
    Q[t+100] = '\n'.join(bad(f'if entity @e[tag={n}_{x}]', '내 기체 파괴 뒤 남음 '+x) for x in ('root', 'part', 'seat', 'body'))+'\n'+bad('if entity @a[tag=any_pilot]', '파괴 뒤 탑승 태그')+'\nexecute store result score #py zz run data get entity @a[limit=1] Health 1\n'+info('탈출한 조종사 생명력', '#py', 20)+'\n'+bad('unless score #py zz matches 15..', '탈출 때 다침')+'\ngamemode creative @a'; t += 40
    Q[t+62] = 'execute as @e[type=item_display,tag=%s_root] at @s run function %s:mech/remove\nkill @e[type=!player]\ndifficulty peaceful\nscoreboard players add #i zz 1\nscoreboard players set #t zz 0' % (n, n); return Q
def space_(id):
    u = units.get(id) or {}; n = {'nu': 'nu', 'sazabi': 'sz'}.get(id) or u['cls']; r = f'@e[type=item_display,tag={n}_root,limit=1]'; bad = lambda c, x: f'execute {c} run '+say(f'FAIL|{id}|{x}'); py = f'execute store result score #%s zz run data get entity {r} Pos[1] 100'
    import space; Q = {1: f'tp @a 0 151 0 0 0\nexecute as @a at @s run function ms:summon/{id}', 3: f'tag @a add {n}_try\nexecute as {r} run scoreboard players operation #id {n}_id = @s {n}_id\nexecute as {r} at @s run function {n}:pilot/mount\ntag @a remove {n}_try', 10: f'execute as {r} at @s run tp @s ~ 305 ~'}
    seat = bad(f'unless entity @a[tag={n}_pilot]', '%s 조종 끊김')+f'\nscoreboard players set #r zz 0\nexecute as {r} on passengers if entity @s[type=player] run scoreboard players set #r zz 1\n'+bad('unless score #r zz matches 1', '%s 좌석에서 떨어짐')
    Q[40] = bad(f'unless data entity @a[limit=1] {{Dimension:"ms:space"}}', '우주로 안 감')+'\n'+seat % ('우주', '우주'); Q[80] = py % 'a'; Q[100] = py % 'b'+'\n'+bad('unless score #a zz = #b zz', '무중력 유지'); Q[102] = f'scoreboard players set #p {n}_tmp 1\nscoreboard players set {r} {n}_j 1\nexecute as {r} at @s run function {n}:mech/vertical'
    Q[104] = py % 'c'+'\n'+bad('unless score #c zz > #b zz', '우주 상승'); Q[160] = say(f'SHOT|space_{id}'); Q[200] = f'execute as {r} at @s run tp @s ~ 5 ~'; Q[230] = bad(f'unless data entity @a[limit=1] {{Dimension:"minecraft:overworld"}}', '지상으로 안 감')+'\n'+seat % ('지상', '지상')
    Q[232] = 'ride @a[limit=1] dismount'; Q[236] = 'execute as @e[type=item_display,tag=%s_root] at @s run function %s:mech/remove\ngamemode spectator @a' % (n, n); t = 240
    if id == A.space.split(',')[0]:
        for k, (ko, x, z, R, *_z) in space.PL.items():
            if A.planets != 'all' and k not in A.planets.split(','): continue
            Q[t] = f'execute in ms:space run tp @a {x-R*1.5:.0f} {space.CY+R*.7:.0f} {z-R*1.7:.0f} facing {x} {space.CY-15} {z}'; Q[t+150] = say('SHOT|planet_'+k)
            Q[t+151] = '\n'.join(f'execute in ms:space positioned {x} {space.CY} {z} unless block ~ ~{y} ~ #minecraft:air run scoreboard players add #pl zz 1' for y in (0, R//2, -R//2)); t += 190
        if A.planets != 'all': Q[t-1] = f'execute unless score #pl zz matches {3*len(A.planets.split(","))} run '+say('FAIL|행성이 없음')
        Q[t] = 'execute in ms:space run tp @a 420 150 420 -45 -10'; Q[t+150] = say('SHOT|asteroids'); t += 190
    Q[t+2] = 'gamemode creative @a\nexecute in minecraft:overworld run tp @a 0 151 0 0 0\nscoreboard players add #i zz 1\nscoreboard players set #t zz 0'; return Q
def site_(id):      # 우주시설: 옆으로 이동 -> 저절로 지어지는지 -> 블록이 있는지
    import sites; i = [s['id'] for s in sites.SITES].index(id); S = sites.SITES[i]; X, Z = sites.spots(len(sites.SITES))[i]; sx, sy, sz = S['size']; bad = lambda c, x: f'execute {c} run '+say(f'FAIL|{id}|{x}')
    Q = {1: f'gamemode spectator @a\nexecute as @a at @s run function ms:site/go/{id}', 5: f'execute in ms:space run tp @a {X+sx*.62:.0f} {sites.CY+sy*.5:.0f} {Z+sz*.5+max(sx, sy)*.5:.0f} facing {X} {sites.CY-6} {Z}'}
    Q[260] = bad(f'unless score #s_{id} ms_ct matches 1', '안 지어짐')+f'\nscoreboard players set #n zz 0\nexecute in ms:space store result score #n zz run clone {X-15} {sites.CY-20} {Z-15} {X+15} {sites.CY+12} {Z+15} {X-15} {sites.CY-20} {Z-15} masked force\n'+(bad('unless score #n zz matches 15..', '가운데에 블록이 없음') if id not in ('requiem', 'luna2', 'artemis') else '')+f'\ntellraw @a [{{"text":"ZZ|INFO|{id}|가운데 블록 "}},{{"score":{{"name":"#n","objective":"zz"}}}}]\ntitle @a clear'
    Q[262] = f'tellraw @a [{{"text":"ZZ|INFO|{id}|카메라 "}},{{"entity":"@p","nbt":"Pos"}},{{"text":" "}},{{"entity":"@p","nbt":"Dimension"}},{{"text":" "}},{{"entity":"@p","nbt":"Rotation"}}]'
    Q[340] = say('SHOT|site_'+id); Q[420] = 'scoreboard players add #i zz 1\nscoreboard players set #t zz 0'; return Q
def keys_(id):      # 실제 우클릭: 핫바 칸을 고르고, 무기를 다 바꿔 들 때까지 기다렸다가 사용 키를 한 번 누른다
    n = {'nu': 'nu', 'sazabi': 'sz'}.get(id) or units[id]['cls']; kit = open(glob.glob(f'{D}/{n}/function/'+(f'm/{id}/' if id in units else 'pilot/')+'kit.mcfunction')[0], encoding='utf8').read(); r = f'@e[type=item_display,tag={n}_root,limit=1]'; bad = lambda c, x: f'execute {c} run '+say(f'FAIL|{id}|{x}')
    its = re.findall(r'hotbar\.(\d) with \S+?custom_data=\{\w+:1b,\w+:"(\w+)"', kit); N = dict(saber=1, rifle=2, bazooka=3, funnel=4, vulcan=5, form=7); t = 30
    Q = {1: f'scoreboard objectives add zk dummy\nscoreboard players set #rate zk {A.rate}\nscoreboard players set #keys zk 0\ngamemode {A.mode} @a\ntp @a 0 151 0 0 0\nexecute as @a at @s run function ms:summon/{id}', 3: f'tag @a add {n}_try\nexecute as {r} run scoreboard players operation #id {n}_id = @s {n}_id\nexecute as {r} at @s run function {n}:pilot/mount\ntag @a remove {n}_try'}
    for i, k in its:
        if k not in N: continue
        c = N[k]; Q[t] = f'scoreboard players set #slot zk {int(i)+1}\nscoreboard players set #u zz 0'; Q[t+42] = f'execute store result score #u zz run scoreboard players get @a[limit=1] ms_use\nscoreboard players set {r} {n}_c{c} 0\n'*(c < 6)+'scoreboard players set #use zk 1'; ok = [f'if score {r} {n}_c{c} matches 1..']*(c < 6)+[f'if entity @e[tag={n}_shot]', f'if score {r} {n}_tt matches 1..', f'if score {r} {n}_sw matches 1..', f'if score {r} {n}_rk matches 1..']
        ck = '\n'.join(f'execute {o} run scoreboard players set #ok zz 1' for o in ok); Q[t+42] += '\nscoreboard players set #ok zz 0'; W_ = 30
        for i_ in range(1, W_): Q[t+42+i_] = ck
        Q[t+42+W_] = ck+f'\nexecute if score #ok zz matches 0 run tellraw @a [{{"text":"ZZ|FAIL|{id}|우클릭 {k} (us/wpn/sp/tt/cr ="}},'+',{"text":"/"},'.join(f'{{"score":{{"name":"{r}","objective":"{n}_{q}"}}}}' for q in ('us', 'wpn', 'sp', 'tt', 'cr'))+',{"text":")"}]'
        t += 44+W_+(75 if k == 'form' else 0)
    Q[t] = 'ride @a[limit=1] dismount'; Q[t+4] = 'tp @a 0 151 0\nexecute as @a at @s run function ms:remove\nkill @e[type=!player]\nscoreboard players add #i zz 1\nscoreboard players set #t zz 0'; return Q
def gear_():      # 플레이어용 소형 무장 (모드): 손에 든 모습 사진, 빔·매그넘·바주카 실제 우클릭 피해, 사벨·호크 왼쪽 클릭, 제트팩 상승·돌진·낙하 피해
    G = ['gear_beam_rifle', 'gear_beam_magnum', 'gear_bazooka', 'gear_beam_saber', 'gear_heat_hawk', 'gear_shield', 'gear_jetpack']; B = 'nu_blocks:'
    bad = lambda c, x: f'execute {c} run '+say(f'FAIL|gear|{x}'); shot = lambda x: say(f'SHOT|gear_{x}'); slot = lambda k: f'scoreboard players set #slot zk {k}'; cam = lambda v: f'scoreboard players set #cam zk {v}'; keys = lambda k: f'scoreboard players set #keys zk {k}'
    info = lambda t, v: f'tellraw @a [{{"text":"ZZ|INFO|gear|{t} "}},{{"score":{{"name":"{v}","objective":"zz"}}}}]'; hp = lambda v, tg: f'execute store result score #{v} zz run data get entity @e[tag={tg},limit=1] Health 10'
    pos = lambda v: '\n'.join(f'execute store result score #{v}{a} zz run data get entity @a[limit=1] Pos[{i}] 100' for i, a in enumerate('xyz'))
    golem = lambda tg, z: f'summon iron_golem 0 151 {z} {{NoAI:1b,Tags:[{tg}],Rotation:[180f,0f]}}'
    Q = {1: 'scoreboard objectives add zk dummy\nscoreboard players set #rate zk 20\n'+keys(0)+'\ngamemode survival @a\nclear @a\neffect give @a resistance 1000 4 true\neffect give @a saturation 1000 1 true\ntp @a 0 151 -2 0 0\n'+'\n'.join(f'item replace entity @a hotbar.{k} with {B}{x}' for k, x in enumerate(G))}
    t = 20
    for k, x in enumerate(G):      # 든 모습: 앞에서 (3인칭), 1인칭
        Q[t] = slot(k+1)+'\n'+cam(2)+('\nitem replace entity @a weapon.offhand with '+B+'gear_shield' if x == 'gear_shield' else '\nitem replace entity @a weapon.offhand with air'); Q[t+50] = shot(x[5:]+'_front'); Q[t+90] = cam(0); Q[t+140] = shot(x[5:]+'_fp'); t += 180      # 사진이 1초 넘게 늦게 찍힐 때가 있다
    Q[t] = cam(0)+'\nitem replace entity @a weapon.offhand with air\ntp @a 0 151 0 0 0\n'+golem('zt1', 8); Q[t+4] = slot(1); Q[t+14] = 'tp @a 0 151 0 0 3\nscoreboard players set #use zk 1'
    Q[t+20] = hp('a', 'zt1')+'\n'+info('빔 라이플 뒤 골렘 체력(x10)', '#a')+'\n'+bad('unless score #a zz matches ..930', '빔 라이플 피해 없음')+'\nkill @e[tag=zt1]\n'+golem('zt2', 8)+'\n'+golem('zt3', 12)+'\n'+slot(2); t += 24
    Q[t+12] = 'tp @a 0 151 0 0 3\nscoreboard players set #use zk 1'; Q[t+14] = shot('magnum_fire')
    Q[t+20] = hp('a', 'zt2')+'\n'+hp('b', 'zt3')+'\n'+info('매그넘 앞 골렘(x10)', '#a')+'\n'+info('매그넘 뒤 골렘(x10)', '#b')+'\n'+bad('unless score #a zz matches ..800', '매그넘 앞 피해')+'\n'+bad('unless score #b zz matches ..800', '매그넘 꿰뚫기')+'\nkill @e[tag=zt2]\nkill @e[tag=zt3]\n'+golem('zt4', 14)+'\n'+slot(3); t += 24
    Q[t+12] = 'tp @a 0 151 0 0 3\nscoreboard players set #use zk 1'; Q[t+15] = shot('bazooka_fly'); Q[t+40] = hp('a', 'zt4')+'\n'+info('바주카 뒤 골렘(x10)', '#a')+'\n'+bad('unless score #a zz matches ..950', '바주카 피해')+'\nkill @e[tag=zt4]\n'+golem('zt5', 2.6)+'\n'+slot(4); t += 44
    for k, x in ((4, '사벨'), (5, '호크')):
        Q[t+12] = 'tp @a 0 151 0 0 10\nscoreboard players set #atk zk 1'; Q[t+18] = hp('a', 'zt5')+'\n'+info(f'{x} 뒤 골렘(x10)', '#a')+'\n'+bad('unless score #a zz matches ..900', f'{x} 피해')+'\nexecute store result score #f zz run data get entity @e[tag=zt5,limit=1] Fire\n'+info(f'{x} 불(틱)', '#f')+'\n'+bad('unless score #f zz matches 1..', f'{x} 불이 안 붙음')
        Q[t+20] = 'data merge entity @e[tag=zt5,limit=1] {Health:100f,Fire:0s}\n'+slot(k+1); t += 44      # 죽은 골렘의 쓰러지는 몸이 다음 클릭을 막지 않게 같은 골렘을 되살려 쓴다, 도끼 공격 충전 기다림
    Q[t] = 'kill @e[tag=zt5]\nitem replace entity @a armor.chest with '+B+'gear_jetpack\neffect clear @a resistance\ntp @a 0 151 -50 0 0\n'+slot(7)+'\n'+cam(1); Q[t+6] = pos('a')+'\n'+keys(1 << 11); Q[t+20] = shot('jet_up'); Q[t+36] = pos('b')+'\n'+keys((1 << 7) | (1 << 12))+'\nscoreboard players operation #by zz -= #ay zz\n'+info('제트팩 1.5초 상승(x100)', '#by')+'\n'+bad('unless score #by zz matches 400..', '제트팩으로 안 올라감')
    Q[t+44] = shot('jet_dash')+'\n'+cam(2); Q[t+66] = pos('c')+'\n'+keys(0)+'\nscoreboard players operation #cz zz -= #bz zz\n'+info('제트팩 1.5초 돌진(x100)', '#cz')+'\n'+bad('unless score #cz zz matches 1200..', '제트팩 돌진이 느림')+'\n'+cam(0)
    Q[t+130] = 'execute store result score #h zz run data get entity @a[limit=1] Health 10\n'+info('착지 뒤 체력(x10)', '#h')+'\n'+bad('unless score #h zz matches 200..', '제트팩 낙하 피해')+'\n'+bad('unless entity @a[nbt={OnGround:1b}]', '착지 안 함')
    Q[t+134] = 'clear @a\nkill @e[type=!player]\ngamemode creative @a\ntp @a 0 151 0 0 0\nscoreboard players add #i zz 1\nscoreboard players set #t zz 0'; return Q
def cockpit_(id='rx78', n_=int(os.environ.get('NU_CKN', 1))):      # 조종석 1인칭: 두 팔이 조종간을 잡는지, 앞으로·위로 키를 누르면 조종간이 기우는지 (NU_CK 로 자리 후보 여러 개)
    n = {'nu': 'nu', 'sazabi': 'sz'}.get(id) or units[id]['cls']; r = f'@e[type=item_display,tag={n}_root,limit=1]'; shot = lambda x: say(f'SHOT|cockpit_{x}'); keys = lambda k: f'scoreboard players set #keys zk {k}'
    Q = {1: f'scoreboard objectives add zk dummy\nscoreboard players set #rate zk 20\n{keys(0)}\ngamemode survival @a\nxp set @a 0 levels\ntp @a 0 151 0 0 0\nexecute as @a at @s run function ms:summon/{id}',
         3: f'tag @a add {n}_try\nexecute as {r} run scoreboard players operation #id {n}_id = @s {n}_id\nexecute as {r} at @s run function {n}:pilot/mount\ntag @a remove {n}_try', 30: 'scoreboard players set #cam zk 0'}; t = 60
    for w_ in (os.environ.get('NU_CKW', 'rifle').split(',') if os.environ.get('NU_CKARM') else ['']):
        for k in range(n_): Q[t] = f'xp set @a {k} levels'+(f'\nscoreboard players set #slot zk {dict(rifle=2,bazooka=3,saber=1)[w_]}' if w_ else ''); Q[t+45] = shot(f'{w_}v{k}'); t += 60
    for k, x in ((2, 'rifle'), (3, 'bazooka'), (1, 'saber')): Q[t] = f'scoreboard players set #slot zk {k}'; Q[t+28] = shot(x); t += 60      # 사진은 1~1.5초 늦게 찍힌다      # 무기를 든 기체 팔과 내 손이 함께 보이는지
    Q[t] = keys(1 << 7); Q[t+40] = shot('forward'); Q[t+46] = keys(1 << 11); Q[t+86] = shot('up'); Q[t+92] = keys(1 << 9); Q[t+132] = shot('left'); Q[t+136] = keys(0)
    Q[t+180] = 'execute as @a run ride @s dismount\nkill @e[type=!player]\ngamemode creative @a\ntp @a 0 151 0 0 0\nscoreboard players add #i zz 1\nscoreboard players set #t zz 0'; return Q
def ore_():      # 건다리움 광물 (모드): 돌·심층암 덩어리에 광맥을 놓아 광석이 생기는지, 캐면 원석이 나오는지, 합금 제작법이 있는지, 사진
    B = 'nu_blocks:'; bad = lambda c, x: f'execute {c} run '+say(f'FAIL|ore|{x}'); info = lambda t, v: f'tellraw @a [{{"text":"ZZ|INFO|ore|{t} "}},{{"score":{{"name":"{v}","objective":"zz"}}}}]'
    Q = {1: 'gamemode creative @a\nclear @a\nkill @e[type=!player]\nfill 20 120 20 35 127 35 minecraft:stone\nfill 20 112 20 35 119 35 minecraft:deepslate'}
    Q[4] = '\n'.join(f'place feature {B}gundarium_ore {x} {y} {z}' for x, y, z in ((24, 124, 24), (31, 124, 31), (24, 116, 31), (31, 116, 24), (27, 120, 27), (28, 123, 22), (22, 115, 28)))
    Q[8] = (f'execute store result score #a zz run clone 20 112 20 35 127 35 20 112 20 filtered {B}gundarium_ore force\nexecute store result score #b zz run clone 20 112 20 35 127 35 20 112 20 filtered {B}deepslate_gundarium_ore force\n'
            + info('돌 광석 수', '#a')+'\n'+info('심층암 광석 수', '#b')+'\n'+bad('unless score #a zz matches 1..', '돌 광석이 안 생김')+'\n'+bad('unless score #b zz matches 1..', '심층암 광석이 안 생김'))
    Q[10] = (f'setblock 0 150 6 {B}gundarium_ore\nloot spawn 0 152 6 mine 0 150 6 minecraft:iron_pickaxe\nsetblock 1 150 6 {B}deepslate_gundarium_ore\nloot spawn 1 152 6 mine 1 150 6 minecraft:diamond_pickaxe')
    Q[12] = (f'execute store result score #r zz if entity @e[type=item,nbt={{Item:{{id:"{B}raw_gundarium"}}}}]\n'+info('캔 원석 더미', '#r')+'\n'+bad('unless score #r zz matches 2', '철·다이아 곡괭이로 캔 원석이 2 더미가 아님')
            + f'\nkill @e[type=item]\nexecute store result score #c zz run recipe give @a {B}gundarium_alloy\nexecute store result score #d zz run recipe give @a {B}gundarium_ingot_from_smelting_raw_gundarium\nexecute store result score #e zz run recipe give @a {B}gundarium_ingot_block\n'
            + bad('unless score #c zz matches 1', '합금 제작법 없음')+'\n'+bad('unless score #d zz matches 1', '원석 굽기 제작법 없음')+'\n'+bad('unless score #e zz matches 1', '주괴 블록 제작법 없음'))
    Q[14] = (f'setblock 0 151 4 {B}gundarium_ore\nsetblock 1 151 4 {B}deepslate_gundarium_ore\nsetblock 2 151 4 {B}raw_gundarium_block\nsetblock 3 151 4 {B}gundarium_ingot_block\nfill 0 150 4 3 150 4 minecraft:stone\n'
             f'item replace entity @a hotbar.0 with {B}raw_gundarium 5\nitem replace entity @a hotbar.1 with {B}gundarium_ingot 7\nscoreboard players set #slot zk 2\ntime set day\ntp @a 1.5 151.5 1.2 0 25')
    Q[34] = say('SHOT|ore_blocks')
    Q[140] = 'fill 0 150 4 3 151 4 minecraft:air\nfill 20 112 20 35 127 35 minecraft:air\nclear @a\nkill @e[type=!player]\ntp @a 0 151 0 0 0\nscoreboard players add #i zz 1\nscoreboard players set #t zz 0'; return Q
def gtest_(n=int(os.environ.get('GTEST', 8))):      # 손에 든 방향 고르기용: jar 에 넣은 nu_blocks:gtest_<k> 를 차례로 들고 앞(3인칭)과 1인칭 사진
    Q = {1: 'scoreboard objectives add zk dummy\nscoreboard players set #rate zk 20\nscoreboard players set #keys zk 0\ngamemode survival @a\nclear @a\ntp @a 0 151 0 0 0\nscoreboard players set #slot zk 1'}; t = 20
    for k in range(n):
        Q[t] = f'item replace entity @a hotbar.0 with minecraft:stick[minecraft:item_model="nu_blocks:gtest_{k}"] {k+1}\nscoreboard players set #cam zk 2'; Q[t+50] = say(f'SHOT|gtest_{k}_front'); Q[t+90] = 'scoreboard players set #cam zk 0'; Q[t+140] = say(f'SHOT|gtest_{k}_fp'); t += 180      # 사진이 늦게 찍혀도 섞이지 않게 넉넉히, 개수 = 후보 번호
    Q[t] = 'clear @a\ngamemode creative @a\nscoreboard players add #i zz 1\nscoreboard players set #t zz 0'; return Q
def scene(id, m):      # 진짜 키 입력으로 보는 장면 (보통 속도): ntd 디스트로이, unit 방향키로 분리 유닛, unitkey 전용 아이템으로, cloud 구름 위 떨림, swap 무기를 바꾸자마자 우클릭
    n = {'nu': 'nu', 'sazabi': 'sz'}.get(id) or units[id]['cls']; r = f'@e[type=item_display,tag={n}_root,limit=1]'; dr = f'@e[type=item_display,tag={n}_dr,limit=1]'; bad = lambda c, x: f'execute {c} run '+say(f'FAIL|{id}|{m} {x}'); shot = lambda x: say(f'SHOT|{id}_{m}_{x}'); slot = lambda k: f'scoreboard players set #slot zk {k}'; use = 'scoreboard players set #use zk 1'; keys = lambda k: f'scoreboard players set #keys zk {k}'
    info = lambda t, v: f'tellraw @a [{{"text":"ZZ|INFO|{id}|{t} "}},{{"score":{{"name":"{v}","objective":"zz"}}}}]'; pos = lambda v, e: '\n'.join(f'execute store result score #{v}{a} zz run data get entity {e} Pos[{i}] 100' for i, a in enumerate('xyz')); same = lambda a, b: ' '.join(f'if score #{a}{q} zz = #{b}{q} zz' for q in 'xz'); near = lambda a, b: '\n'.join([f'scoreboard players set #{a}{b} zz 0']+[f'scoreboard players operation #d zz = #{a}{q} zz\nscoreboard players operation #d zz -= #{b}{q} zz\nexecute unless score #d zz matches -30..30 run scoreboard players set #{a}{b} zz 1' for q in 'xz'])
    seated = lambda x: f'scoreboard players set #r zz 0\nexecute as {r} on passengers if entity @s[type=player] run scoreboard players set #r zz 1\n'+bad('unless score #r zz matches 1', x+' 좌석에 없음')+'\n'+bad(f'unless entity @a[tag={n}_pilot,gamemode=survival]', x+' 게임 모드/조종 태그')
    Q = {1: f'scoreboard objectives add zk dummy\nscoreboard players set #rate zk 20\n{keys(0)}\ngamemode survival @a\ntp @a 0 151 0 0 0\nitem replace entity @a hotbar.1 with minecraft:stick 5\nitem replace entity @a hotbar.5 with minecraft:apple 3\nitem replace entity @a hotbar.7 with minecraft:bread 2\nexecute as @a at @s run function ms:summon/{id}', 3: f'tag @a add {n}_try\nexecute as {r} run scoreboard players operation #id {n}_id = @s {n}_id\nexecute as {r} at @s run function {n}:pilot/mount\ntag @a remove {n}_try', 40: slot(6), 70: use}
    if m == 'ntd':
        o = MATE[id]['id']; is_ = lambda i: f'entity {r[:-1]},nbt={{item:{{components:{{"minecraft:custom_data":{{m:"{i}"}}}}}}}}]'
        Q[80] = bad(f'unless entity @a[tag={n}_cine,gamemode=spectator]', '정면 카메라 시작 안 됨')+'\n'+shot('1'); Q[86] = shot('1b'); Q[96] = shot('2'); Q[108] = shot('3'); Q[126] = shot('4')
        Q[160] = seated('변신 뒤')+'\n'+bad('unless '+is_(o), '모습')+'\n'+bad('unless items entity @a hotbar.1 *[custom_data~{%s:"rifle"}]' % n, '무장 아이템')+'\n'+bad(f'if entity @e[tag={n}_cam]', '카메라 남음')+'\n'+slot(2); Q[185] = shot('cockpit'); Q[190] = f'execute store result score #q zz run scoreboard players get {r} {n}_nt\n'+info('남은 시간(틱)', '#q')+'\n'+use
        Q[200] = bad(f'unless score {r} {n}_c2 matches 1..', '변신 뒤 우클릭'); Q[210] = f'scoreboard players set {r} {n}_nt 205'; Q[225] = shot('warn'); Q[440] = bad(f'unless score {r} {n}_tt matches 1..', '자동 해제 시작 안 됨'); Q[443] = shot('off1'); Q[452] = shot('off2'); Q[463] = shot('off')
        Q[520] = seated('해제 뒤')+'\n'+bad('unless '+is_(id), '자동 해제 뒤 모습')+'\n'+bad('unless entity @a[nbt={active_effects:[{id:"minecraft:blindness"}]}]', '실명')+'\n'+shot('blind'); Q[640] = bad('if entity @a[nbt={active_effects:[{id:"minecraft:blindness"}]}]', '실명이 안 풀림'); t = 645
    elif m == 'psy':      # 사이코 필드: 켜기, 탄 막기, 각성, 냉각
        sc = lambda k, v: f'scoreboard players set {r} {n}_{k} {v}'; cam = lambda v: f'scoreboard players set #cam zk {v}'; get = lambda k, v: f'execute store result score #{v} zz run scoreboard players get {r} {n}_{k}'
        Q[150] = slot(7); Q[151] = sc('ps', 100); Q[185] = use; Q[190] = bad(f'if score {r} {n}_pf matches 1..', '감응이 모자란데 켜짐')+'\n'+sc('ps', 1000)+'\n'+sc('pe', 2000); Q[192] = use
        Q[196] = bad(f'unless score {r} {n}_pf matches 1..', '방어막 켜기')+'\n'+bad(f'unless entity @e[tag={n}_fld]', '방어막 모델')+'\n'+cam(2); Q[204] = shot('field')
        Q[210] = f'scoreboard players set #cur {n}_id 9999\nkill @e[tag={n}_aim]\nexecute at {r} run summon marker ~ ~-6 ~ {{Tags:[{n},{n}_aim]}}\nexecute at {r} positioned ~ ~-6 ~45 summon item_display run function {n}:shot/init_beam {{c:16711680,ca:"[1.0,0.5,0.5]",cb:"[1.0,0.1,0.1]",cf:"[1.0,0.1,0.1,1.0]",d:100}}\nexecute at {r} run summon arrow ~ ~-6 ~-30 {{Motion:[0.0,0.0,3.0]}}\n'+get('hp', 'h1')+'\n'+get('pf', 'p1')
        Q[222] = get('hp', 'h2')+'\n'+get('pf', 'p2')+'\n'+info('막기 전 내구(x10)', '#p1')+'\n'+info('막은 뒤 내구(x10)', '#p2')+'\nscoreboard players operation #p1 zz -= #p2 zz\n'+bad('unless score #p1 zz matches 1000..1100', '빔 100 + 화살을 막은 만큼 안 줄어듦')+'\n'+bad('unless score #h1 zz = #h2 zz', '방어막 안에서 체력이 줄어듦')
        Q[223] = f'execute at {r} positioned ~ ~-8 ~ run damage @e[tag={n}_body,limit=1,sort=nearest] 40 minecraft:mob_attack'; Q[226] = get('hp', 'h3')+'\n'+bad('unless score #h3 zz = #h2 zz', '직접 피해가 체력으로 감'); Q[228] = sc('px', 160); Q[232] = shot('ready')+'\n'+use
        Q[236] = bad(f'unless score {r} {n}_pw matches 1..', '각성')+'\n'+cam(2); Q[256] = shot('awake'); Q[290] = cam(1); Q[296] = shot('awake_back'); Q[330] = cam(0); Q[336] = shot('awake_cockpit'); Q[540] = bad(f'if score {r} {n}_pf matches 1..', '각성이 안 끝남')+'\n'+bad(f'if entity @e[tag={n}_fld]', '방어막 남음')+'\n'+bad(f'unless score {r} {n}_pc matches 800..', '냉각')+'\n'+cam(2); Q[548] = shot('after'); Q[580] = cam(0); t = 582
    elif m in ('unit', 'unitkey'):
        fw, up, fire = (1, 16, 64) if m == 'unit' else (1 << 7, 1 << 11, 0); Q[80] = shot('split'); Q[125] = seated('분리 뒤')+'\n'+(slot(8) if m == 'unitkey' else slot(2)); Q[160] = pos('a', r); Q[161] = keys(fw)
        Q[166] = bad(f'unless entity {dr}', '유닛이 안 떨어짐')+'\n'+pos('c', dr); Q[186] = pos('d', dr)+'\n'+pos('b', r)+'\n'+near('c', 'd')+'\n'+near('a', 'b')+'\n'+bad('if score #cd zz matches 0', '유닛이 안 움직임')+'\n'+bad('if score #ab zz matches 1', '본체도 같이 움직임')+'\n'+shot('fly')+'\n'+keys(up); Q[206] = pos('e', dr)+'\n'+bad('unless score #ey zz > #dy zz', '상승')+'\n'+keys(fire)+('\n'+use if m == 'unitkey' else '')
        ck = f'execute if entity @e[tag={n}_shot] run scoreboard players set #ok zz 1'; Q[205] = 'scoreboard players set #ok zz 0'; Q.update({t: ck for t in range(207, 222)}); Q[222] = bad('unless score #ok zz matches 1', '유닛 발사')+'\n'+keys(1 << 7 if m == 'unit' else 0)+f'\nscoreboard players set #n zz 0\nexecute as {dr} on passengers run scoreboard players add #n zz 1\n'+info('유닛 부품', '#n')
        Q[242] = pos('f', r)+'\n'+near('b', 'f')+'\n'+(bad('if score #bf zz matches 0', '본체 이동') if m == 'unit' else '')+'\n'+keys(0)+'\n'+slot(6); Q[275] = use; Q[345] = seated('합친 뒤')+'\n'+bad(f'if entity {dr}', '유닛이 남음')+f'\nscoreboard players set #n zz 0\nexecute as {r} on passengers if entity @s[tag={n}_part] run scoreboard players add #n zz 1\n'+bad(f'unless score #n zz matches {len(units[id]["parts"])}..', '합친 뒤 부품 수')+'\n'+shot('dock'); Q[346] = use; Q[420] = keys(fw)+'\n'+(slot(8) if m == 'unitkey' else slot(2)); Q[450] = bad(f'unless entity {dr}', '다시 분리')+'\n'+keys(0); t = 455
    elif m == 'dmg':      # 손상: 내구를 깎아 가며 그을음, 파괴, 복구, 완전 파괴와 잔해
        cam = lambda v: f'scoreboard players set #cam zk {v}'; hp_ = lambda pc: f'scoreboard players set #k zz {pc}\nscoreboard players operation #k zz *= {r} {n}_hx\nscoreboard players set #c zz 100\nscoreboard players operation #k zz /= #c zz\nscoreboard players operation {r} {n}_hp = #k zz\nscoreboard players set {r} {n}_hr 300'
        cnt = lambda v, sel: f'execute store result score #{v} zz if entity @e[{sel}]'; deb = 'type=item_display,tag=ms_deb'; stand = f'gamemode spectator @a'; Q = {k: v for k, v in Q.items() if k < 60}; Q[50] = cam(int(os.environ.get('CAM', 2))); t = 60
        for k, pc in enumerate((78, 60, 40, 20, 10), 1):
            Q[t] = hp_(pc); Q[t+4] = bad(f'unless score {r} {n}_dg matches {k}', f'{pc}% 단계'); Q[t+30] = cnt('d', f'type=item_display,tag={n}_dec')+'\n'+cnt('e', deb)+'\n'+info(f'{pc}% 그을음', '#d')+'\n'+info(f'{pc}% 잔해', '#e')+'\n'+shot(str(pc)); t += 34
        Q[t] = bad('unless score #e zz matches 2..', '잔해 없음')+'\n'+hp_(100); Q[t+4] = bad(f'unless score {r} {n}_dg matches 0', '회복 뒤 단계')+'\n'+bad(f'if entity @e[tag={n}_dec]', '회복 뒤 그을음 남음')+f'\nscoreboard players set #v zz 0\nexecute as {r} on passengers if entity @s[tag={n}_part,nbt={{item:{{components:{{"minecraft:item_model":"ms:void"}}}}}}] run scoreboard players add #v zz 1\n'+bad('unless score #v zz matches 0', '회복 뒤 빈 부품'); Q[t+20] = shot('heal')
        Q[t+22] = hp_(35); Q[t+30] = f'scoreboard players set {r} {n}_hp 5\nexecute as {r} at @s run damage @e[type=wandering_trader,tag={n}_body,limit=1] 100 minecraft:mob_attack'; Q[t+36] = bad(f'if entity @e[tag={n}_root]', '파괴 뒤 남음')+'\n'+cnt('a', deb); Q[t+90] = info('파괴 뒤 잔해', '#a')+'\n'+bad('unless score #a zz matches 6..', '파괴 잔해 부족')+'\n'+cam(0)+'\n'+f'gamemode spectator @a\nexecute as @e[{deb},limit=1] at @s run tp @a ~14 ~9 ~14 facing ~ ~ ~'; Q[t+120] = shot('wreck')
        Q[t+420] = cnt('b', deb)+'\n'+cnt('f', 'tag=ms_fall')+'\n'+info('20초 뒤 잔해', '#b')+'\n'+bad('unless score #b zz matches 6..', '잔해가 사라짐')+'\n'+bad('unless score #f zz matches 0', '아직 떨어지는 잔해')+'\nexecute as @a run function ms:debris/clear'; Q[t+423] = bad('if entity @e[tag=ms_deb]', '치우기'); 
        Q[t+430] = 'gamemode creative @a\ntp @a 0 151 0\nclear @a\nkill @e[type=!player]\nscoreboard players add #i zz 1\nscoreboard players set #t zz 0'; return Q
    elif m == 'cloud':
        del Q[70]; rot = lambda v: f'execute store result score #{v} zz run data get entity @a[limit=1] Rotation[1] 100'; Q[60] = f'execute as {r} at @s run tp @s ~ 170 ~\n'+keys(1 << 11); Q[64] = rot('a')+'\nscoreboard players set #s zz 0'
        ck = lambda: rot('b')+'\nexecute unless score #a zz = #b zz run scoreboard players add #s zz 1'; Q.update({t: ck() for t in range(65, 75)}); Q[75] = info('구름 아래에서 흔들린 틱', '#s')+'\n'+bad('if score #s zz matches 1..', '구름 아래에서 흔들림')+f'\nexecute as {r} at @s run tp @s ~ 215 ~\nscoreboard players set #s zz 0'; Q.update({t: ck() for t in range(80, 100)}); Q[100] = info('구름 위에서 흔들린 틱 (20 가운데)', '#s')+'\n'+bad('unless score #s zz matches 8..', '구름 위에서 안 흔들림')+'\n'+keys(0)
        Q[130] = rot('a')+'\nscoreboard players set #s zz 0'; Q.update({t: ck() for t in range(131, 150)}); Q[150] = info('멈춘 뒤 흔들린 틱', '#s'); t = 152
    elif m == 'equip':      # 추가 장비 (equip.py): 장착 모습, 미사일 일제 사격과 남은 수, 다 쓰면 분리(모델 숨김), 다시 장착, 부스트 연료, 실드 파손
        Q.pop(70, None); Q.pop(40, None); cam = lambda v: f'scoreboard players set #cam zk {v}'; sc = lambda k, v: f'scoreboard players set {r} {n}_{k} {v}'; get = lambda k, v: f'execute store result score #{v} zz run scoreboard players get {r} {n}_{k}'
        fl = lambda b: f'@e[type=item_display,tag={n}_p_torso,nbt={{item:{{components:{{"minecraft:custom_model_data":{{flags:[{b}]}}}}}}}}]'
        Q[60] = bad(f'unless items entity @a hotbar.8 *[custom_data~{{{n}:"equip"}}]', '9번 칸 장비 아이템')+'\n'+bad(f'unless score {r} {n}_ea matches 1', '처음부터 장착')+'\n'+bad(f'unless entity {fl("1b")}', '장비 모델 표시')+'\n'+get('em', 'e0')+'\n'+info('미사일', '#e0')+'\n'+cam(2)
        Q[84] = shot('on_front'); Q[90] = cam(1); Q[112] = shot('on_back'); Q[118] = cam(0); Q[124] = slot(9); Q[150] = use
        ck = f'execute if entity @e[tag={n}_shot] run scoreboard players set #ok zz 1'; Q[149] = 'scoreboard players set #ok zz 0'; Q.update({t: ck for t in range(151, 166)})
        Q[168] = bad('unless score #ok zz matches 1', '미사일 발사')+'\n'+get('em', 'e1')+'\n'+info('쏜 뒤 미사일', '#e1')+'\nscoreboard players operation #e0 zz -= #e1 zz\n'+bad('unless score #e0 zz matches 4', '한 번에 4발이 줄지 않음')+'\n'+shot('fire')
        Q[176] = sc('em', 0)+'\n'+sc('ec', 0); Q[180] = use; Q[186] = bad(f'unless score {r} {n}_ea matches 2', '다 쓰면 분리')+'\n'+bad(f'unless entity {fl("0b")}', '분리 뒤 모델 숨김')+'\n'+cam(1); Q[208] = shot('purged_back'); Q[212] = cam(0)+'\n'+use
        Q[216] = bad(f'unless score {r} {n}_ea matches 2', '보급 시간 전에 다시 장착됨')+'\n'+sc('ec', 0); Q[220] = use; Q[226] = bad(f'unless score {r} {n}_ea matches 1', '다시 장착')+'\n'+bad(f'unless entity {fl("1b")}', '다시 장착 뒤 모델')+'\n'+get('em', 'e2')+'\n'+info('다시 장착 뒤 미사일', '#e2')
        Q[230] = slot(2)+'\n'+keys((1 << 7) | (1 << 12)); Q[290] = get('fu', 'f1')+'\n'+get('fux', 'f0')+'\n'+info('3초 부스트 뒤 연료', '#f1')+'\n'+info('최대 연료', '#f0')+'\n'+bad('unless score #f1 zz < #f0 zz', '부스트에 연료가 줄지 않음')+'\n'+sc('fu', 0)
        Q[300] = bad(f'unless score {r} {n}_s matches 0', '연료가 없는데 부스트')+'\n'+keys(0)
        Q[310] = sc('sh', 1)+'\n'+sc('sr', 0)+f'\nscoreboard players set #cur {n}_id 9999\nkill @e[tag={n}_aim]\nexecute at @e[type=wandering_trader,tag={n}_body,limit=1,sort=nearest] run summon marker ~ ~1 ~ {{Tags:[{n},{n}_aim]}}\nexecute at @e[type=wandering_trader,tag={n}_body,limit=1,sort=nearest] positioned ~ ~1 ~40 summon item_display run function {n}:shot/init_beam {{c:16711680,ca:"[1.0,0.5,0.5]",cb:"[1.0,0.1,0.1]",cf:"[1.0,0.1,0.1,1.0]",d:100}}'
        Q.update({k: f'execute as {r} if score @s {n}_sb matches ..0 run scoreboard players set @s {n}_gd 20' for k in range(305, 310)}); Q.update({k: Q.get(k, '')+f'\nexecute as {r} if score @s {n}_sb matches ..0 run scoreboard players set @s {n}_gd 20' for k in range(310, 338)})
        Q[340] = bad(f'unless score {r} {n}_sb matches 1..', '실드 파손')+'\n'+get('sb', 's1')+'\n'+info('실드 파손 남은 틱', '#s1')
        Q = {k+40*sum(k > x for x in (84, 112, 208)): v for k, v in Q.items()}      # 사진은 1~1.5초 늦게 찍히니 사진 뒤 카메라를 바로 바꾸지 않는다
        t = 470; Q[t+113] = bad('if items entity @a hotbar.8 *', '내린 뒤 장비 아이템 남음')
    elif m == 'hit':      # 피격 반응: 조금 맞으면 움찔, 최대 체력 1/4 을 맞으면 쓰러졌다가 일어난다
        Q.pop(70, None); Q.pop(40, None); tb = f'@e[type=minecraft:wandering_trader,tag={n}_body,limit=1]'; big = stats.hp(units[id])//4+5
        Q[100] = f'damage {tb} 4'; Q[104] = bad(f'unless score {r} {n}_fl matches 1..', '움찔 안 함')+'\n'+shot('flinch')
        Q[130] = f'damage {tb} {big}'; Q[134] = bad(f'unless score {r} {n}_dw matches 1..', '쓰러지지 않음'); Q[146] = shot('down'); Q[200] = bad(f'unless score {r} {n}_dw matches 0', '일어나지 않음')+'\n'+shot('up'); t = 210
    elif m == 'paint':      # 도색: 회색으로 태어나고, 탄 동안 표식, 내리면 칠 그대로, 염료/반딧불 먹물/점토를 진짜 우클릭 경로(상호작용 기록)로
        Q.pop(70, None); Q.pop(40, None); tor = f'@e[type=item_display,tag={n}_p_torso,limit=1]'; cols = lambda k: f'data modify storage zz:t {k} set value []\nexecute as @e[type=item_display,tag={n}_part] run data modify storage zz:t {k} append from entity @s item.components."minecraft:custom_model_data".colors'      # 모든 부품의 색
        same = lambda a, b, x, want: f'data modify storage zz:t x set from storage zz:t {a}\nexecute store success score #df zz run data modify storage zz:t x set from storage zz:t {b}\n'+bad(f'unless score #df zz matches {0 if want else 1}', x)
        pc = lambda v, x, eq=True: (f'scoreboard players operation #pc zz = {r} {n}_pc0\n' if id in ('nu', 'sazabi') else f'execute store result score #pc zz run data get entity {r} item.components."minecraft:custom_data".pc[0]\n')+bad(f'{"unless" if eq else "if"} score #pc zz matches {v}', x)
        click = lambda it: f'scoreboard players set #slot zk 9\nitem replace entity @a hotbar.8 with minecraft:{it} 2\ndata modify storage zz:t i set value {{timestamp:0L}}\ndata modify storage zz:t i.player set from entity @a[limit=1] UUID\ndata modify entity @e[type=interaction,tag={n}_seat,limit=1] interaction set from storage zz:t i'
        Q[2] = pc(0xC3C6CB, '새 기체가 회색이 아님')+'\n'+cols('a')+'\n'+bad(f'unless data entity {tor} item.components."minecraft:custom_model_data".colors[0]', '몸통 색 없음'); Q[12] = cols('b')+'\n'+same('a', 'b', '탄 뒤 표식 없음', False)+'\n'+shot('grey')
        Q[20] = 'ride @a[limit=1] dismount\ntp @a 0 151 0'; Q[98] = cols('c')+'\n'+same('a', 'c', '내린 뒤 칠이 바뀜', True); Q[102] = click('red_dye')
        Q[108] = pc(0xC22F35, '빨간 염료로 칠해지지 않음')+'\n'+bad('if entity @a[nbt={RootVehicle:{}}]', '염료를 들고 눌렀는데 탐')+'\n'+cols('d')+'\n'+same('a', 'd', '칠했는데 모델 색이 그대로', False)+'\n'+bad('unless items entity @a weapon.mainhand minecraft:red_dye', '염료가 다 없어짐')+'\n'+shot('red')
        Q[114] = click('glow_ink_sac'); Q[120] = pc(0xC3C6CB, '원작 색으로 안 바뀜', False)+'\n'+pc(0xC22F35, '원작 색으로 안 바뀜(빨강 남음)', False)+'\n'+shot('orig'); Q[126] = click('clay_ball')
        Q[132] = pc(0xC3C6CB, '점토로 회색이 안 됨')+'\n'+cols('e')+'\n'+same('a', 'e', '다시 회색인데 모델 색이 다름', True); Q[136] = click('stick'); Q[220] = bad('unless entity @a[nbt={RootVehicle:{}}]', '도색 물건이 아니면 탑승해야 함'); t = 230
    elif m == 'combo':      # 합체/분리: 앞장선 기체의 도색을 합체 기체가 이어받고, 분리하면 되돌려 받는다 (id = 앞장선 기체)
        c = next(k for k, u in units.items() if u.get('combo', {}).get('role') == 'combined' and u['combo']['members'][0] == id); mem = units[c]['combo']['members']; cc = units[c]['cls']; rc = f'@e[type=item_display,tag={cc}_root,limit=1]'
        pc = lambda e, v, x: f'execute store result score #pc zz run data get entity {e} item.components."minecraft:custom_data".pc[0]\n'+bad(f'unless score #pc zz matches {v}', x)
        Q.pop(70, None); Q.pop(40, None); Q[10] = '\n'.join(f'execute as @a at @s positioned ~{14+8*i} ~ ~{6*i} run function ms:summon/{x}' for i, x in enumerate(mem[1:]))
        Q[20] = f'data modify entity {r} item.components."minecraft:custom_data".pc[0] set value {0xC22F35}\nexecute as {r} run function {n}:paint/apply with entity @s item.components."minecraft:custom_data"'
        Q[24] = f'execute as {r} at @s run function ms:combo/{c}/try'; Q[30] = bad(f'unless entity {r[:-1]},tag=ms_busy]', '합체 시작 안 됨')
        Q[110] = bad(f'unless entity {rc}', '합체 기체 없음')+'\n'+pc(rc, 0xC22F35, '합체 기체가 도색을 안 이어받음')+'\n'+bad(f'unless entity @a[tag={cc}_pilot]', '합체 뒤 탑승 안 됨')+'\n'+shot('joined')
        Q[116] = f'execute as {rc} at @s run function ms:combo/{c}/split'; Q[170] = bad(f'unless entity {r}', '분리 뒤 앞장선 기체 없음')+'\n'+pc(r, 0xC22F35, '분리 뒤 도색을 안 돌려받음')+'\n'+bad(f'if entity {rc}', '분리 뒤 합체 기체 남음')
        Q[200] = '\n'.join(f'execute as @e[type=item_display,tag={units[x]["cls"]}_root] at @s run function {units[x]["cls"]}:mech/remove' for x in mem[1:]); t = 205
    elif m == 'bump':      # 충돌: 앞의 자쿠를 뚫고 지나가지 못하고, 가는 길의 잔해는 밀려난다. 앞 기체 = zz_me 표시가 없는 기체 (내 기체와 같은 등급일 수 있다)
        o = '@e[type=item_display,tag=ms_any,tag=!zz_me,limit=1]'; Q[59] = f'tag {r} add zz_me'; dz = lambda a, b, v: f'scoreboard players operation #{v} zz = #{b}z zz\nscoreboard players operation #{v} zz -= #{a}z zz'
        Q[60] = 'execute as @a at @s run function ms:summon/zaku2'; Q[100] = pos('o', o)+f'\nexecute as {o} at {r} rotated as {r} positioned ^ ^ ^16 run tp @s ~ ~ ~\nexecute store result entity {o} Pos[1] double 0.01 run scoreboard players get #oy zz'; Q[64] = f'execute as {r} at @s rotated ~ 0 positioned ^ ^ ^9 run summon item_display ~ 151.6 ~ {{Tags:[ms_deb,ms_r1,zzd],item:{{id:"minecraft:stone",count:1}}}}'
        Q[110] = pos('a', '@e[tag=zzd,limit=1]')+'\n'+pos('o', o)+'\n'+pos('s', r)+'\n'+''.join(info(f'{t_} 시작 {q}', f'#{v}{q}')+'\n' for t_, v in (('잔해', 'a'), ('앞 기체', 'o'), ('내 기체', 's')) for q in 'xz')+keys(1 << 7); Q[230] = keys(0); Q[240] = pos('b', r)+'\n'+pos('c', o)+'\n'+pos('e', '@e[tag=zzd,limit=1]')+'\n'+dz('c', 'b', 'g')+'\n'+dz('e', 'a', 'k')
        Q[241] = ''.join(info(f'{t_} 끝 {q}', f'#{v}{q}')+'\n' for t_, v in (('잔해', 'e'), ('앞 기체', 'c'), ('내 기체', 'b')) for q in 'xz')+info('앞 기체와의 거리(x100)', '#g')+'\n'+info('잔해가 밀린 거리(x100)', '#k')+'\n'+bad('unless score #g zz matches 450..', '앞 기체를 뚫고 지나감')+'\n'+bad('unless score #k zz matches 100..', '잔해가 안 밀림')+'\n'+bad('unless entity @e[tag=zzd]', '잔해가 사라짐')+f'\nexecute as {o} run function {units["zaku2"]["cls"]}:mech/remove\nkill @e[tag=zzd]'
        Q[245] = 'ride @a[limit=1] dismount'; Q[250] = 'gamemode survival @a\neffect give @a resistance 20 4 true\nexecute as @e[type=shulker,tag=ms_deck,limit=1] at @s run tp @a ~ ~9 ~'      # 어깨 위 받침에 설 수 있는지
        Q[290] = 'execute as @a store result score #py zz run data get entity @s Pos[1] 100\nexecute as @e[type=shulker,tag=ms_deck,limit=1] store result score #dy zz run data get entity @s Pos[1] 100\nscoreboard players add #dy zz 100\n'+info('플레이어 높이(x100)', '#py')+'\n'+bad('unless score #py zz >= #dy zz', '받침 위에 못 섬'); t = 300
    else:      # swap: 무기를 고르고 2틱 뒤에 바로 누른다
        del Q[70]; Q[40] = slot(2); Q[90] = slot(1); Q[93] = use; ck = f'execute if score {r} {n}_c1 matches 1.. run scoreboard players set #ok zz 1\nexecute if score {r} {n}_sw matches 1.. run scoreboard players set #ok zz 1'; Q[92] = 'scoreboard players set #ok zz 0'; Q.update({t: ck for t in range(94, 135)}); Q[135] = bad('unless score #ok zz matches 1', '바꾸자마자 누른 우클릭이 버려짐'); t = 136
    Q[t] = 'ride @a[limit=1] dismount'; Q[t+20] = bad(f'if entity {dr}', '내린 뒤 유닛 남음') if id != 'seravee' else ''; Q[t+110] = bad('unless items entity @a hotbar.1 minecraft:stick', '내린 뒤 원래 물건')+'\n'+(bad('unless items entity @a hotbar.5 minecraft:apple', '내린 뒤 원래 물건 6번 칸')+'\n'+bad('unless items entity @a hotbar.7 minecraft:bread', '내린 뒤 원래 물건 8번 칸')); Q[t+112] = 'tp @a 0 151 0\nexecute as @a at @s run function '+(f'{n}:remove' if id in ('nu', 'sazabi') else 'ms:remove')
    Q[t+116] = '\n'.join(bad(f'if entity @e[tag={n}_{x}]', '제거 뒤 남음 '+x) for x in ('root', 'part', 'dr', 'dp', 'cam', 'fld'))+'\nclear @a\nkill @e[type=!player]\nscoreboard players add #i zz 1\nscoreboard players set #t zz 0'; return Q
def kits():      # 상자 <- 제작기 <- 레드스톤 블록을 기체 수만큼 늘어놓는다
    Q = {k: '' for k in (1, 5, 30)}; at = {}; Q[1] = 'gamemode survival @a\n'
    for i, f in enumerate(sorted(glob.glob(D+'/ms/recipe/kit/*.json'))):
        id = os.path.basename(f)[:-5]; d = json.load(open(f, encoding='utf8')); p = ''.join(d['pattern']); x, z = -60+i % 20*3, -60+i//20*3; at[id] = (x, z); its = ','.join('{Slot:%db,id:"%s",count:1}' % (j, d['key'][c]) for j, c in enumerate(p))
        Q[1] += f'setblock {x} 151 {z} chest\nsetblock {x} 152 {z} crafter[orientation=down_north]{{Items:[{its}]}}\n'; Q[5] += f'setblock {x} 153 {z} redstone_block\n'
        Q[30] += f'execute unless data block {x} 151 {z} Items[{{id:"minecraft:iron_golem_spawn_egg",components:{{"minecraft:entity_data":{{data:{{id:"{id}"}}}}}}}}] run '+say(f'FAIL|{id}|제작 안 됨')+'\n'
    t = 40; NS = {'nu': 'nu', 'sazabi': 'sz'}
    for id in ('nu', 'sazabi', 'zeta', 'ob_bastion', 'vg_anvil'):
        n = NS.get(id) or units[id]['cls']; x, z = at[id]; Q[t] = f'tp @a 0 151 0 0 0\nsetblock 2 151 2 dispenser[facing=up]\nitem replace block 2 151 2 container.4 from block {x} 151 {z} container.0'; Q[t+2] = 'setblock 2 151 3 redstone_block'
        Q[t+12] = f'execute unless entity @e[type=item_display,tag={n}_root] run '+say(f'FAIL|{id}|키트 소환 안 됨')+f'\nexecute if entity @e[type=marker,tag=ms_kit] run '+say(f'FAIL|{id}|표식이 남음')+f'\nexecute if items block 2 151 2 container.* * run '+say(f'FAIL|{id}|키트가 안 줄어듦')+'\nfill 2 151 2 2 151 3 air\nexecute as @a at @s run function ms:remove\nkill @e[type=!player]'; t += 16
    Q[t] = 'execute if entity @e[tag=ms_any] run '+say('FAIL|키트|제거 안 됨')+f'\ntellraw @a [{{"text":"ZZ|INFO|키트 제작 시도 {len(at)}"}}]\nscoreboard players add #i zz 1\nscoreboard players set #t zz 0'; return [Q]
def build():
    seq = [gear_() if x == 'gear' else ore_() if x == 'ore' else cockpit_() if x == 'cockpit' else gtest_() if x == 'gtest' else scene(*x.split(':')) for x in A.scene.split(',')] if A.scene else [keys_(i) for i in A.keys.split(',')] if A.keys else kits() if A.kits else [site_(i) for i in A.sites.split(',')] if A.sites else [space_(i) for i in A.space.split(',')] if A.space else [combat(i) for i in A.combat.split(',') if i] or [steps(i) for i in ids]; hold = 70
    for s in shots:      # 사진: 보통 속도로 세워 두고 SHOT 신호를 보내면 바깥에서 창을 찍는다
        id, m = s[0], (s[1] if len(s) > 1 else ''); n = units[id]['cls']; root = f'@e[type=item_display,tag={n}_root,limit=1]'; nm = id+('_'+m if m else ''); q = {1: f'tp @a 0 151 -6 0 0\nexecute as @a at @s run function ms:summon/{id}'}
        if m: q[3] = f'tag @a add {n}_try\nexecute as {root} run scoreboard players operation #id {n}_id = @s {n}_id\nexecute as {root} at @s run function {n}:pilot/mount\ntag @a remove {n}_try'
        t0 = 40
        view = f'gamemode spectator @a\nexecute as {root} at @s rotated ~ 0 positioned ^%s ^%s ^%s run tp @a ~ ~ ~ facing entity @s eyes'
        if m == 'tf': q[10] = f'scoreboard players set {root} {n}_wpn 7\nexecute as {root} at @s run function {n}:m/{id}/fire'; q[50] = 'ride @a[limit=1] dismount'; q[54] = view % (13, -3, 17); t0 = 60
        elif m == '': q[4] = view % (11, -4, 26)
        q[t0] = 'title @a clear\ntitle @a actionbar ""'; q[t0+30] = say('SHOT|'+nm); q[t0+30+hold] = 'ride @a[limit=1] dismount'; q[t0+34+hold] = 'execute as @a at @s run function ms:remove\nkill @e[type=!player]\ngamemode creative @a\ntp @a 0 151 0 0 0\nscoreboard players add #i zz 1\nscoreboard players set #t zz 0'; seq.append(q)
    if os.environ.get('TRACE'):      # 조사용: 점수 변화를 틱마다 찍는다 (TRACE=93-140:use,wpn,us)
        rg, ks = os.environ['TRACE'].split(':'); a_, b_ = map(int, rg.split('-'))
        for S, x in zip(seq, (A.scene or A.keys or A.only).split(',')):
            n = units[x.split(':')[0]]['cls']
            for t in range(a_, b_): S[t] = 'tellraw @a [{"text":"ZZ|INFO|%d "}' % t+''.join(',{"text":" %s="},{"score":{"name":"%s","objective":"%s_%s"}}' % (k, '@a[limit=1]' if k == 'use' else f'@e[type=item_display,tag={n}_root,limit=1]', 'ms' if k == 'use' else n, k) for k in ks.split(','))+']\n'+S.get(t, '')
    for i, S in enumerate(seq):
        for t, s in S.items(): w(f'zz/function/u/{i}/{t}.mcfunction', s)
    w('zz/function/u/end/1.mcfunction', '')
    w('zz/function/load.mcfunction', 'scoreboard objectives add zz dummy\nscoreboard players set #i zz -1\nscoreboard players set #t zz 0\nscoreboard players set #done zz 0'+('' if A.scene else '\nscoreboard objectives add ms_key dummy\nscoreboard players set #nocine ms_key 1'))
    w('zz/function/tick.mcfunction', f'''execute unless entity @a run return 0
scoreboard players add #t zz 1
execute if score #i zz matches 0 if score #t zz matches 40 run gamerule minecraft:fall_damage true
execute if score #i zz matches -1 run return run function zz:setup
execute if score #i zz matches {len(seq)}.. run return run function zz:end
execute store result storage zz:s i int 1 run scoreboard players get #i zz
execute store result storage zz:s t int 1 run scoreboard players get #t zz
function zz:go with storage zz:s''')
    w('zz/function/go.mcfunction', '$function zz:u/$(i)/$(t)')
    fill = '\n'.join(f'fill {x} 150 {z} {x+31} 150 {z+31} minecraft:smooth_stone\nfill {x} 151 {z} {x+31} 180 {z+31} minecraft:air' for x in range(-64, 64, 32) for z in range(-64, 64, 32))
    w('zz/function/setup.mcfunction', f'''execute if score #t zz matches 1 run gamemode creative @a
execute if score #t zz matches 1 run forceload add -64 -64 63 63
execute if score #t zz matches 1 run tp @a 0 200 0 0 0
execute if score #t zz matches 1 run difficulty peaceful
execute if score #t zz matches 1 run time set 5000
execute if score #t zz matches 1 run gamerule minecraft:fall_damage false
execute if score #t zz matches 40 run function zz:fill
execute if score #t zz matches 60 run tp @a 0 151 0 0 0
execute if score #t zz matches 60 run say ZZ|START
execute if score #t zz matches 60 run scoreboard players set #i zz 0
execute if score #t zz matches 60 run scoreboard players set #t zz 0''')
    w('zz/function/fill.mcfunction', fill); w('zz/function/end.mcfunction', 'execute if score #t zz matches 2.. run return 0\ntellraw @a [{"text":"ZZ|END|"},{"score":{"name":"#done","objective":"zz"}}]')
    w('minecraft/tags/function/load.json', '{"values":["zz:load"]}'); w('minecraft/tags/function/tick.json', '{"values":["zz:tick"]}')
    shutil.copy(P+'/nu_gundam_datapack/pack.mcmeta', W+'/datapacks/zz_test/pack.mcmeta')
# ---------- 별도 게임 폴더와 실행 ----------
shutil.rmtree(G, ignore_errors=True); [shutil.rmtree(q, ignore_errors=True) for q in glob.glob(os.path.join(tempfile.gettempdir(), 'ms_game_test*')) if time.time()-os.path.getmtime(q) > 1800]; os.makedirs(W+'/data/minecraft'); os.makedirs(G+'/resourcepacks'); os.makedirs(G+'/nat'); shutil.copy(T+'/level.dat', W); shutil.copy(T+'/data/minecraft/world_gen_settings.dat', W+'/data/minecraft')
if not A.bundle: shutil.copytree(P+'/nu_gundam_datapack', W+'/datapacks/nu_gundam_datapack'); shutil.copytree(P+'/nu_gundam_resourcepack', G+'/resourcepacks/nu_gundam_resourcepack')      # --bundle: 완성본 자바 모드 하나만 (팩이 jar 안에)
build()
open(G+'/options.txt', 'w', encoding='utf8').write('resourcePacks:["vanilla","file/nu_gundam_resourcepack"]\nlang:ko_kr\nonboardAccessibility:false\ntutorialStep:none\nrenderDistance:'+('14' if A.space or A.sites else '6')+'\nsimulationDistance:6\nfullscreen:false\nexclusiveFullscreen:false\npauseOnLostFocus:false\nsoundCategory_master:0.0\nmaxFps:60\nchatScale:0.0\nchatHeightUnfocused:0.0\ntextBackgroundOpacity:0.0\nmenuBackgroundBlurriness:0\ninactivityFpsLimit:"minimized"\n')
j = json.load(open(f'{MC}/versions/{VER}/{VER}.json', encoding='utf8'))
def ok(l):
    r = 'rules' not in l
    for x in l.get('rules', []):
        if x.get('os', {}).get('name') in (None, 'windows'): r = x['action'] == 'allow'
    return r
cp = [q for q in (f"{MC}/libraries/{l['downloads']['artifact']['path']}" for l in j['libraries'] if ok(l) and 'artifact' in l.get('downloads', {})) if os.path.exists(q)]+[f'{MC}/versions/{VER}/{VER}.jar']
MAIN = j['mainClass']
if A.keys or A.scene or A.bundle:      # Fabric 으로 띄우고 우리 모드와 키 입력 모드를 넣는다
    FV = 'fabric-loader-0.20.1-26.3'; q = json.load(open(f'{MC}/versions/{FV}/{FV}.json', encoding='utf8')); MAIN = q['mainClass']; have = {tuple(l['name'].split(':')[:2]) for l in q['libraries']}; fl = []
    for l in q['libraries']: g_, a_, v_ = l['name'].split(':')[:3]; c_ = f"{MC}/libraries/{g_.replace('.', '/')}/{a_}/{v_}/{a_}-{v_}.jar"; fl.append(c_ if os.path.exists(c_) else f'{P}/test_instance/loader/{os.path.basename(c_)}')
    drop_ = {f"{a}-" for _, a in have}; cp = fl+[c for c in cp if not any(os.path.basename(c).startswith(d) and os.path.basename(c)[len(d):][:1].isdigit() for d in drop_)]; os.makedirs(G+'/mods')
    for m in glob.glob(P+'/test_instance/mods/fabric-api*.jar')+glob.glob(P+('/완성본/자바/gundam-java-*.jar' if A.bundle else '/gundarium_mod/*.jar'))+[HERE+'/test_keys.jar']: shutil.copy(m, G+'/mods')
J = os.environ.get('JAVA') or f"C:/Program Files (x86)/Minecraft Launcher/runtime/{j['javaVersion']['component']}/windows-x64/{j['javaVersion']['component']}/bin/java.exe"
cmd = [J, '-Xss1M', '-Dnu.gear.debug=true', *(['-Dnu.ck='+os.environ['NU_CK']] if os.environ.get('NU_CK') else []), *([f'-Dnu.ckarm.{w_}='+os.environ['NU_CKARM'] for w_ in os.environ.get('NU_CKW', 'rifle').split(',')] if os.environ.get('NU_CKARM') else []), '-Xms1G', '-Xmx'+A.xmx, '-XX:+UseCompactObjectHeaders', '-XX:+UseStringDeduplication', '-XX:+UseZGC', '--enable-native-access=ALL-UNNAMED', '--add-exports', 'java.base/jdk.internal.misc=ALL-UNNAMED', f'-Dorg.lwjgl.system.SharedLibraryExtractPath={G}/nat', f'-Djna.tmpdir={G}/nat', f'-Dio.netty.native.workdir={G}/nat', f'-Dlog4j.configurationFile=file:///{MC}/assets/log_configs/client-1.21.2.xml', '-cp', ';'.join(cp), MAIN,
       '--username', 'Tester', '--version', VER, '--gameDir', G, '--assetsDir', MC+'/assets', '--assetIndex', j['assetIndex']['id'], '--uuid', '0'*31+'1', '--accessToken', '0', '--versionType', 'release', '--width', '1280', '--height', '720', '--quickPlaySingleplayer', 't']
SHOT = r'''param([int]$Id,[string]$Out)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;using System.Runtime.InteropServices;
public class W{[DllImport("user32.dll")]public static extern bool PrintWindow(IntPtr h,IntPtr d,uint f);[DllImport("user32.dll")]public static extern bool GetClientRect(IntPtr h,out R r);[DllImport("user32.dll")]public static extern bool SetProcessDPIAware();public struct R{public int l,t,r,b;}}
"@
[void][W]::SetProcessDPIAware(); $h=(Get-Process -Id $Id).MainWindowHandle; $r=New-Object W+R; [void][W]::GetClientRect($h,[ref]$r)
$b=New-Object Drawing.Bitmap $r.r,$r.b; $g=[Drawing.Graphics]::FromImage($b); $d=$g.GetHdc(); [void][W]::PrintWindow($h,$d,3); $g.ReleaseHdc($d); $b.Save($Out)'''      # 자기가 띄운 게임 창만 찍는다
open(G+'/shot.ps1', 'w', encoding='utf-8-sig').write(SHOT)
# 새 차원(우주) 때문에 월드를 열 때 '실험적 설정' 경고가 뜬다. 자기가 띄운 창에만 메시지를 보내 '그냥 시작' 단추를 누른다 (실제 마우스는 안 움직임)
open(G+'/click.ps1', 'w', encoding='utf-8-sig').write('''param([int]$Id)
Add-Type -Name W -Namespace C -MemberDefinition '[DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l); [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out R r); public struct R { public int l, t, r, b; }'
$h = (Get-Process -Id $Id).MainWindowHandle; if ($h -eq 0) { exit }; $r = New-Object C.W+R; [void][C.W]::GetClientRect($h, [ref]$r)
$x = [int]($r.r*.687); $y = [int]($r.b*.571); $l = [IntPtr]($y*65536+$x)
[void][C.W]::PostMessage($h, 0x200, 0, $l); Start-Sleep -m 120; [void][C.W]::PostMessage($h, 0x201, 1, $l); Start-Sleep -m 80; [void][C.W]::PostMessage($h, 0x202, 0, $l)
''')
t0 = time.time(); p = subprocess.Popen(cmd, cwd=G, stdout=open(G+'/out.log', 'w'), stderr=subprocess.STDOUT); fails = []; errs = []; done = None; off = 0; ready = None; tick = 0; joined = False; started = False; slow = 0; last = 0      # started: 서버가 시작된 뒤에는 누르지 않는다 (월드를 여는 중에 누르면 서버가 멈췄다 다시 열려 꺼짐)
try:
    while time.time()-t0 < A.limit and done is None and p.poll() is None:
        time.sleep(.25); f = G+'/logs/latest.log'
        if not (A.keys or A.scene) and tick % 4 == 0 and not joined and not started and time.time()-t0 > 8 and (not slow or time.time()-max(slow, last) > 6): last = time.time(); subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', G+'/click.ps1', '-Id', str(p.pid)])
        tick += 1
        if not os.path.exists(f): continue
        b = open(f, 'rb').read(); new = b[off:]; k = new.rfind(b'\n')+1; off += k
        for l in new[:k].decode('utf8', 'replace').splitlines():
            if 'logged in with entity id' in l: joined = True
            if 'Starting integrated minecraft server' in l: started = True
            if 'data pack' in l and not slow: slow = time.time()      # 월드를 열기 시작하면(데이터팩 읽기) 6초에 한 번만 누른다: 실험적 설정 확인 창은 눌러야 하고, 여는 중에 또 누르면 월드가 두 번 열려 꺼진다
            if 'atlas/items' in l: print('아이템 아틀라스', re.search(r'(\d+x\d+)x\d', l)[1], '/ 리소스 읽기', round(time.time()-t0), '초', flush=True)
            if 'Failed to load function' in l or 'Whilst parsing' in l and 'Caused' in l or re.search(r'Unable to load model|Missing (textures|model)|Couldn.t (load|parse)|Failed to (compile|load|link)|Missing resource|ERROR\]: (Shader|Couldn)', l): errs.append(l[l.find(']: ')+3:][:220])
            m = re.search(r'ZZ\|(.*)', l)
            if not m: continue
            m = m[1].strip()
            if m == 'START': ready = time.time(); print('월드 준비', round(ready-t0), '초', flush=True)
            elif m.startswith('FAIL|'): fails.append(m[5:]); print('  실패', m[5:], flush=True)
            elif m.startswith('INFO|'): print(m[5:], flush=True)
            elif m.startswith('SHOT|'): os.makedirs(A.out, exist_ok=True); subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', G+'/shot.ps1', '-Id', str(p.pid), '-Out', f'{A.out}/{m[5:]}.png']); print('사진', m[5:], flush=True)
            elif m.startswith('END|'): done = int(m[4:])
finally:
    code = p.poll(); p.kill(); p.wait()
for e in dict.fromkeys(errs): print('게임 오류:', e)
for x in dict.fromkeys(fails): print('실패:', x)
print(f'점검한 기체 {(done if done is not None else "중단") if not ALT else "시나리오"}/{(1 if A.kits else len((A.scene or A.keys or A.space or A.sites or A.combat).split(","))) if ALT else len(ids)} / 실패 {len(set(fails))} / 게임 오류 {len(set(errs))} / {round(time.time()-t0)}초'+(f' / 게임이 먼저 꺼짐(코드 {code})' if code is not None else ''))
if not A.keep and not errs and done == (0 if ALT else len(ids)): shutil.rmtree(G, ignore_errors=True)
else: print('기록:', G+'/logs/latest.log')
sys.exit(bool(fails or errs or done != (0 if ALT else len(ids))))
