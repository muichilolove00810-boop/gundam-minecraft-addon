# 테스트 인스턴스(별도 게임 폴더 + 크리에이티브 월드) 생성 후 런처 프로필에 등록. 런처를 끈 상태에서 실행
import json, gzip, glob, os, shutil, sys, datetime
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); MC = os.environ['APPDATA']+'/.minecraft'
G = P+'/test_instance'; W = G+'/saves/nu_test'
if os.path.exists(G): sys.exit('test_instance 가 이미 있습니다: '+G)
src = [d for d in glob.glob(MC+'/saves/*') if os.path.exists(d+'/level.dat')][0]
b = gzip.open(src+'/level.dat').read()
def sub(old, new):
    global b
    assert b.count(old) == 1, old; b = b.replace(old, new)
s = lambda t: len(t.encode()).to_bytes(2, 'big')+t.encode()
sub(b'\x01'+s('allowCommands')+b'\0', b'\x01'+s('allowCommands')+b'\1')
sub(b'\x03'+s('GameType')+bytes(4), b'\x03'+s('GameType')+b'\0\0\0\1')
sub(b'\x08'+s('LevelName')+s('새로운 세계'), b'\x08'+s('LevelName')+s('NU Gundam Test'))
os.makedirs(W+'/data/minecraft'); gzip.open(W+'/level.dat', 'wb').write(b)
shutil.copy(src+'/data/minecraft/world_gen_settings.dat', W+'/data/minecraft/')     # 지형 생성 설정만 복사
shutil.copytree(P+'/nu_gundam_datapack', W+'/datapacks/nu_gundam_datapack')
shutil.copytree(P+'/nu_gundam_resourcepack', G+'/resourcepacks/nu_gundam_resourcepack')
open(G+'/options.txt', 'w', encoding='utf8').write('resourcePacks:["vanilla","file/nu_gundam_resourcepack"]\nlang:ko_kr\nonboardAccessibility:false\ntutorialStep:none\nrenderDistance:12\n')
f = MC+'/launcher_profiles.json'; shutil.copy2(f, f+'.nu_backup'); j = json.load(open(f, encoding='utf8'))
now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')
j['profiles']['nu-gundam-test'] = {'created': now, 'lastUsed': now, 'icon': 'Grass', 'name': 'NU Gundam Test', 'type': 'custom', 'lastVersionId': '26.3', 'gameDir': os.path.normpath(G)}
json.dump(j, open(f, 'w', encoding='utf8'), ensure_ascii=False, indent=2); print('ok', G)
