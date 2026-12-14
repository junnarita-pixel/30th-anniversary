#!/usr/bin/env python3
"""vov.jp の公開用フォルダに、検索エンジンと AI が読むための情報を入れる（build_vov_site.py から呼ばれる）

  python3 scripts/vov_ai.py <公開用フォルダ> [vov-data.js の場所か URL]

することは3つ。どれも、サイトに載っている文だけを使い、新しい文は作らない。
  1. お知らせ・イベント・活動レポートを、ページの HTML にも書いておく（プログラムを動かさない AI のため。
     ふつうのブラウザでは、ページの中のプログラムが同じ場所を最新の内容に並べ直す）
  2. 入会案内の「よくある質問」を、機械が読める形（FAQPage）でも入れる
  3. llms.txt（AI 向けの案内）を作る
"""
import datetime, html, json, os, re, sys, urllib.request

BASE = "https://vov.jp/"
W = "月火水木金土日"
JST = datetime.timezone(datetime.timedelta(hours=9))
esc = lambda t: html.escape(str(t or ""), quote=True).replace("&#x27;", "'")

def load(src):
    s = urllib.request.urlopen(src, timeout=30).read().decode("utf-8") if src.startswith("http") else open(src, encoding="utf-8").read()
    dec = json.JSONDecoder()
    out = {m[1]: dec.raw_decode(s, m.end())[0] for m in re.finditer(r"^\s*(info|events|posts|changes):\s*(?=\[)", s, re.M)}
    if not {"info", "events", "posts"} <= set(out): sys.exit("vov-data.js を読み取れません：" + str(list(out)))
    return out

def real(t):      # 「テストテスト」だけの本文は、書きかけなので使わない
    t = str(t or "").strip()
    return "" if re.fullmatch(r"(テスト|test|\s)+", t, re.I) else t

def ymd(d):
    x = datetime.date.fromisoformat(d); return f"{x:%Y.%m.%d}（{W[x.weekday()]}）"

def plain(h):
    h = re.sub(r"<(script|style).*?</\1>|<!--.*?-->", "", h, flags=re.S)
    h = re.sub(r"<br\s*/?>", "\n", h); t = html.unescape(re.sub(r"<[^>]+>", "", h))
    return "\n".join(re.sub(r"[ \t　]+", " ", x).strip() for x in t.split("\n") if x.strip())

def put(path, elid, inner):      # id の付いた空の入れ物に中身を入れる。前に入れたものは入れ替える
    s = open(path, encoding="utf-8").read(); s = re.sub(r"<!--pre-->.*?<!--/pre-->", "", s, flags=re.S) if elid is None else s
    if elid:
        s, n = re.subn(r'(<div\b[^>]*\bid="' + elid + r'"[^>]*>)(</div>)', lambda m: m[1] + "<!--pre-->" + inner + "<!--/pre-->" + m[2], s)
        if n != 1: sys.exit(f"{path} に空の #{elid} が見つかりません（{n}）")
    open(path, "w", encoding="utf-8").write(s)

def notice_card(it):
    when = "　".join(x for x in (it.get("time"), it.get("place")) if x); body = real(it.get("body")); text = real(it.get("text"))
    if body and text and re.sub(r"\s", "", body).startswith(re.sub(r"\s", "", text)): text = ""
    kind = it["kind"] == "notice"
    return (f'<a class="info-card{" has-img" if it.get("image") else ""}" href="vov_news.html#{esc(it["id"])}">'
            + (f'<div class="info-ph has-img"><img src="{esc(it["image"])}" alt="{esc(it["title"])}" loading="lazy" decoding="async"></div>' if it.get("image") else "")
            + f'<div class="info-body"><div class="info-meta"><span class="info-tag{" notice" if kind else ""}">{esc(it.get("tag") or ("お知らせ" if kind else "イベント"))}</span><span class="info-date">{ymd(it["date"])}</span></div>'
            + f'<h3 class="info-title">{esc(it["title"])}</h3>' + (f'<p class="info-when">{esc(when)}</p>' if when else "")
            + "".join(f'<p class="info-text">{esc(x)}</p>' for x in (text, body) if x) + "</div></a>")

def post_card(it):
    return (f'<a class="post" href="vov_posts.html#{esc(it["id"])}"><div class="post-img">'
            + (f'<img src="{esc(it["image"])}" alt="{esc(it["title"])}" loading="lazy" decoding="async">' if it.get("image") else "")
            + f'</div><div class="post-body"><span class="post-date">{it["date"].replace("-", ".")}</span><h3 class="post-title">{esc(it["title"])}</h3><p class="post-ex">{esc(real(it.get("text")) or real(it.get("body")))}</p></div></a>')

def run(out, data):
    P = lambda f: os.path.join(out, f); R = lambda f: open(P(f), encoding="utf-8").read()
    today = datetime.datetime.now(JST).date().isoformat()
    items = [dict(x, kind="notice") for x in data["info"]] + [dict(x, kind="event") for x in data["events"]]
    items = [x for x in items if x.get("date")]
    coming = sorted((x for x in items if x["date"] >= today), key=lambda x: x["date"]); past = sorted((x for x in items if x["date"] < today), key=lambda x: x["date"], reverse=True)
    posts = sorted(data["posts"], key=lambda x: x["date"], reverse=True)
    for f in ("index.html", "vov_news.html", "vov_posts.html"): put(P(f), None, "")
    put(P("vov_news.html"), "news-items", "".join(map(notice_card, coming + past)))
    put(P("index.html"), "info-list", "".join(map(notice_card, (coming + [x for x in past if x["kind"] == "notice"])[:4])))
    put(P("vov_posts.html"), "posts-g", "".join(map(post_card, posts))); put(P("index.html"), "top-posts", "".join(map(post_card, posts[:3])))

    j = R("vov_join.html"); faq = [(plain(q), plain(a)) for q, a in re.findall(r'<div class="fq">(.*?)</div><div class="fa">(.*?)</div>', j, re.S)]
    faq = [(re.sub(r"^Q\.\s*", "", q), a) for q, a in faq]
    if not faq: sys.exit("入会案内の「よくある質問」を読み取れません")
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
    j = re.sub(r'<script type="application/ld\+json" id="ld-faq">.*?</script>\n?', "", j, flags=re.S)
    open(P("vov_join.html"), "w", encoding="utf-8").write(j.replace("</head>", '<script type="application/ld+json" id="ld-faq">' + json.dumps(ld, ensure_ascii=False) + "</script>\n</head>", 1))

    sc, ab, hi, top = R("vov_schedule.html"), R("vov_about.html"), R("vov_history.html"), R("index.html")
    desc = lambda h: html.unescape(re.search(r'<meta name="description" content="([^"]*)"', h)[1]); title = lambda h: html.unescape(re.search(r"<title>(.*?)</title>", h, re.S)[1]).split("|")[0].strip()
    one = lambda h: re.sub(r"\s*\n\s*", "。", plain(h)).replace("。。", "。")
    reh = [(plain(re.sub(r"<span.*?</span>", "", n)), plain(d).replace("\n", "　")) for n, d in re.findall(r'<div class="reh-body">\s*<h3>(.*?)</h3>\s*<p>(.*?)</p>', sc, re.S)]
    acc = [(plain(n), plain(d).replace("\n", "　")) for n, d in re.findall(r'<div class="access-info">.*?<h3>(.*?)</h3>\s*<p class="access-t">(.*?)</p>', sc, re.S)]
    fee = one(re.search(r'<p class="fee-desc">(.*?)</p>', sc, re.S)[1])
    led = [(plain(r), plain(n), plain(e)) for r, n, e in re.findall(r'leader-role">(.*?)</p>\s*<h3 class="leader-name">(.*?)</h3>\s*<p class="leader-en">(.*?)</p>', ab, re.S)]
    his = [(plain(y), one(t)) for y, t in re.findall(r'<div class="tl-year">(.*?)</div>\s*(.*?)(?=<div class="tl-year">|</section>)', hi, re.S)]
    his = [(y, re.split(r"。?各年の写真は", t)[0]) for y, t in his]
    step = [(plain(n), one(d)) for n, d in re.findall(r'<div class="st-b"><h3>(.*?)</h3>(.*?)</div>\s*</div>', j, re.S)]
    for k, v in {"リハーサル": reh, "会場": acc, "指導者": led, "歩み": his, "入会までの流れ": step}.items():
        if not v: sys.exit(f"llms.txt に使う「{k}」を読み取れません。ページの作りが変わっていないか見てください")
    def ev(it):
        b = " ".join(x for x in (real(it.get("text")), real(it.get("body"))) if x)
        return f"- {ymd(it['date'])} {it['title'].strip()}" + "".join("／" + it[k] for k in ("time", "place") if it.get(k)) + (f"：{re.sub(chr(92) + 's+', ' ', b)[:220]}" if b else "")
    pages = [("vov_about.html", ab), ("vov_schedule.html", sc), ("vov_join.html", j), ("vov_news.html", R("vov_news.html")), ("vov_posts.html", R("vov_posts.html")), ("vov_gallery.html", R("vov_gallery.html")), ("vov_history.html", hi), ("vov_contact.html", R("vov_contact.html"))]
    L = ["# Voices of Vision（VOV）", "", "> " + desc(top), "", "## 基本の情報", "- 名前：Voices of Vision（略称 VOV）", "- 種類：名古屋のゴスペルクワイア（合唱団）", "- 公式サイト：" + BASE,
         *[f"- {r}：{n}（{e}）" for r, n, e in led], "- 会費：" + fee, "- お問い合わせ・体験申込：" + BASE + "vov_contact.html", "- YouTube：https://www.youtube.com/@voicesofvisionofficial442", "- Facebook：https://www.facebook.com/Voices.of.Vision/",
         "", "## リハーサル", *[f"- {n}：{d}" for n, d in reh], "- 日程は変更になる場合があります。最新の日程：" + BASE + "vov_schedule.html#mcal", "", "## 会場", *[f"- {n}：{d}" for n, d in acc],
         "", "## 入会までの流れ", *[f"{i}. {n}：{d}" for i, (n, d) in enumerate(step, 1)], "", "## よくある質問", *[x for q, a in faq for x in (f"- Q. {q}", "  A. " + a.replace("\n", " "))],
         "", "## これからのイベント・お知らせ（" + today + " の時点）", *(map(ev, coming) if coming else ["- いまお知らせできるものはありません"]), "- 最新の一覧：" + BASE + "vov_news.html",
         "", "## 最近の活動レポート", *map(ev, posts[:5]), "- 一覧：" + BASE + "vov_posts.html", "", "## VOVの歩み", *[f"- {y}：{t}" for y, t in his],
         "", "## ページ", f"- [トップ]({BASE})：{desc(top)}", *[f"- [{title(h)}]({BASE}{f})：{desc(h)}" for f, h in pages], ""]
    open(P("llms.txt"), "w", encoding="utf-8").write("\n".join(L))

ROBOTS = """User-agent: *
Allow: /

# AI の検索と要約のロボットも歓迎（引用・要約の対象になるため）
""" + "".join(f"User-agent: {x}\nAllow: /\n" for x in ("GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot-Extended")) + """
Sitemap: https://vov.jp/sitemap.xml
"""

if __name__ == "__main__":
    if len(sys.argv) < 2: print(__doc__); sys.exit(2)
    out = sys.argv[1]; run(out, load(sys.argv[2] if len(sys.argv) > 2 else os.path.join(out, "vov_assets", "vov-data.js"))); print("AI と検索のための情報を入れました：", out)
