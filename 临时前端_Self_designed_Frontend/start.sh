#!/usr/bin/env bash
set -euo pipefail
front=$(cd -- "$(dirname -- "$0")" && pwd)
project=$(dirname -- "$front")
port=${1:-18889}
if [[ ! $port =~ ^[1-9][0-9]{3,4}$ ]] || (( port < 1024 || port > 65535 )); then
    echo "请指定 1024 到 65535 之间的端口" >&2
    exit 2
fi
# 重复启动保留当前进程，避免中断已在队列中的转换。
unit=scores-test-workbench
if systemctl is-active --quiet "$unit"; then
    systemctl show "$unit" --property=ActiveState,ExecStart
    exit 0
fi
listeners=$(ss -H -lnt "sport = :$port")
if [[ -n "$listeners" ]]; then
    echo "端口 $port 已有监听进程" >&2
    exit 1
fi
bash "$front/prepare.sh"

# 资源限制作用于整个服务及其子进程。日志只进入本机的运行目录。
run="$project/临时他人测试存放/运行"
systemd-run --unit="$unit" --collect --working-directory="$front" \
    --property=Restart=on-failure --property=RestartSec=2 --property=MemoryMax=4G \
    --property=TasksMax=180 --property=CPUQuota=200% --property=UMask=0077 \
    --property="StandardOutput=append:$run/service.log" --property="StandardError=append:$run/service.log" \
    --setenv="TMPDIR=$run/tmp" --setenv=PYTHONNOUSERSITE=1 \
    "$project/.conda/envs/SCORES/bin/python" -B -u "$front/server.py" --host 127.0.0.1 --port "$port"
