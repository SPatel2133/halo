"""Render writeup/WRITEUP.md into a static HF Space (writeup/space/index.html + README.md)."""
import pathlib, markdown
here = pathlib.Path(__file__).parent
md = (here / "WRITEUP.md").read_text().replace("](space/", "](")  # images live next to index.html
import re
# Python-Markdown starts a list only after a blank line; GitHub does not need one. Add it before a list's first item.
md = re.sub(r"(?m)^(?!\s*(?:- |\d+\. )|\s*$|\|)(.+)\n(?=(?:- |\d+\. ))", r"\1\n\n", md)
body = markdown.markdown(md, extensions=["tables", "fenced_code"])
css = """body{max-width:860px;margin:2.5rem auto;padding:0 1.2rem;font:16px/1.6 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;color:#1b1f24}
h1{font-size:1.8rem;line-height:1.25}h2{margin-top:2.2rem;border-bottom:1px solid #e3e6ea;padding-bottom:.3rem}
table{border-collapse:collapse;margin:1rem 0;font-size:.92rem}th,td{border:1px solid #d6dae0;padding:.35rem .6rem;text-align:left;vertical-align:top}
th{background:#f4f6f8}code{background:#f4f6f8;padding:.1rem .3rem;border-radius:3px;font-size:.9em}pre{background:#f4f6f8;padding:.8rem;overflow-x:auto;border-radius:4px}pre code{padding:0}img{max-width:100%;margin:1rem 0}"""
html = f"<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Canary Shield</title><style>{css}</style></head><body>{body}</body></html>"
(here / "space" / "index.html").write_text(html)
(here / "space" / "README.md").write_text("---\ntitle: Canary Shield\nemoji: 🛡️\ncolorFrom: yellow\ncolorTo: gray\nsdk: static\npinned: false\nlicense: apache-2.0\n---\n\nCanary Shield write-up (Halo competition, ft-meta). The page is index.html.\n")
print("ok", len(html))
