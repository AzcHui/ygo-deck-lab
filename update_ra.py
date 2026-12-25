#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 1308「PRIDE AND SOUL」太阳神预览卡写进 cards.json（占位号版）。

占位号 101308020 / 101308060 对应 PASO-JP020 / PASO-JP060，
由用户客户端占位卡号提供。2027-01-23 发售后拿到正式 8 位卡密，
把 RA["id"] 改掉重跑即可（脚本幂等：按 cn_name 与 id 双重识别，先删旧再写）。

用法：python update_ra.py
"""
import json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
CARDS = os.path.join(HERE, "cards.json")

T_EFFECT = 33       # 怪兽+效果
T_QUICK = 65538     # 魔法+速攻
RACE_MACHINE = 32
SETCODE_RA = 495    # 太阳神系列

RA = [
    dict(
        paso="PASO-JP020", id=101308020,
        cn="太阳神的螺穿机-钢钻龙", jp="太陽神の螺穿機-ドリラゴ",
        en="",
        types="[怪兽|效果] 机械/暗\n[★4] 1600/1100",
        data={"type": T_EFFECT, "atk": 1600, "def": 1100, "level": 4,
              "race": RACE_MACHINE, "attribute": 32},
        desc="这个卡名的①②③的效果1回合各能使用1次。\r\n"
             "①：这张卡在手牌存在，自己场上有「太阳神」怪兽存在的情况下才能发动。"
             "这张卡特殊召唤。这个回合，这张卡可以直接攻击。\r\n"
             "②：这张卡召唤·特殊召唤的情况下才能发动。"
             "从手牌将「太阳神的螺穿机-钢钻龙」以外的1只「太阳神」怪兽特殊召唤。\r\n"
             "③：这个回合有「不死的太阳神」被送去自己的墓地的情况下，结束阶段才能发动。"
             "墓地的这张卡加入手牌。",
    ),
    dict(
        paso="PASO-JP060", id=101308060,
        cn="太阳神解合", jp="太陽神解合",
        en="",
        types="[魔法|速攻]",
        data={"type": T_QUICK, "atk": 0, "def": 0, "level": 0,
              "race": 0, "attribute": 0},
        desc="这个卡名的卡1回合只能发动1张。\r\n"
             "①：可以从以下的效果选择1个发动。\r\n"
             "●：将自己场上的1只「拉之翼神龙」怪兽解放才能发动。"
             "自己基本分回复那只怪兽的攻击力数值。那之后，"
             "可以从自己的墓地将1只「拉之翼神龙」无视召唤条件并攻击力·守备力变为4000特殊召唤。\r\n"
             "●：将自己的墓地的怪兽作为融合素材回到卡组，将1只「太阳神」融合怪兽融合召唤。"
             "这个效果特殊召唤的怪兽在结束阶段送去墓地。",
    ),
]


def main():
    db = json.load(open(CARDS, encoding="utf-8"))
    names = {p["cn"] for p in RA}
    old_ids = {p["id"] for p in RA}
    removed = [k for k, c in db.items()
               if c.get("cn_name") in names or int(c.get("id") or 0) in old_ids]
    for k in removed:
        del db[k]
    cid = max(int(c.get("cid") or 0) for c in db.values()) + 1
    for p in RA:
        entry = {
            "cid": cid,
            "id": p["id"],
            "cn_name": p["cn"],
            "sc_name": p["cn"],
            "md_name": p["cn"],
            "nwbbs_n": p["cn"],
            "cnocg_n": p["cn"],
            "jp_ruby": "",
            "jp_name": p["jp"],
            "en_name": p["en"],
            "text": {"types": p["types"], "pdesc": "", "desc": p["desc"]},
            "data": {"ot": 11, "setcode": SETCODE_RA, **p["data"]},
        }
        db[str(cid)] = entry
        cid += 1
    out = dict(sorted(db.items(), key=lambda kv: int(kv[0])))
    with open(CARDS, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"已写入 {len(RA)} 张太阳神预览卡（移除旧条目 {len(removed)} 张）")
    print("占位号：" + " ".join(f'{p["paso"]}={p["id"]}' for p in RA))
    print(f"cards.json 现有 {len(out)} 条")


if __name__ == "__main__":
    main()
