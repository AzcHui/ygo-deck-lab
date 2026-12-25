#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""开场推演器 —— 不只统计摸到什么，还推演这一手 T1 能做到什么。

用法：
  python sim_open.py <ydk>                 默认 100 次、先手 5 张
  python sim_open.py <ydk> -n 200 -k 6
  python sim_open.py <ydk> --brief

推演规则（按方界本家机制写死，换卡组要改 ROUTES）：
  方界融合怪的攻击力 = 墓地「方界胤 毗贾姆」数 × 倍率
  阿底提 800 / 伐萝陀 1000 / 圣魂 1500
  → 所以"先堆毗贾姆再融合"是这套牌成败的分水岭
"""
import json, os, sys, random, argparse
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
CARDS = os.path.join(HERE, 'cards.json')

# ---- 卡密 ----
DITIAN   = 100272001   # 无穷方界器 地天
TIANCHEN = 20137754    # 流星方界器 天尘
PIJIAM   = 15610297    # 方界胤 毗贾姆
NUOPO    = 30270176    # 暗黑方界神 深红之挪婆
YE       = 9659580     # 方界业（永续魔法）
JUE      = 100272006   # 方界觉（永续魔法）
LINGYU   = 100272005   # 方界领域（场地）
HESHEN   = 34325937    # 方界合神（陷阱）
FANGZHEN = 100272007   # 方界防阵（反击陷阱）
FA       = 1218214     # 方界法（永续魔法）
JIANGSHI = 2434862     # 方界降世（陷阱）
GANTAER  = 4998619     # 方界超兽 破坏之乾闼尔
JIALOU   = 78509901    # 方界兽 利刃之迦楼迪亚
YINTUOLUO= 3775068     # 方界超帝 死雷之印陀罗

TERRAFORM= 73628505   # 星球改造（拿场地=领域，等于第5种启动点）
KUSHI    = 74191942   # 苦涩的选择
MUGEN    = 55144522   # 强欲之壶
SHASHA   = 79571449   # 天使的施舍
DANZAI   = 74519184   # 手札断杀
NARIKIN  = 70368879   # 成金哥布林

# 抽卡/堆墓引擎的"净增手牌"与"净增墓地"
DRAWERS = {MUGEN: (2, 0), SHASHA: (1, 0), NARIKIN: (1, 0), DANZAI: (0, 2)}

FB_MAIN = {DITIAN, TIANCHEN, PIJIAM, NUOPO, GANTAER, JIALOU, YINTUOLUO}
# 能堆毗贾姆进墓的：方界业①(3只) / 天尘①(1) / 方界觉①(1) / 方界法①(1)
PILERS = {YE: 3, TIANCHEN: 1, JUE: 1, FA: 1}


def load_db():
    raw = json.load(open(CARDS, encoding='utf-8'))
    return {c['id']: c for c in raw.values()}


def load_deck(path):
    main, sec = [], None
    for line in open(path, encoding='utf-8'):
        s = line.strip()
        if s.startswith('#main'):  sec = 'main';  continue
        if s.startswith('#extra'): sec = 'extra'; continue
        if s.startswith('!side'):  sec = 'side';  continue
        if s.startswith('#') or not s: continue
        if sec == 'main': main.append(int(s))
    return main


def analyze(hand):
    """推演这一手 T1 的最好结果。
    返回 dict: start=启动方式, nf=场上/手卡方界怪兽数, pile=墓地毗贾姆, tops=终端列表
    """
    h = list(hand)
    c = Counter(h)
    has = lambda x: c.get(x, 0) > 0

    start = None
    # ---- 启动方式判定（优先级：地天 > 领域/星球改造 > 天尘 > 方界觉）----
    if has(DITIAN):
        start = '地天自特召'
    elif has(TERRAFORM) or has(LINGYU):
        start = '领域检索地天'
    elif has(TIANCHEN):
        start = '天尘通召堆墓'
    elif has(JUE):
        start = '方界觉堆墓'
    elif has(FANGZHEN) or has(HESHEN):
        start = '陷阱被动'

    # ---- 能否凑出融合素材（含检索链）----
    nfb = sum(n for k, n in c.items() if k in FB_MAIN)
    # 领域① 能拿 1 只 4 星以下方界怪兽；地天② 能拿领域再转 1 只
    if has(LINGYU) or has(DITIAN) or has(TERRAFORM):
        nfb += 1
    # 防阵① 从卡组特召最多 2 只（陷阱，T2 起才生效，T1 只算盖放）
    # 方界业③ / 方界法③ 也能从卡组·墓地回 1 只，但要走"业进墓"的路线，单独在 pile 里体现
    can_fetch_pijiam = has(LINGYU) or has(DITIAN) or has(FANGZHEN)

    # ---- 堆毗贾姆（决定打点，卡组只有 3 张是硬上限）----
    # 地天② 能从卡组检索 2 张方界魔陷 → 只要地天能上场，就必有方界业
    # 领域线：领域①拿地天 → 地天②检索方界业，同样成立
    if has(KUSHI):
        pile = 3                 # 苦涩的选择：选5张，4张进墓 → 3只毗贾姆进墓
    elif has(YE) or has(DITIAN) or has(LINGYU) or has(TERRAFORM):
        pile = 3
    else:
        n = sum([has(TIANCHEN), has(JUE), has(FA)])
        pile = min(n, 3)
    # 卡组只有 3 张毗贾姆：堆进墓的 + 留 1 只做融合素材，总数不能超过 3
    pile = min(pile, 2)          # 最多堆 2 只，剩 1 只留给融合素材
    if can_fetch_pijiam or has(PIJIAM):
        pile += 1                # 素材那只也会进墓
    pile = min(pile, 3)

    tops = []
    if start in ('地天自特召', '领域检索地天', '天尘通召堆墓', '方界觉堆墓'):
        if nfb >= 2:
            tops.append(('阿底提', pile * 800))
        if nfb >= 3:
            tops.append(('伐萝陀', pile * 1000))
        if nfb >= 4:
            tops.append(('圣魂', pile * 1500))
    return dict(start=start, nfb=nfb, pile=pile, tops=tops)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ydk')
    ap.add_argument('-n', '--times', type=int, default=100)
    ap.add_argument('-k', '--hand', type=int, default=5, choices=[5, 6])
    ap.add_argument('--seed', type=int, default=None)
    ap.add_argument('--brief', action='store_true')
    ap.add_argument('--draw', action='store_true', help='模拟抽卡引擎（强欲/施舍/成金）的二次摸牌')
    a = ap.parse_args()
    if a.seed is not None:
        random.seed(a.seed)

    db = load_db(); deck = load_deck(a.ydk)
    nm = lambda cid: db.get(cid, {}).get('cn_name', str(cid))

    print('=' * 78)
    print('开场推演：%s  主卡%d  %s%d张 × %d次%s'
          % (os.path.basename(a.ydk), len(deck), '先手' if a.hand == 5 else '后手',
             a.hand, a.times, '' if a.seed is None else '  seed=%d' % a.seed))
    print('=' * 78)

    startc, pilec, topc, atkc = Counter(), Counter(), Counter(), Counter()
    rows = []
    nofield = 0
    for i in range(a.times):
        draw = random.sample(deck, a.hand)
        if a.draw:
            pool = list(deck)
            for c in draw:
                if c in pool: pool.remove(c)
            ex = min(sum(DRAWERS.get(c, (0, 0))[0] for c in draw), len(pool))
            if ex: draw = draw + random.sample(pool, ex)
        r = analyze(draw)
        startc[r['start'] or '无启动'] += 1
        pilec[min(r['pile'], 3)] += 1
        if r['nfb'] == 0: nofield += 1
        best = r['tops'][-1] if r['tops'] else None
        topc[best[0] if best else '无融合怪'] += 1
        if best:
            b = best[1]
            atkc['0' if b == 0 else '1-1500' if b <= 1500 else '1600-3000' if b <= 3000 else '3001+'] += 1
        rows.append((draw, r))

    if not a.brief:
        print()
        for i, (draw, r) in enumerate(rows, 1):
            names = ' | '.join(nm(c) for c in draw)
            top = ('%s ATK%d' % (r['tops'][-1][0], r['tops'][-1][1])) if r['tops'] else '—'
            print('#%03d [%-8s] 毗贾姆%d 方界怪%d → %-14s | %s'
                  % (i, r['start'] or '无启动', r['pile'], r['nfb'], top, names))

    print()
    print('-' * 78)
    print('① 启动方式')
    for k, v in startc.most_common():
        print('   %-12s %3d 次 %5.1f%% %s' % (k, v, v / a.times * 100, '#' * int(v / a.times * 40)))
    print()
    print('② 墓地毗贾姆数（= 融合怪打点的唯一来源）')
    for k in sorted(pilec):
        v = pilec[k]
        print('   %d 只        %3d 次 %5.1f%% %s' % (k, v, v / a.times * 100, '#' * int(v / a.times * 40)))
    print()
    print('③ 最好终端')
    for k, v in topc.most_common():
        print('   %-10s %3d 次 %5.1f%%' % (k, v, v / a.times * 100))
    print()
    print('④ 该终端攻击力分布')
    for k in ['0', '1-1500', '1600-3000', '3001+']:
        v = atkc[k]
        if k in atkc:
            print('   %-10s %3d 次 %5.1f%% %s' % (k, v, v / a.times * 100, '#' * int(v / a.times * 40)))
    print()
    print('⑤ 起手无任何方界怪兽：%d 次 %.1f%%' % (nofield, nofield / a.times * 100))
    print('-' * 78)


if __name__ == '__main__':
    main()
