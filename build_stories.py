#!/usr/bin/env python3
"""Build the public stories index from the three 2026-12-12 story notes."""
import os, html, re
import markdown

ROOT = "/root/work/bak-site"
DOCS = os.path.join(ROOT, "docs")
OUT = os.path.join(DOCS, "stories")
SRC = "/root/.openclaw/workspace/outreach"
GH_PROFILE = "https://github.com/rytjy"
GH_KIT = "https://github.com/rytjy/backtest-audit-kit"
BLOB = GH_KIT + "/blob/main/"

CSS = """
:root{--ink:#101820;--paper:#f6f3ec;--card:#fffdf8;--amber:#c8963e;--teal:#1f6f5c;--muted:#6e6a63;--line:#ddd6c8}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.7 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans SC",Arial,sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--teal);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:880px;margin:0 auto;padding:0 28px}
.topbar{background:var(--ink);color:#c9c2b4;font-size:13px;padding:10px 0}
.topbar .wrap{display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap}
.topbar a{color:#fff;opacity:.85}
header.hero{background:var(--ink);color:#fff;padding:56px 0 48px;border-bottom:6px solid var(--amber)}
.eyebrow{font-size:11px;letter-spacing:.18em;color:#c9c2b4;text-transform:uppercase}
h1{font:700 44px/1.1 Georgia,"Songti SC","Times New Roman",serif;margin:14px 0 14px;letter-spacing:-.01em}
.sub{font-size:18px;color:#e7dfd0;max-width:720px;margin:0}
main{padding:48px 0 72px}
.grid{display:grid;grid-template-columns:1fr;gap:18px}
.card{display:block;background:var(--card);border:1px solid var(--line);padding:24px 26px}
.card:hover{border-color:var(--amber)}
.card .kicker{font-size:11px;letter-spacing:.14em;color:var(--muted);text-transform:uppercase}
.card h2{font:700 24px/1.25 Georgia,"Songti SC",serif;margin:8px 0 8px;color:var(--ink)}
.card p{margin:0 0 10px;color:#3c3a36}
.card .metric{font:600 13px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--teal)}
footer{border-top:1px solid var(--line);padding:26px 0 40px;color:var(--muted);font-size:13px}
article{max-width:760px;margin:0 auto;padding:44px 0 60px}
article h1{color:var(--ink);font-size:36px;margin:10px 0 18px}
article h2{font:700 24px/1.3 Georgia,"Songti SC",serif;margin:36px 0 10px}
article p,article li{color:#2c2a27}
article blockquote{margin:0 0 22px;padding:14px 18px;background:#efe9dc;border-left:4px solid var(--amber);color:#3c3a36}
article blockquote p{margin:0 0 6px;font-size:15px}
article table{border-collapse:collapse;width:100%;margin:14px 0 22px;font-size:14px}
article th,article td{border:1px solid var(--line);padding:7px 10px;text-align:left}
article th{background:#efe9dc}
article code{font:13px/1.5 ui-monospace,SFMono-Regular,Menlo,monospace;background:#efe9dc;padding:1px 5px}
article pre{background:var(--ink);color:#e7dfd0;padding:16px 18px;overflow-x:auto;font-size:13px;line-height:1.5}
article pre code{background:none;padding:0;color:inherit}
article hr{border:none;border-top:1px solid var(--line);margin:32px 0}
.backlink{margin-top:44px;font-size:14px}
"""

def page(title, body, desc=""):
    return f"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<style>{CSS}</style>
</head><body>
<div class="topbar"><div class="wrap"><span>Stories · rytjy</span><span><a href="../index.html">Case library</a> · <a href="{GH_PROFILE}">GitHub</a></span></div></div>
{body}
<footer><div class="wrap">Written from reproducible artefacts: public issues, merged pull requests, and a released package. Each page states its scope at the top. · <a href="../index.html">Backtest case library</a></div></footer>
</body></html>"""

STORIES = [
    dict(slug="x402-4281", f="STORIES_20261212_x402_4281.md",
         kicker="协议缺陷 · 报告 → 修复合并",
         card="x402 的 amount 字段声明为 str 却从不校验：三种输入抛裸 ValueError，另外三种被静默接受。报告 #4281，修复 #4291 于次日合并。",
         metric="#4281 → #4291 · 2 种失败模式 · 1 个字段"),
    dict(slug="polars-anta-75", f="STORIES_20261212_polars_anta_75.md",
         kicker="开源贡献 · PR 合并",
         card="给 polars-anta 补上 Ledoit-Wolf 解析非线性收缩（QIS）。固定种子 Monte Carlo：Frobenius 误差与条件数同时低于样本协方差和线性收缩。",
         metric="c=0.5：误差 0.3887→0.2686 · 条件数 217.3→24.4"),
    dict(slug="perp-pnl", f="STORIES_20261212_perp_pnl.md",
         kicker="工具 · 公开可跑",
         card="把成交与资金费喂进一个独立账本，逐笔对账交易所的 closedPnl。真实 Hyperliquid 账单 236 fills、43 条资金费，差额定在 0.01 USDT。",
         metric="236 fills · 43 funding · 0.01 USDT 容差"),
]

cards = []
for s in STORIES:
    cards.append(f"""<a class="card" href="{s['slug']}.html">
<div class="kicker">{html.escape(s['kicker'])}</div>
<h2>{html.escape(s['card'].split('。')[0])}</h2>
<p>{html.escape(s['card'])}</p>
<div class="metric">{html.escape(s['metric'])}</div>
</a>""")

index_body = f"""<header class="hero"><div class="wrap">
<div class="eyebrow">Notes from the work · three verifications</div>
<h1>三件事：找到、修好、能证明。</h1>
<p class="sub">每一页只讲一个具体问题：机制是什么、证据是什么、边界在哪。没有收益承诺，没有“更稳”这种形容词。</p>
</div></header>
<main><div class="wrap"><div class="grid">{''.join(cards)}</div></div></main>"""

os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(
    page("Stories — three verifications", index_body,
         "Three concrete engineering stories: an x402 amount-validation defect, a covariance shrinkage PR, and an independent PnL reconciliation tool."))

for s in STORIES:
    raw = open(os.path.join(SRC, s["f"]), encoding="utf-8").read()
    title = raw.splitlines()[0].lstrip("# ").strip()
    body_md = "\n".join(raw.splitlines()[1:]).strip()
    body_html = markdown.markdown(body_md, extensions=["fenced_code", "tables", "sane_lists"])
    art = f"""<div class="wrap"><article>
<p class="eyebrow" style="color:#6e6a63">{html.escape(s['kicker'])}</p>
<h1>{html.escape(title)}</h1>
{body_html}
<p class="backlink"><a href="index.html">← 全部三篇</a> &nbsp;·&nbsp; <a href="{GH_PROFILE}">GitHub</a></p>
</article></div>"""
    open(os.path.join(OUT, s["slug"] + ".html"), "w", encoding="utf-8").write(
        page(title + " · Stories", art, s["card"]))

print("built", len(STORIES), "stories ->", OUT)
