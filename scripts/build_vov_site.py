#!/usr/bin/env python3
"""vov.jp 用の専用リポジトリに入れる中身を、いまの確認用サイトから作る。

使い方
  python3 scripts/build_vov_site.py 出力先のフォルダ [--public] [--no-cname]

やること
  - VOV の公開する9ページと、写真・データだけを写す（ほかの案件のファイルと、VOV 向けの確認資料3ページは入れない）
  - TOP を index.html に置く（https://vov.jp/ で TOP が開くように）。vov_top.html は index へ移るだけのページにする
  - お知らせ・活動レポートなどのデータは、いま動いている同期（30th-anniversary 側）の vov-data.js を読む。
    読めないときは、書き出したときの控え（vov_assets/vov-data.js）で表示する。
    専用リポジトリの側で同期を動かすようにしたら --own-data を付けて作り直す
  - canonical・og:url・サイトマップのアドレスを https://vov.jp/ に書き換える
  - CNAME（vov.jp）を置く。DNS をつなぐ前に仮のアドレスで見るときは --no-cname
  - --public を付けないときは、検索に出ない設定（noindex と robots.txt の Disallow）のまま
"""
import json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import vov_ai

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = "https://junnarita-pixel.github.io/30th-anniversary/"
NEW = "https://vov.jp/"
LIVE_DATA = OLD + "vov_assets/vov-data.js"
PAGES = ["vov_top.html", "vov_about.html", "vov_schedule.html", "vov_news.html", "vov_posts.html",
         "vov_history.html", "vov_gallery.html", "vov_join.html", "vov_contact.html", "vov_privacy.html"]
DOCS = ["vov_docs.html", "vov_sitemap.html", "vov_update.html"]   # VOV 向けの資料。公開用には入れず、確認用サイトにだけ置く

# ないアドレスを開いたときの画面。どの深さのアドレスでも出るので、リンクはすべて / から書く
NOT_FOUND = """<!DOCTYPE html>
<html lang="ja"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ページが見つかりません | Voices of Vision</title><meta name="robots" content="noindex">
<link rel="icon" type="image/svg+xml" href="/vov_assets/favicon.svg">
<style>*{box-sizing:border-box;margin:0}body{min-height:100vh;display:grid;place-items:center;padding:40px 24px;background:#1C1410;color:#FBF9F5;font-family:'Noto Sans JP','Hiragino Sans',sans-serif;text-align:center;line-height:1.9}
b{display:block;color:#D4B061;font:700 26px 'Noto Serif',Georgia,serif;margin-bottom:26px}h1{font:700 22px/1.6 'Noto Serif JP','Hiragino Mincho ProN',serif;margin-bottom:30px}
a{display:inline-block;margin:6px;padding:13px 26px;color:#FBF9F5;text-decoration:none;font-weight:700;font-size:14px;border:1px solid #B8923A}a:first-of-type{background:#6D2B3D}</style></head>
<body><main><b>Voices of Vision</b><h1>ページが見つかりません</h1><a href="/">トップ</a><a href="/vov_schedule.html">活動・スケジュール</a><a href="/vov_news.html">お知らせ</a><a href="/vov_contact.html">お問い合わせ</a></main></body></html>
"""

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    out = os.path.abspath(sys.argv[1]); public = "--public" in sys.argv; own = "--own-data" in sys.argv
    if os.path.exists(out) and os.listdir(out) and not os.path.exists(os.path.join(out, ".vov-build")):
        sys.exit(f"{out} は空でなく、前にこのスクリプトで作ったフォルダでもないので止めます")
    os.makedirs(out, exist_ok=True)
    for p in DOCS:
        if os.path.exists(os.path.join(out, p)): os.remove(os.path.join(out, p))
    for p in PAGES:
        s = open(os.path.join(SRC, p), encoding="utf-8").read().replace(OLD + "vov_top.html", NEW).replace(OLD, NEW)
        s = s.replace('href="vov_top.html', 'href="./')
        if not own:
            s = s.replace('<script src="vov_assets/vov-data.js"></script>',
                          '<script src="vov_assets/vov-data.js"></script>\n<script src="' + LIVE_DATA + '"></script>')
        if public:
            s = re.sub(r'\s*<meta name="robots" content="noindex[^"]*">', "", s)
        if p != "vov_top.html":      # 検索エンジンに伝える、ページの位置（パンくず）。名前は題の「 | 」の前を使う
            name = re.search(r"<title>(.*?)</title>", s, re.S)[1].split("|")[0].strip()
            crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Voices of Vision", "item": NEW},
                {"@type": "ListItem", "position": 2, "name": name, "item": NEW + p}]}
            s = s.replace("</head>", '<script type="application/ld+json">' + json.dumps(crumb, ensure_ascii=False) + "</script>\n</head>", 1)
        open(os.path.join(out, p), "w", encoding="utf-8").write(s)
    # TOP は index.html に。vov_top.html（これまでのリンク）は index へ移す
    os.replace(os.path.join(out, "vov_top.html"), os.path.join(out, "index.html"))
    open(os.path.join(out, "vov_top.html"), "w", encoding="utf-8").write(
        '<!DOCTYPE html>\n<html lang="ja"><head><meta charset="UTF-8"><title>Voices of Vision</title>'
        f'<meta http-equiv="refresh" content="0; url=./"><link rel="canonical" href="{NEW}">'
        '<script>location.replace("./" + location.hash)</script></head><body><a href="./">Voices of Vision</a></body></html>\n')
    shutil.copytree(os.path.join(SRC, "vov_assets"), os.path.join(out, "vov_assets"), dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns(".DS_Store", "sitemap"))
    shutil.rmtree(os.path.join(out, "vov_assets", "sitemap"), ignore_errors=True)   # 確認資料用の画像
    if not own:      # 同期の仕組みは 30th-anniversary 側で動かすので、こちらには入れない
        for d in (".github", "scripts"): shutil.rmtree(os.path.join(out, d), ignore_errors=True)
    if own: os.makedirs(os.path.join(out, "scripts"), exist_ok=True)
    if own: shutil.copy(os.path.join(SRC, "scripts", "sync_microcms.py"), os.path.join(out, "scripts"))
    wf = None if not own else os.path.join(SRC, ".github", "workflows", "sync-microcms.yml")
    if wf and os.path.exists(wf):
        os.makedirs(os.path.join(out, ".github", "workflows"), exist_ok=True); shutil.copy(wf, os.path.join(out, ".github", "workflows"))
    sm = open(os.path.join(SRC, "vov_sitemap.xml"), encoding="utf-8").read().replace(OLD, NEW)
    sm = sm.replace(f"<loc>{NEW}vov_top.html</loc>", f"<loc>{NEW}</loc>")
    open(os.path.join(out, "sitemap.xml"), "w", encoding="utf-8").write(sm)
    open(os.path.join(out, "robots.txt"), "w", encoding="utf-8").write(
        vov_ai.ROBOTS if public else "User-agent: *\nDisallow: /\n")
    cn = os.path.join(out, "CNAME")
    if "--no-cname" in sys.argv:
        if os.path.exists(cn): os.remove(cn)
    else: open(cn, "w").write("vov.jp\n")
    open(os.path.join(out, ".vov-build"), "w").write("scripts/build_vov_site.py で作ったフォルダの目印\n")
    open(os.path.join(out, ".nojekyll"), "w").write("")
    shutil.copy(os.path.join(SRC, "vov_assets", "favicon.ico"), os.path.join(out, "favicon.ico"))
    open(os.path.join(out, "404.html"), "w", encoding="utf-8").write(NOT_FOUND)
    vov_ai.run(out, vov_ai.load(os.path.join(SRC, "vov_assets", "vov-data.js")))      # AI と検索のための情報（llms.txt など）
    left = [p for p in os.listdir(out) if p.endswith(".html") and OLD in open(os.path.join(out, p), encoding="utf-8").read().replace(LIVE_DATA, "")]
    print("書き出し:", out, "／ 検索:", "公開" if public else "出ない設定のまま", "／ 古いアドレスが残ったページ:", left or "なし")

if __name__ == "__main__":
    main()
