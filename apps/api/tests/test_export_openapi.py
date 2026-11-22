import json
import warnings
from pathlib import Path

import pytest
from fastapi import FastAPI

from app import export_openapi
from app.export_openapi import main
from app.main import operation_id


def test_export_uses_endpoint_function_name_as_operation_id(tmp_path: Path) -> None:
    # Arrange
    out = tmp_path / "openapi.json"

    # Act
    main([str(out)])

    # Assert
    schema = json.loads(out.read_text())
    assert schema["paths"]["/health"]["get"]["operationId"] == "get_health"


def test_export_fails_on_duplicate_operation_ids_so_local_regeneration_never_drops_a_method(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Arrange
    app = FastAPI(generate_unique_id_function=operation_id)
    for prefix in ("/a", "/b"):
        app.get(f"{prefix}/items")(lambda: [])
    monkeypatch.setattr(export_openapi, "create_app", lambda: app)
    out = tmp_path / "openapi.json"

    # Act / Assert: outside pytest's filter the warning would only print, so main itself must escalate it
    with warnings.catch_warnings(), pytest.raises(UserWarning, match="Duplicate Operation ID"):
        warnings.simplefilter("always")
        main([str(out)])
    assert not out.exists()
