import pytest


def test_items_get(client, headers):
    response = client.get("/items", headers=headers["student"])
    assert response.status_code == 200
    assert len(response.json()) == 6


def test_items_create(client, headers, assignment):
    response = client.post("/items", json=assignment, headers=headers["teacher"])
    assert response.status_code == 201
    assert response.json()["title"] == assignment["title"]


def test_items_validation(client, headers):
    response = client.post("/items", json={}, headers=headers["teacher"])
    assert response.status_code == 422


def test_crud(client, headers, assignment):
    teacher = headers["teacher"]
    identifier = client.post("/assignments", json=assignment, headers=teacher).json()["id"]
    path = f"/assignments/{identifier}"
    assert client.get(path, headers=teacher).status_code == 200
    changed = {**assignment, "title": "Updated title"}
    assert client.put(path, json=changed, headers=teacher).json()["title"] == changed["title"]
    assert client.delete(path, headers=teacher).status_code == 204
    assert client.get(path, headers=teacher).status_code == 404


@pytest.mark.parametrize("path", ["/health", "/auth/groups", "/docs"])
def test_public_endpoints(client, path):
    assert client.get(path).status_code == 200


def test_bad_json(client, headers):
    response = client.post("/items", content=b"{", headers={**headers["teacher"], "Content-Type": "application/json"})
    assert response.status_code == 400


def test_catalog_crud(client, headers):
    admin = headers["admin"]
    result = client.post("/catalog/groups", headers=admin, json={"name": "Test Group"})
    assert result.status_code == 201
    path = f'/catalog/groups/{result.json()["id"]}'
    assert client.put(path, headers=admin, json={"name": "New Group"}).json()["name"] == "New Group"
    assert client.delete(path, headers=admin).status_code == 204
