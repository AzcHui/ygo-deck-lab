#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 cards.json 同步到客户端 cards.cdb（2026-12-02 大更新后）的正式卡密口径。

做三件事：
1. 12 个旧 9 位占位号按 12-02 对照表转正式 8 位卡密，译名/效果/数值从 ygocdb API 覆盖
   （旧条目的 ot=9 与旧译名会一并修正）
2. 补入 cdb 有、json 完全没有的非衍生物新卡（RV02 方界/海晶少女/鬼计等）
3. 保留被 .ydk 引用的预览占位号（皮呐/不可见之手）、id=0 残片与「一卡一号」结构

幂等：重复运行不会新增重复条目。
用法：python sync_cards.py [--dry-run]
"""
import glob, json, os, shutil, sqlite3, sys, urllib.parse, urllib.request

sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
CARDS = os.path.join(HERE, 'cards.json')
CDB = os.path.join(HERE, 'cards.cdb')
BACKUP = os.path.join(HERE, 'cards.backup_before_sync.json')
API = 'https://ygocdb.com/api/v0/?search='

# 12-02 客户端大更新的占位号 → 正式 8 位号对照
OLD2NEW = {
    100272001: (65506471, '无穷方界器 生祖'),
    100272002: (92990170, '燎炎方界神 狱焰之阿尔底提亚'),
    100272003: (28395288, '溟渊方界神 深渊之伐格楼达'),
    100272004: (5383983,  '创世方界超神 天神之魂天·无穷'),
    100272005: (31878592, '方界领域'),
    100272006: (68272637, '方界觉'),
    100272007: (4661345,  '方界防阵'),
    101307035: (90917401, '终天狱神 Ω比托利姆'),
    101307045: (60344723, '无垢大牵绊 神艺学徒'),
    101307046: (96749437, '无垢大血盟 终刻龙机'),
    101307060: (56349876, '狱神封门-共灭之剑-'),
    101307061: (82833574, '神幻学都 无垢大艺术'),
}

_CACHE = {}
def fetch_name(name, want_id=None):
    """按卡名向 ygocdb 查完整元数据；want_id 指定时按 id 精确取。"""
    key = name
    if key not in _CACHE:
        url = API + urllib.parse.quote(name)
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=30) as r:
            _CACHE[key] = json.load(r).get('result', [])
    res = _CACHE[key]
    if want_id is not None:
        for c in res:
            if c.get('id') == want_id:
                return c
        return None   # 找不到目标 id 就不返回模糊命中，交给 cdb 兜底
    return res[0] if res else None

def slim(online):
    """只取 cards.json 用的字段，避免线上 html/weight 等噪声。"""
    keep = ('cid', 'id', 'cn_name', 'sc_name', 'md_name', 'nwbbs_n', 'cnocg_n',
            'md_en_n', 'md_jp_n', 'set_ext', 'wiki_en', 'jp_ruby', 'jp_name',
            'en_name', 'text', 'data')
    return {k: online[k] for k in keep if k in online}

def main():
    dry = '--dry-run' in sys.argv
    db = json.load(open(CARDS, encoding='utf-8'))
    by_id = {}
    for k, c in db.items():
        by_id[c['id']] = (k, c)

    # 客户端卡库（含 datas 全字段与 text.desc，供 API 兜底）
    con = sqlite3.connect(CDB)
    cdb = {r[0]: dict(name=r[1], desc=r[2], ot=r[3], setcode=r[4], type=r[5],
                      atk=r[6], def_=r[7], level=r[8], race=r[9], attribute=r[10])
           for r in con.execute(
               'SELECT d.id, t.name, t.desc, d.ot, d.setcode, d.type, '
               'd.atk, d.def, d.level, d.race, d.attribute '
               'FROM datas d JOIN texts t ON d.id=t.id')}
    con.close()

    # 保护：被 ydk 引用的 9 位预览占位号不能动
    used = set()
    for f in glob.glob(os.path.join(HERE, 'decks', '**', '*.ydk'), recursive=True):
        for line in open(f, encoding='utf-8'):
            s = line.strip()
            if s.isdigit():
                used.add(int(s))
    protected = {i for i in by_id if i >= 100000000 and i in used}

    changes = []
    # 1) 旧占位号转正
    for old, (new, nm) in OLD2NEW.items():
        if new in by_id:
            continue  # 已同步过
        if old not in by_id:
            continue
        k, entry = by_id[old]
        if old in protected:
            print(f'跳过（仍被 ydk 引用）: {old} {entry.get("cn_name")}')
            continue
        online = fetch_name(nm, want_id=new)
        if not online:
            print(f'!! API 未查到 {new} {nm}，跳过'); continue
        updated = dict(entry)
        for fld in ('id', 'cn_name', 'nwbbs_n', 'jp_ruby', 'jp_name', 'wiki_en', 'text', 'data'):
            if fld in online:
                updated[fld] = online[fld]
        db[k] = updated
        by_id[new] = (k, updated)
        del by_id[old]
        changes.append(('转正', old, new, updated.get('cn_name')))

    # 2) 补 cdb 独有、json 全无的非衍生物新卡
    jnames = {c.get('cn_name') for c in db.values() if c.get('cn_name')}
    next_cid = max(int(c.get('cid') or 0) for c in db.values()) + 1
    for cid, info in sorted(cdb.items()):
        nm = info['name']
        if cid in by_id or cid >= 100000000 or nm in jnames or '衍生物' in (nm or ''):
            continue
        online = fetch_name(nm, want_id=cid)
        src = 'API'
        if online:
            entry = slim(online)
        else:
            # API 按译名搜不到时用 cdb 兜底：数值/效果原样，types 按位精确推导
            RACE = {1:'战士',2:'魔法师',4:'天使',8:'恶魔',16:'不死',32:'机械',64:'水',
                    128:'炎',256:'岩石',512:'鸟兽',1024:'植物',2048:'昆虫',4096:'雷',
                    8192:'龙',16384:'兽',32768:'兽战士',65536:'恐龙',131072:'鱼',
                    262144:'海龙',524288:'爬虫类',1048576:'念动力',2097152:'幻神兽',
                    4194304:'创造神',8388608:'幻龙',16777216:'电子界',33554432:'幻想魔'}
            ATTR = {1:'地',2:'水',4:'炎',8:'风',16:'光',32:'暗',64:'神'}
            t = info['type']
            main = '怪兽' if t & 1 else '魔法' if t & 2 else '陷阱' if t & 4 else '未知'
            kinds = [k for bit, k in ((16,'通常'),(32,'效果'),(64,'融合'),(128,'仪式'),
                                      (256,'同调'),(512,'超量'),(1024,'灵摆'),
                                      (4096,'调整'),(8192,'连接')) if t & bit]
            head = '[%s|%s]' % (main, '|'.join(kinds)) if kinds else '[%s]' % main
            tstr = f'{head} {RACE.get(info["race"],"?")}/{ATTR.get(info["attribute"],"?")}\n[★{info["level"]}] {info["atk"]}/{info["def_"]}'
            entry = {
                'cid': next_cid, 'id': cid, 'cn_name': nm,
                'sc_name': nm, 'md_name': nm, 'cnocg_n': nm,
                'text': {'types': tstr, 'pdesc': '', 'desc': info['desc'] or ''},
                'data': {'ot': info['ot'], 'setcode': info['setcode'], 'type': t,
                         'atk': info['atk'], 'def': info['def_'], 'level': info['level'],
                         'race': info['race'], 'attribute': info['attribute']},
            }
            src = 'cdb兜底'
            print(f'API 未查到 {cid} {nm}，改用 cdb 数据兜底')
        entry['cid'] = next_cid
        for f in ('sc_name', 'md_name', 'cnocg_n'):
            entry.setdefault(f, nm)
        db[str(next_cid)] = entry
        by_id[cid] = (str(next_cid), entry)
        jnames.add(nm)
        next_cid += 1
        changes.append(('新增' if src == 'API' else '新增(cdb)', None, cid, nm))

    print(f'共 {len(changes)} 项变动，cards.json {len(db)} → ', end='')
    out = dict(sorted(db.items(), key=lambda kv: int(kv[0])))
    print(len(out), '条')
    for act, old, new, nm in changes:
        print(f'  {act}: {old or "—"} → {new} {nm}')

    if dry:
        print('[dry-run] 未写入文件')
        return
    if changes:
        if not os.path.exists(BACKUP):
            shutil.copy2(CARDS, BACKUP)
            print('备份:', os.path.basename(BACKUP))
        with open(CARDS, 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
        print('已写入 cards.json')
    else:
        print('无需更新')

if __name__ == '__main__':
    main()
