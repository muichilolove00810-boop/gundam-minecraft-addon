# 공용 엔진의 마무리: load/tick 태그, 소환 함수 ms:summon/<id>, 목록 ms:list : python ms_list.py <데이터팩>
import json, os, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import classes as CLX, space, psycho, damage, sites
sys.stdout.reconfigure(encoding='utf8')
dp = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); MD = os.path.join(HERE, 'meta_orig'); CL = CLX.order(MD)
UNI = dict(CLX.BUILTIN)
for f in sorted(glob.glob(MD+'/x_*.json')):      # 외부 기체 팩
    us = json.load(open(f, encoding='utf8'))
    if us: UNI[os.path.basename(f)[:-5]] = next(iter(us.values()))['uni_name']+' (외부 팩)'
UNI['ext'] = '단독 기체'
def w(p, s): p = f'{dp}/data/{p}'; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf8', newline='\n').write(s)
have = [c for c in CL if os.path.isdir(f'{dp}/data/{c}')]
for t in ('load', 'tick'): w(f'minecraft/tags/function/{t}.json', json.dumps({'values': [f'{n}:{t}' for n in ['nu', 'sz']+have]+(['ms:load'] if t == 'load' else ['ms:tick'])}))
N = 2+sum(len(json.load(open(f'{HERE}/meta_orig/{k}.json', encoding='utf8'))) for k in UNI if k != 'ext')
ALL = {u['id']: u for k in UNI if k != 'ext' for u in json.load(open(f'{HERE}/meta_orig/{k}.json', encoding='utf8')).values()}
J = lambda x: json.dumps(x, ensure_ascii=False); n = 0
click = lambda c: {'action': 'suggest_command', 'command': c}
w('ms/function/deck/kill.mcfunction', 'execute on passengers run kill @s\nkill @s\n')      # 기체 위 받침(셜커) 치우기
w('ms/function/load.mcfunction', sites.LOAD+'scoreboard objectives add ms_ct dummy\nscoreboard objectives add ms_dk dummy\nscoreboard objectives add ms_use minecraft.used:minecraft.warped_fungus_on_a_stick\nscoreboard objectives add ms_key dummy\nscoreboard objectives add ms_fh dummy\n'+'tellraw @a '+J([{'text': '[중기체] ', 'color': 'red'}, {'text': f'{N}기 준비 완료. ', 'color': 'white'}, {'text': '[전체 목록]', 'color': 'gold', 'click_event': click('/function ms:list')}])+'\n')
L = ['tellraw @s '+J({'text': '===== 중기체 목록 (진영을 누르세요) =====', 'color': 'gold'}), 'tellraw @s '+J([{'text': '▶ 우주시설 ', 'color': 'green', 'click_event': click('/function ms:site/list')}, {'text': f'{len(sites.SITES)}곳', 'color': 'gray'}])]
for k, name in UNI.items():
    f = f'{HERE}/meta_orig/{k}.json'; us = list(json.load(open(f, encoding='utf8')).values()) if os.path.exists(f) else []
    if k == 'ext': us += [dict(id='nu', ko='뉴 건담', ns='nu'), dict(id='sazabi', ko='사자비', ns='sz')]
    n += len(us); L.append('tellraw @s '+J([{'text': f'▶ {name} ', 'color': 'aqua', 'click_event': click(f'/function ms:list_{k}')}, {'text': f'{len(us)}기', 'color': 'gray'}]))
    w(f'ms/function/list_{k}.mcfunction', 'tellraw @s '+J([{'text': f'{name}: ', 'color': 'aqua'}]+[{'text': f"[{u['ko']}] ", 'color': 'yellow' if i % 2 else 'white', 'click_event': click(f"/function ms:summon/{u['id']}")} for i, u in enumerate(us)])+'\n')
    for u in us: w(f"ms/function/summon/{u['id']}.mcfunction", (f"function {u['ns']}:summon" if 'ns' in u else f"function {u['cls']}:summon {{m:\"{u['id']}\"}}")+'\n')
# ---------- 합체 / 분리 ---------- (구성 기체가 날아와 붙고 큰 기체 하나가 된다. 조종사는 그대로 옮겨 탄다)
SEAT = {c: CLX.info(MD, c)[1] for c in CL}; CMB = {u['id']: u for u in ALL.values() if u.get('combo', {}).get('role') == 'combined'}
CD = lambda x: 'if data entity @s item.components."minecraft:custom_data"{m:"%s"}' % x
TICK = ['scoreboard players add @e[type=marker,tag=ms_hitpt] ms_ct 1', 'kill @e[type=marker,tag=ms_hitpt,scores={ms_ct=3..}]', 'scoreboard players add @e[type=item_display,tag=ms_dkc] ms_dk 1', 'execute as @e[type=item_display,tag=ms_dkc,scores={ms_dk=6..}] run function ms:deck/kill', 'execute as @e[type=item_display,tag=ms_lead] at @s run function ms:combo/tick', 'execute as @e[type=item_display,tag=ms_out] at @s run function ms:combo/out',
        'execute as @e[type=item_display,tag=ms_busy,tag=!ms_lead] unless entity @e[type=item_display,tag=ms_lead,limit=1] run tag @s remove ms_busy']
space.build(w); psycho.build(w); damage.build(w); w('ms/function/tick.mcfunction', '\n'.join(TICK+space.TICK+psycho.TICK+damage.TICK+sites.TICK)+'\n')
w('ms/function/combo/tick.mcfunction', ''.join(f'execute if entity @s[tag=ms_cl_{c}] run return run function ms:combo/{c}/tick\nexecute if entity @s[tag=ms_sp_{c}] run return run function ms:combo/{c}/split_tick\n' for c in CMB)+'tag @s remove ms_lead\n')
w('ms/function/combo/out.mcfunction', 'scoreboard players remove @s ms_ct 1\nexecute positioned ^ ^0.3 ^1.1 run tp @s ~ ~ ~\n'+''.join(f'execute if entity @s[tag={c}_root] run scoreboard players set @s {c}_cl 3\n' for c in CL)+'particle minecraft:flame ~ ~-3 ~ 0.4 0.4 0.4 0.03 4 force\nexecute if score @s ms_ct matches ..0 run tag @s remove ms_out\n')
for c, u in CMB.items():
    mem = u['combo']['members']; R = int(u['combo']['range']); lead = mem[0]; cl = {x: ALL[x]['cls'] for x in mem}; cc = u['cls']; P = f'ms/function/combo/{c}'; names = ', '.join(ALL[x]['ko'] for x in mem[1:])
    T = ['execute if entity @s[tag=ms_busy] run return 0', f'tag @e[type=item_display,tag=ms_cm_{c}] remove ms_cm_{c}']
    for x in mem[1:]:
        T += ['tag @e[type=item_display,tag=ms_cq] remove ms_cq', f'execute as @e[type=item_display,tag={cl[x]}_root,distance=1..{R}] {CD(x)} unless entity @s[tag=ms_busy] run tag @s add ms_cq', f'tag @e[type=item_display,tag=ms_cq,sort=nearest,limit=1] add ms_cm_{c}']
    T += [f'execute store result score #n ms_ct if entity @e[type=item_display,tag=ms_cm_{c}]', f'execute unless score #n ms_ct matches {len(mem)-1} run return run execute on passengers if entity @s[type=player] run tellraw @s ' + J([{'text': '[합체] ', 'color': 'aqua'}, {'text': f'{R}블록 안에 {names} 이(가) 있어야 합니다.', 'color': 'white'}]),
          f'tag @s add ms_busy', 'tag @s add ms_lead', f'tag @s add ms_cl_{c}', f'tag @e[type=item_display,tag=ms_cm_{c}] add ms_busy', 'scoreboard players set @s ms_ct 50',
          f'execute as @e[type=item_display,tag=ms_cm_{c}] on passengers if entity @s[type=player] run ride @s dismount',
          'tellraw @a[distance=..96] ' + J([{'text': '[합체] ', 'color': 'aqua'}, {'text': u['combo']['name'], 'color': 'gold'}, {'text': ' 합체 개시!', 'color': 'white'}]), 'playsound nu:boot player @a ~ ~ ~ 3 0.7', 'playsound nu:jet_start player @a ~ ~ ~ 3 0.8']
    w(f'{P}/try.mcfunction', '\n'.join(T)+'\n')
    w(f'{P}/tick.mcfunction', '\n'.join([
        'scoreboard players remove @s ms_ct 1', f'execute as @e[type=item_display,tag=ms_cm_{c}] at @s run function ms:combo/{c}/fly',
        'particle minecraft:electric_spark ~ ~-8 ~ 4 6 4 0.6 20 force', 'particle minecraft:end_rod ~ ~-8 ~ 3 5 3 0.05 6 force',
        'execute if score @s ms_ct matches 20 run playsound nu:dock player @a ~ ~ ~ 3 0.8',
        'execute if score @s ms_ct matches 12 run playsound nu:dock player @a ~ ~ ~ 3 1.1', 'execute if score @s ms_ct matches 6 run particle minecraft:flash{color:[0.8,0.95,1.0,1.0]} ~ ~-8 ~ 0 0 0 0 3 force',
        'execute if score @s ms_ct matches 6 run particle minecraft:explosion_emitter ~ ~-10 ~ 2 3 2 0 2 force', 'execute if score @s ms_ct matches 6 run playsound nu:explosion player @a ~ ~ ~ 2 1.4',
        f'execute if score @s ms_ct matches ..0 run function ms:combo/{c}/join'])+'\n')
    w(f'{P}/fly.mcfunction', ''.join(f'execute if entity @s[tag={cl[x]}_root] run scoreboard players set @s {cl[x]}_cl 3\n' for x in set(mem[1:]))+'\n'.join([
        f'execute if entity @e[type=item_display,tag=ms_cl_{c},distance=..3,limit=1] run return 0', f'execute facing entity @e[type=item_display,tag=ms_cl_{c},limit=1] feet positioned ^ ^0.3 ^1.6 run tp @s ~ ~ ~',
        'particle minecraft:flame ~ ~-4 ~ 0.6 0.6 0.6 0.04 6 force', 'particle minecraft:cloud ~ ~-6 ~ 0.6 0.4 0.6 0.02 3 force'])+'\n')
    pos = lambda: ['kill @e[type=marker,tag=ms_cpos]', 'summon marker ~ ~ ~ {Tags:[ms_cpos]}', 'execute rotated as @s run tp @e[type=marker,tag=ms_cpos] ~ ~ ~ ~ 0', 'tag @a remove ms_cp', 'execute on passengers if entity @s[type=player] run tag @s add ms_cp']
    mount = lambda k: [f'execute as @e[type=item_display,tag={k}_root,sort=nearest,limit=1] at @s run function ms:combo/mount_{k}']
    w(f'{P}/join.mcfunction', '\n'.join(pos()+[f'execute as @e[type=item_display,tag=ms_cm_{c},tag={cl[x]}_root] {CD(x)} at @s run function {cl[x]}:mech/remove' for x in mem[1:]]+['data modify storage ms:cp p set from entity @s item.components."minecraft:custom_data"', f'function {cl[lead]}:mech/remove',      # 도색은 앞장선 기체 것을 합체 기체가 이어받는다
        f'execute as @e[type=marker,tag=ms_cpos,limit=1] at @s run function ms:combo/{c}/join2'])+'\n')
    w(f'{P}/join2.mcfunction', '\n'.join([f'execute positioned ~ ~-{SEAT[cl[lead]]} ~ run function {cc}:m/{c}/spawn', f'execute as @e[type=item_display,tag={cc}_root,sort=nearest,limit=1] run function ms:combo/paint_{cc}']+mount(cc)+['particle minecraft:flash{color:[1.0,0.95,0.7,1.0]} ~ ~ ~ 0 0 0 0 2 force', 'particle minecraft:firework ~ ~ ~ 6 8 6 0.3 120 force',
        'particle minecraft:white_smoke ~ ~-10 ~ 6 3 6 0.15 120 force', 'playsound nu:boot player @a ~ ~ ~ 3 1', 'tag @a remove ms_cp', 'kill @s'])+'\n')
    w(f'{P}/split.mcfunction', '\n'.join(['execute if entity @s[tag=ms_busy] run return 0', 'tag @s add ms_busy', 'tag @s add ms_lead', f'tag @s add ms_sp_{c}', 'scoreboard players set @s ms_ct 24',
        'tellraw @a[distance=..96] ' + J([{'text': '[합체] ', 'color': 'aqua'}, {'text': u['combo']['name'], 'color': 'gold'}, {'text': ' 분리!', 'color': 'white'}]), 'playsound nu:undock player @a ~ ~ ~ 3 0.7'])+'\n')
    w(f'{P}/split_tick.mcfunction', '\n'.join(['scoreboard players remove @s ms_ct 1', 'particle minecraft:electric_spark ~ ~-8 ~ 5 7 5 0.8 25 force',
        f'execute if score @s ms_ct matches ..0 run function ms:combo/{c}/split_go'])+'\n')
    nm = len(mem)-1; ang = [(-150+300*i/max(nm-1, 1)) if nm > 1 else 180 for i in range(nm)]
    w(f'{P}/split_go.mcfunction', '\n'.join(pos()+['data modify storage ms:cp p set from entity @s item.components."minecraft:custom_data"', f'function {cc}:mech/remove', f'execute as @e[type=marker,tag=ms_cpos,limit=1] at @s run function ms:combo/{c}/split2'])+'\n')
    w(f'{P}/split2.mcfunction', '\n'.join([f'execute positioned ~ ~-{SEAT[cc]} ~ run function {cl[lead]}:m/{lead}/spawn', f'execute as @e[type=item_display,tag={cl[lead]}_root,sort=nearest,limit=1] run function ms:combo/paint_{cl[lead]}']+mount(cl[lead])+sum(([f'execute positioned ~ ~-{SEAT[cc]} ~ rotated ~{a:.0f} 0 positioned ^ ^ ^4 run function {cl[x]}:m/{x}/spawn',
        f'execute positioned ~ ~-{SEAT[cc]} ~ rotated ~{a:.0f} 0 positioned ^ ^ ^4 as @e[type=item_display,tag={cl[x]}_root,sort=nearest,limit=1] run function ms:combo/launch'] for x, a in zip(mem[1:], ang)), [])+[
        'particle minecraft:flash{color:[0.8,0.95,1.0,1.0]} ~ ~ ~ 0 0 0 0 2 force', 'particle minecraft:white_smoke ~ ~-10 ~ 6 3 6 0.2 120 force', 'playsound nu:explosion player @a ~ ~ ~ 2 1.6', 'tag @a remove ms_cp', 'kill @s'])+'\n')
w('ms/function/combo/launch.mcfunction', 'tag @s add ms_out\nscoreboard players set @s ms_ct 18\n')
for k in CL:
    w(f'ms/function/combo/paint_{k}.mcfunction', 'execute unless data storage ms:cp p.pc run return 0\ndata modify entity @s item.components."minecraft:custom_data".pc set from storage ms:cp p.pc\ndata modify entity @s item.components."minecraft:custom_data".ps set from storage ms:cp p.ps\n'
      f'function {k}:paint/apply with entity @s item.components."minecraft:custom_data"\n')
    w(f'ms/function/combo/mount_{k}.mcfunction', f'scoreboard players operation #id {k}_id = @s {k}_id\ntag @a[tag=ms_cp] add {k}_try\nfunction {k}:pilot/mount\ntag @a remove {k}_try\n')
w('ms/function/list.mcfunction', '\n'.join(L)+'\n')
w('ms/function/remove.mcfunction', 'tag @e[type=item_display,tag=ms_pick] remove ms_pick\ntag @e[type=item_display,tag=ms_any,sort=nearest,limit=1] add ms_pick\n'+'\n'.join(f'execute as @e[type=item_display,tag=ms_pick,tag={c}_root] at @s run function {c}:mech/remove' for c in have)+'\n')
for o in ('on', 'off'): w(f'ms/function/terrain_{o}.mcfunction', '\n'.join(f'function {c}:terrain_{o}' for c in have)+'\n')
json.dump({'pack': {'description': f'중기체 {n}기 - 탑승 / 전투', 'min_format': [121, 0], 'max_format': 999}}, open(f'{dp}/pack.mcmeta', 'w', encoding='utf8'), ensure_ascii=False); print('LIST', n)
