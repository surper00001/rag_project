#!/usr/bin/env bash
# WSL：不要用 /mnt/d/.../backend/.venv（Windows 建的目录在 Linux 下无效）
# 用法：source scripts/wsl-dev.sh   然后再 uv run ...
# 或：  ./scripts/wsl-dev.sh uv run alembic upgrade head

set -e
BACKEND_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="${HOME}/.local/bin:${PATH}"
export UV_PROJECT_ENVIRONMENT="${UV_PROJECT_ENVIRONMENT:-${HOME}/.venvs/ai-project-backend}"
export PYTHONPATH="${BACKEND_ROOT}"

if [[ "${BASH_SOURCE[0]}" != "${0}" ]]; then
  # sourced
  cd "${BACKEND_ROOT}"
else
  cd "${BACKEND_ROOT}"
  exec "$@"
fi
