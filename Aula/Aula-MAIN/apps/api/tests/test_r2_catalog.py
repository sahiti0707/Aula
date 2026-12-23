"""Public catalog contract: list ids must resolve through the detail endpoint."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_catalog_listed_ids_resolve_to_detail(client: TestClient) -> None:
    listed = client.get("/api/v1/public/catalog")
    assert listed.status_code == 200, listed.text
    items = listed.json()["items"]
    assert items

    for item in items:
        detail = client.get(f"/api/v1/public/catalog/{item['id']}")
        assert detail.status_code == 200, (item["id"], detail.text)
        assert detail.json()["id"] == item["id"]
        assert detail.json()["title"] == item["title"]


def test_catalog_detail_unknown_id_is_404(client: TestClient) -> None:
    response = client.get("/api/v1/public/catalog/00000000-0000-4000-8000-00000000dead")
    assert response.status_code == 404
