#!/usr/bin/env bash
# Linux 和 macOS 使用相同的 Compose 配置。从文件管理器启动时，当前目录可能在项目之外。
set -euo pipefail
CDPATH='' cd -- "$(dirname "$0")"

scores_error() {
    printf '%s\n' "$@" >&2
    exit 1
}

[[ -f compose.yaml ]] || scores_error "缺少 compose.yaml，请完整拉取仓库后重试。"
docker compose version >/dev/null 2>&1 ||
    scores_error "请先安装 Docker 和 Docker Compose v2.20 或更高版本。"
[[ $(docker info --format '{{.OSType}}' 2>/dev/null) == linux ]] ||
    scores_error "无法连接 Linux 容器引擎。请启动 Docker 并检查当前账号的访问权限。"

if [[ -n ${SCORES_PORT:-} ]]; then
    [[ $SCORES_PORT =~ ^[1-9][0-9]{0,4}$ ]] && (( SCORES_PORT <= 65535 )) ||
        scores_error "SCORES_PORT 应为 1 到 65535 之间的十进制端口号。"
fi

printf '正在构建并启动 SCORES，首次启动需要一些时间。\n'
docker compose -f compose.yaml up -d --build --wait ||
    scores_error "启动失败。请检查上面的错误，或运行 docker compose logs web 查看日志。" \
        "如果端口已被占用，请先执行 export SCORES_PORT=18890 再重试。"

# 查询实际映射，以兼容在 .env 里指定的端口。只为本机地址打开浏览器。
address=$(docker compose -f compose.yaml port web 18889) ||
    scores_error "无法查询工作台端口，请运行 docker compose ps 检查服务。"
[[ $address =~ ^127\.0\.0\.1:[0-9]+$ ]] ||
    scores_error "工作台未返回预期的本机地址，请运行 docker compose ps 检查端口映射。"
printf '工作台已就绪  http://%s/\n' "$address"
if [[ -z ${CI:-} && $(uname -s) == Darwin ]]; then
    open "http://$address/" || printf '请在浏览器中打开上面的地址。\n'
fi
