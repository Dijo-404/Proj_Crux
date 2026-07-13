"""Production entry point; importing this module requires fail-closed settings."""

from __future__ import annotations

import uvicorn

from .app import create_app
from .config import Settings

app = create_app(Settings.from_env())


def run() -> None:
    """Run the service using Uvicorn's import-string mode."""

    uvicorn.run(
        "crux_financial_agent.main:app",
        host="0.0.0.0",  # noqa: S104 - container listener; edge policy handles exposure
        port=8080,
        proxy_headers=False,
        server_header=False,
    )


if __name__ == "__main__":
    run()
