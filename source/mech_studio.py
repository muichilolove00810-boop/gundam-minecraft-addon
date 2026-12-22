# 기체 스튜디오: 외부 기체 팩 등록 / 수정 / 검사 / 미리보기 / 빌드 GUI.   python source/mech_studio.py
# 소스 코드를 고치지 않고 mechpacks/ 아래 팩 폴더(또는 zip)만 다룬다. 빌드하면 데이터팩/리소스팩에 자동 포함.
import json, os, re, shutil, subprocess, sys, threading, queue, tkinter as tk
from tkinter import ttk, filedialog, messagebox
import mechpack as MP
HERE = MP.HERE; ROOT = MP.ROOT
BLENDER = os.environ.get('BLENDER') or r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
BASH = shutil.which('bash') or r'C:\Program Files\Git\bin\bash.exe'
RP = os.path.join(ROOT, 'nu_gundam_resourcepack'); META = os.path.join(HERE, 'meta_orig'); SHOTS = os.path.join(ROOT, 'screenshots', 'packs')
NONE = '(없음)'
class Studio(tk.Tk):
    def __init__(s):
        super().__init__(); s.title('기체 스튜디오 - 외부 기체 팩'); s.geometry('1280x820'); s.q = queue.Queue(); s.cur = None; s.vars = {}; s.busy = False
        ttk.Style().configure('Treeview', rowheight=22)
        pw = ttk.PanedWindow(s, orient='horizontal'); pw.pack(fill='both', expand=True)
        left = ttk.Frame(pw, padding=4); pw.add(left, weight=1)
        s.tree = ttk.Treeview(left, show='tree', selectmode='browse'); s.tree.column('#0', width=270); s.tree.pack(fill='both', expand=True); s.tree.bind('<<TreeviewSelect>>', s.pick)
        for t, f in (('새 팩', s.new_pack), ('새 기체 (모델 불러오기)', s.new_mech), ('팩 설정', s.edit_pack), ('폴더 열기', s.open_dir), ('새로고침', s.refresh)): ttk.Button(left, text=t, command=f).pack(fill='x', pady=1)
        right = ttk.Frame(pw, padding=4); pw.add(right, weight=4)
        s.nb = ttk.Notebook(right); s.nb.pack(fill='both', expand=True)
        bar = ttk.Frame(right); bar.pack(fill='x', pady=3)
        for t, f in (('저장', s.save), ('설정 검사', s.check_cfg), ('모델 검사 (Blender)', s.check_model), ('미리보기', s.preview), ('변신 미리보기', lambda: s.preview('tf')), ('전체 빌드', s.build), ('테스트 인스턴스 동기화', s.sync)):
            ttk.Button(bar, text=t, command=f).pack(side='left', padx=2)
        s.status = ttk.Label(bar, text=''); s.status.pack(side='right')
        s.log = tk.Text(right, height=11, wrap='word', font=('Consolas', 9)); s.log.pack(fill='x'); s.log.tag_config('err', foreground='#c02020'); s.log.tag_config('warn', foreground='#a06000'); s.log.tag_config('ok', foreground='#207020')
        s.tabs = {}
        for k in ('기본', '뼈 대응', '무장', '능력', '변신', '합체', '고급 (JSON)'): f = ttk.Frame(s.nb, padding=8); s.nb.add(f, text=k); s.tabs[k] = f
        s.refresh(); s.after(100, s.pump)
        s.say('mechpacks 폴더: '+MP.PACKS+'\n새 기체: 왼쪽 [새 팩] → [새 기체] 로 .bbmodel / Blockbench .json / .obj 를 고르면 뼈 이름을 읽어 파트를 자동 대응합니다.')
    # ---------- 로그 ----------
    def say(s, t, tag=None):
        s.log.insert('end', t+'\n', tag or ('err' if t.startswith(('MPERR', '오류', '실패')) else 'warn' if t.startswith(('MPWARN', '경고')) else 'ok' if t.startswith(('MPOK', 'MPDONE', '완료')) else None)); s.log.see('end')
    def pump(s):
        try:
            while True:
                k, v = s.q.get_nowait()
                if k == 'line': s.say(v)
                elif k == 'done': s.busy = False; s.status['text'] = v
                elif k == 'img': s.show(v)
        except queue.Empty: pass
        s.after(100, s.pump)
    def run(s, cmds, label, after=None):
        if s.busy: messagebox.showinfo('작업 중', '이전 작업이 끝날 때까지 기다려 주세요'); return
        s.busy = True; s.status['text'] = label+' 중...'; s.say(f'== {label}')
        def go():
            ok = True
            for c in cmds:
                try:
                    p = subprocess.Popen(c, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf8', errors='replace', env={**os.environ, 'PYTHONIOENCODING': 'utf8'}, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                    for l in p.stdout:
                        l = l.rstrip()
                        if l and not re.match(r'^(Blender|Read |\d\d:\d\d\.\d+ +render|Fra:|Saved:|$)', l): s.q.put(('line', l))
                    ok = p.wait() == 0 and ok
                except FileNotFoundError as e: s.q.put(('line', f'실패: 프로그램 없음 {e}')); ok = False
                if not ok: break
            if after and ok: after()
            s.q.put(('done', label+(' 완료' if ok else ' 실패')))
        threading.Thread(target=go, daemon=True).start()
    # ---------- 목록 ----------
    def refresh(s):
        s.tree.delete(*s.tree.get_children()); s.packs = {}
        for name, folder in MP.find_packs():
            try: pk, ms = MP.load_pack(folder)
            except Exception as e: s.say(f'오류: {name}: {e}'); continue
            s.packs[name] = (folder, pk, ms); zipped = not folder.startswith(MP.PACKS)
            node = s.tree.insert('', 'end', iid='p:'+name, text=f"{pk.get('faction') or name}  [{name}]"+(' (zip, 읽기 전용)' if zipped else ''), open=True)
            for m in ms: s.tree.insert(node, 'end', iid=f'm:{name}:{m["id"]}', text=f"{m.get('ko')}  ({m['id']})")
    def sel(s):
        i = s.tree.selection(); return i[0] if i else ''
    def pick(s, _=None):
        i = s.sel()
        if not i.startswith('m:'): return
        _, pn, mid = i.split(':', 2); m = next(x for x in s.packs[pn][2] if x['id'] == mid); s.cur = (pn, m); s.form(m)
    def all_ids(s): return [m['id'] for f, pk, ms in s.packs.values() for m in ms]
    # ---------- 새 팩 / 새 기체 ----------
    def ask(s, title, fields):
        d = tk.Toplevel(s); d.title(title); d.transient(s); d.grab_set(); vs = {}
        for r, (k, lab, v) in enumerate(fields):
            ttk.Label(d, text=lab).grid(row=r, column=0, sticky='w', padx=6, pady=3); vs[k] = tk.StringVar(value=v); ttk.Entry(d, textvariable=vs[k], width=40).grid(row=r, column=1, padx=6)
        out = {}
        def ok(): out.update({k: v.get().strip() for k, v in vs.items()}); d.destroy()
        ttk.Button(d, text='확인', command=ok).grid(row=len(fields), column=1, sticky='e', padx=6, pady=6); s.wait_window(d); return out or None
    def new_pack(s):
        r = s.ask('새 팩', [('name', '폴더 이름 (영어 소문자)', 'my_pack'), ('faction', '세계관 / 소속 이름 (목록에 보이는 이름)', '나의 기체들'), ('author', '제작자', ''), ('license', '사용 권한 / 라이선스', '직접 제작')])
        if not r: return
        n = MP.slug(r['name']).strip('_')
        if not n: messagebox.showerror('오류', '폴더 이름은 영어 소문자/숫자/_'); return
        d = os.path.join(MP.PACKS, n)
        if os.path.exists(d): messagebox.showerror('오류', '이미 있는 팩'); return
        os.makedirs(os.path.join(d, 'mechs')); json.dump({**MP.default_pack(n), **{k: r[k] for k in ('faction', 'author', 'license')}}, open(os.path.join(d, 'pack.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
        s.refresh(); s.say('완료: 팩 만듦 '+d)
    def edit_pack(s):
        i = s.sel(); pn = i.split(':')[1] if i else None
        if not pn: return
        folder, pk, _ = s.packs[pn]; r = s.ask('팩 설정', [('faction', '세계관 / 소속 이름', pk.get('faction', '')), ('author', '제작자', pk.get('author', '')), ('license', '사용 권한', pk.get('license', ''))])
        if r: pk.update(r); json.dump(pk, open(os.path.join(folder, 'pack.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1); s.refresh()
    def new_mech(s):
        i = s.sel()
        if not i: messagebox.showinfo('팩 선택', '먼저 왼쪽에서 팩을 고르세요 (없으면 [새 팩])'); return
        pn = i.split(':')[1]; folder = s.packs[pn][0]
        if not folder.startswith(MP.PACKS): messagebox.showerror('오류', 'zip 팩은 읽기 전용입니다. 풀어서 폴더로 넣으세요'); return
        f = filedialog.askopenfilename(title='모델 파일', filetypes=[('모델', '*.bbmodel *.json *.obj'), ('모두', '*.*')])
        if not f: return
        base = MP.slug(os.path.splitext(os.path.basename(f))[0]).strip('_') or 'mech'
        if not base[0].isalpha(): base = 'm_'+base
        r = s.ask('새 기체', [('id', 'id (영어 소문자, 모든 팩에서 하나뿐)', base), ('ko', '이름 (한글)', base), ('en', '이름 (영문)', base.upper()), ('height', '키 (m)', '20')])
        if not r: return
        if r['id'] in s.all_ids(): messagebox.showerror('오류', '이미 있는 id'); return
        d = os.path.join(folder, 'mechs', r['id']); os.makedirs(d, exist_ok=True); shutil.copy2(f, d); src = os.path.dirname(f)
        if f.lower().endswith('.obj'):      # 재질 / 텍스처도 같이
            for l in open(f, encoding='utf8', errors='replace'):
                if l.startswith('mtllib'):
                    mt = os.path.join(src, l.split(None, 1)[1].strip())
                    if os.path.exists(mt):
                        shutil.copy2(mt, d)
                        for l2 in open(mt, encoding='utf8', errors='replace'):
                            if l2.strip().startswith('map_Kd') and os.path.exists(os.path.join(src, l2.split(None, 1)[1].strip())): shutil.copy2(os.path.join(src, l2.split(None, 1)[1].strip()), d)
        else:
            for t in os.listdir(src):
                if t.lower().endswith('.png'): shutil.copy2(os.path.join(src, t), d)
        try: bones = MP.read_bones(f)
        except Exception as e: bones = []; s.say(f'경고: 뼈 목록을 읽지 못함 {e}')
        m = MP.default_mech(r['id'], os.path.basename(f), bones); m.update(ko=r['ko'], en=r['en'], height=float(r['height'] or 20)); m['_dir'] = d
        if f.lower().endswith('.obj'): m['units_per_meter'] = 1
        MP.save_mech(m); s.refresh(); s.tree.selection_set(f'm:{pn}:{m["id"]}'); s.say(f'완료: 기체 만듦 {d} (뼈 {len(bones)}개 자동 대응: {sum(1 for v in m["bones"].values() if v)}개)')
    def open_dir(s):
        i = s.sel(); p = MP.PACKS
        if i.startswith('p:'): p = s.packs[i[2:]][0]
        if i.startswith('m:') and s.cur: p = s.cur[1]['_dir']
        os.makedirs(p, exist_ok=True); os.startfile(p) if hasattr(os, 'startfile') else None
    # ---------- 편집 폼 ----------
    def clear(s):
        for f in s.tabs.values():
            for w in f.winfo_children(): w.destroy()
        s.vars = {}
    def field(s, tab, r, key, lab, val, kind='entry', values=None, width=30, col=0):
        f = s.tabs[tab]; ttk.Label(f, text=lab).grid(row=r, column=col, sticky='w', pady=2, padx=(0, 6))
        if kind == 'check': v = tk.BooleanVar(value=bool(val)); ttk.Checkbutton(f, variable=v).grid(row=r, column=col+1, sticky='w')
        else:
            v = tk.StringVar(value='' if val is None else str(val))
            (ttk.Combobox(f, textvariable=v, values=values, width=width-2, state='readonly' if kind == 'combo' else 'normal') if kind in ('combo', 'ecombo') else ttk.Entry(f, textvariable=v, width=width)).grid(row=r, column=col+1, sticky='w')
        s.vars[key] = v; return v
    def form(s, m):
        s.clear(); T = '기본'; zip_ = not m['_dir'].startswith(MP.PACKS)
        rows = [('ko', '이름 (한글)', m.get('ko')), ('en', '이름 (영문)', m.get('en')), ('height', '키 (m, 6~60)', m.get('height')), ('model', '모델 파일', m.get('model'))]
        ttk.Label(s.tabs[T], text=f"id: {m['id']}    폴더: {m['_dir']}"+('   (zip: 읽기 전용)' if zip_ else ''), foreground='#555').grid(row=0, column=0, columnspan=4, sticky='w', pady=(0, 6))
        for r, (k, lab, v) in enumerate(rows, 1): s.field(T, r, k, lab, v, width=40)
        ttk.Button(s.tabs[T], text='모델 바꾸기', command=s.change_model).grid(row=4, column=2, padx=4)
        s.field(T, 5, 'skeleton', '골격', m.get('skeleton'), 'combo', ['custom', 'standard'])
        ttk.Label(s.tabs[T], text='custom = 전용 골격(관절/조종석/능력/애니메이션 모두 반영, 최대 11기)\nstandard = 가장 가까운 공용 골격에 맞춤(개수 제한 없음)', foreground='#555', wraplength=330, justify='left').grid(row=5, column=2, columnspan=3, sticky='w')
        s.field(T, 6, 'front', '모델 앞쪽 방향', m.get('front'), 'combo', MP.FRONTS)
        s.field(T, 7, 'units_per_meter', '모델 단위 / 1m (Blockbench 16, OBJ 보통 1)', m.get('units_per_meter'))
        ttk.Label(s.tabs[T], text='※ 키(height)에 맞춰 크기를 다시 맞추므로 이 값은 관절/조종석 좌표 해석에만 쓰임', foreground='#555', wraplength=330, justify='left').grid(row=7, column=2, columnspan=3, sticky='w')
        s.field(T, 8, 'voxel', 'OBJ 복셀 크기 (m)', m.get('voxel'))
        s.field(T, 9, 'beam_color', '빔 / 발광 색 (RRGGBB)', m.get('beam_color'))
        s.field(T, 10, 'melee_stance', '근접 자세로 서기', m.get('melee_stance'), 'check')
        ck = m.get('cockpit'); s.field(T, 11, 'cockpit', '조종석 위치 x,y,z (모델 좌표, 비우면 cockpit 로케이터 / 머리 위)', ','.join(map(str, ck)) if ck else '')
        s.field(T, 12, 'glow_bones', '발광 뼈 이름 (쉼표)', ','.join(m.get('glow_bones') or []), width=40)
        s.field(T, 13, 'anim_sign', '애니메이션 회전 부호 x,y,z (뒤집혀 보이면 -1)', ','.join(map(str, m.get('anim_sign') or [1, 1, 1])))
        tx = m.get('textures') or {}; s.field(T, 14, 'textures', '텍스처 바꾸기 (이름=파일, 쉼표)', ','.join(f'{k}={v}' for k, v in tx.items()), width=40)
        # 뼈 대응
        T = '뼈 대응'; f = s.tabs[T]
        try: bones = MP.read_bones(os.path.join(m['_dir'], m['model']))
        except Exception: bones = []
        bones = list(dict.fromkeys(bones+list(m.get('bones') or {})))
        top = ttk.Frame(f); top.grid(row=0, column=0, columnspan=4, sticky='w')
        ttk.Button(top, text='이름으로 다시 자동 대응', command=lambda: [v.set(MP.guess_part(b) or NONE) for b, v in s.bonevars.items()]).pack(side='left')
        ttk.Label(top, text='  파트: 몸통 torso, 허리 waist, 머리 head, 어깨 hoodL/R, 위팔 uarmL/R, 아래팔 farmL/R, 허벅지 thighL/R, 정강이 shinL/R, 발 footL/R, 무기 rifle/saber/bazooka/shield ...  (L = 기체 왼쪽)', foreground='#555', wraplength=760, justify='left').pack(side='left')
        cv = tk.Canvas(f, height=520, width=900); sb = ttk.Scrollbar(f, orient='vertical', command=cv.yview); inner = ttk.Frame(cv); cv.create_window(0, 0, window=inner, anchor='nw'); cv.configure(yscrollcommand=sb.set)
        cv.grid(row=1, column=0, sticky='nsew'); sb.grid(row=1, column=1, sticky='ns'); inner.bind('<Configure>', lambda e: cv.configure(scrollregion=cv.bbox('all')))
        s.bonevars = {}; opts = [NONE]+[f'{p}' for p in MP.PARTS]; jt = m.get('joints') or {}
        ttk.Label(inner, text='모델 뼈 이름', font=('', 9, 'bold')).grid(row=0, column=0, sticky='w'); ttk.Label(inner, text='기체 파트', font=('', 9, 'bold')).grid(row=0, column=1, sticky='w'); ttk.Label(inner, text='설명', font=('', 9, 'bold')).grid(row=0, column=2, sticky='w')
        for r, b in enumerate(bones, 1):
            v = tk.StringVar(value=(m.get('bones') or {}).get(b) or NONE); s.bonevars[b] = v
            ttk.Label(inner, text=b).grid(row=r, column=0, sticky='w', padx=(0, 8)); cb = ttk.Combobox(inner, textvariable=v, values=opts, width=14, state='readonly'); cb.grid(row=r, column=1, sticky='w')
            lab = ttk.Label(inner, text=MP.PART_KO.get(v.get(), ''), foreground='#555'); lab.grid(row=r, column=2, sticky='w', padx=6); v.trace_add('write', lambda *_, v=v, lab=lab: lab.configure(text=MP.PART_KO.get(v.get(), '')))
        if not bones: ttk.Label(inner, text='(뼈/그룹이 없음: OBJ 는 키에 맞춘 사람형 골격으로 자동 분할)').grid(row=1, column=0, columnspan=3)
        # 무장
        T = '무장'; f = s.tabs[T]; W = m.get('weapons') or {}; s.wvars = {}
        for c, h in enumerate(('칸', '종류', '표시 이름', '발사 위치')): ttk.Label(f, text=h, font=('', 9, 'bold')).grid(row=0, column=c, sticky='w', padx=4)
        for r, slot in enumerate('12345', 1):
            w = W.get(slot) or ['', '', {}]; kv = tk.StringVar(value=w[0] or NONE); nv = tk.StringVar(value=w[1]); sv = tk.StringVar(value=(w[2] if len(w) > 2 else {}).get('src') or '(기본)')
            ttk.Label(f, text=slot+('  (근접 가능)' if slot == '1' else '  (원격 비행체 칸)' if slot == '4' else '')).grid(row=r, column=0, sticky='w', padx=4)
            ttk.Combobox(f, textvariable=kv, values=[NONE]+MP.KINDS, width=12, state='readonly').grid(row=r, column=1, padx=4); ttk.Entry(f, textvariable=nv, width=28).grid(row=r, column=2, padx=4)
            ttk.Combobox(f, textvariable=sv, values=['(기본)']+MP.SRC, width=10, state='readonly').grid(row=r, column=3, padx=4); s.wvars[slot] = (kv, nv, sv, (w[2] if len(w) > 2 else {}))
        ttk.Label(f, text='6번 칸 = 방패/방어 (자동), 7번 = 변신, 8번 = 합체.\n종류: '+', '.join(f'{k}={v}' for k, v in MP.KIND_KO.items()), foreground='#555', wraplength=880, justify='left').grid(row=7, column=0, columnspan=4, sticky='w', pady=8)
        # 능력
        T = '능력'; a = {**{'speed': 1.0, 'boost': 1.0, 'fly': True, 'step': 7.4, 'damage': 1.0}, **(m.get('abilities') or {})}
        for r, (k, lab) in enumerate((('speed', '걷기 속도 배율 (0.2~3)'), ('boost', '부스터 속도 배율 (0.2~3)'), ('step', '한 번에 넘는 높이 (블록, 1~20)'), ('damage', '공격력 배율 (0.1~5)'))): s.field(T, r, 'ab_'+k, lab, a[k])
        s.field(T, 4, 'ab_fly', '비행 (점프 = 상승)', a['fly'], 'check')
        ttk.Label(s.tabs[T], text='※ 공용 골격(standard)에서는 적용되지 않음', foreground='#555').grid(row=5, column=0, columnspan=2, sticky='w', pady=6)
        # 변신
        T = '변신'; t = m.get('transform') or {}
        s.field(T, 0, 'tf_on', '변신 사용', bool(m.get('transform')), 'check')
        s.field(T, 1, 'tf_kind', '변신 종류', t.get('kind', 'jet'), 'combo', MP.TF_KINDS)
        ttk.Label(s.tabs[T], text='\n'.join(f'{k}: {v}' for k, v in MP.TF_KO.items()), foreground='#555', justify='left').grid(row=1, column=2, rowspan=6, sticky='nw', padx=12)
        s.field(T, 2, 'tf_name', '변신 형태 이름', t.get('name', ''))
        s.field(T, 3, 'tf_move', '이동 방식 (custom)', t.get('move', 'fly'), 'combo', MP.MOVE)
        s.field(T, 4, 'tf_gait', '지상 이동 동작 (custom)', t.get('gait', 'roll'), 'combo', MP.GAIT)
        s.field(T, 5, 'tf_body', '몸통 위치/기울기: 높이m, 앞숙임도 (custom)', ','.join(map(str, t.get('body') or [0, 0])))
        s.field(T, 6, 'tf_speed', '속도 배율: 부스트, 순항 (custom)', ','.join(map(str, t.get('speed') or [1.4, .7])))
        ttk.Label(s.tabs[T], text='custom 변신: 모델에 "transform" 애니메이션(마지막 프레임 = 변신 형태, 중간이 단계 장면)을 넣으면 그대로 씁니다.\n선택: "transform_walk", "transform_idle" 애니메이션 = 변신 상태의 이동/대기 동작.', foreground='#555', justify='left').grid(row=8, column=0, columnspan=3, sticky='w', pady=8)
        # 합체
        T = '합체'; c = m.get('combine') or {}
        s.field(T, 0, 'cb_on', '이 기체는 합체 형태', bool(m.get('combine')), 'check')
        s.field(T, 1, 'cb_name', '합체 이름', c.get('name', ''))
        s.field(T, 2, 'cb_range', '모이는 범위 (블록, 8~96)', c.get('range', 48))
        ttk.Label(s.tabs[T], text='구성 기체 (첫 번째 = 리더: 리더 탑승자가 [합체] 아이템을 씀)').grid(row=3, column=0, sticky='nw', pady=4)
        lb = tk.Listbox(s.tabs[T], selectmode='multiple', height=12, exportselection=False, width=34); lb.grid(row=3, column=1, sticky='w'); s.cb_list = lb
        order = list(c.get('members') or []); others = [i for i in s.all_ids() if i != m['id'] and i not in order]
        for i in order+others: lb.insert('end', i)
        for k in range(len(order)): lb.selection_set(k)
        bx = ttk.Frame(s.tabs[T]); bx.grid(row=3, column=2, sticky='nw', padx=6)
        def mv(d):
            ss = lb.curselection()
            if len(ss) != 1: return
            k = ss[0]; j = k+d
            if not 0 <= j < lb.size(): return
            t_ = lb.get(k); sel = set(lb.get(x) for x in lb.curselection()); lb.delete(k); lb.insert(j, t_); [lb.selection_set(x) for x in range(lb.size()) if lb.get(x) in sel]
        ttk.Button(bx, text='위로', command=lambda: mv(-1)).pack(fill='x'); ttk.Button(bx, text='아래로', command=lambda: mv(1)).pack(fill='x')
        ttk.Label(s.tabs[T], text='합체: 리더가 [합체]를 쓰면 범위 안의 구성 기체가 모여 이 기체로 바뀌고, 리더 조종사가 탑승합니다 (구성 기체 조종사는 내림).\n분리: 합체 기체 탑승 중 [분리]. 구성 기체는 같은 빌드에 있어야 합니다 (다른 팩 기체도 가능).', foreground='#555', justify='left').grid(row=5, column=0, columnspan=3, sticky='w', pady=8)
        # 고급
        T = '고급 (JSON)'; f = s.tabs[T]
        ttk.Label(f, text='joints: {파트: [x,y,z]} 관절 위치 직접 지정 (모델 좌표)    poses: {자세이름: {파트: [rx,ry,rz]}}    animations: 이름 바꾸기 등 메모용\n자세 이름: stand, walk_a~d, arm_a/b, fly, fly_b, swing_a~d, idle, aim, climb_a/b ... (모델 애니메이션 walk/attack/attack2/fly/idle/climb 은 자동으로 나뉘어 들어감)', foreground='#555', justify='left').pack(anchor='w')
        s.adv = tk.Text(f, height=28, font=('Consolas', 10)); s.adv.pack(fill='both', expand=True)
        s.adv.insert('1.0', json.dumps({k: m.get(k) or {} for k in ('joints', 'poses', 'animations')}, ensure_ascii=False, indent=1))
    def change_model(s):
        if not s.cur: return
        m = s.cur[1]; f = filedialog.askopenfilename(title='모델 파일', filetypes=[('모델', '*.bbmodel *.json *.obj')])
        if not f: return
        if os.path.dirname(os.path.abspath(f)) != os.path.abspath(m['_dir']): shutil.copy2(f, m['_dir'])
        s.vars['model'].set(os.path.basename(f)); s.say('모델 바꿈: '+os.path.basename(f)+' (저장하면 반영, 뼈 대응은 저장 후 다시 열면 갱신)')
    # ---------- 폼 -> 설정 ----------
    def collect(s):
        pn, m = s.cur; m = dict(m); V = {k: v.get() for k, v in s.vars.items()}; E = []
        nums = lambda t, n: [float(x) for x in re.split(r'[,\s]+', t.strip()) if x] if t.strip() else None
        for k in ('ko', 'en', 'model', 'skeleton', 'front', 'beam_color'): m[k] = V[k].strip() if isinstance(V[k], str) else V[k]
        try:
            m['height'] = float(V['height']); m['units_per_meter'] = float(V['units_per_meter']); m['voxel'] = float(V['voxel'] or .4)
            ck = nums(V['cockpit'], 3); m['cockpit'] = ck
            if ck is not None and len(ck) != 3: E.append('조종석 위치는 x,y,z 세 숫자')
            sg = nums(V['anim_sign'], 3) or [1, 1, 1]; m['anim_sign'] = sg if sg != [1, 1, 1] else None
        except ValueError as e: E.append(f'숫자 칸 확인: {e}')
        m['melee_stance'] = bool(V['melee_stance']); m['glow_bones'] = [x.strip() for x in V['glow_bones'].split(',') if x.strip()] or None
        m['textures'] = dict(x.split('=', 1) for x in V['textures'].split(',') if '=' in x) if V['textures'].strip() else {}
        m['bones'] = {b: (v.get() if v.get() != NONE else None) for b, v in s.bonevars.items()}
        W = {}
        for slot, (kv, nv, sv, opt) in s.wvars.items():
            if kv.get() != NONE:
                o = {k: v for k, v in opt.items() if k != 'src'}
                if sv.get() != '(기본)': o['src'] = sv.get()
                W[slot] = [kv.get(), nv.get().strip() or MP.KIND_KO[kv.get()], o]
        m['weapons'] = W
        try: m['abilities'] = {'speed': float(V['ab_speed']), 'boost': float(V['ab_boost']), 'step': float(V['ab_step']), 'damage': float(V['ab_damage']), 'fly': bool(V['ab_fly'])}
        except ValueError: E.append('능력 값은 숫자')
        if V['tf_on']:
            t = {'kind': V['tf_kind']}
            if V['tf_name'].strip(): t['name'] = V['tf_name'].strip()
            if V['tf_kind'] == 'custom':
                try: t.update(move=V['tf_move'], body=nums(V['tf_body'], 2) or [0, 0], speed=nums(V['tf_speed'], 2) or [1.4, .7])
                except ValueError: E.append('변신 숫자 칸 확인')
                if V['tf_move'] == 'ground': t['gait'] = V['tf_gait']
                old = (s.cur[1].get('transform') or {}).get('pose')
                if old: t['pose'] = old
            m['transform'] = t
        else: m['transform'] = None
        if V['cb_on']:
            try: m['combine'] = {'members': [s.cb_list.get(i) for i in range(s.cb_list.size()) if s.cb_list.selection_includes(i)], 'range': float(V['cb_range'] or 48), 'name': V['cb_name'].strip() or m['ko']}
            except ValueError: E.append('합체 범위는 숫자')
        else: m['combine'] = None
        try: m.update(json.loads(s.adv.get('1.0', 'end')))
        except Exception as e: E.append(f'고급 JSON 오류: {e}')
        return m, E
    def save(s, quiet=False):
        if not s.cur: return False
        if not s.cur[1]['_dir'].startswith(MP.PACKS): messagebox.showerror('읽기 전용', 'zip 팩은 저장할 수 없습니다'); return False
        m, E = s.collect()
        if E: [s.say('오류: '+e) for e in E]; return False
        MP.save_mech(m); s.cur[1].clear(); s.cur[1].update(m)
        if not quiet: s.say(f"완료: 저장 {m['id']}")
        return True
    def check_cfg(s):
        if not s.cur: return
        m, E = s.collect(); ids = s.all_ids(); builtin = set()
        for f in os.listdir(META):
            if f[0] != '_' and f.endswith('.json') and not f.startswith('x_') and f != 'common.json': builtin |= set(json.load(open(os.path.join(META, f), encoding='utf8')))
        E2, W = MP.check_mech(m, builtin | {'nu', 'sazabi'}, ids)
        if ids.count(m['id']) > 1: E2.append('여러 팩에서 같은 id')
        for e in E+E2: s.say('오류: '+e)
        for w in W: s.say('경고: '+w)
        if not E+E2: s.say(f"완료: 설정 검사 통과 {m['id']} (경고 {len(W)})")
    def check_model(s):
        if not s.cur or not s.save(True): return
        rep = os.path.join(MP.PACKS, '_import_report.json')
        s.run([[BLENDER, '-b', '--factory-startup', '--python', os.path.join(HERE, 'ms_import.py'), '--', RP, META, '--check', '--only', s.cur[1]['id'], '--report', rep]], '모델 검사')
    def preview(s, pose=None):
        if not s.cur or not s.save(True): return
        pn, m = s.cur; uni = 'x_'+(MP.slug(pn).strip('_') or 'pack'); os.makedirs(SHOTS, exist_ok=True)
        img = os.path.join(SHOTS, f"ms_{uni}_sel_1{'_'+pose if pose else ''}.png")
        cmds = [[BLENDER, '-b', '--factory-startup', '--python', os.path.join(HERE, 'ms_import.py'), '--', RP, META],
                [BLENDER, '-b', '--factory-startup', '--python', os.path.join(HERE, 'ms_preview.py'), '--', RP, META, SHOTS, uni, m['id']]+(['--pose', pose] if pose else [])]
        if pose and not m.get('transform'): s.say('오류: 변신이 설정되지 않음 (변신 탭)'); return
        s.say('※ 미리보기는 리소스팩 모델을 다시 만듭니다. 게임에 넣으려면 [전체 빌드]')
        s.run(cmds, '미리보기', after=lambda: s.q.put(('img', img)))
    def show(s, path):
        if not os.path.exists(path): s.say('오류: 미리보기 그림 없음 '+path); return
        w = tk.Toplevel(s); w.title(os.path.basename(path)); im = tk.PhotoImage(file=path)
        k = max(1, (im.width()+1199)//1200); im = im.subsample(k) if k > 1 else im; w.im = im; tk.Label(w, image=im).pack()
    def build(s):
        if s.cur: s.save(True)
        s.run([[BASH, os.path.join(HERE, 'build_ms.sh')]], '전체 빌드 (내장 기체 298기 + 팩, 수 분)')
    def sync(s): s.run([[BASH, os.path.join(HERE, 'sync_test.sh')]], '테스트 인스턴스 동기화')
if __name__ == '__main__':
    if '--selftest' in sys.argv:      # 창 없이: 모든 기체를 폼에 넣었다 빼서 설정이 그대로인지 확인
        app = Studio(); app.withdraw(); bad = 0
        for pn, (folder, pk, ms) in app.packs.items():
            for m in ms:
                app.cur = (pn, m); app.form(m); out, E = app.collect()
                nz = lambda x: json.dumps(json.loads(json.dumps(x), parse_float=float, parse_int=float), sort_keys=True)
                diff = [k for k in m if not k.startswith('_') and nz(m.get(k)) != nz(out.get(k)) and not (not m.get(k) and not out.get(k))]
                print('STUDIO', m['id'], 'E', E, 'diff', diff); bad += bool(E or diff)
        app.destroy(); print('STUDIO DONE bad', bad); sys.exit(bool(bad))
    if '--shot' in sys.argv:      # 창 그림 저장 (문서용): --shot <png> [탭 번호]
        out = sys.argv[sys.argv.index('--shot')+1]; tab = int(sys.argv[sys.argv.index('--shot')+2]) if len(sys.argv) > sys.argv.index('--shot')+2 else 0; app = Studio()
        first = next((f'm:{pn}:{ms[0]["id"]}' for pn, (f, pk, ms) in app.packs.items() if ms), None)
        if first: app.tree.selection_set(first); app.update(); app.pick(); app.nb.select(tab)
        def snap():
            app.update(); x, y, w, h = app.winfo_rootx(), app.winfo_rooty(), app.winfo_width(), app.winfo_height()
            ps = f"Add-Type -AssemblyName System.Drawing; $b=New-Object System.Drawing.Bitmap {w},{h}; $g=[System.Drawing.Graphics]::FromImage($b); $g.CopyFromScreen({x},{y},0,0,$b.Size); $b.Save('{out}')"
            subprocess.run(['powershell', '-NoProfile', '-Command', ps]); app.destroy()
        app.attributes('-topmost', True); app.after(1500, snap); app.mainloop(); sys.exit()
    Studio().mainloop()
