# CFD study of the v2 ducts' shapes (DESIGN.md, v2): steady RANS (simpleFoam, k-omega SST) of the air in one duct,
# meshed with snappyHexMesh, in the opencfd/openfoam-default:2406 container under podman.
#
#   uv run study.py eval funnel '{"centre": [2, 1]}'      one shape: prints and caches its result
#   uv run study.py sweep funnel 24                        that many shapes spread over BOUNDS (Latin hypercube)
#   uv run study.py table funnel                           every cached result, best first
#
# The geometry comes from ducts_v2.py through geometry.py (freecadcmd), so the CAD and the study share one definition.
# What it reports:
#   dp_total  total-pressure loss inlet to outlet, Pa (what the fan has to make up)
#   cov_n     area-weighted coefficient of variation of the outlet-normal velocity over the outlet (0: perfectly even).
#             |U| is not enough: air sliding along the fin face counts as speed there but does not go into the fins.
#   cov       the same of |U|, kept for reference
# The funnel's inlet is the intake fan's face, its outlet the fin inlet face; the exhaust duct's inlet is the fin
# outlet face (an even flow out of the fins), its outlet the end fan's face. Both carry the same flow, Q below.
import hashlib
import re
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.environ.get("CFD_RUNS", os.path.join(HERE, "runs"))
IMAGE = "docker.io/opencfd/openfoam-default:2406"
Q = 0.020          # m3/s: about 42 CFM, what a 120 mm case fan moves against a heatsink like this
H = 0.0025         # background cell size, m; walls are refined once (1.25 mm)
NP = 8             # processes
ITER = 800
# The funnel's study carries a slab of the heatsink's fins past its outlet, as a porous zone: zipper fins are plates
# normal to Z, so air in them moves along X (and a little in Y inside one channel), never across the plates in Z.
# Without them the free outlet lets air slide along the fin face, which no real heatsink allows. Laminar flow between
# plates of gap s: dp/L = 12 mu U_channel / s^2, so Darcy d = 12 / (s^2 eps) on the superficial speed. The slab is
# short (SLAB) but carries the whole fin length's resistance along X, so the pressure the fins hold against is right.
FIN = {"gap": 1.5e-3, "porosity": 0.83, "length": 0.240, "slab": 0.030, "x0": 0.047, "y1": 0.0289}   # y1: the slab's top (the funnel's slot is above)


# The assembly (intake fan -> funnel -> the whole fins -> exhaust duct -> end fan) is driven by the two fans instead
# of a set flow: each is a fanPressure boundary with a P-Q curve, so the flow is wherever the fans and the path's
# resistance meet. The fans' model is not known yet; this is a typical 120 mm fan at about 1900 RPM (Q m3/s, dp Pa).
FAN = ((0.0, 30.0), (0.005, 27.0), (0.010, 23.0), (0.015, 18.0), (0.020, 12.0), (0.025, 6.0), (0.030, 0.0))
FIN_ASM = dict(FIN, slab=0.240, x1=0.287, y1=0.0276)
# Each fan is its 25 mm deep annulus (hub r 20 blocked) with a momentum source that follows the fan curve locally:
# dp = p0 - k u on the axial speed u through the annulus, a straight line through FAN's ends. A fan as a uniform
# pressure jump over a boundary let the air take the shortest way through a small part of the end fan's face; a real
# fan pushes harder where less air passes, which this keeps.
FAN_MODEL = "zone-linear-v1"
ITER_ASM = 1500


def _fin_d(fin):
    d = 12.0 / (fin["gap"] ** 2 * fin["porosity"])
    return d * fin["length"] / fin["slab"], d, 1000 * d * fin["length"] / fin["slab"]


def _plane_fo(name, x, op, fields, y1):
    return (f"    {name} {{ type surfaceFieldValue; libs (fieldFunctionObjects); regionType sampledSurface; name {name};\n"
            f"      sampledSurfaceDict {{ type cuttingPlane; planeType pointAndNormal;\n"
            f"        pointAndNormalDict {{ point ({x} 0 0); normal (1 0 0); }}\n"
            f"        bounds (-1 -1 -1) (1 {y1} 1); interpolate false; }}\n"
            f"      operation {op}; weightField none; fields ({fields}); writeFields false; writeControl timeStep; writeInterval 50; }}\n")


def _case_files(dom, fin=None, fans=False):
    x0, y0, z0, x1, y1, z1 = dom["bbox_m"]
    m = 0.002
    x0, y0, z0, x1, y1, z1 = x0 - m, y0 - m, z0 - m, x1 + m, y1 + m, z1 + m
    n = [max(4, round((b - a) / H)) for a, b in ((x0, x1), (y0, y1), (z0, z1))]
    px, py, pz = dom["inside_m"]
    hdr = "FoamFile { version 2.0; format ascii; class %s; object %s; }\n"
    f = {}
    f["system/blockMeshDict"] = hdr % ("dictionary", "blockMeshDict") + f"""
vertices ( ({x0} {y0} {z0}) ({x1} {y0} {z0}) ({x1} {y1} {z0}) ({x0} {y1} {z0})
           ({x0} {y0} {z1}) ({x1} {y0} {z1}) ({x1} {y1} {z1}) ({x0} {y1} {z1}) );
blocks ( hex (0 1 2 3 4 5 6 7) ({n[0]} {n[1]} {n[2]}) simpleGrading (1 1 1) );
boundary ( background {{ type patch; faces ( (0 3 2 1) (4 5 6 7) (0 1 5 4) (2 3 7 6) (0 4 7 3) (1 2 6 5) ); }} );
"""
    f["system/snappyHexMeshDict"] = hdr % ("dictionary", "snappyHexMeshDict") + f"""
castellatedMesh true; snap true; addLayers false;
geometry {{ domain.stl {{ type triSurfaceMesh; name domain;
    regions {{ inlet {{ name inlet; }} outlet {{ name outlet; }} walls {{ name walls; }} }} }} }};
castellatedMeshControls {{
    maxLocalCells 2000000; maxGlobalCells 8000000; minRefinementCells 0; nCellsBetweenLevels 2;
    features ();
    refinementSurfaces {{ domain {{ level (1 1);
        regions {{ inlet {{ level (1 1); patchInfo {{ type patch; }} }} outlet {{ level (1 1); patchInfo {{ type patch; }} }}
                  walls {{ level (1 1); patchInfo {{ type wall; }} }} }} }} }};
    resolveFeatureAngle 30; refinementRegions {{}}; locationInMesh ({px} {py} {pz}); allowFreeStandingZoneFaces true;
}};
snapControls {{ nSmoothPatch 3; tolerance 2.0; nSolveIter 50; nRelaxIter 5; nFeatureSnapIter 10;
    implicitFeatureSnap true; explicitFeatureSnap false; multiRegionFeatureSnap false; }};
addLayersControls {{ relativeSizes true; layers {{}}; expansionRatio 1.2; finalLayerThickness 0.5; minThickness 0.1;
    nGrow 0; featureAngle 60; nRelaxIter 3; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10;
    maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3; minMedialAxisAngle 90; nBufferCellsNoExtrude 0;
    nLayerIter 50; }};
meshQualityControls {{ maxNonOrtho 65; maxBoundarySkewness 20; maxInternalSkewness 4; maxConcave 80; minVol 1e-13;
    minTetQuality 1e-15; minArea -1; minTwist 0.02; minDeterminant 0.001; minFaceWeight 0.05; minVolRatio 0.01;
    minTriangleTwist -1; nSmoothScale 4; errorReduction 0.75; relaxed {{ maxNonOrtho 75; }} }};
mergeTolerance 1e-6;
"""
    fz = (dom.get("fans") or {}) if fans else {}
    fan_actions, fan_opts = "", ""
    if fz:
        import math
        a = math.pi * ((fz["r_out"] / 1000) ** 2 - (fz["r_hub"] / 1000) ** 2)
        p0, qmax = FAN[0][1] / 1.2, FAN[-1][0]                      # kinematic
        su, sp = p0 / (fz["t"] / 1000), p0 * a / qmax / (fz["t"] / 1000)
        for z in fz["zones"]:
            p1 = " ".join(str(v / 1000) for v in z["p1"])
            p2 = " ".join(str(v / 1000) for v in z["p2"])
            fan_actions += (f"{{ name {z['name']}Set; type cellSet; action new; source cylinderToCell; point1 ({p1}); "
                            f"point2 ({p2}); radius {fz['r_out'] / 1000}; innerRadius {fz['r_hub'] / 1000 - 0.001}; }}\n"
                            f"{{ name {z['name']}; type cellZoneSet; action new; source setToCellZone; set {z['name']}Set; }}\n")
            d = " ".join(str(su * v) for v in z["dir"])
            fan_opts += (f"{z['name']} {{ type vectorSemiImplicitSource; selectionMode cellZone; cellZone {z['name']};\n"
                         f"    volumeMode specific; sources {{ U (({d}) {-sp}); }} }}\n")
    if fin:
        dx, dy, dz = _fin_d(fin)
        f["system/topoSetDict"] = hdr % ("dictionary", "topoSetDict") + f"""
actions ( {{ name finsSet; type cellSet; action new; source boxToCell; box ({fin['x0']} -1 -1) ({fin.get('x1', 1)} {fin['y1']} 1); }}
          {{ name fins; type cellZoneSet; action new; source setToCellZone; set finsSet; }}
{fan_actions} );
"""
        f["system/fvOptions"] = hdr % ("dictionary", "fvOptions") + f"""
fins {{ type explicitPorositySource; explicitPorositySourceCoeffs {{ selectionMode cellZone; cellZone fins;
    type DarcyForchheimer; DarcyForchheimerCoeffs {{ d ({dx:.4e} {dy:.4e} {dz:.4e}); f (0 0 0);
    coordinateSystem {{ type cartesian; origin (0 0 0); rotation {{ type axes; e1 (1 0 0); e2 (0 1 0); }} }} }} }} }}
{fan_opts}"""
    f["system/decomposeParDict"] = hdr % ("dictionary", "decomposeParDict") + f"numberOfSubdomains {NP};\nmethod scotch;\n"
    f["system/controlDict"] = hdr % ("dictionary", "controlDict") + f"""
application simpleFoam; startFrom latestTime; startTime 0; stopAt endTime; endTime {ITER_ASM if fans else ITER}; deltaT 1;
writeControl timeStep; writeInterval {ITER_ASM if fans else ITER}; purgeWrite 0; writeFormat binary; writePrecision 8; runTimeModifiable false;
functions {{
{(_plane_fo("finIn", fin["x0"] - 0.0015, "areaAverage", "ptot magU", fin["y1"]) + _plane_fo("finCoV", fin["x0"] + 0.004, "CoV", "U", fin["y1"])) if fin else ""}    ptot {{ type pressure; libs (fieldFunctionObjects); mode total; rho rhoInf; rhoInf 1.2; pRef 0;
            result ptot; writeControl timeStep; writeInterval 50; executeControl timeStep; executeInterval 50; }}
    magU {{ type mag; libs (fieldFunctionObjects); field U; result magU;
            writeControl timeStep; writeInterval 50; executeControl timeStep; executeInterval 50; }}
    inlet {{ type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name inlet; operation areaAverage;
             fields (ptot magU); writeFields false; writeControl timeStep; writeInterval 50; }}
    outlet {{ type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name outlet; operation areaAverage;
              fields (ptot magU); writeFields false; writeControl timeStep; writeInterval 50; }}
    flowIn {{ type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name inlet; operation sum;
              fields (phi); writeFields false; writeControl timeStep; writeInterval 50; }}
    fanInCoV {{ type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name inlet; operation CoV;
                fields (U); writeFields false; writeControl timeStep; writeInterval 50; }}
    outletUCoV {{ type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name outlet; operation CoV;
                  fields (U); writeFields false; writeControl timeStep; writeInterval 50; }}
    outletCoV {{ type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name outlet; operation CoV;
                 fields (magU); writeFields false; writeControl timeStep; writeInterval 50; }}
}}
"""
    f["system/fvSchemes"] = hdr % ("dictionary", "fvSchemes") + """
ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; limited cellLimited Gauss linear 1; grad(U) $limited; grad(k) $limited; grad(omega) $limited; }
divSchemes { default none; div(phi,U) bounded Gauss linearUpwind limited; div(phi,k) bounded Gauss upwind;
             div(phi,omega) bounded Gauss upwind; div((nuEff*dev2(T(grad(U))))) Gauss linear; }
laplacianSchemes { default Gauss linear limited corrected 0.33; }
interpolationSchemes { default linear; }
snGradSchemes { default limited corrected 0.33; }
wallDist { method meshWave; }
"""
    f["system/fvSolution"] = hdr % ("dictionary", "fvSolution") + """
solvers { p { solver GAMG; smoother GaussSeidel; tolerance 1e-7; relTol 0.05; }
          "(U|k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0.1; } }
SIMPLE { nNonOrthogonalCorrectors 1; consistent yes; residualControl { p 2e-4; U 2e-5; "(k|omega)" 2e-5; } }
relaxationFactors { equations { U 0.8; ".*" 0.7; } fields { p 1; } }
"""
    f["constant/transportProperties"] = hdr % ("dictionary", "transportProperties") + "transportModel Newtonian;\nnu 1.5e-05;\n"
    f["constant/turbulenceProperties"] = hdr % ("dictionary", "turbulenceProperties") + \
        "simulationType RAS;\nRAS { RASModel kOmegaSST; turbulence on; printCoeffs off; }\n"
    bc = lambda inlet, outlet, walls: f"boundaryField {{ inlet {{ {inlet} }} outlet {{ {outlet} }} walls {{ {walls} }} }}\n"
    if fans:
        curve = " ".join(f"({q} {dp / 1.2:.4f})" for q, dp in FAN)          # kinematic, as simpleFoam's p
        fp = lambda d: (f"type fanPressure; direction {d}; fanCurve table ({curve}); p0 uniform 0; value uniform 0;"
                        if not fz else "type totalPressure; p0 uniform 0; value uniform 0;")
        f["0.orig/U"] = hdr % ("volVectorField", "U") + "dimensions [0 1 -1 0 0 0 0];\ninternalField uniform (0 0 0);\n" + bc(
            "type pressureInletOutletVelocity; value uniform (0 0 0);",
            "type pressureInletOutletVelocity; value uniform (0 0 0);", "type noSlip;")
        f["0.orig/p"] = hdr % ("volScalarField", "p") + "dimensions [0 2 -2 0 0 0 0];\ninternalField uniform 0;\n" + bc(
            fp("in"), fp("out"), "type zeroGradient;")
    else:
        f["0.orig/U"] = hdr % ("volVectorField", "U") + "dimensions [0 1 -1 0 0 0 0];\ninternalField uniform (0 0 0);\n" + bc(
            f"type flowRateInletVelocity; volumetricFlowRate {Q}; extrapolateProfile no; value uniform (0 0 0);",
            "type inletOutlet; inletValue uniform (0 0 0); value uniform (0 0 0);", "type noSlip;")
        f["0.orig/p"] = hdr % ("volScalarField", "p") + "dimensions [0 2 -2 0 0 0 0];\ninternalField uniform 0;\n" + bc(
            "type zeroGradient;", "type fixedValue; value uniform 0;", "type zeroGradient;")
    f["0.orig/k"] = hdr % ("volScalarField", "k") + "dimensions [0 2 -2 0 0 0 0];\ninternalField uniform 0.02;\n" + bc(
        "type inletOutlet; inletValue uniform 0.02; value uniform 0.02;" if fans else
        "type turbulentIntensityKineticEnergyInlet; intensity 0.05; value uniform 0.02;",
        "type inletOutlet; inletValue uniform 0.02; value uniform 0.02;", "type kqRWallFunction; value uniform 0.02;")
    f["0.orig/omega"] = hdr % ("volScalarField", "omega") + "dimensions [0 0 -1 0 0 0 0];\ninternalField uniform 50;\n" + bc(
        "type inletOutlet; inletValue uniform 50; value uniform 50;" if fans else
        "type turbulentMixingLengthFrequencyInlet; mixingLength 0.005; value uniform 50;",
        "type inletOutlet; inletValue uniform 50; value uniform 50;", "type omegaWallFunction; value uniform 50;")
    f["0.orig/nut"] = hdr % ("volScalarField", "nut") + "dimensions [0 2 -1 0 0 0 0];\ninternalField uniform 0;\n" + bc(
        "type calculated; value uniform 0;", "type calculated; value uniform 0;", "type nutkWallFunction; value uniform 0;")
    f["run.sh"] = f"""#!/bin/bash
source /usr/lib/openfoam/openfoam2406/etc/bashrc || true   # returns non-zero in this image
set -e
cd /case
blockMesh > log.blockMesh 2>&1
snappyHexMesh -overwrite > log.snappy 2>&1
[ -f system/topoSetDict ] && topoSet > log.topoSet 2>&1
checkMesh > log.checkMesh 2>&1 || true
rm -rf 0 && cp -r 0.orig 0
decomposePar -force > log.decompose 2>&1
mpirun --allow-run-as-root --oversubscribe -np {NP} simpleFoam -parallel > log.simpleFoam 2>&1
"""
    return f


def _dat(pp, name):
    """A function object's output; after a restart it is under the restart's start time, so take the latest."""
    base = os.path.join(pp, name)
    return os.path.join(base, sorted(os.listdir(base), key=float)[-1], "surfaceFieldValue.dat")


def _last(path, cols):
    rows = [l.split() for l in open(path) if l.strip() and not l.startswith("#")]
    return dict(zip(cols, map(float, rows[-1][1:]))), int(float(rows[-1][0]))


def evaluate(part, params, tag=None, extend=None):
    """extend: carry an already solved case on to that many iterations (the assembly converges slowly: the fans' flow
    builds up over thousands of SIMPLE iterations against the fins' resistance) and collect it again."""
    fin = {"funnel": FIN, "assembly": FIN_ASM}.get(part)
    fans = part == "assembly"
    key = hashlib.sha1(json.dumps([part, params, Q, H, ITER] + ([fin] if fin else []), sort_keys=True).encode()
                       ).hexdigest()[:10] if not fans else hashlib.sha1(json.dumps(
        [part, params, FAN, FIN_ASM, H, ITER_ASM, FAN_MODEL], sort_keys=True).encode()).hexdigest()[:10]
    run = os.path.join(RUNS, f"{part}_{tag or key}")
    res_path = os.path.join(run, "result.json")
    conf = os.path.join(RUNS, "containers.conf")
    if extend and os.path.exists(res_path):
        cd = os.path.join(run, "system", "controlDict")
        txt = re.sub(r"endTime \d+;", f"endTime {extend};", open(cd).read())
        open(cd, "w").write(re.sub(r"writeInterval (\d+); purgeWrite", f"writeInterval {extend}; purgeWrite", txt))
        sh = (f"source /usr/lib/openfoam/openfoam2406/etc/bashrc || true; cd /case; "
              f"mpirun --allow-run-as-root --oversubscribe -np {NP} simpleFoam -parallel > log.simpleFoam.{extend} 2>&1")
        r = subprocess.run(["podman", "run", "--rm", "-v", f"{run}:/case", IMAGE, "bash", "-c", sh],
                           env=dict(os.environ, CONTAINERS_CONF_OVERRIDE=conf), capture_output=True, text=True,
                           timeout=14400)
        dom = json.load(open(os.path.join(run, "constant", "triSurface", "domain.json")))
        return _collect(run, part, params, dom, fin, fans, r, res_path)
    if os.path.exists(res_path):
        return json.load(open(res_path))
    os.makedirs(os.path.join(run, "constant", "triSurface"), exist_ok=True)
    env = dict(os.environ, CFD_HERE=HERE, CFD_PART=part, CFD_PARAMS=json.dumps(params),
               CFD_SLAB=str(fin["slab"] * 1000 if part == "funnel" else 0),
               CFD_OUT=os.path.join(run, "constant", "triSurface"))
    g = subprocess.run(["freecadcmd", "-c", f"exec(open('{os.path.join(HERE, 'geometry.py')}').read())"],
                       env=env, capture_output=True, text=True, timeout=600)
    if "GEOM reject" in g.stdout:
        res = {"part": part, "params": params, "error": "clearance", "log": g.stdout[-300:]}
        json.dump(res, open(res_path, "w"), indent=1)
        return res
    if "GEOM ok" not in g.stdout:
        res = {"part": part, "params": params, "error": "geometry", "log": (g.stdout + g.stderr)[-2000:]}
        json.dump(res, open(res_path, "w"), indent=1)
        return res
    dom = json.load(open(os.path.join(run, "constant", "triSurface", "domain.json")))
    for rel, text in _case_files(dom, fin, fans).items():
        os.makedirs(os.path.dirname(os.path.join(run, rel)), exist_ok=True)
        open(os.path.join(run, rel), "w").write(text)
    if not os.path.exists(conf):
        os.makedirs(RUNS, exist_ok=True)
        open(conf, "w").write("[containers]\nkeyring = false\n")   # the session keyring quota is exhausted here
    r = subprocess.run(["podman", "run", "--rm", "-v", f"{run}:/case", IMAGE, "bash", "/case/run.sh"],
                       env=dict(os.environ, CONTAINERS_CONF_OVERRIDE=conf), capture_output=True, text=True, timeout=7200)
    return _collect(run, part, params, dom, fin, fans, r, res_path)


def _collect(run, part, params, dom, fin, fans, r, res_path):
    pp = os.path.join(run, "postProcessing")
    try:
        inl, it = _last(_dat(pp, "inlet"), ["ptot", "magU"])
        out, _ = _last(_dat(pp, "outlet"), ["ptot", "magU"])
        cov, _ = _last(_dat(pp, "outletCoV"), ["cov"])
        cells = next((l.split()[-1] for l in open(os.path.join(run, "log.checkMesh")) if l.strip().startswith("cells:")), "?")
        res = {"part": part, "params": params, "iter": it, "cells": cells, "dp_total": inl["ptot"] - out["ptot"],
               "u_in": inl["magU"], "u_out": out["magU"], "cov": cov["cov"], "areas_mm2": dom["areas_mm2"],
               "clearance_mm": dom["clearance_mm"]}
        if fans:
            fl, _ = _last(_dat(pp, "flowIn"), ["phi"])
            def vcov(name):
                row = [l.split() for l in open(_dat(pp, name))
                       if l.strip() and l[0] != "#"][-1]
                return [abs(float(v.strip("()"))) for v in row[1:4]]
            fc = [l.split() for l in open(_dat(pp, "finCoV"))
                  if l.strip() and l[0] != "#"][-1]
            res = {"part": part, "params": params, "iter": it, "cells": cells, "q": abs(fl["phi"]),
                   "dp_total": inl["ptot"] - out["ptot"], "cov_fins": abs(float(fc[1].strip("("))),
                   "cov_fan_in": vcov("fanInCoV")[1], "cov_fan_out": vcov("outletUCoV")[0],
                   "areas_mm2": dom["areas_mm2"], "fan": FAN, "fin": fin}
        elif fin:   # the duct's own loss stops at the fin face; the evenness is read just inside the fins
            fi, _ = _last(_dat(pp, "finIn"), ["ptot", "magU"])
            fc = [l.split() for l in open(_dat(pp, "finCoV"))
                  if l.strip() and l[0] != "#"][-1]
            res.update(dp_total=inl["ptot"] - fi["ptot"], dp_fins=fi["ptot"] - out["ptot"],
                       cov_n=abs(float(fc[1].strip("("))), fin=fin)
    except Exception as e:   # noqa: BLE001 (record what failed and move on)
        res = {"part": part, "params": params, "error": f"solve: {e}", "log": (r.stdout + r.stderr)[-2000:]}
    if "error" not in res and "cov_n" not in res and not fans:
        res["cov_n"] = normal_cov(run)
    json.dump(res, open(res_path, "w"), indent=1)
    return res


def normal_cov(run):
    """CoV of U_x over the outlet patch (both ducts' outlets face X), from the converged fields."""
    hdr = "FoamFile { version 2.0; format ascii; class dictionary; object covUn; }\n"
    open(os.path.join(run, "system", "covUn"), "w").write(hdr + (
        "functions { covUn { type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name outlet;\n"
        "  operation CoV; fields (U); writeFields false; } }\n"))
    sh = ("source /usr/lib/openfoam/openfoam2406/etc/bashrc || true; cd /case; "
          "[ -d processor0 ] && [ ! -d \"$(ls -d processor0/[1-9]* | sort -n | tail -1 | xargs basename)\" ] "
          "&& reconstructPar -latestTime > log.reconstruct 2>&1; "
          "postProcess -latestTime -fields '(U)' -dict system/covUn > log.covUn 2>&1")
    conf = os.path.join(RUNS, "containers.conf")
    subprocess.run(["podman", "run", "--rm", "-v", f"{run}:/case", IMAGE, "bash", "-c", sh],
                   env=dict(os.environ, CONTAINERS_CONF_OVERRIDE=conf), check=True, capture_output=True)
    base = os.path.join(run, "postProcessing", "covUn")
    t = sorted(os.listdir(base), key=float)[-1]
    rows = [l.split() for l in open(os.path.join(base, t, "surfaceFieldValue.dat")) if l.strip() and l[0] != "#"]
    return abs(float(rows[-1][1].strip("(")))


def rescore(part):
    """Add cov_n to cached results that predate it."""
    for d in sorted(os.listdir(RUNS)):
        f = os.path.join(RUNS, d, "result.json")
        if d.startswith(part + "_") and os.path.exists(f):
            res = json.load(open(f))
            if "error" in res or "cov_n" in res:
                continue
            res["cov_n"] = normal_cov(os.path.join(RUNS, d))
            json.dump(res, open(f, "w"), indent=1)
            print(d, round(res["cov_n"], 3), flush=True)


# the shape parameters each duct exposes (ducts_v2.P / PI) and the ranges studied
BOUNDS = {
    "funnel": {"centre": [(1.2, 4.0), (0.6, 1.6)], "shape": [(1.2, 4.0), (0.6, 1.6)], "round_until": (0.4, 0.85)},
    "exhaust": {"flare": [(1.2, 4.0), (0.6, 1.6), (0.3, 0.9)]},
}


def _flat(part):
    out = []
    for k, v in BOUNDS[part].items():
        out += [(k, i, b) for i, b in enumerate(v)] if isinstance(v, list) else [(k, None, v)]
    return out


def _params(part, x):
    p = {}
    for (k, i, _), xv in zip(_flat(part), x):
        if i is None:
            p[k] = round(xv, 3)
        else:
            p.setdefault(k, []).append(round(xv, 3))
    return p


def score(res):
    """Lower is better. funnel: an even feed across the fin inlet matters most, the loss second; exhaust: the loss
    matters most, an even draw over the fan second. Both normalised to the current shapes' baseline runs."""
    if "error" in res:
        return float("inf")
    if res["part"] == "funnel":
        return res["cov"] / 0.210 + 0.5 * res["dp_total"] / 7.91
    return res["dp_total"] / 6.28 + 0.5 * res["cov"] / 0.845


def sweep(part, n, seed=1, workers=2):
    import random
    from concurrent.futures import ThreadPoolExecutor
    rnd = random.Random(seed)
    dims = _flat(part)
    cols = [[(j + rnd.random()) / n for j in range(n)] for _ in dims]
    for c in cols:
        rnd.shuffle(c)
    xs = [[lo + (hi - lo) * cols[d][j] for d, (_, _, (lo, hi)) in enumerate(dims)] for j in range(n)]
    with ThreadPoolExecutor(workers) as ex:
        for res in ex.map(lambda x: evaluate(part, _params(part, x)), xs):
            print(json.dumps({k: res.get(k) for k in ("params", "dp_total", "cov", "error")}), flush=True)


def table(part):
    rows = []
    for d in os.listdir(RUNS):
        f = os.path.join(RUNS, d, "result.json")
        if d.startswith(part + "_") and os.path.exists(f):
            rows.append(json.load(open(f)))
    rows.sort(key=score)
    for r in rows:
        print(f"{score(r):7.3f}  dp {r.get('dp_total', float('nan')):6.2f} Pa  cov {r.get('cov', float('nan')):.3f}  "
              f"{json.dumps(r['params'])}  {r.get('error', '')}")


if __name__ == "__main__":
    if sys.argv[1] == "sweep":
        sweep(sys.argv[2], int(sys.argv[3]))
    elif sys.argv[1] == "rescore":
        rescore(sys.argv[2])
    elif sys.argv[1] == "table":
        table(sys.argv[2])
    elif sys.argv[1] == "eval":
        print(json.dumps(evaluate(sys.argv[2], json.loads(sys.argv[3]) if len(sys.argv) > 3 else {},
                                  sys.argv[4] if len(sys.argv) > 4 else None,
                                  int(sys.argv[5]) if len(sys.argv) > 5 else None), indent=1))
