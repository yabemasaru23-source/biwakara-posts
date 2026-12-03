# -*- coding: utf-8 -*-
"""菅井様の回答（2026-12-03 17:47、12/7〜12/24分の3項目）を反映する。

  1 修正 年末のご挨拶に（d95）：「在庫があるものは〜」の1文を削除。
        販売は三和ゆめランドだけでなく市内各所でしているため。贈り物として勧める書き方は差し支えない
  2 修正 年末年始の窓口（d99）：「年末年始は〜」の1文を「年末年始のお休みは、12/29～1/3です。」に
  3 ○   今年はじまった基金（d102）：このままでよい
"""
import json
import os

import check
from add_days5 import ig

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(HERE, "posts.json")
p = json.load(open(F, encoding="utf-8"))
D = {d["id"]: d for d in p["days"]}
NOTE = "facts.md（菅井様 2026-12-03 回答）の範囲で執筆"


def put(did, xs, **kw):
    d = D[did]
    for v, t in zip(d["xv"], xs):
        v["text"] = t
    for v, t in zip(d["igv"], xs):
        v["text"] = ig(t, "")
    d["x"] = xs[0]
    d["ask"] = []
    d["check"] = [NOTE]
    d.update(kw)


put("d95", [
    "年末のご挨拶に、びわ茶はいかがでしょうか。\n三和ゆめランドでつくっている授産品です。",
    "お世話になった方へ、年末のご挨拶にびわ茶を。\n三和ゆめランドでつくっている授産品です。",
    "年末のご挨拶、何を贈りますか。\nびわ茶は、三和ゆめランドでつくっている授産品です。"],
    igslides=["年末のご挨拶に\nびわ茶を", "三和ゆめランドの\n授産品", "お世話になった\n方へ"])

HOL = "年末年始のお休みは、12/29～1/3です。"
put("d99", [
    "みんなのびわから基金へのお問い合わせ窓口は、社会福祉法人 出島福祉村（095-842-8222）です。\n" + HOL + "\nお急ぎの方は、早めにご連絡ください。",
    "年末年始のお問い合わせについて。\n窓口は社会福祉法人 出島福祉村（095-842-8222）です。\n" + HOL,
    "年末年始、問い合わせはいつまでできるでしょうか。\n窓口は社会福祉法人 出島福祉村（095-842-8222）です。\n" + HOL],
    igslides=["年末年始の\nお問い合わせ", "窓口は\n出島福祉村", "お休みは\n12/29〜1/3"])

D["d102"]["ask"] = []
D["d102"]["check"] = [NOTE]

for did in ("d95", "d99", "d102"):
    s = json.dumps(D[did], ensure_ascii=False)
    assert "在庫" not in s and "お休みをいただく期間" not in s and "お休みの期間があります" not in s, did
    for v in D[did]["xv"]:
        assert len(v["text"].replace("\n", "")) <= 140, (did, v["id"])

check.run(p)
json.dump(p, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("反映しました（d95・d99 修正、d102 このまま）")
