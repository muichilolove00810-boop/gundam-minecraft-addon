# 기체별 대미지. 무장 종류의 기본값 x 기체 위력(POWER). 자바(ms_engine.py, datapack.py), 베드락(bedrock_export.py), 탭 설명(blocks.py)이 같이 쓴다
# 단위는 마인크래프트 대미지(하트 반 칸 = 1). 동시에 여러 발이 맞아도 무적 시간 때문에 한 발만 들어가므로 여러 발 무장은 한 발을 세게 잡는다
BASE = dict(melee=60, fist=90, whip=45, flame=18, beam=40, rapid=24, beam2=48, beam3=56, mega=95, sat=200, mg=10, gat=12, vulcan=6, bz=70, grenade=60, missile=65, funnel=26, stomp=30, land=60)
TIER = {      # 원작에서의 위상으로 나눈 위력
    1.8: 'neo_zeong destroy_gundam libra soleil',
    1.5: 'psycho_gundam alpha_azieru dendrobium hashmal nahel_argama ra_cailum rewloola minerva archangel ptolemaios2 peacemillion diva',
    1.6: 'turn_a turn_x devil_gundam oo_quanta wing_zero wing_zero_ew mighty_sf g_self_perfect age_fx vagan_gear tr_grand',
    1.4: 'xi_gundam penelope nightingale unicorn banshee hinu god_gundam master_gundam gundam_dx virsago_cb ashtaron_hc epyon strike_freedom destiny_spec2 infinite_justice oo_raiser raphael calibarn aerial_rebuild barbatos_lupus_rex bael kimaris_vidar legilis age2_dark_hound g_lucifer kabakali dahack rasveht nu sazabi',
    1.25: 'zz sinanju kshatriya qubeley f91 zeus_gundam heavens_sword gundam_x gundam_x_divider leopard_destroy airmaster_burst ashtaron virsago belphagor deathscythe_hell altron heavyarms_custom sandrock_custom tallgeese_iii tallgeese_ii freedom destiny justice akatsuki providence rising_freedom seravee cherudim arios arche oo_gundam avalanche_exia age3_normal age3_fortress age3_orbital age1_glansa zeydra farsia aerial lfrith_ur lfrith_thorn schwarzette pharact barbatos_lupus gusion_fullcity gundam_vidar flauros graze_ein g_self_assault g_self_space g_arcane g_rach mack_knife bellona',
    1.1: 'zeta hyaku_shiki rx78 shining_gundam dragon_gundam gundam_maxter gundam_rose bolt_gundam rising_gundam gundam_spiegel kowloon_gundam leopard airmaster bertigo gx_bit wing_gundam deathscythe sandrock shenlong heavyarms tallgeese geminass_01 vayeate strike aile_strike force_impulse astray_red blitz duel aegis buster strike_noir exia dynames kyrios virtue o_gundam astraea exia_repair2 brave age1_normal age1_titus age1_spallow age2_normal age2_double_bullet zedas darilbalde michaelis lfrith dilanza_guel dilanza_sol beguir_pente barbatos gusion gusion_rebake kimaris kimaris_trooper astaroth grimgerde reginlaze_julia helmwige_reincar g_self montero hecate wuxia ghaitrash sumo wodom',
    .85: 'zaku2 gouf death_army daughtress jenice_kai leo aries union_flag genoace graze dilanza demi_trainer gundnode kapool kapool_corin borjarnon walking_dumpling cannon_illefuto zssan bandit grimoire recten catsith space_jahannam zaku_warrior',
}
POWER = {i: k for k, v in TIER.items() for i in v.split()}
CLOSE = {'epyon', 'deathscythe', 'deathscythe_hell', 'barbatos', 'barbatos_lupus', 'barbatos_lupus_rex', 'exia', 'avalanche_exia', 'exia_repair2', 'god_gundam', 'master_gundam', 'shining_gundam', 'age1_titus', 'bael', 'gouf', 'sandrock', 'sandrock_custom', 'astray_red', 'schwarzette', 'helmwige_reincar', 'gusion'}      # 격투 특화: 근접 +20%
FORM = dict(master_gundam_normal=(.9, 1.2), nadleeh=(1., .85), seraphim=(1., .85), oo_raiser_split=(.9, .9), raphael_split=(1., .85))      # 모습이 바뀐 형태: 원래 기체에 곱하는 (대미지, 체력). 적지 않은 형태는 강화형 (1.25, 1.15)
def power(u):
    if u.get('form_of'): return round(power(dict(u, id=u['form_of'], form_of=None))*FORM.get(u['id'], (1.25,))[0], 3)
    return POWER.get(u['id']) or (1. if not u['id'][:3] in ('vg_', 'ae_', 'kr_', 'th_') else round(.55+.027*u['h'], 2))      # 오리지널은 덩치로: 15m 0.96, 27m 1.28
def damage(u, kind):      # u: 메타(id, h), kind: 무장 종류
    return max(1, round(BASE[kind]*power(u)*(1.2 if (u.get('form_of') or u['id']) in CLOSE and kind in ('melee', 'fist', 'whip') else 1)))
NU = dict(saber='melee', rifle='beam', bazooka='bz', funnel='funnel', vulcan='vulcan'); SZ = dict(rifle='beam3', bazooka='mega', vulcan='missile')      # 손으로 만든 2기의 무장 종류
def hp(u):      # 기체 체력: 위력과 덩치. 근접 기체는 조금 더 튼튼하다
    if u.get('form_of'): return int(round(hp(dict(u, id=u['form_of'], form_of=None))*FORM.get(u['id'], (0, 1.15))[1], -1))
    return int(round(1000*power(u)*(3. if u.get('ship') else min(1.25 if u['h'] < 31 else 2.4, max(.8, u['h']/18)))*(1.1 if u['id'] in CLOSE else 1), -1))
