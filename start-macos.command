#!/bin/bash
set -euo pipefail
CDPATH='' cd -- "$(dirname "$0")"

# 双击脚本时 Terminal 可能没有加载 Docker Desktop 的命令行路径。
export PATH="$PATH:$HOME/.docker/bin:/Applications/Docker.app/Contents/Resources/bin"
exec /bin/bash ./start-linux.sh
