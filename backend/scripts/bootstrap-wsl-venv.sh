#!/usr/bin/env bash
# WSL：删掉 /mnt/d 上无效或 Windows 遗留的 .venv，并把环境指到 Linux 家目录下的 venv。
# 用法：在 backend 目录执行  bash scripts/bootstrap-wsl-venv.sh  然后照常 uv run …

set -euo pipefail
BACKEND_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="${BACKEND_ROOT}/.venv"
TARGET="${UV_PROJECT_ENVIRONMENT:-${HOME}/.venvs/ai-project-backend}"

export PATH="${HOME}/.local/bin:${PATH}"

if [[ -d "${VENV_DIR}" ]] && [[ ! -x "${VENV_DIR}/bin/python" ]]; then
  echo "移除无效 .venv（无 Linux python）：${VENV_DIR}"
  if ! rm -rf "${VENV_DIR}"; then
    echo "WSL 下 rm 失败时，请在 Windows 资源管理器中删除该文件夹后再运行本脚本。"
    exit 1
  fi
fi

export UV_PROJECT_ENVIRONMENT="${TARGET}"
export PYTHONPATH="${BACKEND_ROOT}"
cd "${BACKEND_ROOT}"

echo "UV_PROJECT_ENVIRONMENT=${UV_PROJECT_ENVIRONMENT}"
uv sync
echo "完成。之后请：source scripts/wsl-dev.sh  再执行  uv run …"
echo "或单次：./scripts/wsl-dev.sh uv run alembic upgrade head"
