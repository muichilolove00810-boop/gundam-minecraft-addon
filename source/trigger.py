# 우클릭 입력 다듬기 (ms_engine.py, datapack.py 공용. hp.lines 가 부른다)
# 무기를 바꿔 드는 동작(약 1.2초) 중에 누른 우클릭을 nu_fq 틱 동안 기억했다가 준비되면 쏜다. 그 사이 다른 무기로 바꾸면 버린다. 재장전 중이면 남은 초를 보여 준다
import re
KEEP = 34
def lines(name, s):
    if name == 'load': return s+'\nscoreboard objectives add nu_fq dummy\nscoreboard objectives add nu_fw dummy\nscoreboard players set #20 nu_tmp 20'
    if name == 'mech/weapons':
        L = s.splitlines(); i = next(i for i, l in enumerate(L) if 'run function nu:mech/fire' in l); cond = L[i].strip().split(' at @s run function')[0]; j = L.index('scoreboard players set @a[tag=nu_me] ms_use 0')
        q = [f'execute if score #fire nu_tmp matches 1 run scoreboard players set @s nu_fq {KEEP}', 'execute if score #fire nu_tmp matches 1 run scoreboard players operation @s nu_fw = @s nu_wpn', 'scoreboard players set #fire nu_tmp 0', 'execute unless score @s nu_fw = @s nu_wpn run scoreboard players set @s nu_fq 0']
        if 'nu_tt' in cond: q.append('execute if score @s nu_wpn matches 7.. if score @s nu_tt matches 1.. run scoreboard players set @s nu_fq 0')      # 변신 중에 또 누른 변신은 버린다
        q += ['execute if score @s nu_fq matches 1.. run scoreboard players set #fire nu_tmp 1', 'execute if score @s nu_fq matches 1.. run scoreboard players remove @s nu_fq 1']
        return '\n'.join(L[:j+1]+q+L[j+1:i]+[cond+' run scoreboard players set @s nu_fq 0']+L[i:])
    if name == 'mech/hud':
        a = 'scoreboard players set @s nu_hud 0'; return s.replace(a, a+'\nscoreboard players set #20 nu_tmp 20\nscoreboard players set #cs nu_tmp 0\n'+'\n'.join(f'execute if score @s nu_wpn matches {k} run scoreboard players operation #cs nu_tmp = @s nu_c{k}' for k in range(1, 6))+'\nscoreboard players operation #cs nu_tmp /= #20 nu_tmp\nscoreboard players add #cs nu_tmp 1', 1)
    return s.replace('  □ 충전 중","color":"gray"}', '  □ 재장전 ","color":"gray"},{"score":{"name":"#cs","objective":"nu_tmp"},"color":"white"},{"text":"초","color":"gray"}')
