#!/usr/bin/env bash
# vendor/ 以下の submodule を partial clone + sparse-checkout で初期化・更新する
#
# 巨大なリポジトリ（FreeCAD-library 約 3GB 等）から必要なファイルだけを取得する。
# 対象: vendor/<name>.sparse がある submodule（.sparse に sparse-checkout パターン）
#
# .gitmodules では update = none にしてあり、`git submodule update --init` や
# `git clone --recursive` では取得されない（全ファイル取得の事故防止）。
# 必ずこのスクリプト経由で取得する。
#
# 使い方:
#   tools/setup_vendor.sh            # 全 vendor submodule
#   tools/setup_vendor.sh FreeCAD-library
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

names=("$@")
if ((${#names[@]} == 0)); then
    for f in vendor/*.sparse; do names+=("$(basename "$f" .sparse)"); done
fi

for name in "${names[@]}"; do
    path="vendor/$name"
    sparse="vendor/$name.sparse"
    [[ -f $sparse ]] || { echo "error: $sparse がありません" >&2; exit 1; }
    url=$(git config -f .gitmodules "submodule.$path.url")
    patterns=()
    while IFS= read -r line; do
        [[ -z $line || $line == \#* ]] || patterns+=("$line")
    done < "$sparse"

    if ! git -C "$path" rev-parse --git-dir > /dev/null 2>&1 || \
       [[ $(git -C "$path" rev-parse --show-toplevel) != "$PWD/$path" ]]; then
        echo "clone   $path (blob:none, sparse)"
        git submodule init "$path"
        rmdir "$path" 2> /dev/null || true
        git clone --filter=blob:none --no-checkout --sparse "$url" "$path"
        git submodule absorbgitdirs "$path"
    fi
    git -C "$path" sparse-checkout set --no-cone "${patterns[@]}"
    # update = none を一時的に上書きして、記録されたコミットをチェックアウト
    git -c "submodule.$path.update=checkout" submodule update "$path"
    echo "ok      $path ($(git -C "$path" rev-parse --short HEAD))"
done
