"""Write the OpenAPI schema to a file: `python -m app.export_openapi <path>`."""

import json
import sys
import warnings
from pathlib import Path

from app.main import create_app


def main(argv: list[str]) -> None:
    if len(argv) != 1:
        sys.exit("usage: python -m app.export_openapi <path>")
    with warnings.catch_warnings():
        # A duplicate operationId would silently drop a TS client method; pytest has the same filter.
        warnings.filterwarnings("error", "Duplicate Operation ID", UserWarning)
        schema = create_app().openapi()
    Path(argv[0]).write_text(json.dumps(schema, indent=2) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
