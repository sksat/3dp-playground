# FreeCAD の GUI 上で実行し、ドキュメントを色付き GLB に書き出す。
#
# 色は ViewProvider (ShapeAppearance) にしか無いので freecadcmd では取れない。
# QT_QPA_PLATFORM=offscreen で GUI を起動すれば、ウィンドウ無しで ViewProvider が復元される。
#
# 引数は環境変数で渡す (FreeCAD の argv はスクリプト名以外も自分で解釈してしまうため):
#   FC_EXPORT_IN   入力 .FCStd
#   FC_EXPORT_OUT  出力 .glb
#   FC_EXPORT_LOG  結果 JSON の書き出し先
import glob
import json
import os
import re
import sys
import traceback
import zipfile

result = {"ok": False}
try:
    import FreeCAD
    import ImportGui

    src = os.path.abspath(os.environ["FC_EXPORT_IN"])
    # GL コンテキストが無い状態でリンク先ドキュメントを芋づる式に読ませると
    # GUI 側で止まって戻らない (FreeCAD 1.1.4)。リンク先を先に 1 つずつ開いておくと
    # リンクは解決済みになり止まらない。同じディレクトリ以下だけでは、
    # ほかのディレクトリへのリンク (bc250_case -> ../bc250) が芋づる式に残り、
    # たまに止まった。リンク先は Document.xml の file="..." からたどり、
    # リンクされる側から順に開く。
    def linked_files(path):
        with zipfile.ZipFile(path) as z:
            xml = z.read("Document.xml").decode("utf-8", "replace")
        base = os.path.dirname(path)
        return sorted(
            {os.path.abspath(os.path.join(base, f)) for f in re.findall(r'file="([^"]+\.FCStd)"', xml)}
        )

    order, seen = [], set()

    def visit(path):
        if path in seen or not os.path.exists(path):
            return
        seen.add(path)
        for dep in linked_files(path):
            visit(dep)
        order.append(path)

    visit(src)
    # リンクされていない同じディレクトリ以下のドキュメントも、従来どおり開いておく
    for path in sorted(
        glob.glob(os.path.join(os.path.dirname(src), "**", "*.FCStd"), recursive=True)
    ):
        visit(os.path.abspath(path))
    for path in order:
        if path != src:
            FreeCAD.openDocument(path)
    result["preopened"] = [os.path.relpath(p, os.path.dirname(src)) for p in order if p != src]
    doc = FreeCAD.openDocument(src)
    # FeaturePython の Proxy が読めない (Workbench 未導入) 場合も保存済み Shape は残るので、
    # recompute はせずに保存時の形状をそのまま書き出す。
    roots = [
        o
        for o in doc.RootObjects
        if o.TypeId not in ("App::Origin", "Spreadsheet::Sheet")
        and getattr(o, "ViewObject", None) is not None
        and o.ViewObject.Visibility
    ]
    result["roots"] = [o.Name for o in roots]
    result["linked_documents"] = sorted(
        d for d in FreeCAD.listDocuments() if d != doc.Name
    )
    result["broken"] = [
        f"{d.Name}:{o.Name}"
        for d in FreeCAD.listDocuments().values()
        for o in d.Objects
        if hasattr(o, "Shape") and o.Shape.isNull() and o.TypeId.startswith("Part::")
    ]
    ImportGui.export(roots, os.environ["FC_EXPORT_OUT"])
    result["ok"] = os.path.exists(os.environ["FC_EXPORT_OUT"])
except Exception:  # noqa: BLE001 結果 JSON に残して呼び出し側で失敗扱いにする
    result["error"] = traceback.format_exc()

with open(os.environ["FC_EXPORT_LOG"], "w") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
sys.stdout.flush()
# 通常終了だと GUI のイベントループに入って戻ってこない
os._exit(0 if result["ok"] else 1)
