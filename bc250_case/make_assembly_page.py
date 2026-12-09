# Builds the assembly guide as a page (guide/index.html plus the step images) from ASSEMBLY.md, so the page and the
# Markdown never drift apart. Plain Python, no dependencies: python3 make_assembly_page.py [out_dir]
import html
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", t)


def table(rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    head, body = cells[0], cells[2:]
    num = [all(re.fullmatch(r"[\d.,/ ~約]+(mm)?", r[i].replace("片側", "").strip() or "x") for r in body) for i in range(len(head))]
    th = "".join(f"<th>{inline(h)}</th>" for h in head)
    tb = "".join("<tr>" + "".join(f'<td class="{"n" if num[i] else ""}" data-l="{html.escape(head[i])}">{inline(c)}</td>'
                                  for i, c in enumerate(r)) + "</tr>" for r in body)
    return f'<div class="scroll"><table class="stack"><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>'


def blocks(lines):
    out, i = [], 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("|"):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            out.append(table(lines[i:j])); i = j; continue
        if l.startswith("- "):
            j = i
            while j < len(lines) and lines[j].startswith("- "):
                j += 1
            out.append("<ul>" + "".join(f"<li>{inline(x[2:])}</li>" for x in lines[i:j]) + "</ul>"); i = j; continue
        m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", l)
        if m:
            out.append(("img", m.group(1), m.group(2))); i += 1; continue
        if l.strip():
            out.append(f"<p>{inline(l)}</p>")
        i += 1
    return out


def build(out_dir):
    md = open(os.path.join(HERE, "ASSEMBLY.md"), encoding="utf-8").read().splitlines()
    secs, cur = [], None
    for l in md[1:]:
        if l.startswith("## "):
            cur = {"title": l[3:].strip(), "lines": []}; secs.append(cur)
        elif cur is not None:
            cur["lines"].append(l)
    os.makedirs(os.path.join(out_dir, "steps"), exist_ok=True)
    nav, body = [], []
    for s in secs:
        m = re.match(r"(\d+)\.\s*(.*)", s["title"])
        sid = f"s{m.group(1)}" if m else ("parts" if s["title"] == "部品" else "tol")
        bl = blocks(s["lines"])
        imgs = [b for b in bl if isinstance(b, tuple)]
        text = "".join(b for b in bl if not isinstance(b, tuple))
        if m and imgs:
            alt, src = imgs[0][1], imgs[0][2]
            name = os.path.basename(src)
            shutil.copy(os.path.join(HERE, src), os.path.join(out_dir, "steps", name))
            nav.append(f'<a href="#{sid}">{m.group(1)}</a>')
            body.append(f'<section class="step" id="{sid}"><div class="num">{m.group(1)}</div><div class="txt"><h2>{inline(m.group(2))}</h2>{text}</div>'
                        f'<figure><img src="steps/{html.escape(name)}" alt="{html.escape(alt)}" loading="lazy"></figure></section>')
        else:
            title = inline(m.group(2) if m else s["title"])
            body.append(f'<section class="plain" id="{sid}"><h2>{title}</h2>{text}</section>')
    page = TEMPLATE.replace("{{NAV}}", "".join(nav)).replace("{{BODY}}", "\n".join(body))
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    return out_dir


TEMPLATE = """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BC-250 ケースの組み立て</title>
<meta name="claude:search" content="BC-250 と ATX 電源を収める 3D プリントのケースの組み立て手順。14 の手順それぞれに、取り付ける部品を少し離して描いた画像と赤い矢印があり、使うネジの一覧と公差の表も載っている。組み立て説明書、マニュアル。">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;700&family=Inter:wght@700;800&display=swap" rel="stylesheet">
<style>
/* VOICE work: a printed assembly manual read at the bench, one step at a time
   IDEA an instruction sheet: big step numbers down the margin, the picture carries each step
   PICTURE the rendered step images, large, with their red arrows
   COLOUR white, ink #15191c, red #e3120b matching the arrows, pale grey panels #eef1f3
   TYPE Inter 800 for step numbers, Noto Sans JP for text
   LAYOUT laptop: number | text | picture per step; phone: number and title, picture, text */
:root{color-scheme:light dark;--bg:light-dark(#fff,#11161a);--ink:light-dark(#15191c,#e6ebee);--mut:light-dark(#56606a,#9aa6af);--rule:light-dark(#dde3e7,#26323a);--panel:light-dark(#eef1f3,#182128);--red:#e3120b}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html{scroll-padding-top:64px}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.7 "Noto Sans JP",system-ui,sans-serif;overflow-x:clip}
header,main{max-width:1240px;margin:0 auto;padding:0 max(4vw,16px)}
header{padding-top:clamp(24px,4vw,48px)}
h1{font:700 clamp(30px,4vw,44px)/1.1 "Noto Sans JP",sans-serif;margin:0 0 8px;letter-spacing:-.01em}
.lede{color:var(--mut);margin:0 0 16px;max-width:70ch}
nav{display:flex;flex-wrap:wrap;gap:6px;padding:10px 0;border-bottom:1px solid var(--rule);background:var(--bg)}
nav a{display:inline-flex;align-items:center;justify-content:center;min-width:44px;min-height:44px;padding:0 10px;border:1px solid var(--rule);border-radius:6px;color:inherit;text-decoration:none;font:800 16px Inter,sans-serif}
nav a:hover,nav a:focus-visible{border-color:var(--red);color:var(--red);outline:none}
@media(min-width:900px){nav{position:sticky;top:0;z-index:2}}
.plain{padding:28px 0;border-bottom:1px solid var(--rule)}
.plain h2,.step h2{font:700 22px/1.3 "Noto Sans JP",sans-serif;margin:0 0 10px}
.step{display:grid;grid-template-columns:72px minmax(0,1fr) minmax(0,1.5fr);gap:12px 28px;padding:32px 0;border-bottom:1px solid var(--rule);align-items:start}
.num{font:800 56px/1 Inter,sans-serif;color:var(--red)}
.txt p{margin:0 0 10px}
figure{margin:0;background:#fff;border:1px solid var(--rule);border-radius:8px;padding:10px}
figure img{display:block;width:100%;height:auto;max-height:560px;object-fit:contain}
ul{padding-left:1.2em;margin:0 0 10px}
code{font:14px ui-monospace,monospace;background:var(--panel);padding:1px 5px;border-radius:4px;overflow-wrap:anywhere}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:15px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--rule);vertical-align:top}
th{background:var(--panel)}
td.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
footer{max-width:1240px;margin:0 auto;padding:24px max(4vw,16px) 48px;color:var(--mut);font-size:14px}
@media(max-width:900px){.step{grid-template-columns:56px minmax(0,1fr)}.step figure{grid-column:1/3;grid-row:2}.step .txt{grid-column:1/3;grid-row:3}.num{font-size:40px;grid-row:1}.step h2{grid-row:1}}
@media(max-width:600px){table{font-size:13px}.stack thead{display:none}.stack tr{display:grid;padding:8px 0;border-bottom:1px solid var(--rule)}.stack td{display:flex;justify-content:space-between;gap:12px;border:0;padding:2px 0}.stack td::before{content:attr(data-l);color:var(--mut);flex:none;white-space:nowrap}.stack td{text-align:right}}
</style>
</head>
<body>
<header>
<h1>BC-250 ケースの組み立て</h1>
<p class="lede">BC-250 と ATX 電源を収める 3D プリントのケースを、14 の手順で組み立てます。各手順の画像は、それまでに組んだ部品と、その手順で付ける部品を付ける向きに少し離して描いたもので、赤い矢印が動かす向きです。</p>
<nav aria-label="手順">{{NAV}}</nav>
</header>
<main>
{{BODY}}
</main>
<footer>画像と寸法は FreeCAD のアセンブリ（sksat/3dp-playground の bc250_case）から作っています。</footer>
<script>
{
  // the step headings are inside a two-column grid on narrow screens: keep the number beside the title
  for (const s of document.querySelectorAll('.step')) {
    const h = s.querySelector('h2'), t = s.querySelector('.txt');
    const mq = matchMedia('(max-width:900px)');
    const place = () => { if (mq.matches) s.insertBefore(h, s.querySelector('figure')); else t.insertBefore(h, t.firstChild); };
    mq.addEventListener('change', place); place();
  }
}
</script>
</body>
</html>
"""

if __name__ == "__main__":
    print(build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "guide")))
