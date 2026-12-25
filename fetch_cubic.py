#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""从 ygocdb API 拉取「方界」全卡，并与本地 cards.json 做差异对比。
用法：python fetch_cubic.py
输出：cubic_cards.json（线上最新方界卡）、控制台打印新增卡
"""
import json
import os
import sys
import urllib.parse
import urllib.request

API = "https://ygocdb.com/api/v0/?search="
KEYWORD = "方界"
OUT = "cubic_cards.json"
LOCAL = "cards.json"

sys.stdout.reconfigure(encoding="utf-8")


def fetch(keyword):
    url = API + urllib.parse.quote(keyword)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["result"]


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    online = {c["id"]: c for c in fetch(KEYWORD)}

    local_ids = set()
    local_path = os.path.join(base, LOCAL)
    if os.path.exists(local_path):
        with open(local_path, encoding="utf-8") as f:
            local_ids = {c["id"] for c in json.load(f).values()}

    out_path = os.path.join(base, OUT)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(sorted(online.values(), key=lambda c: c["id"]), f,
                  ensure_ascii=False, indent=1)

    print(f"线上「{KEYWORD}」卡共 {len(online)} 张，本地卡库已有 {len(set(online) & local_ids)} 张")
    new = [c for c in online.values() if c["id"] not in local_ids]
    if new:
        print(f"\n本地卡库缺少 {len(new)} 张新卡：")
        for c in sorted(new, key=lambda x: x["id"]):
            print(f"  {c['id']:>8}  {c['cn_name']}")
        ids = [str(c["id"]).zfill(8) for c in new]
        print("\nydk 用密码：\n" + "\n".join(ids))
    else:
        print("没有新卡，线上库尚未收录（未发售的卡不会出现在 API 里）")
    print(f"\n已保存：{out_path}")


if __name__ == "__main__":
    main()
