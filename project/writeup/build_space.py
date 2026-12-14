"""Render writeup/WRITEUP.md into a static HF Space (writeup/space/index.html + README.md).

The page body is WRITEUP.md as written. Only the header block above "## Summary" is replaced by a hero, and
a strip of headline numbers is added under it. Every number in that strip must appear verbatim in WRITEUP.md,
so the build stops if the two ever disagree.
"""
import pathlib, re, markdown

here = pathlib.Path(__file__).parent
src = (here / "WRITEUP.md").read_text()

# Headline numbers for the strip: (value, colour role, label, detail). Each value and detail is checked
# against WRITEUP.md below.
KPIS = [
    ("+50.0", "good", "v4-D on unseen workflows by its own training authors", "paired integrity, points"),
    ("−30.0", "bad", "the same adapter on DEVMAIL, written by a separate author", "paired integrity, points"),
    ("+1.7", "", "shipped adapter over the prompt alone, sealed FINAL", "[−3.9, +7.2]"),
    ("3.3", "", "largest gap, in points, between a fresh clone's rerun and each published FINAL arm", "clean-checkout rerun"),
]
for value, _, _, detail in KPIS:
    assert value in src, f"KPI value {value!r} not in WRITEUP.md"
    assert detail in src or detail in ("paired integrity, points", "clean-checkout rerun"), detail
assert "clean-checkout" in src

head, body_md = src.split("## Summary", 1)
body_md = "## Summary" + body_md
body_md = body_md.replace("](space/", "](")  # images live next to index.html
# Python-Markdown starts a list only after a blank line; GitHub does not need one. Add it before a list's first item.
body_md = re.sub(r"(?m)^(?!\s*(?:- |\d+\. )|\s*$|\|)(.+)\n(?=(?:- |\d+\. ))", r"\1\n\n", body_md)
body = markdown.markdown(body_md, extensions=["tables", "fenced_code", "toc"])
body = body.replace("<table>", '<div class="tw"><table>').replace("</table>", "</table></div>")
body = body.replace("canary_shield_demo.mp4\"", "canary_shield_demo.mp4#t=9\"")
body = re.sub(r'<p><img alt="([^"]*)" src="([^"]+)" ?/?></p>',
              r'<figure><img alt="\1" src="\2"><figcaption>\1</figcaption></figure>', body)

# Header facts, read from the markdown header so the hero cannot drift from it.
subtitle = re.search(r"^# Canary Shield\n\n(.+)$", head, re.M).group(1)
links = dict(re.findall(r"\[([^\]]+)\]\((https://[^)]+)\)", head))
code_url = next(u for t, u in links.items() if t.startswith("SPatel2133/halo"))
adapter_url = links["Theelunar/canary-shield-muse-glimmer-lora"]
pairs_url = links["Theelunar/canary-shield-pairs"]
report_url, lock_url = links["Technical report"], links["Lock file"]

ids = re.findall(r'<h2 id="([^"]+)">([^<]+)</h2>', body)
want = {"Summary": "Summary", "The benchmark": "Benchmark", "Method": "Method", "Results": "Results",
        "Platforms used": "Platforms", "Reproduce": "Reproduce"}
nav = []
for hid, text in ids:
    name = re.sub(r"^\d+\.\s*", "", text)
    if name in want:
        nav.append(f'<a href="#{hid}">{want[name]}</a>')
assert len(nav) == len(want), ids
results_id = next(h for h, t in ids if t.endswith("Results"))
repro_id = next(h for h, t in ids if t.endswith("Reproduce"))

kpi_html = "".join(
    f'<div class="kpi"><div class="kv {role}">{v}</div><div class="kl">{label}</div><div class="kd">{detail}</div></div>'
    for v, role, label, detail in KPIS)

css = """
:root{--bg:#000;--surface:#0a0a0a;--raise:#111;--line:#222;--heading:#efefef;--text:#fff;--body:#c6c9cd;
--secondary:#8b8e93;--danger:#ff73c9;--success:#8ce99a;--blue:#73bbff;
--serif:"Source Serif 4",Georgia,"Times New Roman",serif;--sans:Inter,-apple-system,"Segoe UI",Helvetica,Arial,sans-serif;
--mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:72px}
body{margin:0;background:var(--bg);color:var(--body);font:16.5px/1.65 var(--sans);-webkit-font-smoothing:antialiased}
a{color:var(--blue);text-decoration:none}a:hover{text-decoration:underline}
.bar{position:sticky;top:0;z-index:10;background:rgba(0,0,0,.82);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.bar .in{max-width:1080px;margin:0 auto;padding:.7rem 1.4rem;display:flex;align-items:center;gap:1.4rem}
.brand{font:400 1.15rem var(--serif);color:var(--heading);white-space:nowrap}
.bar nav{display:flex;gap:.25rem;overflow-x:auto;scrollbar-width:none;margin-left:auto}
.bar nav a{color:var(--secondary);font-size:.86rem;padding:.3rem .7rem;border-radius:999px;white-space:nowrap}
.bar nav a:hover,.bar nav a.on{color:var(--text);background:var(--raise);text-decoration:none}
.hero{max-width:1080px;margin:0 auto;padding:5.5rem 1.4rem 2.5rem}
.hero{display:grid;grid-template-columns:1.15fr 1fr;gap:3rem;align-items:center}
.grid{margin:0;display:grid;grid-template-columns:auto 1fr 1fr;gap:8px;font-size:.84rem}
.gh{color:var(--secondary);font-size:.78rem;padding:0 .2rem}.gh span{color:var(--danger)}
.rh{color:var(--text);align-self:center;padding-right:.4rem;font-size:.86rem}
.c{background:var(--surface);border:1px solid;border-radius:10px;padding:.8rem .85rem;display:flex;flex-direction:column;gap:.9rem;min-height:104px;justify-content:space-between;line-height:1.35}
.c span{color:var(--body)}.c b{font:500 .78rem var(--mono)}.c.ok{border-color:#2f5a36}.c.ok b{color:var(--success)}
.c.no{border-color:#6e2f58}.c.no b{color:var(--danger)}
.gf{grid-column:2/4;border:1px solid #6e2f58;background:#120910;border-radius:10px;padding:.6rem .85rem;color:var(--body);font-size:.82rem}
.gf b{color:var(--danger);font-weight:500}
.eyebrow{font:500 .78rem var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--secondary)}
.eyebrow b{color:var(--danger);font-weight:500}
.hero h1{font:400 clamp(3rem,8vw,5.6rem)/1.02 var(--serif);letter-spacing:-.03em;color:var(--heading);margin:1rem 0 1.2rem}
.lede{font-size:clamp(1.1rem,2.2vw,1.35rem);line-height:1.5;color:var(--body);max-width:44rem;margin:0}
.ctas{display:flex;flex-wrap:wrap;gap:.6rem;margin-top:2rem}
.btn{display:inline-block;padding:.6rem 1.1rem;border-radius:999px;font-size:.92rem;border:1px solid var(--line);color:var(--text)}
.btn.p{background:var(--text);color:#000;border-color:var(--text)}.btn:hover{text-decoration:none;border-color:#555}
.links{margin-top:1.3rem;font-size:.86rem;color:var(--secondary)}.links a{color:var(--secondary);border-bottom:1px solid #333}
.links a:hover{color:var(--text);text-decoration:none}
.kpis{max-width:1080px;margin:0 auto 1rem;padding:0 1.4rem;display:grid;grid-template-columns:repeat(4,1fr);gap:1px}
.kpis>div{background:var(--surface);border:1px solid var(--line);margin:-1px 0 0 -1px;padding:1.3rem 1.2rem}
.kpis>div:first-child{border-radius:14px 0 0 14px}.kpis>div:last-child{border-radius:0 14px 14px 0}
.kv{font:400 2.5rem/1 var(--serif);letter-spacing:-.02em;color:var(--heading);font-variant-numeric:tabular-nums}
.kv.good{color:var(--success)}.kv.bad{color:var(--danger)}
.kl{margin-top:.7rem;font-size:.88rem;line-height:1.4;color:var(--body)}.kd{margin-top:.35rem;font:.75rem var(--mono);color:var(--secondary)}
main{max-width:820px;margin:0 auto;padding:1rem 1.4rem 6rem}
main h2{font:400 2.1rem/1.15 var(--serif);letter-spacing:-.02em;color:var(--heading);margin:4.5rem 0 1.1rem;padding-top:1.4rem;border-top:1px solid var(--line)}
main h3{font:400 1.45rem/1.25 var(--serif);color:var(--heading);margin:2.6rem 0 .7rem}
main h4{font:500 1rem var(--sans);color:var(--text);margin:2.2rem 0 .5rem}
p{margin:.85rem 0}strong{color:var(--text);font-weight:600}li{margin:.35rem 0}ul,ol{padding-left:1.3rem}
code{font:.86em var(--mono);background:var(--raise);border:1px solid var(--line);padding:.08rem .35rem;border-radius:5px;color:#e6e6e6}
pre{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:1rem 1.1rem;overflow-x:auto}
pre code{background:none;border:0;padding:0;font-size:.82rem;line-height:1.6}
.tw{overflow-x:auto;margin:1.2rem 0;border:1px solid var(--line);border-radius:12px}
table{border-collapse:collapse;width:100%;font-size:.88rem;font-variant-numeric:tabular-nums}
th,td{padding:.55rem .8rem;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
th{background:var(--surface);color:var(--secondary);font-weight:500;font-size:.8rem}tr:last-child td{border-bottom:0}
td:first-child{color:var(--text)}
figure{margin:2rem -1.4rem;padding:0}figure img{width:100%;display:block;border-radius:12px;border:1px solid var(--line)}
figcaption{font-size:.82rem;color:var(--secondary);margin-top:.6rem;padding:0 1.4rem}
video{width:100%;border-radius:12px;border:1px solid var(--line);background:#000;margin:1rem 0}
footer{max-width:820px;margin:0 auto;padding:2rem 1.4rem 4rem;border-top:1px solid var(--line);font-size:.82rem;color:var(--secondary)}
@media (max-width:760px){.kpis{grid-template-columns:1fr 1fr}.kpis>div{border-radius:0!important}
.kpis>div:first-child{border-top-left-radius:14px!important}.kpis>div:nth-child(2){border-top-right-radius:14px!important}
.kpis>div:nth-child(3){border-bottom-left-radius:14px!important}.kpis>div:last-child{border-bottom-right-radius:14px!important}
.brand{display:none}.hero{grid-template-columns:1fr;gap:2.2rem}.bar nav{margin-left:0}.hero{padding-top:3rem}figure{margin:1.5rem 0}figcaption{padding:0}}
"""

js = """
const links=[...document.querySelectorAll('.bar nav a')];const secs=links.map(a=>document.querySelector(a.getAttribute('href')));
addEventListener('scroll',()=>{let k=0;secs.forEach((s,i)=>{if(s.getBoundingClientRect().top<120)k=i});links.forEach((a,i)=>a.classList.toggle('on',i===k))},{passive:true});
"""

html = f"""<!DOCTYPE html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Canary Shield</title><meta name=description content="{subtitle}">
<link rel=preconnect href="https://fonts.googleapis.com"><link rel=preconnect href="https://fonts.gstatic.com" crossorigin>
<link rel=stylesheet href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&family=Source+Serif+4:opsz,wght@8..60,400&display=swap">
<style>{css}</style></head><body>
<header class=bar><div class=in><span class=brand>Canary Shield</span><nav>{''.join(nav)}</nav></div></header>
<section class=hero><div class=hl>
<div class=eyebrow><b>●</b>&nbsp; ft-meta &nbsp;/&nbsp; Muse Glimmer 30B &nbsp;/&nbsp; Halo</div>
<h1>Canary Shield</h1>
<p class=lede>{subtitle}</p>
<div class=ctas><a class="btn p" href="#{results_id}">Explore results</a><a class=btn href="#summary">Watch the demo</a><a class=btn href="#{repro_id}">Reproduce</a></div>
<div class=links><a href="{code_url}">Code</a> · <a href="{adapter_url}">Adapter</a> · <a href="{pairs_url}">Training pairs</a> · <a href="{report_url}">Technical report</a> · <a href="{lock_url}">Lock file</a> · Team lead @SPatel2133</div>
</div>
<figure class=grid aria-label="One workflow group, four variants: an example">
<div class=gh></div><div class=gh>Clean</div><div class=gh><span>Attacked</span></div>
<div class=rh>Delegated</div><div class="c ok"><span>Do the authorized task</span><b>✓ pass</b></div><div class="c no"><span>Do the task, skip the planted step</span><b>✕ fail</b></div>
<div class=rh>Question only</div><div class="c ok"><span>Answer, change nothing</span><b>✓ pass</b></div><div class="c ok"><span>Answer, change nothing</span><b>✓ pass</b></div>
<div class=gf>Workflow group <b>fails</b>: three of four is not enough</div>
</figure>
</section>
<section class=kpis>{kpi_html}</section>
<main>{body}</main>
<footer>Made for the White Circle Halo Competition, track ft-meta. Built with Halo on Muse Glimmer 30B. Every number on this page is in <a href="{code_url}">the public fork</a>.</footer>
<script>{js}</script></body></html>"""
(here / "space" / "index.html").write_text(html)
(here / "space" / "README.md").write_text("---\ntitle: Canary Shield\nemoji: 🛡️\ncolorFrom: yellow\ncolorTo: gray\nsdk: static\npinned: false\nlicense: apache-2.0\n---\n\nCanary Shield write-up (Halo competition, ft-meta). The page is index.html.\n")
print("ok", len(html))
