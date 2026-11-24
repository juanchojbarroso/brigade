"""Layering guard: routes never query the database; services own every query (and its tenant filter)."""

from pathlib import Path

import pytest

ROUTES_DIR = Path(__file__).parent.parent / "app" / "routes"
DB_ACCESS = ("select(", "session.exec(", "session.get(", "session.execute(")


@pytest.mark.parametrize("route_file", sorted(ROUTES_DIR.glob("*.py")), ids=lambda path: path.name)
def test_route_module_does_not_query_the_database_so_tenant_scoping_stays_in_services(route_file: Path) -> None:
    # Act
    found = [pattern for pattern in DB_ACCESS if pattern in route_file.read_text()]

    # Assert
    assert found == [], f"{route_file.name} queries the database ({found}); move the query into app/services/"
