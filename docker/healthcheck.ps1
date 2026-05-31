# docker/healthcheck.ps1
# Docker 容器健康检查脚本 (Windows)
#
# 检查项：
#   1. Python 应用进程是否运行
#   2. API 端点是否响应
#   3. 数据库连接是否正常
#   4. Redis 连接是否正常
#
# 用法：在 Dockerfile 或 docker-compose 中配置
#   HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 `
#     CMD ["powershell", "-File", "C:/app/docker/healthcheck.ps1"]

param(
    [string]$ApiBaseUrl = $env:API_BASE_URL,
    [string]$ApiHealthPath = $env:API_HEALTH_PATH,
    [string]$RedisUrl = $env:REDIS_URL,
    [string]$DatabaseUrl = $env:DATABASE_URL,
    [string]$AppProcessName = $env:APP_PROCESS_NAME,
    [int]$TimeoutSec = 5
)

# 默认值
if (-not $ApiBaseUrl) { $ApiBaseUrl = "http://localhost:3001" }
if (-not $ApiHealthPath) { $ApiHealthPath = "/api/v1/system/health" }
if (-not $RedisUrl) { $RedisUrl = "redis://localhost:6379/0" }
if (-not $AppProcessName) { $AppProcessName = "python" }

$ErrorActionPreference = "Stop"
$exitCode = 0

function Write-Fail {
    param([string]$Message)
    Write-Host "FAIL: $Message"
}

# ─── 1. 检测应用进程 ───────────────────────────────────────────

function Test-AppProcess {
    $proc = Get-Process -Name $AppProcessName -ErrorAction SilentlyContinue
    if ($proc) {
        return $true
    }
    Write-Fail "应用进程未运行 ($AppProcessName)"
    return $false
}

# ─── 2. 检测 API 端点 ──────────────────────────────────────────

function Test-ApiEndpoint {
    try {
        $response = Invoke-WebRequest -Uri "$ApiBaseUrl$ApiHealthPath" -TimeoutSec $TimeoutSec -UseBasicParsing -SkipCertificateCheck -ErrorAction Stop
        if ($response.StatusCode -eq 200 -or $response.StatusCode -eq 204) {
            return $true
        }
    }
    catch {
        try {
            $response = Invoke-WebRequest -Uri "$ApiBaseUrl/" -TimeoutSec $TimeoutSec -UseBasicParsing -SkipCertificateCheck -ErrorAction Stop
            if ($response.StatusCode -eq 200) {
                return $true
            }
        }
        catch {}
    }
    Write-Fail "API 端点无响应"
    return $false
}

# ─── 3. 检测数据库连接 ─────────────────────────────────────────

function Test-Database {
    if (-not $DatabaseUrl) {
        # SQLite 模式
        $configDir = if ($env:CONFIG_DIR) { $env:CONFIG_DIR } else { "C:\config" }
        if (Test-Path "$configDir\mediavault.db" -or (Test-Path "C:\app\database\mediavault.db")) {
            return $true
        }
    }
    else {
        # PostgreSQL 模式
        if ($DatabaseUrl -match '@([^:/]+):?(\d+)?/') {
            $dbHost = $Matches[1]
            $dbPort = if ($Matches[2]) { $Matches[2] } else { "5432" }
            try {
                $tcp = New-Object System.Net.Sockets.TcpClient
                $tcp.Connect($dbHost, [int]$dbPort)
                $tcp.Close()
                return $true
            }
            catch {}
        }
    }
    Write-Fail "数据库连接失败"
    return $false
}

# ─── 4. 检测 Redis 连接 ────────────────────────────────────────

function Test-Redis {
    $redisHost = "localhost"
    $redisPort = "6379"
    if ($RedisUrl -match '://([^:/]+):?(\d+)?') {
        $redisHost = $Matches[1]
        if ($Matches[2]) { $redisPort = $Matches[2] }
    }
    try {
        $tcp = New-Object System.Net.Sockets.TcpClient
        $tcp.Connect($redisHost, [int]$redisPort)
        $tcp.Close()
        return $true
    }
    catch {}
    Write-Fail "Redis 连接失败"
    return $false
}

# ─── 主逻辑 ─────────────────────────────────────────────────────

if (-not (Test-AppProcess)) { $exitCode = 1 }
if (-not (Test-ApiEndpoint)) { $exitCode = 1 }
if (-not (Test-Database)) { $exitCode = 1 }
if (-not (Test-Redis)) { $exitCode = 1 }

exit $exitCode
