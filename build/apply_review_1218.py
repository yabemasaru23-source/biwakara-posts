# -*- coding: utf-8 -*-
"""菅井様の回答（2026-12-18 10:05、12/25〜1/10分の2項目）を反映する。

  1 ○ 年始の窓口（d116）：「年始は、1月4日（月）から通常どおりです」このままでよい
  2 ○ びわ茶は市内各所で（d118）：「びわ茶は、長崎市内の各所で販売しています」このままでよい
      確認のときに「これから出す Instagram の『在庫があるものは、三和ゆめランドでお分けしています』も
      同じ書き方に直します」と伝えてあるので、まだ出していない回のその一文を置き換える。
      i79（3/3「びわ茶を手に取るには」）は回全体が三和ゆめランドでの受け取りの話なので、ここでは触らない。
"""
import json
import os
import re

import check

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(HERE, "posts.json")
p = json.load(open(F, encoding="utf-8"))
NOTE = "facts.md（菅井様 2026-12-18 回答）の範囲で執筆"
OLD = "在庫があるものは、三和ゆめランドでお分けしています。"
NEW = "びわ茶は、長崎市内の各所で販売しています。"

t = open(os.path.join(HERE, "..", "index.html"), encoding="utf-8").read()
st = json.loads(re.search(r'<script id="app-state" type="application/json">(.*?)</script>', t, re.S).group(1))

n = 0
for i, d in enumerate(p["days"]):
    if d["id"] in ("d116", "d118"):
        d["ask"] = []
        d["check"] = [NOTE]
    k = "i%02d" % (i + 1)
    if k == "i79" or (st["items"].get(k) or {}).get("status") == "posted":
        continue
    for v in d.get("igv", []):
        if OLD in v["text"]:
            v["text"] = v["text"].replace(OLD, NEW)
            n += 1
            print(k, v["id"], "を置き換え")

check.run(p)
json.dump(p, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("反映しました（d116・d118 このまま、Instagram %d 件の一文を置き換え）" % n)

# 追記：置き換えたあとに続いていた「お越しの際は先にお電話ください。／三和ゆめランド 095-892-3614」は、
# 「市内各所で販売」と並ぶと意味が通らないので、同じ日に手で削った（i52・i55・i58・i60・i62）。
