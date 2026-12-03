# -*- coding: utf-8 -*-
"""template.html + posts.json + images/*.png から自己完結の index.html を組み立てる。"""
import base64, hashlib, io, json, os, re, subprocess, sys

import check
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
IMG = os.path.join(SITE, "images")

BASE_TAGS = ["びわから基金", "出島福祉村", "親亡き後", "長崎", "障害福祉",
             "地域福祉", "社会福祉法人", "ソーシャルグッド", "長崎モデル", "福祉"]


def main():
    posts = json.load(open(os.path.join(HERE, "posts.json"), encoding="utf-8"))

    try:
        checked = check.run(posts)
    except check.CheckError as e:
        print("検査で止めました:")
        print("  " + str(e))
        sys.exit(1)
    print("検査 OK:", checked, "件")

    names = ["hero"] + ["L" + x["id"] for x in posts["launch"]]         + [x["id"] for x in posts["series"]]
    slides = []
    for d in posts["days"]:
        names.append(d["id"])
        if d.get("igphoto"):
            names.append(d["id"] + "_c")      # Instagram 用の表紙（igphoto があるときだけ）
        for j in range(len(d.get("igslides", []))):
            slides.append("%s_%d" % (d["id"], j + 2))
    names += slides
    images = {}
    # 投稿済みの回の画像は、記録として見るだけなので小さく埋め込む（2026-10-20 Artifact の上限 16MB を超えたため）
    small = done_images(posts)
    for name in names:
        p = os.path.join(IMG, name + ".jpg")
        if not os.path.exists(p):
            continue
        # 画質を落として埋め込む（投稿用の原寸は images/ に残り、原寸リンクから開ける）
        im = Image.open(p).convert("RGB")
        if name in small:
            im = im.resize((320, 320), Image.LANCZOS)
        elif name in slides:          # カルーセルの中身は下見用なので小さくてよい
            im = im.resize((480, 480), Image.LANCZOS)
        elif im.width > 800 and im.width == im.height:   # 正方形の表紙だけ 800px に（2026-12-03 横長の hero まで正方形にして伸びたのを修正）
            im = im.resize((800, 800), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=72, optimize=True)
        b = base64.b64encode(buf.getvalue()).decode("ascii")
        images[name] = "data:image/jpeg;base64," + b

    # ヘッダーの背景写真（文字は HTML で重ねる。2026-12-03 デザイン変更）
    hb = os.path.join(HERE, "src", "farm01.jpg")
    if os.path.exists(hb):
        im = Image.open(hb).convert("RGB")
        w, h = im.size
        th = int(w * 520 / 1600)
        top = max(0, (h - th) // 2)
        im = im.crop((0, top, w, top + th)).resize((1600, 520), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=74, optimize=True)
        images["hero_bg"] = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    # ヘッダーのロゴ（2026-10-03 本人「各サイトにロゴとか入れてください」）。透過PNGのまま埋め込む
    logo = ""
    lp = os.path.join(IMG, "logo.png")
    if os.path.exists(lp):
        logo = "data:image/png;base64," + base64.b64encode(open(lp, "rb").read()).decode("ascii")

    data = {
        "logo": logo,
        "launch": posts["launch"],
        "series": posts["series"],
        "days": posts["days"],
        "images": images,
        "baseTags": BASE_TAGS,
        # 法人（菅井様・池田統括）の確認期間。投稿デスクの「法人のご確認」タブに出す
        "review": (json.load(open(os.path.join(HERE, "review.json"), encoding="utf-8"))
                   if os.path.exists(os.path.join(HERE, "review.json")) else None),
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    tpl = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
    out = tpl.replace("__DATA__", blob)

    dest = os.path.join(SITE, "index.html")
    kept = carry_state(dest)
    if kept is None:
        kept = stamp({"chosen": None, "dates": {}, "igPick": {}, "items": {}})
    if kept:
        out = re.sub(
            r'(<script id="app-state" type="application/json">).*?(</script>)',
            lambda m: m.group(1) + kept + m.group(2), out, count=1, flags=re.S)

    open(dest, "w", encoding="utf-8").write(out)
    subprocess.run([sys.executable, os.path.join(HERE, "gen_gallery.py")], check=True)
    print("built", dest, round(len(out.encode("utf-8")) / 1024), "KB",
          "/ images:", len(images),
          "/ 引き継いだ承認・数字:", "あり" if kept else "なし")


def done_images(posts):
    """投稿が済んだ回の画像名。X と Instagram の両方が済んだ表紙と、Instagram が済んだ回の表紙・中身。"""
    f = os.path.join(SITE, "index.html")
    if not os.path.exists(f):
        return set()
    m = re.search(r'<script id="app-state" type="application/json">(.*?)</script>',
                  open(f, encoding="utf-8").read(), re.S)
    try:
        items = json.loads(m.group(1)).get("items", {}) if m else {}
    except ValueError:
        return set()
    posted = lambda k: (items.get(k) or {}).get("status") == "posted"
    out = set()
    for d in posts["days"]:
        x, i = d["id"], "i" + d["id"][1:]
        if posted(i):
            out.update([x + "_c", x + "_2", x + "_3", x + "_4"])
        if posted(x) and (posted(i) or d.get("igphoto")):
            out.add(x)
    return out


def carry_state(dest):
    """既存 index.html に入っている承認状態・数字を引き継ぐ。
       これをしないと作り直すたびに皆の入力が消える。
       Artifact 側で更新されている場合は、先にそちらを取り込んでから実行すること。"""
    if not os.path.exists(dest):
        return None
    m = re.search(r'<script id="app-state" type="application/json">(.*?)</script>',
                  open(dest, encoding="utf-8").read(), re.S)
    if not m:
        return None
    try:
        st = json.loads(m.group(1))
    except ValueError:
        return None
    st.pop("tab", None)                       # タブは各自の表示状態なので持ち越さない
    items = st.get("items") or {}
    # 何も入っていない空レコードは捨てる（表示しただけで作られるため）
    st["items"] = {k: v for k, v in items.items()
                   if v.get("status", "none") != "none" or v.get("m") or
                   v.get("url") or v.get("x") is not None or v.get("ig") is not None}
    return stamp(st)


def stamp(st):
    """公開する状態に rev（内容のハッシュ）を付ける。
       中身が変われば rev も変わるので、閲覧者のブラウザに残った
       古い控えを捨てさせられる（GitHub Pages 版で必要）。"""
    st.pop("rev", None)
    body = json.dumps(st, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    st["rev"] = hashlib.md5(body.encode("utf-8")).hexdigest()[:10]
    return json.dumps(st, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


if __name__ == "__main__":
    main()
