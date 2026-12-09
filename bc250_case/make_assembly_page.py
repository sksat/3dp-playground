# Builds the assembly guide as a page (guide/index.html plus the step images) from ASSEMBLY.md, so the page and the
# Markdown never drift apart. Plain Python, no dependencies: python3 make_assembly_page.py [out_dir]
import html
import json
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
                        f'<figure data-step="{int(m.group(1)) - 1}"><div class="tabs" role="tablist"><button type="button" role="tab" aria-selected="true" data-v="img">画像</button>'
                        f'<button type="button" role="tab" aria-selected="false" data-v="3d">3D で見る</button></div>'
                        f'<img src="steps/{html.escape(name)}" alt="{html.escape(alt)}" loading="lazy"><div class="v3d" hidden></div></figure></section>')
        elif sid == "tol" and os.path.exists(os.path.join(out_dir, "clearance.json")):
            fits = json.load(open(os.path.join(out_dir, "clearance.json"), encoding="utf-8"))
            cards = "".join(f'<figure class="fit"><img src="clearance/{html.escape(f["id"])}.svg" alt="{html.escape(f["title"])} の断面" loading="lazy">'
                            f'<figcaption><b>{html.escape(f["title"])}</b><span class="clr">{html.escape(f["clearance"])}</span>'
                            f'<span class="why">{html.escape(f["why"])}。{html.escape(f["plane"])}</span></figcaption></figure>' for f in fits)
            body.append(f'<section class="plain" id="{sid}"><h2>すき間（公差）</h2><p class="lede2">かみ合う部品を、その場所で切った断面です。灰色がケース、'
                        f'青がもう一方の部品で、間の白い帯がすき間。左下の赤い線が 1 mm です。</p><div class="fits">{cards}</div></section>')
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
<meta name="claude:search" content="BC-250 と ATX 電源を収める 3D プリントのケースの組み立て手順。14 の手順それぞれに、取り付ける部品を少し離して描いた画像と赤い矢印があり、3D で回して見ることもできる。使うネジの一覧と、すき間を断面で見せる図も載っている。組み立て説明書、マニュアル。">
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
figure{margin:0;background:#fff;border:1px solid var(--rule);border-radius:8px;padding:10px;position:relative}
.tabs{display:flex;gap:6px;margin-bottom:8px}
.tabs button{font:inherit;font-size:14px;min-height:36px;padding:0 12px;border:1px solid var(--rule);border-radius:6px;background:#fff;color:#15191c;cursor:pointer}
.tabs button[aria-selected=true]{border-color:var(--red);color:var(--red);font-weight:700}
.tabs button:focus-visible{outline:2px solid var(--red);outline-offset:2px}
.v3d{position:relative;height:min(62vh,520px);background:#f4f6f7;border-radius:6px;overflow:hidden}
.v3d canvas{display:block;width:100%;height:100%}
.v3d .bar{position:absolute;left:8px;right:8px;bottom:8px;display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;font-size:14px;color:#15191c}
.v3d .bar label{display:flex;gap:8px;align-items:center;background:rgba(255,255,255,.9);padding:4px 10px;border-radius:6px}
.v3d .bar button{font:inherit;font-size:14px;min-height:36px;padding:0 12px;border:1px solid #cfd6db;border-radius:6px;background:#fff;color:#15191c;cursor:pointer}
.v3d .msg{position:absolute;inset:0;display:grid;place-items:center;color:#56606a;font-size:14px}
input[type=range]{accent-color:var(--red);width:150px}
.lede2{color:var(--mut);max-width:70ch}
.fits{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px}
.fit img{width:100%;height:auto;display:block;border-radius:4px}
.fit figcaption{display:grid;gap:2px;margin-top:8px;font-size:14px}
.fit .clr{font:800 18px Inter,sans-serif;color:var(--red)}
.fit .why{color:#56606a}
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
<script>
{
// 3D view of each step: the model (model.json, case coordinates in mm, Z up) loads on the first "3D" click
const LIB = ["https://cdn.jsdelivr.net/npm/three@0.147.0/build/three.min.js",
             "https://cdn.jsdelivr.net/npm/three@0.147.0/examples/js/controls/OrbitControls.js"];
let ready = null, M = null, R = null, cur = -1;
const load = src => new Promise((res, rej) => { const s = document.createElement("script"); s.src = src; s.onload = res; s.onerror = rej; document.head.append(s); });
async function fetchModel(msg) {
  const r = await fetch("model.json");
  const rd = r.body.getReader(); const parts = []; let n = 0;
  for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; msg.textContent = `モデルを読み込んでいます… ${(n / 1e6).toFixed(1)} MB`; }
  const b = new Uint8Array(n); let o = 0; for (const p of parts) { b.set(p, o); o += p.length; }
  return JSON.parse(new TextDecoder().decode(b));
}
const dec = (s, T) => { const bin = atob(s); const u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return new T(u.buffer); };
function init(msg) {
  if (!ready) ready = (async () => {
    for (const s of LIB) await load(s);
    M = await fetchModel(msg);
    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.setClearColor(0xf4f6f7);
    const scene = new THREE.Scene();
    const cam = new THREE.PerspectiveCamera(30, 1, 1, 5000); cam.up.set(0, 0, 1);
    const ctl = new THREE.OrbitControls(cam, renderer.domElement); ctl.enableDamping = true;
    scene.add(new THREE.HemisphereLight(0xffffff, 0x9aa6af, 0.85));
    const sun = new THREE.DirectionalLight(0xffffff, 0.6); sun.position.set(-300, -400, 600); scene.add(sun);
    const meshes = {};
    for (const [id, o] of Object.entries(M.objects)) {
      const g = new THREE.BufferGeometry();
      const p = dec(o.p, Float32Array);
      g.setAttribute("position", new THREE.BufferAttribute(p, 3));
      g.setIndex(new THREE.BufferAttribute(dec(o.i, Uint32Array), 1));
      g.computeVertexNormals();
      const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: o.c, roughness: 0.75, metalness: 0.05, side: THREE.DoubleSide }));
      m.userData = { base: o.o ? p.slice() : null, off: o.o ? dec(o.o, Float32Array) : null };
      m.visible = false; scene.add(m); meshes[id] = m;
    }
    const arrows = new THREE.Group(); scene.add(arrows);
    R = { renderer, scene, cam, ctl, meshes, arrows, t: 1 };
    (function loop() { requestAnimationFrame(loop); if (R.host) { ctl.update(); renderer.render(scene, cam); } })();
  })();
  return ready;
}
const DIRS = { iso: [1, -1, 0.9], iso_low: [1, -1, 0.55], iso_high: [1, -1, 1.3], fan_side: [1, 1, 0.9], inside_back: [1, 1, 0.9], top_tilt: [0.25, -0.55, 1] };
function show(k, frame) {
  const st = M.steps;
  const vis = new Set();
  const only = st[k].only;
  if (only) only.forEach(i => vis.add(i));
  else for (let j = 0; j <= k; j++) st[j].add.forEach(i => vis.add(i));
  for (let j = 0; j <= k; j++) if (st[j].fast && (!only || j === k)) vis.add(st[j].fast);
  for (const [id, m] of Object.entries(R.meshes)) m.visible = vis.has(id);
  cur = k; pose();
  if (frame) {
    const box = new THREE.Box3();
    for (const id of vis) box.expandByObject(R.meshes[id]);
    const f = st[k].focus;
    const c = f ? new THREE.Vector3(f[0], f[1], f[2]) : box.getCenter(new THREE.Vector3());
    const size = f ? f[3] : box.getSize(new THREE.Vector3()).length();
    const d = new THREE.Vector3(...(DIRS[st[k].view] || DIRS.iso)).normalize();
    R.ctl.target.copy(c); R.cam.position.copy(c).addScaledVector(d, size * 1.6); R.cam.updateProjectionMatrix();
  }
}
function pose() {
  const st = M.steps[cur], t = R.t;
  for (const [id, m] of Object.entries(R.meshes)) m.position.set(0, 0, 0);
  for (const [id, v] of Object.entries(st.move)) R.meshes[id]?.position.set(v[0] * t, v[1] * t, v[2] * t);
  for (let j = 0; j < M.steps.length; j++) {
    const fid = M.steps[j].fast; if (!fid) continue;
    const m = R.meshes[fid], pa = m.geometry.attributes.position, s = j === cur ? t : 0;
    for (let i = 0; i < pa.array.length; i++) pa.array[i] = m.userData.base[i] + m.userData.off[i] * s;
    pa.needsUpdate = true; m.geometry.computeBoundingSphere();
  }
  R.arrows.clear();
  if (t > 0.3) for (const a of st.arrows) {
    const dir = new THREE.Vector3(a[3], a[4], a[5]); const L = dir.length(); dir.normalize();
    const h = new THREE.ArrowHelper(dir, new THREE.Vector3(a[0], a[1], a[2]), L, 0xe3120b, Math.min(14, L * 0.4), Math.min(8, L * 0.25));
    h.traverse(o => { if (o.material) { o.material.depthTest = false; o.material.transparent = true; } o.renderOrder = 10; });
    R.arrows.add(h);
  }
}
function attach(fig, k) {
  const host = fig.querySelector(".v3d");
  if (R.host && R.host !== host) R.host.hidden = true, R.host.closest("figure").querySelector("img").hidden = false,
    R.host.closest("figure").querySelectorAll(".tabs button").forEach(b => b.setAttribute("aria-selected", b.dataset.v === "img"));
  R.host = host; host.innerHTML = "";
  host.append(R.renderer.domElement);
  const bar = document.createElement("div"); bar.className = "bar";
  bar.innerHTML = '<label>離す <input type="range" min="0" max="1" step="0.01" value="1"></label><button type="button">視点を戻す</button><span>ドラッグで回転、ホイールかピンチで拡大</span>';
  host.append(bar);
  R.t = 1;
  bar.querySelector("input").addEventListener("input", e => { R.t = +e.target.value; pose(); });
  bar.querySelector("button").addEventListener("click", () => show(k, true));
  const fit = () => { const W = host.clientWidth, H = host.clientHeight; R.renderer.setSize(W, H, false); R.cam.aspect = W / H; R.cam.updateProjectionMatrix(); };
  fit(); new ResizeObserver(fit).observe(host);
  show(k, true);
}
// #v4 opens step 4 in 3D (a link straight to a step's 3D view)
addEventListener("load", () => {
  const m = location.hash.match(/^#v([0-9]+)$/);
  const fig = m && document.querySelector(`figure[data-step="${+m[1] - 1}"]`);
  if (fig) { fig.scrollIntoView(); fig.querySelector('[data-v="3d"]').click(); }
});
for (const fig of document.querySelectorAll("figure[data-step]")) {
  const k = +fig.dataset.step, img = fig.querySelector("img"), host = fig.querySelector(".v3d");
  for (const b of fig.querySelectorAll(".tabs button")) b.addEventListener("click", async () => {
    const three = b.dataset.v === "3d";
    fig.querySelectorAll(".tabs button").forEach(x => x.setAttribute("aria-selected", x === b));
    img.hidden = three; host.hidden = !three;
    if (!three) { if (R && R.host === host) R.host = null; return; }
    host.innerHTML = '<div class="msg">モデルを読み込んでいます…</div>';
    try { await init(host.querySelector(".msg")); attach(fig, k); }
    catch (e) { host.innerHTML = '<div class="msg">3D モデルを読み込めませんでした</div>'; }
  });
}
}
</script>
</body>
</html>
"""

if __name__ == "__main__":
    print(build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "guide")))
