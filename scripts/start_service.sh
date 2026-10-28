#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO_ROOT}"

echo "============================================================"
echo "  CDT-SolidWorks: On-Demand Service Launcher (PC 171)"
echo "============================================================"

# Locate Python
PYTHON_BIN=""
if [ -f "${REPO_ROOT}/.venv/Scripts/python.exe" ]; then
    PYTHON_BIN="${REPO_ROOT}/.venv/Scripts/python.exe"
elif [ -f "${REPO_ROOT}/.venv/bin/python" ]; then
    PYTHON_BIN="${REPO_ROOT}/.venv/bin/python"
elif [ -f "${REPO_ROOT}/venv/Scripts/python.exe" ]; then
    PYTHON_BIN="${REPO_ROOT}/venv/Scripts/python.exe"
elif command -v python3 &>/dev/null; then
    PYTHON_BIN="python3"
elif command -v python &>/dev/null; then
    PYTHON_BIN="python"
else
    echo "[ERROR] Python not found. Please setup .venv."
    exit 1
fi

PORT="${1:-8815}"

export CDT_SOLIDWORKS_BIND_HOST="127.0.0.1"
export CDT_SOLIDWORKS_PORT="${PORT}"
export CDT_SOLIDWORKS_ALLOWED_ROOTS="${CDT_SOLIDWORKS_ALLOWED_ROOTS:-${REPO_ROOT}}"
export CDT_SOLIDWORKS_TOPOLOGY_REFERENCE_SECRET="${CDT_SOLIDWORKS_TOPOLOGY_REFERENCE_SECRET:-cdt-sw-session-secret-2026}"
export SOLIDWORKS_MCP_TOKEN="${SOLIDWORKS_MCP_TOKEN:-cdt-solidworks-session-token}"

echo "[INFO] Python:    ${PYTHON_BIN}"
echo "[INFO] Host:      ${CDT_SOLIDWORKS_BIND_HOST}"
echo "[INFO] Port:      ${CDT_SOLIDWORKS_PORT}"
echo "------------------------------------------------------------"
echo "Starting CDT-SolidWorks service on PC 171..."

exec "${PYTHON_BIN}" -m cdt_solidworks.cli
