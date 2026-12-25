"""YGO 卡库检索工具 —— 降低组卡遗漏率

用法：
  python ygo_tool.py name <关键词>              按卡名搜
  python ygo_tool.py text <关键词>              按效果全文搜
  python ygo_tool.py race <种族> [属性] [星级]   按种族/属性/星级列全量
  python ygo_tool.py card <密码>                看单卡完整效果
  python ygo_tool.py audit <ydk文件>            审核卡组：找漏卡 + 空文本 + 检索范围缺口
  python ygo_tool.py gaps <ydk文件>             只看"卡组内检索卡的范围里有谁没放"
  python ygo_tool.py regex <正则> [数量]         按效果文本正则搜（按"状态条件"找卡用）
  python ygo_tool.py trapfast                    列出所有"能让陷阱当回合发动"的卡"
  python ygo_tool.py check [--lim] <ydk...>       校验 ydk 张数/卡密/三区同名≤3；--lim 才按官方禁限表
  python ygo_tool.py combo <卡名> [数量]          按"机制配合"找卡（送墓/除外/解放/检索联动）
"""
import json, re, sys, os
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
CARDS = os.path.join(HERE, 'cards.json')

RACE = {1:'战士',2:'魔法师',4:'天使',8:'恶魔',16:'不死',32:'机械',64:'水',128:'炎',
        256:'岩石',512:'鸟兽',1024:'植物',2048:'昆虫',4096:'雷',8192:'龙',16384:'兽',
        32768:'兽战士',65536:'恐龙',131072:'鱼',262144:'海龙',524288:'爬虫类',
        1048576:'念动力',2097152:'幻神兽',4194304:'创造神',8388608:'幻龙',
        16777216:'电子界',33554432:'幻想魔'}
ATTR = {1:'地',2:'水',4:'炎',8:'风',16:'光',32:'暗',64:'神'}
EX_KW = ('融合','同调','超量','连接')

_db = None
def db():
    global _db
    if _db is None:
        raw = json.load(open(CARDS, encoding='utf-8'))
        _db = {c['id']: c for c in raw.values()}
    return _db

def desc(c):
    t = c.get('text') or {}
    return ((t.get('desc') or '') + ' ' + (t.get('pdesc') or '')).replace('\r', '')

def types(c):
    return ((c.get('text') or {}).get('types') or '').replace('\n', ' ')

def race(c):
    return RACE.get((c.get('data') or {}).get('race'), '?')

def attr(c):
    return ATTR.get((c.get('data') or {}).get('attribute'), '?')

def level(c):
    d = c.get('data') or {}
    return d.get('level') or d.get('rank') or d.get('link') or 0

def star(c):
    t = types(c)
    m = re.search(r'\[(?:★|☆)(\d+)\]', t)
    return int(m.group(1)) if m else 0

def head(c):
    return f"{c['id']:08d} {c['cn_name']}  [{types(c)}] {attr(c)}/{race(c)} ATK{c.get('data',{}).get('atk')}"

def show(c, full=True):
    print(head(c))
    if full:
        print('   ' + ' '.join(desc(c).split()))

def is_extra(c):
    return any(k in types(c) for k in EX_KW)

# ---------- 命令 ----------
def cmd_name(kw):
    r = [c for c in db().values() if kw in (c.get('cn_name') or '')]
    print(f'# 卡名含「{kw}」：{len(r)} 张')
    for c in sorted(r, key=lambda x: x['id']):
        show(c)

def cmd_text(kw):
    r = [c for c in db().values() if kw in desc(c)]
    print(f'# 效果含「{kw}」：{len(r)} 张')
    for c in sorted(r, key=lambda x: x['id']):
        show(c)

def cmd_race(rn, an=None, lv=None):
    r = [c for c in db().values() if race(c) == rn]
    if an: r = [c for c in r if attr(c) == an]
    if lv: r = [c for c in r if star(c) == int(lv)]
    print(f'# {rn}族{"·"+an if an else ""}{("·"+str(lv)+"星") if lv else ""}：{len(r)} 张')
    for c in sorted(r, key=lambda x: (star(x), x['id'])):
        show(c)

def cmd_card(pid):
    c = db().get(int(pid))
    if not c:
        print('卡密不存在'); return
    show(c)

def read_ydk(path):
    zones = {'main': [], 'extra': [], 'side': []}
    zone = None
    for line in open(path, encoding='utf-8'):
        s = line.strip()
        if s.startswith('#main'): zone = 'main'; continue
        if s.startswith('#extra'): zone = 'extra'; continue
        if s.startswith('!side'): zone = 'side'; continue
        if s.isdigit() and zone: zones[zone].append(int(s))
    return zones

# 检索型效果的规则表：(卡名, 正则, 能拿什么, 过滤器)
SEARCH_RULES = [
    ('塞兰①',      r'这张卡召唤的场合',           '3星以下恐龙族', lambda c: race(c)=='恐龙' and 0<star(c)<=3 and not is_extra(c)),
    ('小角龙①',    r'这张卡被效果破坏送去墓地的场合', '4星以下恐龙族', lambda c: race(c)=='恐龙' and 0<star(c)<=4 and not is_extra(c)),
    ('小翼龙①',    r'这张卡被效果破坏送去墓地的场合', '4星以上恐龙族', lambda c: race(c)=='恐龙' and star(c)>=4 and not is_extra(c)),
    ('地面异临点①', r'从卡组把1只恐龙族调整或者恐龙族通常怪兽', '恐龙族调整 / 恐龙族通常怪兽',
        lambda c: race(c)=='恐龙' and not is_extra(c) and (('调整' in types(c)) or ('通常' in types(c)))),
    ('化石调查',   r'从卡组把1只6星以下的恐龙族怪兽', '6星以下恐龙族', lambda c: race(c)=='恐龙' and 0<star(c)<=6 and not is_extra(c)),
    ('粗人预料',   r'从卡组把1只4星以下的通常怪兽',   '4星以下通常怪兽', lambda c: '通常' in types(c) and 0<star(c)<=4 and not is_extra(c)),
    ('救援兔',     r'从卡组把2只4星以下的同名通常怪兽', '4星以下同名通常怪兽', lambda c: '通常' in types(c) and 0<star(c)<=4 and not is_extra(c)),
    ('食魂窃蛋龙①', r'从卡组选1只恐龙族怪兽',        '任意恐龙族', lambda c: race(c)=='恐龙' and not is_extra(c)),
    ('雨幕龙①',    r'从卡组把1只5星以外的龙族·暗属性怪兽送去墓地', '5星以外龙族暗属性', lambda c: race(c)=='龙' and attr(c)=='暗' and star(c)!=5),
    ('快装龙①',    r'从卡组把1只龙族·暗属性·7星怪兽', '龙族暗属性7星', lambda c: race(c)=='龙' and attr(c)=='暗' and star(c)==7),
    ('龙之灵庙',   r'从卡组把1只龙族怪兽送去墓地',    '任意龙族', lambda c: race(c)=='龙' and not is_extra(c)),
]

def audit(path):
    zones = read_ydk(path)
    deck = zones['main'] + zones['extra'] + zones['side']
    in_deck = set(deck)
    main_ids = zones['main']
    print('=' * 70)
    print(f'卡组审核：{os.path.basename(path)}')
    print(f'  主 {len(zones["main"])} / 额外 {len(zones["extra"])} / 副 {len(zones["side"])}')
    if len(zones['extra']) != 15:
        print(f'  ⚠ 额外卡组 {len(zones["extra"])} 张（应为 15）')
    d = db()
    misses = [i for i in deck if i not in d]
    if misses: print(f'  ⚠ 卡密在库中不存在：{misses}')

    # 卡组构成
    main_cards = [d[i] for i in main_ids if i in d]
    rc = Counter(race(c) for c in main_cards)
    print(f'  种族分布：{dict(rc)}')
    print(f'  属性分布：{dict(Counter(attr(c) for c in main_cards))}')
    print(f'  星级分布：{dict(sorted(Counter(star(c) for c in main_cards if star(c)).items()))}')
    main_races = [max((r for r in rc if r != '?'), key=lambda r: rc[r])] if len([r for r in rc if r != '?']) else []

    # ---- A. 空文本检测：卡组内提到的卡名/系列，卡组里 0 张 ----
    print('\n' + '-' * 70)
    print('A. 空文本检查（卡组里的效果提到某个卡名，但卡组里没有这张卡）')
    deck_names = {(d[i].get('cn_name') or '') for i in deck if i in d}
    all_names = [(c.get('cn_name') or '') for c in d.values()]
    all_names = [n for n in all_names if len(n) >= 2]
    hit = []
    for c in main_cards:
        t = desc(c)
        for nm in all_names:
            if nm == (c.get('cn_name') or '') or len(nm) < 2: continue
            if f'「{nm}」' in t or f'“{nm}”' in t:
                if nm not in deck_names:
                    hit.append(((c.get('cn_name') or ''), nm))
    seen = set()
    for src, tgt in hit:
        if (src, tgt) in seen: continue
        seen.add((src, tgt))
        n_in_lib = sum(1 for x in d.values() if (x.get('cn_name') or '') == tgt)
        print(f'  · {src} 的效果提到「{tgt}」，本卡组 0 张（卡库有 {n_in_lib} 张）')
    if not hit: print('  （无）')

    # ---- B. 检索范围缺口 ----
    print('\n' + '-' * 70)
    print('B. 检索范围缺口（卡组里某张检索卡能拿到的卡，哪些没放进来）')
    for label, pat, scope, filt in SEARCH_RULES:
        if not any(pat in desc(c) for c in main_cards): continue
        pool = [c for c in d.values() if filt(c)]
        outside = [c for c in pool if c['id'] not in in_deck]
        if not pool: continue
        if main_races:
            pool = [c for c in pool if race(c) in main_races]
            outside = [c for c in pool if c['id'] not in in_deck]
        print(f'\n  【{label}】可检索范围：{scope}  —— 卡组语境下 {len(pool)} 张，已用 {len(pool)-len(outside)} 张')
        if outside:
            for c in sorted(outside, key=lambda x: -(x.get('data',{}).get('atk') or 0))[:14]:
                mark = '  ' if not is_extra(c) else 'EX'
                print(f'    {mark} {c["id"]:08d} {c["cn_name"]}  {types(c)}  ATK{c.get("data",{}).get("atk")}')

    # ---- C. 未收录但同种族+关键机制 ----
    print('\n' + '-' * 70)
    print('C. 同种族但未收录：效果含「特殊召唤/从卡组/破坏」的候选（按打点排序）')
    cand = []
    for c in d.values():
        if c['id'] in in_deck or is_extra(c): continue
        if race(c) not in main_races: continue
        t = desc(c)
        score = 0
        if '特殊召唤' in t: score += 3
        if '从卡组' in t: score += 2
        if '破坏' in t: score += 1
        if '加入手卡' in t or '加入手牌' in t: score += 2
        if score >= 3:
            cand.append((score, c.get('data',{}).get('atk') or 0, c))
    for score, atk, c in sorted(cand, key=lambda x: (-x[0], -x[1]))[:20]:
        print(f'    分{score} {c["id"]:08d} {c["cn_name"]}  {types(c)}  ATK{atk}')
        print(f'        {" ".join(desc(c).split())[:150]}')

def gaps(path):
    zones = read_ydk(path)
    deck = zones['main'] + zones['extra'] + zones['side']
    in_deck = set(deck)
    d = db()
    main_cards = [d[i] for i in zones['main'] if i in d]
    for label, pat, scope, filt in SEARCH_RULES:
        if not any(pat in desc(c) for c in main_cards): continue
        pool = [c for c in d.values() if filt(c)]
        outside = [c for c in pool if c['id'] not in in_deck]
        print(f'\n【{label}】{scope}  全库{len(pool)} 已用{len(pool)-len(outside)} 缺{len(outside)}')
        for c in sorted(outside, key=lambda x: -(x.get('data',{}).get('atk') or 0))[:20]:
            print(f'   {c["id"]:08d} {c["cn_name"]}  {types(c)}  ATK{c.get("data",{}).get("atk")}')

def cmd_regex(pat, limit=30):
    import re as _re
    try:
        rx = _re.compile(pat)
    except Exception as e:
        print('正则错误:', e); return
    r = [c for c in db().values() if rx.search(desc(c))]
    print(f'# 效果匹配 /{pat}/：{len(r)} 张')
    for c in sorted(r, key=lambda x: x['id'])[:int(limit)]:
        print(f"  {c['id']:08d} {c['cn_name']}  [{types(c)}]")
        print('     ' + ' '.join(desc(c).split())[:180])

def cmd_trapfast():
    import re as _re
    keys = [r'盖放的回合(也)?能(够)?发动', r'在盖放的回合发动', r'陷阱卡在盖放的回合']
    r = []
    for c in db().values():
        t = desc(c)
        if any(_re.search(k, t) for k in keys):
            r.append(c)
    print(f'# 能让陷阱"盖放回合就发动"的卡：{len(r)} 张')
    for c in sorted(r, key=lambda x: x['id']):
        print(f"  {c['id']:08d} {c['cn_name']}  [{types(c)}]")
        print('     ' + ' '.join(desc(c).split())[:160])


def cmd_find(kw, limit=300):
    """全维度检索：卡名 / 效果文本 / 类型，去重合并。
    解决"名字与字段有差距、但效果相关"的漏卡问题。"""
    db = db() if False else globals()['db']()
    hits = {}
    for c in db.values():
        nm = (c.get('cn_name') or '')
        ds = desc(c)
        ty = (c.get('text') or {}).get('types') or ''
        why = []
        if kw in nm: why.append('卡名')
        if kw in ds: why.append('效果')
        if kw in ty: why.append('类型')
        if why: hits[c['id']] = (c, why)
    print(f'# 「{kw}」全维度检索：{len(hits)} 张')
    for cid, (c, why) in sorted(hits.items(), key=lambda x: x[1][0]['cn_name']):
        d = c.get('data') or {}
        lv = d.get('level'); atk = d.get('atk')
        print(f"  {cid:>9} {c['cn_name']}  L{lv} {atk}  [{'/'.join(why)}]")
        print(f"      {desc(c)[:110]}")


def cmd_legal(path):
    """检查卡组里客户端不认的卡：ot 值异常（如 9 = OCG+非法位）或库中缺失。"""
    D = db()
    bad = []
    missing = []
    for line in open(path, encoding='utf-8'):
        t = line.strip()
        if not t or not t.isdigit():
            continue
        cid = int(t)
        c = D.get(cid)
        if not c:
            missing.append(cid); continue
        o = (c.get('data') or {}).get('ot')
        if o == 9:
            bad.append((cid, c.get('cn_name'), o))
    print(f'# {path}')
    if bad:
        print(f'  ot=9（客户端不识别，必须替换）：{len(set(b[0] for b in bad))} 种')
        seen = set()
        for cid, nm, o in bad:
            if cid in seen: continue
            seen.add(cid)
            print(f'    {cid} {nm}')
    else:
        print('  ot=9：无')
    if missing:
        print(f'  库中缺失：{len(set(missing))} 种')
        for cid in sorted(set(missing)):
            print(f'    {cid}')
    if not bad and not missing:
        print('  OK —— 所有卡都可被客户端识别')


def cmd_cdb(path, db_file='cards.cdb'):
    """把卡组逐张对照客户端卡库 cards.cdb，列出库中没有的卡（客户端会加载失败）。"""
    import sqlite3, os
    if not os.path.exists(db_file):
        print(f'找不到 {db_file}'); return
    con = sqlite3.connect(db_file); cur = con.cursor()
    have = {r[0]: r[1] for r in cur.execute('SELECT d.id, t.name FROM datas d JOIN texts t ON d.id=t.id')}
    D = db()
    miss, ok = [], 0
    seen = set()
    for line in open(path, encoding='utf-8'):
        t = line.strip()
        if not t.isdigit():
            continue
        cid = int(t)
        if cid in seen:
            continue
        seen.add(cid)
        if cid in have:
            ok += 1
        elif cid >= 100000000:
            ok += 1          # 9 位号 = 扩展库(ypk)里的卡，不在 cards.cdb 里属正常
        else:
            miss.append(cid)
    print(f'# {path}  ←  {db_file}（{len(have)} 张）')
    print(f'  命中 {ok} 种，缺失 {len(miss)} 种')
    for cid in sorted(miss):
        nm = (D.get(cid) or {}).get('cn_name') or '（本地库也没有）'
        print(f'    缺 {cid} {nm}')
    if not miss:
        print('  OK —— 全部可被客户端加载')

_cdb_ids = None
def known_ids():
    """cards.json 或客户端 cards.cdb 至少一处存在的卡密（9 位扩展号另按 cmd_cdb 口径放行）。"""
    global _cdb_ids
    if _cdb_ids is None:
        import sqlite3
        p = os.path.join(HERE, 'cards.cdb')
        if os.path.exists(p):
            con = sqlite3.connect(p)
            _cdb_ids = {r[0] for r in con.execute('SELECT id FROM datas')}
            con.close()
        else:
            _cdb_ids = set()
    return set(db().keys()) | _cdb_ids

def cmd_check(*args):
    """默认只校验规则硬约束（主 40~60 / 额外≤15 / 副≤15 / 三区同名≤3 / 卡密存在）；
    传 --lim 时额外按 OCG 2026.10.01 官方禁限表校验。"""
    lim = '--lim' in args
    paths = [x for x in args if x != '--lim']
    if not paths:
        print('用法: python ygo_tool.py check [--lim] <ydk...>')
        return
    # OCG 2026.10.01 适用（禁止=0 / 制限=1 / 準制限=2 / 未列出=3）
    LIM={32909498:0, 91800273:0, 63504681:0, 23516703:0, 61740673:0,
         24224830:0, 21044178:0, 90590303:0, 5851097:0,
         68304193:1, 4928565:1, 23434538:1, 81439173:1, 18144506:1, 65681983:1,
         41420027:1, 83326048:1, 82732705:1, 32807846:1, 73628505:1, 83764718:1,
         94145021:1, 84211599:1, 847915:3,
         14558127:2, 84749824:2}
    kn = known_ids()
    for path in paths:
        lines=open(path, encoding='utf-8').read().split('\n')
        zone=None; z={'main':[],'extra':[],'side':[]}
        for L in lines:
            L=L.strip()
            if L.startswith('#main'): zone='main'; continue
            if L.startswith('#extra'): zone='extra'; continue
            if L.startswith('!side'): zone='side'; continue
            if L.isdigit() and zone: z[zone].append(int(L))
        prob=[]
        if not (40<=len(z['main'])<=60): prob.append(f'主 {len(z["main"])} 张（应 40~60）')
        if len(z['extra'])>15: prob.append(f'额外 {len(z["extra"])} 张（上限 15）')
        if len(z['side'])>15: prob.append(f'副 {len(z["side"])} 张（上限 15）')
        miss=[i for i in z['main']+z['extra']+z['side'] if i not in kn and i < 100000000]
        if miss: prob.append(f'卡密不存在 {miss}')
        tot=Counter(z['main']+z['extra']+z['side'])
        for cid,n in tot.items():
            cap=LIM.get(cid,3) if lim else 3
            if n>cap:
                nm=db().get(cid,{}).get('cn_name',cid)
                prob.append(f'{nm} 三区 {n} 张（{("禁限" if lim else "同名")}上限 {cap}）')
        tag='OK' if not prob else '；'.join(prob)
        print(f'{os.path.basename(path):　<26} 主 {len(z["main"]):3d} / 额外 {len(z["extra"]):2d} / 副 {len(z["side"]):2d}  → {tag}')


# ---------------- 机制标签（配合检索用） ----------------
TAGS = {
 # 输入 / 代价 / 条件
 'IN_discard'   : r'丢弃.{0,6}手卡|把.{0,4}手卡.{0,10}丢弃|舍弃.{0,4}张手牌',
 'IN_tribute'   : r'解放',
 'IN_lp'        : r'支付.{0,8}基本分',
 'IN_target'    : r'以.{0,8}为对象才能发动',
 # 产出
 'OUT_search'   : r'(从卡组把.{0,40}?(加入手卡|加入手牌))|(把.{0,60}?从卡组(加入手卡|加入手牌))',
 'OUT_ss_deck'  : r'从卡组.{0,24}?特殊召唤',
 'OUT_ss_grave' : r'(从自己墓地|从墓地|墓地的).{0,24}?特殊召唤',
 'OUT_send_deck': r'(从卡组.{0,20}?送去墓地)|(把.{0,40}?从卡组送去墓地)',
 'OUT_send_hand': r'(从手卡|把.{0,6}手卡).{0,20}?送去墓地',
 'OUT_banish'   : r'除外',
 'OUT_destroy'  : r'破坏',
 'OUT_draw'     : r'抽.{0,4}张',
 'OUT_negate'   : r'无效',
 'OUT_fusion'   : r'融合召唤',
 'OUT_recover'  : r'(除外状态|除外的).{0,24}?(加入手卡|特殊召唤)',
 # 触发
 'TR_dead'      : r'被送去墓地的?场合|被送去墓地时|送去墓地的场合|这张卡被送去墓地',
 'TR_destroyed' : r'被破坏的?场合|被破坏时',
 'TR_banished'  : r'被除外的?场合|被除外时',
 'TR_gy_banish' : r'把墓地的这张卡除外|这张卡从墓地除外|把.{0,34}这张卡.{0,12}除外',
 'TR_tributed'  : r'被解放的?场合|解放的场合',
 'TR_discarded' : r'被丢弃的?场合|丢弃去墓地的场合',
 'TR_ss'        : r'特殊召唤成功的?场合',
}
TAG_CN = {
 'IN_discard':'弃手卡','IN_tribute':'解放','IN_lp':'付LP','IN_target':'取对象',
 'OUT_search':'卡组检索','OUT_ss_deck':'卡组特召','OUT_ss_grave':'墓地特召',
 'OUT_send_deck':'卡组送墓','OUT_send_hand':'手卡送墓','OUT_banish':'除外',
 'OUT_destroy':'破坏','OUT_draw':'抽卡','OUT_negate':'无效','OUT_fusion':'融合召唤',
 'OUT_recover':'除外回收','TR_dead':'被送墓触发','TR_destroyed':'被破坏触发',
 'TR_banished':'被除外触发','TR_gy_banish':'从墓地除外','TR_tributed':'被解放触发','TR_discarded':'被丢弃触发','TR_ss':'特召成功触发',
}
def tags(c):
    t = desc(c)
    return {k for k, rx in TAGS.items() if re.search(rx, t)}

def cmd_combo(name, limit=12):
    hits=[c for c in db().values() if name in (c.get('cn_name') or '')]
    if not hits:
        print('没找到卡名含「%s」的卡'%name); return
    for target in hits[:3]:
        tg = tags(target)
        print('='*70)
        print(f"{target['cn_name']}  ({target['id']})  [{types(target).split('|')[0].strip('[]')}]")
        print('  机制标签：', '、'.join(TAG_CN[k] for k in sorted(tg)) or '（无）')
        # 需要进墓 / 被除外 / 被丢弃 → 找"送它进去"的卡
        need=[]
        if 'TR_dead' in tg or 'TR_gy_banish' in tg:
            need.append(('OUT_send_deck','卡组送墓'))
            need.append(('OUT_send_hand','手卡送墓'))
        if 'TR_discarded' in tg: need.append(('IN_discard','弃手卡'))
        if 'TR_banished' in tg: need.append(('OUT_banish','除外'))
        if 'TR_tributed' in tg: need.append(('IN_tribute','解放'))
        if need:
            print('  ── 能"把它送进墓地/除外/解放"的卡（两段式配合的起手）──')
            seen=set()
            for key,label in need:
                got=[]
                for c in db().values():
                    if c['id']==target['id'] or c['id'] in seen: continue
                    if key in tags(c): got.append(c)
                def fit(c):
                    t = desc(c)
                    sc = 0
                    sc -= len(re.findall(r'「[^」]+」', t)) * 3      # 字段越多越专用
                    if '送去墓地' in t or '除外' in t: sc += 4
                    if '才能发动' in t: sc -= 1                    # 有前置代价
                    if not is_extra(c): sc += 2
                    if re.search(r'从卡组把1只怪兽|从卡组把1只.{0,6}怪兽', t): sc += 3
                    if '不能' in t or '直到回合结束时' in t: sc -= 2   # 有副作用
                    return (-sc, len(t))                                # 同分时越短越纯粹越前
                got.sort(key=lambda x: (fit(x), x['id']))
                for c in got[:limit]:
                    seen.add(c['id'])
                    print(f"    [{label}] {c['cn_name']}  ({c['id']})")
        # 产出能被谁用
        outs=[k for k in tg if k.startswith('OUT_')]
        if outs:
            print('  ── 它的产出 ──')
            print('    ', '、'.join(TAG_CN[k] for k in sorted(outs)))

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__); sys.exit()
    cmd = sys.argv[1]
    a = sys.argv[2:]
    if cmd == 'name':   cmd_name(a[0])
    elif cmd == 'text': cmd_text(a[0])
    elif cmd == 'race': cmd_race(a[0], a[1] if len(a) > 1 else None, a[2] if len(a) > 2 else None)
    elif cmd == 'card': cmd_card(a[0])
    elif cmd == 'audit': audit(a[0])
    elif cmd == 'gaps': gaps(a[0])
    elif cmd == 'regex': cmd_regex(a[0], a[1] if len(a) > 1 else 30)
    elif cmd == 'trapfast': cmd_trapfast()
    elif cmd == 'find': cmd_find(*a)
    elif cmd == 'cdb': cmd_cdb(*a)
    elif cmd == 'legal': cmd_legal(*a)
    elif cmd == 'check': cmd_check(*a)
    elif cmd == 'combo': cmd_combo(a[0], int(a[1]) if len(a)>1 else 12)
    else: print(__doc__)
