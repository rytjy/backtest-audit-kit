
import os, re, glob, html
import markdown

ROOT = "/root/work/bak-site"
DOCS = os.path.join(ROOT, "docs")
GH = "https://github.com/rytjy/backtest-audit-kit"
BLOB = GH + "/blob/main/"

CASES = [
 dict(n=1,  f="case1_lookahead.md", cat="Look-ahead", metric="90.1% → 65.4%",
      t="The exit scanned the future on the entry bar",
      d="A perpetual strategy with a beautiful win rate produced almost nothing live. The exit logic decided stop or target by scanning forward bars at the moment of entry."),
 dict(n=2,  f="case2_withdrawal.md", cat="Accounting", metric="an order of magnitude",
      t="The bust path forgot cumulative withdrawals",
      d="Strategies configured to withdraw profits looked far worse than identical strategies without withdrawals. The liquidation path dropped wd_cum, so the multiple was computed on a smaller base."),
 dict(n=3,  f="case3_mdd_metric.md", cat="Metric definition", metric="53.1% reported",
      t="The circuit breaker reset the drawdown peak",
      d="A report said max drawdown 53.1% on an account that had nearly been wiped out. On resume, the engine reset the running peak — so the all-time-high drawdown was never measured."),
 dict(n=4,  f="case4_sample_inflation.md", cat="Statistics", metric="t = 15.60",
      t="5-minute bars faked the sample size",
      d="Hundreds of supposedly independent observations produced an enormous t-statistic. A dozen consecutive bars counted the same crash eleven times."),
 dict(n=5,  f="case5_cost_omission.md", cat="Costs", metric="+30% / 749 trips",
      t="A take-profit smaller than one round trip",
      d="A high-turnover strategy showed +30% over 83 days across 749 round trips. No fee, funding or slippage line existed anywhere in the loop."),
 dict(n=6,  f="case6_numeric_cancellation.md", cat="Numerics", metric="R² 0.6 vs 1.0",
      t="R² says 0.6 on a series whose correlation is 1.0",
      d="An expanding R² on a perfectly linear series returned 0.14–0.69. Two nearly equal ~1e4 numbers were subtracted to recover a ~1e-12 variance."),
 dict(n=7,  f="case7_onchain_yield.md", cat="On-chain yield", metric="8.44% APY claim",
      t="The APY you see vs the APY you get",
      d="A vault advertised 8.44% net APY. Sampling convertToAssets at past blocks gives what a holder actually earned — no indexer and no trust in the dashboard."),
 dict(n=8,  f="case8_label_semantics.md", cat="Data semantics", metric="0x median",
      t="A column changed meaning; four engines kept reading it",
      d="A migration moved ret_24h up 24 rows. Engines kept reading the old meaning, and the final backtest reported a median terminal wealth of 0x."),
 dict(n=9,  f="case9_backward_slice_false_positive.md", cat="Self-audit", metric="false positive",
      t="Our own look-ahead checker flagged a backward window",
      d="A rolling window ending today was reported as a future leak. The bug was in the checker: it tested both operands of Add independently."),
 dict(n=10, f="case10_bust_revival.md", cat="Simulation", metric="reset to 1%",
      t="The account that comes back from the dead",
      d="A one-line ruin guard reset a wiped account to 1% and let it keep trading. The bust vanished from the equity curve and later winners compounded from a stake that never existed."),
 dict(n=11, f="case11_multiplicity.md", cat="Multiplicity", metric="1,701 trials",
      t="A bar that measures the search, not the skill",
      d="1,701 setups were scored and an evidence bar promoted the survivors. The bar's denominator counted only setups that reached the gates, not everything that was tried."),
 dict(n=15, f="case15_c2_hypothetical_annualized.md", cat="External claim", metric="+90.2%",
      t="A +90.2% annualised claim, recomputed",
      d="A marketing email claimed +90.2% annualised. The monthly arithmetic checks out; the number is hypothetical, and a few months carry it."),
]

CSS = r"""
:root{--ink:#101820;--paper:#f6f3ec;--card:#fffdf8;--amber:#c8963e;--teal:#1f6f5c;--muted:#6e6a63;--line:#ddd6c8}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--teal);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:1120px;margin:0 auto;padding:0 28px}
header.hero{background:var(--ink);color:#fff;padding:64px 0 56px;border-bottom:6px solid var(--amber)}
.eyebrow{font-size:11px;letter-spacing:.18em;color:#c9c2b4;text-transform:uppercase}
h1{font:700 52px/1.05 Georgia,"Times New Roman",serif;margin:14px 0 12px;letter-spacing:-.01em}
.sub{font-size:19px;color:#e7dfd0;max-width:760px;margin:0}
.hero .links{margin-top:26px;display:flex;gap:18px;flex-wrap:wrap;font-size:14px}
.hero .links a{color:#fff;border-bottom:1px solid rgba(255,255,255,.35);padding-bottom:2px}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:var(--line);border-bottom:1px solid var(--line)}
.stat{background:var(--paper);padding:22px 24px}
.stat b{display:block;font:700 30px/1 Georgia,serif;color:var(--amber)}
.stat span{font-size:12px;color:var(--muted);letter-spacing:.04em}
main{padding:48px 0 72px}
.intro{display:flex;justify-content:space-between;gap:40px;align-items:flex-end;margin-bottom:34px;flex-wrap:wrap}
.intro h2{font:700 30px/1.15 Georgia,serif;margin:0 0 8px}
.intro p{margin:0;color:var(--muted);max-width:680px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.card{background:var(--card);border:1px solid var(--line);padding:22px 22px 18px;display:flex;flex-direction:column;min-height:250px}
.card:hover{border-color:var(--amber)}
.num{font:700 13px/1 Georgia,serif;color:var(--amber);letter-spacing:.08em}
.cat{display:inline-block;font-size:10px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);margin-top:10px}
.card h3{font:700 19px/1.25 Georgia,serif;margin:8px 0 10px}
.card p{font-size:13.5px;color:#3f3b35;margin:0 0 16px}
.metric{margin-top:auto;font:700 13px/1 "SFMono-Regular",Consolas,monospace;color:var(--teal);border-top:1px solid var(--line);padding-top:12px}
.metric span{color:var(--muted);font-weight:400;font-family:inherit}
footer{border-top:1px solid var(--line);padding:28px 0 48px;color:var(--muted);font-size:13px}
.note{background:#efe9dc;border-left:3px solid var(--amber);padding:16px 18px;font-size:13.5px;margin:34px 0 0;color:#3f3b35}
article{max-width:820px;margin:0 auto;padding:44px 0 72px}
article h1{font:700 38px/1.15 Georgia,serif;color:var(--ink)}
article h2{font:700 24px/1.25 Georgia,serif;margin-top:38px;border-top:1px solid var(--line);padding-top:22px}
article h3{font:700 19px/1.3 Georgia,serif;margin-top:26px}
article p,article li{color:#2a2723}
article code{background:#ece5d8;padding:1px 5px;font-size:.9em}
article pre{background:#141c24;color:#ece5d8;padding:16px 18px;overflow:auto;font-size:13px;line-height:1.55;border-left:3px solid var(--amber)}
article pre code{background:none;padding:0;color:inherit}
article table{border-collapse:collapse;width:100%;margin:18px 0;font-size:13.5px}
article th,article td{border-bottom:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
article th{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
article blockquote{border-left:3px solid var(--line);margin:18px 0;padding:2px 0 2px 16px;color:var(--muted)}
.topbar{background:var(--ink);color:#fff;padding:14px 0;font-size:13px}
.topbar .wrap{display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap}
.topbar a{color:#fff}
.crumb{color:#c9c2b4}
@media(max-width:900px){.grid{grid-template-columns:repeat(2,1fr)}.stats{grid-template-columns:repeat(2,1fr)}h1{font-size:38px}}
@media(max-width:600px){.grid{grid-template-columns:1fr}article h1{font-size:30px}}
"""

def rewrite_links(body):
    def rep(m):
        href = m.group(1)
        if re.match(r'^(https?:|mailto:|#)', href) or href.startswith('/'):
            return m.group(0)
        if href.endswith('.md'):
            return 'href="%s%s"' % (BLOB, href)
        return 'href="%s%s"' % (BLOB, href)
    return re.sub(r'href="([^"]+)"', rep, body)

def page(title, body, depth=0):
    prefix = "../" if depth else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="Twelve reproducible cases of backtests that lied: look-ahead, accounting, costs, statistics, semantics.">
<style>{CSS}</style></head>
<body>
<div class="topbar"><div class="wrap"><span class="crumb">Backtest case library</span><span><a href="{prefix}index.html">All cases</a> · <a href="{prefix}stories/index.html">Stories</a> · <a href="{GH}">GitHub</a> · <a href="https://pypi.org/project/backtest-audit-kit/">PyPI</a></span></div></div>
{body}
<footer><div class="wrap">MIT licensed. No signals, no return promises, no access to funds. Each case states its own scope and provenance.</div></footer>
</body></html>"""

os.makedirs(os.path.join(DOCS, "cases"), exist_ok=True)

cards = []
for c in CASES:
    src = os.path.join(ROOT, "cases", c["f"])
    raw = open(src, encoding="utf-8").read()
    title_m = re.search(r'^#\s+(.+)$', raw, re.M)
    title = title_m.group(1).strip() if title_m else c["t"]
    body_md = re.sub(r'^#\s+.+\n', '', raw, count=1)
    body_html = markdown.markdown(body_md, extensions=["fenced_code", "tables", "sane_lists"])
    body_html = rewrite_links(body_html)
    slug = re.sub(r'\.md$', '', c["f"])
    art = f"""<article>
<p class="eyebrow" style="color:#6e6a63">Case {c['n']} · {html.escape(c['cat'])}</p>
<h1>{html.escape(title)}</h1>
{body_html}
<p style="margin-top:40px"><a href="../index.html">← All cases</a> &nbsp;·&nbsp; <a href="{BLOB}cases/{c['f']}">Source on GitHub</a></p>
</article>"""
    open(os.path.join(DOCS, "cases", slug + ".html"), "w", encoding="utf-8").write(page(title, art, depth=1))
    cards.append(f"""<a class="card" href="cases/{slug}.html">
<div class="num">CASE {c['n']:02d}</div>
<div class="cat">{html.escape(c['cat'])}</div>
<h3>{html.escape(c['t'])}</h3>
<p>{html.escape(c['d'])}</p>
<div class="metric">{html.escape(c['metric'])} <span>— key number</span></div>
</a>""")

hero = f"""<header class="hero"><div class="wrap">
<div class="eyebrow">Backtest audit kit · public case library</div>
<h1>Twelve ways a backtest lies.</h1>
<p class="sub">Each case shows the mechanism, the number, and how to reproduce the finding. No signals. No return promises. Just checks.</p>
<div class="links"><a href="stories/index.html">Stories</a><a href="{GH}">Repository</a><a href="https://pypi.org/project/backtest-audit-kit/">pip install backtest-audit-kit</a><a href="{GH}/blob/main/PORTFOLIO.md">Portfolio</a></div>
</div></header>
<div class="stats"><div class="wrap" style="display:contents">
<div class="stat"><b>12</b><span>CASES</span></div>
<div class="stat"><b>4</b><span>DETERMINISTIC CHECKERS</span></div>
<div class="stat"><b>18</b><span>PASSING TESTS</span></div>
<div class="stat"><b>MIT</b><span>LICENSE</span></div>
</div></div>"""

main = f"""<main><div class="wrap">
<div class="intro"><div><h2>What is in the library</h2>
<p>Look-ahead, accounting, costs, metric definitions, statistics, numerics, on-chain yield and data semantics. Two entries are self-audits, including one where our own checker was wrong.</p></div></div>
<div class="grid">{''.join(cards)}</div>
<div class="note"><strong>Provenance.</strong> Cases are written from reproducible artefacts: code, CSVs, blocks, or a published table. Case 11 is a re-derivation from the target's own published output, not a local re-run; case 15 recomputes a marketing email's arithmetic. Each page states its scope at the top.</div>
</div></main>"""

open(os.path.join(DOCS, "index.html"), "w", encoding="utf-8").write(page("Backtest case library — twelve ways a backtest lies", hero + main))
print("built", len(CASES), "cases", "->", DOCS)
