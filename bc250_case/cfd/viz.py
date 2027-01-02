# Pictures of a solved case from study.py: |U| with in-plane arrows on cutting planes through the duct and on its
# outlet face. Samples the latest time with OpenFOAM's surfaces function (in the container), plots with matplotlib.
#
#   uv run --with numpy --with matplotlib viz.py RUN_DIR [RUN_DIR ...]    writes RUN_DIR/viz.png for each
import os
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.tri import Triangulation  # noqa: E402

IMAGE = "docker.io/opencfd/openfoam-default:2406"
# planes per duct (mm): name, point, normal, the two in-plane axes to plot (0 x, 1 y, 2 z)
PLANES = {
    "funnel": [("plan Z 64.5 (fan axis height)", (60, 40, 64.5), (0, 0, 1), (0, 1)),
               ("section Y 50", (60, 50, 64.5), (0, 1, 0), (0, 2)),
               ("fin inlet X 47 (outlet)", None, None, (1, 2))],
    "exhaust": [("plan Z 64.5 (fan axis height)", (340, 14.6, 64.5), (0, 0, 1), (0, 1)),
                ("side Y 14.6 (fan axis)", (340, 14.6, 64.5), (0, 1, 0), (0, 2)),
                ("fan face X 397.5 (outlet)", None, None, (1, 2))],
    # the whole path; the fin plane is cut 4 mm into the fins and kept below the heatsink's top (the funnel is above)
    "assembly": [("plan Z 64.5 (fan axis height)", (200, 30, 64.5), (0, 0, 1), (0, 1)),
                 ("in the fins X 51", (51, 15, 64.5), (1, 0, 0), (1, 2), ((-1000, -1000, -1000), (1000, 27.6, 1000))),
                 ("end fan face X 397.5 (outlet)", None, None, (1, 2))],
}


def sample(run, part):
    surf = []
    for i, (name, pt, nrm, *rest) in enumerate(PLANES[part]):
        if pt is None:
            surf.append(f"s{i} {{ type patch; patches (outlet); interpolate true; }}")
        else:
            p = " ".join(str(v / 1000) for v in pt)
            n = " ".join(str(v) for v in nrm)
            bnd = ""
            if len(rest) > 1:
                lo, hi = rest[1]
                bnd = "bounds (" + " ".join(str(v / 1000) for v in lo) + ") (" + " ".join(str(v / 1000) for v in hi) + "); "
            surf.append(f"s{i} {{ type cuttingPlane; planeType pointAndNormal; pointAndNormalDict {{ point ({p}); "
                        f"normal ({n}); }} {bnd}interpolate true; }}")
    open(os.path.join(run, "system", "vizSurfaces"), "w").write(
        "FoamFile { version 2.0; format ascii; class dictionary; object vizSurfaces; }\n"
        "functions { vizSurfaces { type surfaces; libs (sampling); surfaceFormat raw; fields (U p);\n"
        "surfaces { " + " ".join(surf) + " } } }\n")
    sh = ("source /usr/lib/openfoam/openfoam2406/etc/bashrc || true; cd /case; "
          "[ -d processor0 ] && reconstructPar -latestTime > log.reconstruct 2>&1; "
          "postProcess -latestTime -fields '(U p)' -dict system/vizSurfaces > log.viz 2>&1")
    conf = os.path.join(os.path.dirname(run), "containers.conf")
    subprocess.run(["podman", "run", "--rm", "-v", f"{run}:/case", IMAGE, "bash", "-c", sh],
                   env=dict(os.environ, CONTAINERS_CONF_OVERRIDE=conf), check=True, capture_output=True)


def load(run, i):
    base = os.path.join(run, "postProcessing", "vizSurfaces")
    t = sorted(os.listdir(base), key=float)[-1]
    f = os.path.join(base, t, f"U_s{i}.raw")
    return np.loadtxt(f, comments="#")      # x y z Ux Uy Uz


def plot(run):
    part = os.path.basename(run).split("_")[0]
    sample(run, part)
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.6))
    vmax = None
    data = [load(run, i) for i in range(3)]
    vmax = np.percentile(np.linalg.norm(np.vstack([d[:, 3:6] for d in data]), axis=1), 99)
    for ax, (name, _, _, (a, b), *_), d in zip(axes, PLANES[part], data):
        xy = d[:, [a, b]] * 1000
        u = d[:, 3:6]
        mag = np.linalg.norm(u, axis=1)
        tri = Triangulation(xy[:, 0], xy[:, 1])
        # drop triangles that span outside the duct (long edges)
        pts = xy[tri.triangles]
        edge = np.max(np.linalg.norm(pts - np.roll(pts, 1, axis=1), axis=2), axis=1)
        tri.set_mask(edge > 6.0)
        cs = ax.tripcolor(tri, mag, shading="gouraud", cmap="turbo", vmin=0, vmax=vmax)
        k = max(1, len(xy) // 450)
        ax.quiver(xy[::k, 0], xy[::k, 1], u[::k, a], u[::k, b], color="k", scale=vmax * 25, width=0.002, alpha=0.6)
        ax.set_aspect("equal")
        ax.set_title(name, fontsize=10)
        ax.set_xlabel("XYZ"[a] + " mm")
        ax.set_ylabel("XYZ"[b] + " mm")
    fig.colorbar(cs, ax=axes, shrink=0.8, label="|U| m/s")
    res = os.path.join(run, "result.json")
    if os.path.exists(res):
        import json
        r = json.load(open(res))
        fig.suptitle(f"{os.path.basename(run)}: dp {r.get('dp_total', 0):.2f} Pa, outlet CoV {r.get('cov', 0):.3f}  "
                     f"{json.dumps(r.get('params'))}", fontsize=10)
    out = os.path.join(run, "viz.png")
    fig.savefig(out, dpi=110, bbox_inches="tight")
    print(out)




# ---- sweep GIFs: cutting planes stepped along the flow, |U| on each, two cases side by side ----
SWEEP = {   # axis (0 x, 1 y, 2 z), range (mm), the in-plane axes to plot, a point on the axis line
    "funnel": (1, (74.0, 12.0), (0, 2), (60.0, 40.0, 64.5)),
    "exhaust": (0, (288.0, 397.0), (1, 2), (340.0, 14.6, 64.5)),
}


def sample_sweep(run, part, n):
    ax, (a0, a1), _, pt = SWEEP[part]
    surf = []
    for i in range(n):
        p = list(pt)
        p[ax] = a0 + (a1 - a0) * i / (n - 1)
        nrm = [0, 0, 0]
        nrm[ax] = 1
        surf.append(f"w{i} {{ type cuttingPlane; planeType pointAndNormal; pointAndNormalDict {{ point "
                    f"({' '.join(str(v / 1000) for v in p)}); normal ({' '.join(map(str, nrm))}); }} interpolate true; }}")
    open(os.path.join(run, "system", "vizSweep"), "w").write(
        "FoamFile { version 2.0; format ascii; class dictionary; object vizSweep; }\n"
        "functions { vizSweep { type surfaces; libs (sampling); surfaceFormat raw; fields (U);\n"
        "surfaces { " + " ".join(surf) + " } } }\n")
    sh = ("source /usr/lib/openfoam/openfoam2406/etc/bashrc || true; cd /case; "
          "[ -d processor0 ] && [ ! -d 800 ] && reconstructPar -latestTime > log.reconstruct 2>&1; "
          "postProcess -latestTime -fields '(U)' -dict system/vizSweep > log.vizsweep 2>&1")
    conf = os.path.join(os.path.dirname(run), "containers.conf")
    subprocess.run(["podman", "run", "--rm", "-v", f"{run}:/case", IMAGE, "bash", "-c", sh],
                   env=dict(os.environ, CONTAINERS_CONF_OVERRIDE=conf), check=True, capture_output=True)
    base = os.path.join(run, "postProcessing", "vizSweep")
    t = sorted(os.listdir(base), key=float)[-1]
    out = []
    for i in range(n):
        f = os.path.join(base, t, f"U_w{i}.raw")
        out.append(np.loadtxt(f, comments="#") if os.path.exists(f) and os.path.getsize(f) > 100 else None)
    return out


def gif(runs, labels, out, n=30):
    import json
    from matplotlib.animation import PillowWriter
    part = os.path.basename(runs[0]).split("_")[0]
    ax_i, (a0, a1), (a, b), _ = SWEEP[part]
    data = [sample_sweep(os.path.abspath(r), part, n) for r in runs]
    allmag = np.concatenate([np.linalg.norm(d[:, 3:6], axis=1) for ds in data for d in ds if d is not None])
    vmax = np.percentile(allmag, 99)
    lim = np.array([[d[:, [a, b]].min(0), d[:, [a, b]].max(0)] for ds in data for d in ds if d is not None]) * 1000
    lo, hi = lim[:, 0].min(0) - 3, lim[:, 1].max(0) + 3
    fig, axes = plt.subplots(1, len(runs), figsize=(5.2 * len(runs), 5.6))
    axes = np.atleast_1d(axes)
    titles = []
    for r, lab in zip(runs, labels):
        res = json.load(open(os.path.join(r, "result.json")))
        titles.append(f"{lab}\ndp {res['dp_total']:.1f} Pa, outlet CoV {res['cov']:.3f}")
    writer = PillowWriter(fps=6)
    with writer.saving(fig, out, dpi=80):
        for i in range(n):
            for k, axx in enumerate(axes):
                axx.clear()
                d = data[k][i]
                if d is not None and len(d) > 3:
                    xy = d[:, [a, b]] * 1000
                    mag = np.linalg.norm(d[:, 3:6], axis=1)
                    tri = Triangulation(xy[:, 0], xy[:, 1])
                    pts = xy[tri.triangles]
                    tri.set_mask(np.max(np.linalg.norm(pts - np.roll(pts, 1, axis=1), axis=2), axis=1) > 6.0)
                    axx.tripcolor(tri, mag, shading="gouraud", cmap="turbo", vmin=0, vmax=vmax)
                axx.set_xlim(lo[0], hi[0]); axx.set_ylim(lo[1], hi[1]); axx.set_aspect("equal")
                axx.set_title(titles[k], fontsize=9)
                axx.set_xlabel("XYZ"[a] + " mm"); axx.set_ylabel("XYZ"[b] + " mm")
            pos = a0 + (a1 - a0) * i / (n - 1)
            fig.suptitle(f"{part}: |U| (0..{vmax:.1f} m/s) on the plane {'XYZ'[ax_i]} = {pos:.0f} mm", fontsize=10)
            writer.grab_frame()
    plt.close(fig)
    print(out)


# ---- clearer pictures: streamlines on the plan at the fan axis height, the feed into the fins as profiles, and
# tracer particles moving through the plan (GIF). Each shows the runs side by side. ----
def _plan_field(run, part, res=0.6):
    """|U| and in-plane (a, b) velocity of the plan Z 64.5 on a regular grid (mm), NaN outside the duct."""
    from matplotlib.tri import LinearTriInterpolator
    d = load(run, 0)
    xy, u = d[:, :2] * 1000, d[:, 3:5]
    tri = Triangulation(xy[:, 0], xy[:, 1])
    pts = xy[tri.triangles]
    tri.set_mask(np.max(np.linalg.norm(pts - np.roll(pts, 1, axis=1), axis=2), axis=1) > 6.0)
    gx = np.arange(xy[:, 0].min(), xy[:, 0].max(), res)
    gy = np.arange(xy[:, 1].min(), xy[:, 1].max(), res)
    X, Y = np.meshgrid(gx, gy)
    U = LinearTriInterpolator(tri, u[:, 0])(X, Y).filled(np.nan)
    Vv = LinearTriInterpolator(tri, u[:, 1])(X, Y).filled(np.nan)
    return gx, gy, U, Vv


def _ensure_sampled(run):
    if not os.path.isdir(os.path.join(run, "postProcessing", "vizSurfaces")):
        sample(run, os.path.basename(run).split("_")[0])


def compare(runs, labels, out):
    """Streamlines on the plan and the feed profiles, the runs side by side (one row each)."""
    import json
    part = os.path.basename(runs[0]).split("_")[0]
    for r in runs:
        _ensure_sampled(r)
    fig, axes = plt.subplots(len(runs), 3, figsize=(17, 5.2 * len(runs)), gridspec_kw={"width_ratios": [2.2, 1, 1.4]})
    vmax = 0
    fields = [_plan_field(r, part) for r in runs]
    for _, _, U, Vv in fields:
        vmax = max(vmax, np.nanpercentile(np.hypot(U, Vv), 99))
    for k, (r, lab) in enumerate(zip(runs, labels)):
        res = json.load(open(os.path.join(r, "result.json")))
        gx, gy, U, Vv = fields[k]
        S = np.hypot(U, Vv)
        ax = axes[k, 0]
        ax.imshow(S, origin="lower", extent=(gx[0], gx[-1], gy[0], gy[-1]), cmap="turbo", vmin=0, vmax=vmax, alpha=0.85)
        ax.streamplot(gx, gy, np.nan_to_num(U), np.nan_to_num(Vv), color="k", density=1.6, linewidth=0.7, arrowsize=0.8,
                      broken_streamlines=False)
        ax.contour(gx, gy, np.isnan(S).astype(float), levels=[0.5], colors="0.3", linewidths=1.2)
        ax.set_aspect("equal"); ax.set_xlabel("X mm"); ax.set_ylabel("Y mm")
        ax.set_title(f"{lab}: streamlines at the fan's axis height (Z 64.5)\n"
                     f"total-pressure loss {res['dp_total']:.1f} Pa", fontsize=10)
        # the feed into the fins (funnel) / the draw into the fan (exhaust): the outlet face
        d = load(r, 2)
        a, b = PLANES[part][2][3]
        xy = d[:, [a, b]] * 1000
        un = np.abs(d[:, 3 + (0 if part == "funnel" else 0)])     # the outlet's normal is X for both ducts
        ax2 = axes[k, 1]
        tri = Triangulation(xy[:, 0], xy[:, 1])
        pts = xy[tri.triangles]
        tri.set_mask(np.max(np.linalg.norm(pts - np.roll(pts, 1, axis=1), axis=2), axis=1) > 6.0)
        cs = ax2.tripcolor(tri, un, shading="gouraud", cmap="turbo", vmin=0, vmax=vmax)
        ax2.set_aspect("equal"); ax2.set_xlabel("XYZ"[a] + " mm"); ax2.set_ylabel("XYZ"[b] + " mm")
        ax2.set_title(("into the fins (X 47)" if part == "funnel" else "into the fan (X 397.5)") +
                      f"\nCoV {res['cov']:.3f} (0 = even)", fontsize=10)
        ax3 = axes[k, 2]
        for axis_i, name in ((b, "XYZ"[b]), (a, "XYZ"[a])):
            coord = xy[:, 0 if axis_i == a else 1]
            bins = np.linspace(coord.min(), coord.max(), 25)
            idx = np.digitize(coord, bins)
            prof = [un[idx == i].mean() if np.any(idx == i) else np.nan for i in range(1, len(bins))]
            ax3.plot(0.5 * (bins[1:] + bins[:-1]), prof, label=f"along {name}")
        ax3.axhline(np.mean(un), color="0.5", ls="--", lw=0.8, label="mean")
        ax3.set_ylim(0, vmax); ax3.set_xlabel("position mm"); ax3.set_ylabel("normal speed m/s")
        ax3.set_title("feed profile (averaged across)", fontsize=10); ax3.legend(fontsize=8)
    fig.colorbar(cs, ax=axes[:, :2], shrink=0.6, label="speed m/s")
    fig.savefig(out, dpi=100, bbox_inches="tight")
    plt.close(fig)
    print(out)


def particles(runs, labels, out, n_frames=90, n_part=500):
    if os.path.basename(runs[0]).startswith("assembly"):
        n_frames, n_part = 150, 900
    """Tracer particles carried by the plan's flow (fan axis height), the runs side by side."""
    import json
    from matplotlib.animation import PillowWriter
    part = os.path.basename(runs[0]).split("_")[0]
    for r in runs:
        _ensure_sampled(r)
    fields = [_plan_field(r, part) for r in runs]
    vmax = max(np.nanpercentile(np.hypot(U, Vv), 99) for _, _, U, Vv in fields)
    rng = np.random.default_rng(1)
    wide = part == "assembly"
    fig, axes = plt.subplots(len(runs) if wide else 1, 1 if wide else len(runs),
                             figsize=(12, 3.6 * len(runs)) if wide else (6.4 * len(runs), 4.8))
    axes = np.atleast_1d(axes)
    def seed(gx, gy, U, Vv, m):
        # start where the flow enters: the inlet edge of the plan (funnel: the fan face, top; exhaust: the fin outlet, left)
        S = np.hypot(U, Vv)
        if part in ("funnel", "assembly"):
            row = np.where(~np.isnan(S[-3]))[0]
            return np.column_stack([gx[rng.choice(row, m)], np.full(m, gy[-3]) - rng.random(m) * 2])
        col = np.where(~np.isnan(S[:, 2]))[0]
        return np.column_stack([np.full(m, gx[2]) + rng.random(m) * 2, gy[rng.choice(col, m)]])
    state = []
    for gx, gy, U, Vv in fields:
        p = seed(gx, gy, U, Vv, n_part)
        state.append(p)
    def vel(f, p):
        gx, gy, U, Vv = f
        i = np.clip(((p[:, 1] - gy[0]) / (gy[1] - gy[0])).astype(int), 0, len(gy) - 1)
        j = np.clip(((p[:, 0] - gx[0]) / (gx[1] - gx[0])).astype(int), 0, len(gx) - 1)
        return np.column_stack([U[i, j], Vv[i, j]])
    dt = (5e-3 if part == "assembly" else 2.4e-3) / vmax   # s per frame: how far the fastest particles move a frame, m
    titles = []
    for r, lab in zip(runs, labels):
        res = json.load(open(os.path.join(r, "result.json")))
        titles.append(f"{lab}: {res['q'] * 1000:.2f} L/s ({res['q'] * 2119:.1f} CFM)" if "q" in res else
                      f"{lab}: loss {res['dp_total']:.1f} Pa, outlet CoV {res['cov']:.3f}")
    writer = PillowWriter(fps=15)
    warm = 400 if part == "assembly" else 120
    with writer.saving(fig, out, dpi=75):
        for frame in range(-warm, n_frames):
            for k, f in enumerate(fields):
                p = state[k]
                v = vel(f, p)
                bad = np.isnan(v).any(axis=1)
                p[~bad] += v[~bad] * dt * 1000   # m/s * s -> mm
                v2 = vel(f, p)
                # stuck against a wall (the nearest grid cell's speed is ~0) or out of the duct: start again
                gx_, gy_ = f[0], f[1]
                gone = (p[:, 0] < gx_[0]) | (p[:, 0] > gx_[-1]) | (p[:, 1] < gy_[0]) | (p[:, 1] > gy_[-1])
                lost = bad | gone | np.isnan(v2).any(axis=1) | (np.nan_to_num(np.hypot(*v2.T)) < 0.03 * vmax)
                if lost.any():
                    p[lost] = seed(*f, lost.sum())
                if frame < 0:
                    continue
                ax = axes[k]
                ax.clear()
                gx, gy, U, Vv = f
                S = np.hypot(U, Vv)
                ax.imshow(S, origin="lower", extent=(gx[0], gx[-1], gy[0], gy[-1]), cmap="turbo", vmin=0, vmax=vmax,
                          alpha=0.35)
                ax.contour(gx, gy, np.isnan(S).astype(float), levels=[0.5], colors="0.3", linewidths=1.0)
                spd = np.hypot(*vel(f, p).T)
                ax.scatter(p[:, 0], p[:, 1], s=3, c=spd, cmap="turbo", vmin=0, vmax=vmax)
                ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
                ax.set_xlim(gx[0], gx[-1]); ax.set_ylim(gy[0], gy[-1])
                ax.set_title(titles[k], fontsize=9)
            if frame >= 0:
                fig.suptitle(f"{part}: air at the fan's axis height (colour: speed, 0..{vmax:.0f} m/s)", fontsize=10)
                writer.grab_frame()
    plt.close(fig)
    print(out)


def _tri(xy):
    tri = Triangulation(xy[:, 0], xy[:, 1])
    pts = xy[tri.triangles]
    tri.set_mask(np.max(np.linalg.norm(pts - np.roll(pts, 1, axis=1), axis=2), axis=1) > 6.0)
    return tri


def assembly(runs, labels, out):
    """The whole path for each run (one row each): streamlines on the plan at the fans' axis height, the speed along
    X just inside the fins (what the heatsink gets), and the draw through the end fan's face."""
    import json
    for r in runs:
        _ensure_sampled(r)
    fig = plt.figure(figsize=(18, 4.6 * len(runs)))
    gs = fig.add_gridspec(len(runs), 4, width_ratios=[4.2, 0.55, 1.1, 0.25], wspace=0.25)
    fields = [_plan_field(r, "assembly", res=0.8) for r in runs]
    vmax = max(np.nanpercentile(np.hypot(U, Vv), 99) for _, _, U, Vv in fields)
    for k, (r, lab) in enumerate(zip(runs, labels)):
        res = json.load(open(os.path.join(r, "result.json")))
        gx, gy, U, Vv = fields[k]
        S = np.hypot(U, Vv)
        ax = fig.add_subplot(gs[k, 0])
        ax.imshow(S, origin="lower", extent=(gx[0], gx[-1], gy[0], gy[-1]), cmap="turbo", vmin=0, vmax=vmax,
                  aspect="equal")
        ax.streamplot(gx, gy, np.nan_to_num(U), np.nan_to_num(Vv), color="k", density=(3.5, 1.2), linewidth=0.6,
                      arrowsize=0.7, broken_streamlines=False)
        ax.contour(gx, gy, np.isnan(S).astype(float), levels=[0.5], colors="0.3", linewidths=1.0)
        ax.axvspan(47, 287, color="w", alpha=0.12)
        ax.text(167, 2, "fins (porous: air only along X)", ha="center", va="bottom", fontsize=8, color="w")
        ax.set_xlabel("X mm"); ax.set_ylabel("Y mm")
        ax.set_title(f"{lab}: flow {res['q'] * 2119:.1f} CFM ({res['q'] * 1000:.2f} L/s), "
                     f"plan at the fans' axis height", fontsize=10)
        for j, (i, ttl, key) in enumerate(((1, "into the fins\n(X 51)", "cov_fins"),
                                           (2, "end fan face\n(X 397.5)", "cov_fan_out"))):
            d = load(r, i)
            xy = d[:, [1, 2]] * 1000
            ax2 = fig.add_subplot(gs[k, 1 + j])
            cs = ax2.tripcolor(_tri(xy), np.clip(d[:, 3], 0, None), shading="gouraud", cmap="turbo", vmin=0,
                               vmax=vmax)
            ax2.set_aspect("equal"); ax2.set_xlabel("Y mm"); ax2.set_ylabel("Z mm")
            ax2.set_title(f"{ttl}\nCoV {res[key]:.2f}", fontsize=9)
    fig.colorbar(cs, cax=fig.add_subplot(gs[:, 3]), label="speed (m/s); right panels: along X")
    fig.savefig(out, dpi=95, bbox_inches="tight")
    plt.close(fig)
    print(out)


if __name__ == "__main__":
    #   viz.py RUN [RUN ...]                         planes picture per run
    #   viz.py gif OUT.gif RUN:LABEL [RUN:LABEL]     a sweep GIF, the runs side by side
    if sys.argv[1] == "assembly":
        pairs = [x.rsplit(":", 1) for x in sys.argv[3:]]
        assembly([os.path.abspath(p) for p, _ in pairs], [lab for _, lab in pairs], sys.argv[2])
    elif sys.argv[1] in ("compare", "particles"):
        pairs = [x.rsplit(":", 1) for x in sys.argv[3:]]
        (compare if sys.argv[1] == "compare" else particles)([os.path.abspath(p) for p, _ in pairs],
                                                            [lab for _, lab in pairs], sys.argv[2])
    elif sys.argv[1] == "gif":
        pairs = [x.rsplit(":", 1) for x in sys.argv[3:]]
        gif([os.path.abspath(p) for p, _ in pairs], [lab for _, lab in pairs], sys.argv[2])
    else:
        for r in sys.argv[1:]:
            plot(os.path.abspath(r))
