#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""摸卡模拟器 —— 只统计起手，不复盘对局。

用法：
  python sim.py <ydk>                      默认 100 次、先手 5 张
  python sim.py <ydk> -n 200 -h 6          200 次、后手 6 张
  python sim.py <ydk> -n 100 -h 5 --show 100   显示每一次摸到的卡
  python sim.py <ydk> -n 100 --seed 42     固定随机种子（可复现）
  python sim.py <ydk> --brief             只输出统计，不列每手

卡手判定基于「角色表」。换卡组时改 ROLES 即可。
"""
import json, os, sys, random, argparse
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
CARDS = os.path.join(HERE, 'cards.json')

# ---------------- 角色表（按卡组语义定制） ----------------
# 方界_v8 用。换卡组时改这里。
ROLES = {
    # 单卡就能动起来：地天自特召+②检索、天尘通召堆墓+业③检索、领域①检索、方界觉①堆墓
    '启动': [100272001, 20137754, 100272005, 100272006],
    # 直接把素材/挪婆调出来
    '素材引擎': [6498706, 17194258, 31464658],
    # 融合手段（能把手卡·场上的方界怪兽变成融合怪）
    '融合手段': [100272001, 100272006, 24094653, 34325937],
    # 阻抗/手坑
    '阻抗': [14558127, 23434538, 10045474, 24299458, 65681983],
    # 慢速陷阱（T1 用不了）
    '陷阱': [100272007, 34325937],
    # 需要配合才成立的牌（单独上手偏弱）
    '需配合': [15610297, 9659580, 35261759],
}
# 每类里"同名1回合1次"，起手≥2张即产生当回合废牌
ONCE_PER_TURN = set([100272001, 20137754, 100272005, 100272006, 9659580,
                     6498706, 17194258, 31464658, 24094653, 34325937,
                     35261759, 10045474, 14558127, 24299458])


def load_db():
    raw = json.load(open(CARDS, encoding='utf-8'))
    return {c['id']: c for c in raw.values()}


def load_deck(path):
    main, sec = [], None
    for line in open(path, encoding='utf-8'):
        s = line.strip()
        if s.startswith('#main'):   sec = 'main';  continue
        if s.startswith('#extra'):  sec = 'extra'; continue
        if s.startswith('!side'):   sec = 'side';  continue
        if s.startswith('#') or not s: continue
        if sec == 'main':
            main.append(int(s))
    return main


def tags_of(cid):
    return [k for k, v in ROLES.items() if cid in v]


def judge(hand):
    """返回 (状态, 说明列表)

    状态口径（按"这一手能不能主动做事情"分层）：
      展开   有启动点 → 能做出阿底提或更高级
      只能站  无启动点、但有引擎/毗贾姆，能勉强站 1 只
      只能抗  无启动点、无引擎，只有手坑/陷阱
      空过   什么都没有
    """
    cids = [c for c, _ in hand]
    notes = []

    has_start = any(c in ROLES['启动'] for c in cids)
    has_engine = any(c in ROLES['素材引擎'] for c in cids)
    has_fuse = any(c in ROLES['融合手段'] for c in cids)
    has_neg = any(c in ROLES['阻抗'] for c in cids)
    has_pijiam = 15610297 in cids          # 毗贾姆可通召，能站场
    trap_n = sum(1 for c in cids if c in ROLES['陷阱'])

    # 同名冗余：1回合1次的卡起手≥2张 → 至少1张当回合是废牌
    cnt = Counter(cids)
    dup = [c for c, n in cnt.items() if n >= 2 and c in ONCE_PER_TURN]

    if has_start:
        state = '展开'
        # 方界怪兽数量（决定能做到阿底提还是更高级）
        nf = sum(1 for c in cids if c in (100272001, 20137754, 15610297, 30270176))
        notes.append('方界怪%d' % nf)
        if has_fuse:
            notes.append('融合入口在手')
    elif has_engine or has_pijiam:
        state = '只能站'
    elif has_neg:
        state = '只能抗'
    else:
        state = '空过'

    if dup:
        notes.append('同名冗余x%d' % len(dup))
    if trap_n >= 2:
        notes.append('陷阱拥堵')
    if not has_neg and state == '展开':
        notes.append('无手坑')
    return state, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ydk')
    ap.add_argument('-n', '--times', type=int, default=100)
    ap.add_argument('-k', '--hand', dest='hand', type=int, default=5,
                    choices=[5, 6], help='手牌数：5=先手，6=后手')
    ap.add_argument('--show', type=int, default=0, help='显示前 N 次明细，0=全部')
    ap.add_argument('--seed', type=int, default=None)
    ap.add_argument('--brief', action='store_true')
    a = ap.parse_args()

    if a.seed is not None:
        random.seed(a.seed)

    db = load_db()
    deck = load_deck(a.ydk)
    name = lambda cid: (db.get(cid, {}).get('cn_name') or str(cid))

    print('=' * 74)
    print('摸卡模拟：%s   主卡 %d 张   %s %d 张 × %d 次%s'
          % (os.path.basename(a.ydk), len(deck),
             '先手' if a.hand == 5 else '后手', a.hand, a.times,
             '' if a.seed is None else '  seed=%d' % a.seed))
    print('=' * 74)

    states, stat_notes = Counter(), Counter()
    card_hits = Counter()
    show_n = a.show if a.show else (0 if a.brief else a.times)
    rows = []

    for i in range(a.times):
        draw = random.sample(deck, a.hand)
        hand = [(cid, name(cid)) for cid in draw]
        st, notes = judge(hand)
        states[st] += 1
        for n in notes:
            stat_notes[n] += 1
        for cid in draw:
            card_hits[cid] += 1
        rows.append((hand, st, notes))

    if show_n:
        print()
        mk = {'展开': '  ', '只能站': ' !', '只能抗': '!!', '空过': 'XX'}
        for i, (hand, st, notes) in enumerate(rows[:show_n], 1):
            names = ' | '.join(n for _, n in hand)
            extra = ('  <- ' + ', '.join(notes)) if notes else ''
            print('#%03d %s %s%s' % (i, mk[st], names, extra))

    print()
    print('-' * 74)
    print('状态分布（%d 次）' % a.times)
    for k in ['展开', '只能站', '只能抗', '空过']:
        v = states[k]
        print('  %-8s %3d 次  %5.1f%%  %s'
              % (k, v, v / a.times * 100, '#' * int(v / a.times * 44)))
    print()
    print('明细计数')
    for k, v in stat_notes.most_common():
        print('  %-14s %3d 次  %5.1f%%' % (k, v, v / a.times * 100))
    print()
    print('单卡起手出现频次（前 15）')
    for cid, v in card_hits.most_common(15):
        print('  %-22s %3d 次  %5.1f%%   %s'
              % (name(cid), v, v / a.times * 100, '/'.join(tags_of(cid))))
    print('-' * 74)


if __name__ == '__main__':
    main()
