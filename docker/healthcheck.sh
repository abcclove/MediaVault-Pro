#!/bin/bash
# docker/healthcheck.sh
# Docker 容器健康检查脚本 (Linux)
#
# 检查项：
#   1. Python 应用进程是否运行
#   2. API 端点是否响应
#   3. 数据库连接是否正常
#   4. Redis 连接是否正常
#
# 用法：在 Dockerfile 或 docker-compose 中配置
#   HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
#     CMD /app/docker/healthcheck.sh || exit 1

set -e

# 配置
API_BASE_URL="${API_BASE_URL:-http://localhost:3001}"
API_HEALTH_PATH="${API_HEALTH_PATH:-/api/v1/system/health}"
REDIS_URL="${REDIS_URL:-redis://localhost:6379/0}"
DATABASE_URL="${DATABASE_URL:-}"
APP_PROCESS_NAME="${APP_PROCESS_NAME:-python}"
TIMEOUT=5

# ─── 1. 检测应用进程 ───────────────────────────────────────────

check_process() {
    if pgrep -f "${APP_PROCESS_NAME}" > /dev/null 2>&1; then
        return 0
    fi
    echo "FAIL: 应用进程未运行 (${APP_PROCESS_NAME})"
    return 1
}

# ─── 2. 检测 API 端点 ──────────────────────────────────────────

check_api() {
    local http_code
    http_code=$(curl -s -o /dev/null -w "%{http_code}" --max-time "${TIMEOUT}" "${API_BASE_URL}${API_HEALTH_PATH}" 2>/dev/null || echo "000")
    if [ "${http_code}" = "200" ] || [ "${http_code}" = "204" ]; then
        return 0
    fi
    # 尝试根路径作为备选
    http_code=$(curl -s -o /dev/null -w "%{http_code}" --max-time "${TIMEOUT}" "${API_BASE_URL}/" 2>/dev/null || echo "000")
    if [ "${http_code}" = "200" ]; then
        return 0
    fi
    echo "FAIL: API 端点无响应 (HTTP ${http_code})"
    return 1
}

# ─── 3. 检测数据库连接 ─────────────────────────────────────────

check_database() {
    if [ -z "${DATABASE_URL}" ]; then
        # SQLite 模式：检查数据库文件是否存在
        if [ -f "${CONFIG_DIR:-/config}/mediavault.db" ] || [ -f "/app/database/mediavault.db" ]; then
            return 0
        fi
    else
        # PostgreSQL 模式：检查端口连通性
        # 从 DATABASE_URL 解析 host:port
        local db_host db_port
        db_host=$(echo "${DATABASE_URL}" | sed -n 's|.*@\([^:/]*\).*|\1|p')
        db_port=$(echo "${DATABASE_URL}" | sed -n 's|.*:\([0-9]*\)/.*|\1|p')
        db_host="${db_host:-localhost}"
        db_port="${db_port:-5432}"

        if command -v pg_isready > /dev/null 2>&1; then
            if pg_isready -h "${db_host}" -p "${db_port}" -t "${TIMEOUT}" > /dev/null 2>&1; then
                return 0
            fi
        elif command -v nc > /dev/null 2>&1; then
            if nc -z -w "${TIMEOUT}" "${db_host}" "${db_port}" > /dev/null 2>&1; then
                return 0
            fi
        fi
    fi
    echo "FAIL: 数据库连接失败"
    return 1
}

# ─── 4. 检测 Redis 连接 ────────────────────────────────────────

check_redis() {
    local redis_host redis_port
    redis_host=$(echo "${REDIS_URL}" | sed -n 's|.*://\([^:/]*\).*|\1|p')
    redis_port=$(echo "${REDIS_URL}" | sed -n 's|.*:\([0-9]*\).*|\1|p')
    redis_host="${redis_host:-localhost}"
    redis_port="${redis_port:-6379}"

    if command -v redis-cli > /dev/null 2>&1; then
        if redis-cli -h "${redis_host}" -p "${redis_port}" ping | grep -q PONG; then
            return 0
        fi
    elif command -v nc > /dev/null 2>&1; then
        if nc -z -w "${TIMEOUT}" "${redis_host}" "${redis_port}" > /dev/null 2>&1; then
            return 0
        fi
    else
        # 无法检测时假定正常（非关键依赖）
        return 0
    fi
    echo "FAIL: Redis 连接失败"
    return 1
}

# ─── 主逻辑 ─────────────────────────────────────────────────────

main() {
    local failed=0

    check_process || failed=1
    check_api || failed=1
    check_database || failed=1
    check_redis || failed=1

    if [ "${failed}" -eq 0 ]; then
        exit 0
    else
        exit 1
    fi
}

main
