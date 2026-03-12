import json
from pathlib import Path

import yaml


def main() -> None:
    # Import app lazily so env/.env is respected.
    import os
    import sys

    base_dir = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(base_dir))
    os.chdir(str(base_dir))

    from app.main import app

    out_dir = base_dir / "api-docs"
    out_dir.mkdir(parents=True, exist_ok=True)

    schema = app.openapi()

    (out_dir / "openapi.json").write_text(
        json.dumps(schema, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "openapi.yaml").write_text(
        yaml.safe_dump(schema, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )

    print(str(out_dir / "openapi.json"))
    print(str(out_dir / "openapi.yaml"))


if __name__ == "__main__":
    main()

