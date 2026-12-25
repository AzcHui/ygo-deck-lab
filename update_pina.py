#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 1308「皮呐 / ピィニャ」预览卡写进 cards.json（占位号版）。

占位号 101308014~101308075 对应 PASO-JP014/015/016/017/031/039/040/056/057/075。
卡包 2026-01-23 发售后拿到正式 8 位卡密，把 PIN["id"] 改掉重跑即可（脚本幂等：
按 PASO 编号识别，先删旧条目再写入新号）。

用法：python update_pina.py
"""
import json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
CARDS = os.path.join(HERE, "cards.json")

# 幻想魔族 race=33554432；属性 地1 水2 炎4 风8 光16 暗32
RACE_IMAGINARY = 33554432
T_EFFECT = 33                 # 怪兽+效果
T_TUNER = 4129                 # 怪兽+效果+调整
T_FUSION_PEND = 16777313       # 怪兽+效果+融合+灵摆
T_SYNCHRO_PEND = 16785441      # 怪兽+效果+同调+灵摆
T_XYZ = 8388641                # 怪兽+效果+超量
T_FIELD = 524290               # 魔法+场地
T_QUICK = 65538                # 魔法+速攻
T_TRAP = 4                     # 陷阱（通常）

def pend_level(star, l, r):
    """灵摆怪兽 level 打包：bits24-31=右刻度, bits16-23=左刻度, bits0-15=阶/级"""
    return (r << 24) | (l << 16) | star

PIN = [
    dict(paso="PASO-JP014", id=101308014, cn="皮呐·噗尼克", jp="ピィニャ・プニコール",
         en="Pinya Punikoru", types="[怪兽|效果] 幻想魔/地\n[★8] 0/3000",
         data={'type':T_EFFECT, 'atk':0, 'def':3000, 'level':8, 'attribute':1},
         desc="这个卡名的①的效果1回合只能使用1次。\r\n"
              "①：这张卡在手牌·墓地存在的情况下，自己·对手的主要阶段，以自己场上的1只「皮呐」怪兽作为对象才能发动。"
              "这张卡特殊召唤，作为对象的怪兽回到手牌。用这个效果特殊召唤的这张卡从场上离开的场合除外。\r\n"
              "②：以场上的这张卡为对象的效果发动时发动（同一连锁上最多1次）。"
              "从额外卡组将1只「皮呐」灵摆怪兽在自己的灵摆区域放置。"),
    dict(paso="PASO-JP015", id=101308015, cn="皮呐·呸噜噜", jp="ピィニャ・ペロロ",
         en="Pinya Peroro", types="[怪兽|效果] 幻想魔/水\n[★4] 0/2000",
         data={'type':T_EFFECT, 'atk':0, 'def':2000, 'level':4, 'attribute':2},
         desc="这个卡名的①②的效果1回合各能使用1次。\r\n"
              "①：对手场上有卡存在的情况下才能发动。这张卡从手牌特殊召唤。\r\n"
              "②：自己的主要阶段才能发动。从卡组将1只水属性以外的「皮呐」怪兽加入手牌。\r\n"
              "③：以场上的这张卡为对象的效果发动时发动（同一连锁上最多1次）。"
              "在自己场上将1只「嗨皮呐碎彩衍生物」（幻想魔族·光·1星·攻/守0）特殊召唤。"
              "这个回合，自己不能将衍生物作为连接素材。"),
    dict(paso="PASO-JP016", id=101308016, cn="皮呐·啦啪嘭", jp="ピィニャ・ラパパ",
         en="Pinya Rapapa", types="[怪兽|效果|调整] 幻想魔/炎\n[★4] 0/1800",
         data={'type':T_TUNER, 'atk':0, 'def':1800, 'level':4, 'attribute':4},
         desc="这个卡名的①②的效果1回合各能使用1次。\r\n"
              "①：以炎属性以外的场上的1只「皮呐」怪兽作为对象才能发动。"
              "这张卡从手牌特殊召唤，作为对象的怪兽的表示形式变更。\r\n"
              "②：自己的主要阶段才能发动。从卡组将1张「皮呐」魔法·陷阱卡加入手牌。\r\n"
              "③：以场上的这张卡为对象的效果发动时发动（同一连锁上最多1次）。"
              "在对手场上将1只「嗨皮呐碎彩衍生物」（幻想魔族·光·1星·攻/守0）以守备表示特殊召唤。"),
    dict(paso="PASO-JP017", id=101308017, cn="皮呐·啵啵姆", jp="ピィニャ・ポッポム",
         en="Pinya Poppomu", types="[怪兽|效果|调整] 幻想魔/风\n[★4] 0/1700",
         data={'type':T_TUNER, 'atk':0, 'def':1700, 'level':4, 'attribute':8},
         desc="这个卡名的①的效果1回合只能使用1次。\r\n"
              "①：以风属性以外的场上的1只「皮呐」怪兽作为对象才能发动。"
              "从卡组将与那只怪兽属性不同的1只「皮呐」怪兽特殊召唤。"
              "这个回合，自己特殊召唤的只能是幻想魔族怪兽。\r\n"
              "②：以场上的这张卡为对象的效果发动时发动（同一连锁上最多1次）。"
              "在对手场上将1只「嗨皮呐碎彩衍生物」（幻想魔族·光·1星·攻/守0）以守备表示特殊召唤。"),
    dict(paso="PASO-JP031", id=101308031, cn="嗨皮呐！派派派对！！", jp="ハッピィニャ！パパパーティー！！",
         en="Happyinya! Papapa Party!!",
         types="[怪兽|效果|融合|灵摆] 幻想魔/暗\n[★8] 2400/0  0/0",
         data={'type':T_FUSION_PEND, 'atk':2400, 'def':0, 'level':pend_level(8, 0, 0), 'attribute':32},
         desc="「皮呐」怪兽+1只以上衍生物\r\n"
              "这个卡名的①②的效果1回合各能使用1次。\r\n"
              "①：这张卡融合召唤的场合，可以以最多为作为其融合素材的衍生物的数量的场上的卡为对象发动。"
              "那些卡返回手牌。\r\n"
              "②：以场上或墓地的卡为对象的效果以外的效果由对手发动时，"
              "可以将自己场上的1只衍生物解放发动。使该效果无效。那之后，可以将这张卡放置到自己的灵摆区。",
         pdesc="①：这张卡根据场上的「嗨皮呐碎彩衍生物」的数量得到以下的效果。\r\n"
               "●2只以上：自己的「皮呐」效果怪兽不会被战斗破坏。\r\n"
               "●4只以上：1回合1次，自己的主要阶段可以发动。"
               "将自己的卡组·墓地·除外状态的1张「皮呐」卡加入手牌。"),
    dict(paso="PASO-JP039", id=101308039, cn="嗨皮呐！砰砰砰游行！！", jp="ハッピィニャ！パパパレード！！",
         en="Happyinya! Papapa Parade!!",
         types="[怪兽|效果|同调|灵摆] 幻想魔/暗\n[★8] 2800/0  9/9",
         data={'type':T_SYNCHRO_PEND, 'atk':2800, 'def':0, 'level':pend_level(8, 9, 9), 'attribute':32},
         desc="调整+1只以上调整以外的怪兽\r\n"
              "这个卡名的①②的效果1回合各能使用1次。\r\n"
              "①：这张卡同调召唤的场合，可以以自己场上的1张其他的「皮呐」卡为对象发动。"
              "从卡组将1张与那张卡卡名不同的「皮呐」卡加入手牌。\r\n"
              "②：对手从额外卡组将怪兽特殊召唤之际，可以将自己场上的1只衍生物解放发动。"
              "使那个无效，将那些怪兽破坏。那之后，可以将这张卡放置到自己的灵摆区。",
         pdesc="①：这张卡根据场上的「嗨皮呐碎彩衍生物」的数量得到以下的效果。\r\n"
               "●3只以上：自己场上的「皮呐」效果怪兽不受以自身为对象的效果以外的对手发动的效果影响。\r\n"
               "●5只以上：1回合1次，可以以场上的最多2张卡为对象发动。将那些卡破坏。"),
    dict(paso="PASO-JP040", id=101308040, cn="嗨皮呐！噗噗噗尼克！！", jp="ハッピィニャ！プププニコール！！",
         en="Happyinya! Pupupunikor!!",
         types="[怪兽|效果|超量] 幻想魔/光\n[☆8] 3000/0",
         data={'type':T_XYZ, 'atk':3000, 'def':0, 'level':8, 'attribute':16},
         desc="等级8怪兽×2只以上\r\n"
              "这张卡在场上有衍生物存在的情况下，也能叠放在自己场上的等级8的「皮呐」怪兽上面来多维召唤。\r\n"
              "①：1回合1次，可以以自己场上的最多3张其他的「皮呐」怪兽为对象发动。"
              "那些怪兽作为这张卡的多维素材。\r\n"
              "②：对手发动怪兽的效果时，可以将这张卡的1个多维素材取除发动（同一连锁上最多1次）。"
              "那个效果变为「将场上的1只「嗨皮呐碎彩衍生物」破坏」。"),
    dict(paso="PASO-JP056", id=101308056, cn="皮呐星球", jp="ピィニャ・プラネット",
         en="Pinya Planet", types="[魔法|场地]",
         data={'type':T_FIELD, 'atk':0, 'def':0, 'level':0, 'attribute':0},
         desc="这个卡名的卡1回合只能发动1张。\r\n"
              "①：作为这张卡发动时的效果处理，可以从卡组将1张「皮呐星球」以外的「皮呐」卡加入手牌。\r\n"
              "②：1回合1次，可以以自己场上的1只幻想魔族怪兽为对象发动。"
              "那只怪兽的攻击力上升场上的「皮呐」怪兽的数量×400。\r\n"
              "③：双方玩家在自身的结束阶段，自身的场上有「嗨皮呐碎彩衍生物」存在的情况下可以发动。抽1张。"),
    dict(paso="PASO-JP057", id=101308057, cn="皮呐圆环", jp="ピィニャ・サークル",
         en="Pinya Circle", types="[魔法|速攻]",
         data={'type':T_QUICK, 'atk':0, 'def':0, 'level':0, 'attribute':0},
         desc="这个卡名的①②的效果1回合各能使用1次。\r\n"
              "①：可以以场上的1只怪兽为对象发动。"
              "在那只怪兽的操作者的场上将1只「嗨皮呐碎彩衍生物」"
              "（幻想魔族·光·1星·攻/守0）以守备表示特殊召唤。\r\n"
              "②：自己的主要阶段可以将墓地的这张卡除外发动。"
              "将包含衍生物的自己场上的怪兽作为融合素材，将1只幻想魔族的融合怪兽融合召唤。"
              "那之际，也能将对手场上的衍生物作为融合素材。"),
    dict(paso="PASO-JP075", id=101308075, cn="皮呐俯冲", jp="ピィニャ・ダイブ",
         en="Pinya Dive", types="[陷阱|通常]",
         data={'type':T_TRAP, 'atk':0, 'def':0, 'level':0, 'attribute':0},
         desc="这个卡名的①②的效果1回合各能使用1次。\r\n"
              "①：可以以最多为自己场上的「嗨皮呐碎彩衍生物」的场上的表侧表示卡为对象发动。"
              "那些卡的效果直到回合结束时为止无效。\r\n"
              "②：这张卡在墓地存在的状态下，自己场上的表侧表示的「皮呐」多维怪兽因对手从场上离开的情况下，"
              "可以将这张卡除外发动（伤害步骤也可发动）。从自己的墓地将「皮呐」怪兽尽可能特殊召唤。"),
]

def main():
    db = json.load(open(CARDS, encoding="utf-8"))
    # 幂等：先删掉所有 PASO 预览条目（按 cn_name 与 id 双重识别）
    names = {p["cn"] for p in PIN}
    old_ids = {p["id"] for p in PIN}
    removed = [k for k, c in db.items()
               if c.get("cn_name") in names or int(c.get("id") or 0) in old_ids]
    for k in removed:
        del db[k]
    cid = max(int(c.get("cid") or 0) for c in db.values()) + 1
    for p in PIN:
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
            "text": {
                "types": p["types"],
                "pdesc": p.get("pdesc", ""),
                "desc": p["desc"],
            },
            "data": {
                "ot": 11,
                "setcode": 0,
                "type": p["data"]["type"],
                "atk": p["data"]["atk"],
                "def": p["data"]["def"],
                "level": p["data"]["level"],
                "race": RACE_IMAGINARY if p["data"]["type"] in
                        (T_EFFECT, T_TUNER, T_FUSION_PEND, T_SYNCHRO_PEND, T_XYZ) else 0,
                "attribute": p["data"]["attribute"],
            },
        }
        db[str(cid)] = entry
        cid += 1
    # 按 cid 数字排序重写，保持与原文件一致的顺序
    out = dict(sorted(db.items(), key=lambda kv: int(kv[0])))
    with open(CARDS, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"已写入 {len(PIN)} 张皮呐预览卡（移除旧条目 {len(removed)} 张）")
    print("占位号：" + " ".join(f'{p["paso"]}={p["id"]}' for p in PIN))
    print(f"cards.json 现有 {len(out)} 条")

if __name__ == "__main__":
    main()
