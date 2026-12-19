# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=1.26"]
# ///
"""リポジトリ内のモデルをレンダリングし、GitHub Pages 用の静的サイトを生成する。

    uv run site/build.py --out _site

OpenSCAD (.scad) は色付き 3MF → GLB、STL、PNG サムネイルを生成する。
FreeCAD (.FCStd) はトップレベルのディレクトリ直下にあるものだけをモデルとみなし
(parts/ 以下はアセンブリから参照される部品)、GUI をオフスクリーンで起動して GLB を書き出す。
SolidCraft (.sc) もトップレベルのディレクトリ直下にあるものだけをモデルとみなし、
solidcraft-cli で色付き 3MF・STL・STEP と PNG サムネイルを書き出し、3MF から GLB を作る。
保存時に有効だったコンフィギュレーションで描画する。
1 つのモデルが失敗してもビルド全体は止めず、失敗はページとレポートに残す。
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import dataclasses
import html
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import meshio

SITE_DIR = Path(__file__).resolve().parent
REPO = SITE_DIR.parent
SKIP_DIRS = {"site", "_site", "node_modules"}

MODEL_VIEWER_URL = (
    "https://ajax.googleapis.com/ajax/libs/model-viewer/4.4.0/model-viewer.min.js"
)
MODEL_VIEWER_SRI = (
    "sha384-wjsPzEO+lXOf7d9csIDfAQpPt2OKuUU3m0K9qsdKIuzX4N8czSF6hdh23eAbZa3p"
)

EMPTY_MARKER = "Current top level object is empty"


@dataclasses.dataclass
class Model:
    kind: str  # "openscad" | "freecad" | "solidcraft"
    rel: str  # リポジトリルートからの相対パス
    library: str
    title: str = ""
    summary: str = ""
    header: str = ""
    status: str = "pending"  # ok | failed | empty
    error: str = ""
    log: str = ""
    warnings: int = 0
    files: dict = dataclasses.field(default_factory=dict)
    stats: dict = dataclasses.field(default_factory=dict)
    seconds: float = 0.0

    @property
    def slug(self) -> str:
        return re.sub(
            r"[^A-Za-z0-9_.-]", "_", self.rel.rsplit(".", 1)[0].replace("/", "__")
        )

    @property
    def stem(self) -> str:
        return Path(self.rel).stem


@dataclasses.dataclass
class Library:
    name: str
    title: str = ""
    summary: str = ""
    has_readme: bool = False
    sources: list = dataclasses.field(
        default_factory=list
    )  # 何も描画しないライブラリ本体


# ---------------------------------------------------------------- 発見とメタデータ


def discover(repo: Path) -> list[Model]:
    models = []
    for top in sorted(p for p in repo.iterdir() if p.is_dir()):
        if top.name.startswith(".") or top.name in SKIP_DIRS:
            continue
        for scad in sorted(top.rglob("*.scad")):
            if any(part.startswith(".") for part in scad.relative_to(repo).parts):
                continue
            models.append(
                Model("openscad", scad.relative_to(repo).as_posix(), top.name)
            )
        for fc in sorted(top.glob("*.FCStd")):
            models.append(Model("freecad", fc.relative_to(repo).as_posix(), top.name))
        for sc in sorted(top.glob("*.sc")):
            models.append(
                Model("solidcraft", sc.relative_to(repo).as_posix(), top.name)
            )
    return models


def parse_scad_header(text: str) -> tuple[str, str, str]:
    lines = []
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("//"):
            break
        lines.append(re.sub(r"^// ?", "", s))
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        return "", "", ""
    title = lines[0].strip()
    summary = []
    for line in lines[1:]:
        if not line.strip():
            break
        summary.append(line.strip())
    return title, " ".join(summary), "\n".join(lines)


def parse_readme(path: Path) -> tuple[str, str]:
    title, para = "", []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not title and line.startswith("# "):
            title = line[2:].strip()
            continue
        if title:
            if line.strip() and not line.startswith(("#", "!", "|", "```", "-")):
                para.append(line.strip())
            elif para:
                break
    return title, " ".join(para)


def load_metadata(models: list[Model]) -> dict[str, Library]:
    libs: dict[str, Library] = {}
    for m in models:
        lib = libs.setdefault(m.library, Library(m.library))
        if m.kind == "openscad":
            m.title, m.summary, m.header = parse_scad_header(
                (REPO / m.rel).read_text(encoding="utf-8")
            )
        m.title = m.title or m.stem
    for lib in libs.values():
        readme = REPO / lib.name / "README.md"
        if readme.exists():
            lib.has_readme = True
            lib.title, lib.summary = parse_readme(readme)
        if not lib.summary:
            main = next(
                (m for m in models if m.rel == f"{lib.name}/{lib.name}.scad"), None
            )
            if main:
                lib.title = lib.title or main.title
                lib.summary = main.summary
        lib.title = lib.title or lib.name
    for m in models:
        if m.kind in ("freecad", "solidcraft"):
            lib = libs[m.library]
            m.title = lib.title if lib.title != lib.name else m.stem
            m.summary = lib.summary
    return libs


# ---------------------------------------------------------------- ビルド


def run(
    cmd: list[str],
    log: list[str],
    timeout: int,
    env: dict | None = None,
    cwd: Path | None = None,
) -> int:
    log.append("$ " + shlex.join(cmd))
    try:
        p = subprocess.run(
            cmd,
            check=False,
            cwd=cwd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            text=True,
            errors="replace",
        )
    except subprocess.TimeoutExpired:
        log.append(f"timeout after {timeout}s")
        return -1
    out = p.stdout.replace("\r", "\n")
    # FreeCAD の進捗表示 "(12 %)" は読む価値が無い
    out = "\n".join(
        l
        for l in out.splitlines()
        if l.strip()
        and not re.fullmatch(
            r"[\s(\d%)]*|.*Importing project files.*|.*Postprocessing.*", l
        )
    )
    log.append(out)
    if p.returncode:
        log.append(f"exit status {p.returncode}")
    return p.returncode


def build_openscad(m: Model, out: Path, args) -> None:
    src = REPO / m.rel
    dst = out / "files" / m.slug
    dst.mkdir(parents=True, exist_ok=True)
    openscad = shlex.split(args.openscad)
    log: list[str] = []
    base = [*openscad, "--backend=manifold"]
    # lazy-union があると color() ごとに別オブジェクトの 3MF になりスライサーで色を割り当てやすい。
    # リリース版は実験的機能を持たないが、その場合も三角形ごとの色は 3MF に残る。
    lazy = ["--enable=lazy-union"] if args.lazy_union else []

    f3mf = dst / f"{m.stem}.3mf"
    rc = run(
        [
            *base,
            *lazy,
            "-O",
            "export-3mf/material-type=color",
            "-o",
            str(f3mf),
            str(src),
        ],
        log,
        args.timeout,
    )
    text = "\n".join(log)
    if EMPTY_MARKER in text:
        m.status, m.log = "empty", text
        shutil.rmtree(dst, ignore_errors=True)
        return
    if rc or not f3mf.exists():
        m.status, m.error, m.log = (
            "failed",
            "OpenSCAD で 3MF を生成できませんでした",
            text,
        )
        return
    m.files["3mf"] = f3mf.name

    try:
        parts = meshio.read_3mf(str(f3mf))
        if not parts:
            raise ValueError("3MF にメッシュがありません")
        m.stats = meshio.parts_stats(parts)
        meshio.write_glb(
            str(dst / f"{m.stem}.glb"),
            meshio.transform_parts(parts, meshio.ZUP_MM_TO_YUP_M),
            m.stem,
        )
        m.files["glb"] = f"{m.stem}.glb"
    except Exception as e:  # noqa: BLE001
        log.append(f"GLB 変換に失敗: {e!r}")

    fstl = dst / f"{m.stem}.stl"
    if (
        run(
            [*base, "--export-format=binstl", "-o", str(fstl), str(src)],
            log,
            args.timeout,
        )
        == 0
        and fstl.exists()
    ):
        m.files["stl"] = fstl.name

    fpng = dst / f"{m.stem}.png"
    rc = run(
        [
            *base,
            "--render",
            "--autocenter",
            "--viewall",
            f"--imgsize={args.thumb_size}",
            "-o",
            str(fpng),
            str(src),
        ],
        log,
        args.timeout,
    )
    if rc == 0 and fpng.exists():
        m.files["png"] = fpng.name

    m.log = "\n".join(log)
    m.warnings = len(re.findall(r"^WARNING:", m.log, re.MULTILINE))
    if "glb" in m.files:
        m.status = "ok"
    else:
        m.status, m.error = "failed", "Web 表示用の GLB を生成できませんでした"


def build_freecad(m: Model, out: Path, args) -> None:
    src = REPO / m.rel
    dst = out / "files" / m.slug
    dst.mkdir(parents=True, exist_ok=True)
    log: list[str] = []
    # GUI のスクリーンショットは手元で撮ったものがリポジトリにあればそれを使う
    png = src.with_suffix(".png")
    if png.exists():
        shutil.copy(png, dst / png.name)
        m.files["png"] = png.name
    with tempfile.TemporaryDirectory(prefix="fcexport-") as tmp:
        tmp = Path(tmp)
        raw = tmp / "raw.glb"
        result = tmp / "result.json"
        env = dict(
            os.environ,
            QT_QPA_PLATFORM="offscreen",
            # ユーザー設定 (Workbench 構成やマクロ) の影響を受けないように隔離する
            FREECAD_USER_HOME=str(tmp / "home"),
            FC_EXPORT_IN=str(src),
            FC_EXPORT_OUT=str(raw),
            FC_EXPORT_LOG=str(result),
        )
        # offscreen プラグインは DISPLAY があると GLX を使おうとし、GL が無い環境で abort する
        for k in ("DISPLAY", "WAYLAND_DISPLAY"):
            env.pop(k, None)
        run(
            [*shlex.split(args.freecad), str(SITE_DIR / "freecad_export.py")],
            log,
            args.timeout,
            env=env,
            cwd=tmp,
        )
        info = (
            json.loads(result.read_text())
            if result.exists()
            else {"ok": False, "error": "結果ファイルがありません"}
        )
        log.append(json.dumps(info, ensure_ascii=False, indent=2))
        if not info.get("ok") or not raw.exists():
            m.status, m.error, m.log = (
                "failed",
                "FreeCAD から GLB を書き出せませんでした",
                "\n".join(log),
            )
            return
        try:
            parts = meshio.read_glb(str(raw))
            meshio.write_glb(str(dst / f"{m.stem}.glb"), parts, m.stem)
            m.files["glb"] = f"{m.stem}.glb"
            mm_zup = meshio.transform_parts(parts, meshio.ZUP_MM_TO_YUP_M.T * 1e6)
            meshio.write_stl(str(dst / f"{m.stem}.stl"), mm_zup)
            m.files["stl"] = f"{m.stem}.stl"
            m.stats = meshio.parts_stats(mm_zup)
        except Exception as e:  # noqa: BLE001
            log.append(f"GLB 変換に失敗: {e!r}")

    m.log = "\n".join(log)
    m.status = "ok" if "glb" in m.files else "failed"
    if m.status == "failed":
        m.error = "GLB への変換に失敗しました"


def build_solidcraft(m: Model, out: Path, args) -> None:
    src = REPO / m.rel
    dst = out / "files" / m.slug
    dst.mkdir(parents=True, exist_ok=True)
    cli = shlex.split(args.solidcraft)
    log: list[str] = []
    # GLB の書き出しは曲面が粗いので、細かく分割される 3MF から GLB を作る
    f3mf, fstl, fstep = (dst / f"{m.stem}.{ext}" for ext in ("3mf", "stl", "step"))
    rc = run(
        [
            *cli,
            "run",
            "--in",
            str(src),
            "--out",
            str(f3mf),
            "--out",
            str(fstl),
            "--out",
            str(fstep),
        ],
        log,
        args.timeout,
    )
    if rc or not f3mf.exists():
        m.status, m.error, m.log = (
            "failed",
            "SolidCraft で 3MF を書き出せませんでした",
            "\n".join(log),
        )
        return
    m.files["3mf"] = f3mf.name
    for k, f in (("stl", fstl), ("step", fstep)):
        if f.exists():
            m.files[k] = f.name

    try:
        parts = meshio.read_3mf(str(f3mf))
        if not parts:
            raise ValueError("3MF にメッシュがありません")
        m.stats = meshio.parts_stats(parts)
        meshio.write_glb(
            str(dst / f"{m.stem}.glb"),
            meshio.transform_parts(parts, meshio.ZUP_MM_TO_YUP_M),
            m.stem,
        )
        m.files["glb"] = f"{m.stem}.glb"
    except Exception as e:  # noqa: BLE001
        log.append(f"GLB 変換に失敗: {e!r}")

    # 手元で撮ったスクリーンショットがあればそれを使い、無ければ CLI で描画する
    png = src.with_suffix(".png")
    if png.exists():
        shutil.copy(png, dst / png.name)
        m.files["png"] = png.name
    else:
        w, h = args.thumb_size.split(",")
        fpng = dst / f"{m.stem}.png"
        if (
            run(
                [
                    *cli,
                    "snapshot",
                    "--in",
                    str(src),
                    "--out",
                    str(fpng),
                    "--width",
                    w,
                    "--height",
                    h,
                    "--no-grid",
                ],
                log,
                args.timeout,
            )
            == 0
            and fpng.exists()
        ):
            m.files["png"] = fpng.name

    m.log = "\n".join(log)
    if "glb" in m.files:
        m.status = "ok"
    else:
        m.status, m.error = "failed", "Web 表示用の GLB を生成できませんでした"


BUILDERS = {
    "openscad": build_openscad,
    "freecad": build_freecad,
    "solidcraft": build_solidcraft,
}


def build_one(m: Model, out: Path, args) -> Model:
    t = time.monotonic()
    try:
        BUILDERS[m.kind](m, out, args)
    except Exception as e:  # noqa: BLE001
        m.status, m.error = "failed", f"内部エラー: {e!r}"
    m.seconds = round(time.monotonic() - t, 1)
    # 公開ページに実行環境の絶対パスを載せない
    m.log = (
        m.log.replace(str(out) + "/", "_site/")
        .replace(str(REPO) + "/", "")
        .replace(str(Path.home()), "~")
    )
    return m


# ---------------------------------------------------------------- HTML

e = html.escape


def page(title: str, body: str, root: str, head: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<link rel="stylesheet" href="{root}style.css">
<link rel="icon" href="data:,">
{head}</head>
<body>
<header class="site"><a href="{root}index.html">3dp-playground</a><span>3D プリント用ライブラリ・作品集</span></header>
<main>
{body}
</main>
<footer>生成: <a href="{e(REPO_URL)}">{e(REPO_SLUG)}</a> @ <code>{e(REF[:12])}</code></footer>
</body>
</html>
"""


def size_text(m: Model) -> str:
    if not m.stats.get("bbox_min"):
        return ""
    d = [b - a for a, b in zip(m.stats["bbox_min"], m.stats["bbox_max"])]
    return " × ".join(f"{v:.1f}" for v in d) + " mm"


def card(m: Model) -> str:
    href = f"models/{m.slug}.html"
    if "png" in m.files:
        thumb = f'<img src="files/{m.slug}/{e(m.files["png"])}" alt="" loading="lazy">'
    else:
        thumb = '<div class="nothumb">プレビューなし</div>'
    badge = '<span class="badge fail">ビルド失敗</span>' if m.status == "failed" else ""
    kind = {
        "freecad": '<span class="badge">FreeCAD</span>',
        "solidcraft": '<span class="badge">SolidCraft</span>',
    }.get(m.kind, "")
    return f"""<a class="card" href="{href}">
<div class="thumb">{thumb}</div>
<div class="body"><h3>{e(m.title)}</h3>{badge}{kind}
<p>{e(m.summary)}</p>
<code>{e(m.rel)}</code></div>
</a>"""


def render_index(libs: dict[str, Library], models: list[Model]) -> str:
    shown = [m for m in models if m.status != "empty"]
    nav = []
    sections = []
    for lib in libs.values():
        ms = [m for m in shown if m.library == lib.name]
        if not ms and not lib.sources:
            continue
        nav.append(f'<a href="#{e(lib.name)}">{e(lib.name)}</a>')
        src_links = ""
        if lib.sources:
            src_links = (
                '<p class="libsrc">ライブラリ: '
                + " ".join(
                    f'<a href="{e(blob_url(s))}"><code>{e(s)}</code></a>'
                    for s in lib.sources
                )
                + "</p>"
            )
        readme = (
            f' <a class="readme" href="{e(tree_url(lib.name))}">README</a>'
            if lib.has_readme
            else ""
        )
        sections.append(
            f"""<section class="lib" id="{e(lib.name)}">
<h2>{e(lib.name)}{readme}</h2>
<p class="libdesc">{e(lib.summary)}</p>
{src_links}
<div class="grid">
{"".join(card(m) for m in ms)}
</div>
</section>"""
        )
    failed = [m for m in shown if m.status == "failed"]
    note = (
        f'<p class="warn">{len(failed)} 件のモデルがビルドに失敗しました。</p>'
        if failed
        else ""
    )
    body = f"""<div class="intro">
<h1>モデル一覧</h1>
<p>OpenSCAD ライブラリのサンプルと FreeCAD・SolidCraft モデル {len(shown)} 件。カードを開くとブラウザ上で 3D 表示できます。</p>
{note}
<nav class="libs">{"".join(nav)}</nav>
</div>
{"".join(sections)}"""
    return page("3dp-playground モデル一覧", body, "")


def render_model(m: Model, lib: Library) -> str:
    base = f"../files/{m.slug}/"
    if "glb" in m.files:
        poster = f' poster="{base}{e(m.files["png"])}"' if "png" in m.files else ""
        # neutral 環境光だと白いパーツが背景に溶けるので、陰影の出る legacy + ACES にしている
        viewer = f"""<model-viewer src="{base}{e(m.files["glb"])}"{poster} camera-controls touch-action="pan-y"
  shadow-intensity="0.6" exposure="0.8" environment-image="legacy" tone-mapping="aces" camera-orbit="-30deg 60deg auto"
  interaction-prompt="none" alt="{e(m.title)} の 3D モデル"></model-viewer>
<p class="hint">ドラッグで回転、ホイール／ピンチで拡大縮小、右ドラッグ／2 本指で移動</p>"""
    else:
        viewer = f'<div class="viewer-error"><strong>{e(m.error or "表示できません")}</strong></div>'

    labels = {
        "3mf": "3MF（マルチカラー）",
        "stl": "STL",
        "step": "STEP",
        "glb": "GLB（表示用）",
    }
    downloads = "".join(
        f'<a class="dl" href="{base}{e(m.files[k])}" download>{v}</a>'
        for k, v in labels.items()
        if k in m.files
    )
    src = f'<a class="dl src" href="{e(blob_url(m.rel))}">ソース（GitHub）</a>'

    facts = []
    if size_text(m):
        facts.append(f"<dt>外形（バウンディングボックス）</dt><dd>{size_text(m)}</dd>")
    if m.stats.get("triangles"):
        facts.append(f"<dt>三角形数</dt><dd>{m.stats['triangles']:,}</dd>")
    if m.stats.get("colors"):
        chips = "".join(
            f'<span class="chip" style="background:{c}" title="{c}"></span>'
            for c in m.stats["colors"]
        )
        facts.append(f"<dt>色</dt><dd>{chips}</dd>")
    if m.kind == "openscad":
        facts.append(
            "<dt>描画パラメータ</dt><dd>ファイル内の既定値（Customizer プリセットは未適用）</dd>"
        )
    if m.kind == "solidcraft":
        facts.append(
            "<dt>描画パラメータ</dt><dd>保存時のパラメータとコンフィギュレーション</dd>"
        )
    header = f"<h2>ヘッダーコメント</h2><pre>{e(m.header)}</pre>" if m.header else ""
    log_open = " open" if m.status == "failed" else ""
    log = f'<details class="log"{log_open}><summary>ビルドログ（警告 {m.warnings} 件, {m.seconds} 秒）</summary><pre>{e(m.log)}</pre></details>'

    head = f'<script type="module" src="{MODEL_VIEWER_URL}" integrity="{MODEL_VIEWER_SRI}" crossorigin="anonymous"></script>\n'
    body = f"""<p class="crumbs"><a href="../index.html">モデル一覧</a> / <a href="../index.html#{e(lib.name)}">{e(lib.name)}</a></p>
<h1>{e(m.title)}</h1>
<p class="lead">{e(m.summary)}</p>
<div class="viewer">{viewer}</div>
<div class="actions">{downloads}{src}</div>
<dl class="facts">{"".join(facts)}</dl>
{header}
{log}"""
    return page(f"{m.title} - 3dp-playground", body, "../", head)


# ---------------------------------------------------------------- main


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "--out", default="_site", help="出力ディレクトリ (既存の内容は消す)"
    )
    ap.add_argument("--openscad", default=os.environ.get("OPENSCAD", "openscad"))
    ap.add_argument(
        "--freecad",
        default=os.environ.get("FREECAD", "FreeCAD"),
        help="GUI 版の FreeCAD (freecadcmd では色が取れない)",
    )
    ap.add_argument(
        "--solidcraft",
        default=os.environ.get("SOLIDCRAFT", "solidcraft-cli"),
        help="solidcraft-cli（GUI 版の AppImage なら 'solidcraft --cli'）",
    )
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--timeout", type=int, default=900, help="1 コマンドあたりの秒数")
    ap.add_argument("--thumb-size", default="800,600")
    ap.add_argument("--only", help="パスにこの文字列を含むモデルだけビルドする")
    ap.add_argument("--skip-freecad", action="store_true")
    ap.add_argument("--skip-solidcraft", action="store_true")
    ap.add_argument(
        "--strict", action="store_true", help="失敗したモデルがあれば終了コード 1"
    )
    args = ap.parse_args()

    probe = subprocess.run(
        [*shlex.split(args.openscad), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    args.lazy_union = "lazy-union" in probe.stdout + probe.stderr
    if not args.lazy_union:
        print(
            "warning: この OpenSCAD は lazy-union に対応していません。3MF は 1 オブジェクトになります",
            file=sys.stderr,
        )

    out = Path(args.out).resolve()
    if out == REPO or REPO.is_relative_to(out):
        ap.error("--out にリポジトリやその親は指定できません")
    # 出力先は丸ごと消すので、前回の出力 (build-report.json がある) か空のディレクトリに限る
    if out.exists() and any(out.iterdir()) and not (out / "build-report.json").exists():
        ap.error(f"{out} は空でなく、このスクリプトの出力でもないので上書きしません")
    shutil.rmtree(out, ignore_errors=True)
    (out / "models").mkdir(parents=True)

    models = discover(REPO)
    if args.only:
        models = [m for m in models if args.only in m.rel]
    if args.skip_freecad:
        models = [m for m in models if m.kind != "freecad"]
    if args.skip_solidcraft:
        models = [m for m in models if m.kind != "solidcraft"]
    libs = load_metadata(models)

    # FreeCAD は重く並列に向かないので先に投入し、OpenSCAD を並行して流す
    order = sorted(models, key=lambda m: m.kind != "freecad")
    with cf.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as ex:
        futures = {ex.submit(build_one, m, out, args): m for m in order}
        for f in cf.as_completed(futures):
            m = f.result()
            print(
                f"[{m.status:6}] {m.seconds:6.1f}s {m.rel}"
                + (f"  ({m.error})" if m.error else ""),
                flush=True,
            )

    for m in models:
        if m.status == "empty":
            libs[m.library].sources.append(m.rel)

    for m in models:
        if m.status != "empty":
            (out / "models" / f"{m.slug}.html").write_text(
                render_model(m, libs[m.library]), encoding="utf-8"
            )
    (out / "index.html").write_text(render_index(libs, models), encoding="utf-8")
    shutil.copy(SITE_DIR / "style.css", out / "style.css")

    report = [
        {k: v for k, v in dataclasses.asdict(m).items() if k not in ("log", "header")}
        | {"slug": m.slug}
        for m in models
    ]
    (out / "build-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    failed = [m for m in models if m.status == "failed"]
    counts = {s: sum(m.status == s for m in models) for s in ("ok", "failed", "empty")}
    summary = [
        "## モデルのビルド結果",
        "",
        f"成功 {counts['ok']} / 失敗 {counts['failed']} / 描画なし（ライブラリ本体） {counts['empty']}",
        "",
    ]
    summary += [f"- 失敗: `{m.rel}` — {m.error}" for m in failed]
    print("\n".join(summary))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n".join(summary) + "\n")
    return 1 if (args.strict and failed) else 0


REPO_SLUG = os.environ.get("GITHUB_REPOSITORY", "sksat/3dp-playground")
REPO_URL = f"https://github.com/{REPO_SLUG}"
REF = os.environ.get("GITHUB_SHA", "main")


def blob_url(rel: str) -> str:
    return f"{REPO_URL}/blob/{REF}/{rel}"


def tree_url(rel: str) -> str:
    return f"{REPO_URL}/tree/{REF}/{rel}"


if __name__ == "__main__":
    sys.exit(main())
