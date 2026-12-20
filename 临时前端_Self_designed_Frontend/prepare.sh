#!/usr/bin/env bash
set -euo pipefail
umask 077
front=$(cd -- "$(dirname -- "$0")" && pwd -P)
project=$(dirname -- "$front")
test_data="$project/临时他人测试存放"
mkdir -p "$test_data"/{示例,任务,运行/tmp,验收}
# 准备公开谱索引会调用 xmllint。使用项目内的命令，避免依赖登录环境。
export PATH="$project/.conda/envs/SCORES/bin:$PATH"
export TMPDIR="$test_data/运行/tmp"
export PYTHONNOUSERSITE=1
export PYTHONDONTWRITEBYTECODE=1

bash "$front/prepare_omr.sh"
"$project/.conda/envs/SCORES/bin/python" -B "$front/prepare_editions.py"

# 只补充缺失的内置示例，保留开发者修改。先写临时文件，再用硬链接发布。
example="$test_data/示例/D-G.123"
if [[ ! -e "$example" && ! -L "$example" ]]; then
    temp=$(mktemp "$test_data/示例/.demo.XXXXXXXX")
    trap 'rm -f -- "$temp"' EXIT
    cp -- "$project/示例/D-G.123" "$temp"
    ln -T -- "$temp" "$example" || cmp -s -- "$temp" "$example"
fi
