#!/usr/bin/env python3
"""Export or verify the provider-owned financial-agent OpenAPI contract."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from crux_financial_agent.app import create_app
from crux_financial_agent.config import Settings


def rendered_contract() -> str:
    app = create_app(
        Settings(
            internal_api_token=(  # noqa: S106
                "openapi-export-token-that-is-not-a-secret"
            ),
            environment="contract-export",
        )
    )
    specification = app.openapi()
    specification["servers"] = [
        {
            "url": "http://financial-agent:8080",
            "description": "Internal Compose service address",
        }
    ]
    specification["info"]["x-contract-owner"] = "financial-agent"
    specification["info"]["x-primary-consumer"] = "orchestrator"
    return yaml.safe_dump(
        specification,
        sort_keys=False,
        allow_unicode=True,
        width=100,
    )


def parse_args() -> argparse.Namespace:
    repository_root = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--target",
        type=Path,
        default=repository_root / "contracts/openapi/financial-agent-v1.yaml",
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="Rewrite the snapshot.")
    mode.add_argument(
        "--check",
        action="store_true",
        help="Fail if the snapshot drifts.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rendered = rendered_contract()
    target = args.target.resolve()
    if args.write:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(rendered, encoding="utf-8")
        print(f"Wrote {target}")
        return 0
    try:
        current = target.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"OpenAPI snapshot is missing: {target}", file=sys.stderr)
        return 1
    if current != rendered:
        print(
            "Financial-agent OpenAPI snapshot is stale. Run:\n"
            "  uv run --project services/financial-agent python "
            "services/financial-agent/scripts/export_openapi.py --write",
            file=sys.stderr,
        )
        return 1
    print(f"OpenAPI snapshot is current: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
