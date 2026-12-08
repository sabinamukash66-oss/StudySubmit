import pytest

from scripts.seed import DEMO_PASSWORD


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


def test_admin_can_create_edit_and_delete_account(client, headers):
    payload = {"email": "new-teacher@study.local", "password": DEMO_PASSWORD,
               "name": "New Teacher", "role": "teacher", "institutional_id": "TC-TEST-001",
               "faculty": "Ақпараттық технологиялар факультеті", "specialty": "Ақпараттық жүйелер",
               "position": "Оқытушы", "academic_degree": "Магистр", "office": "А-220"}
    assert client.post("/users", headers=headers["student"], json=payload).status_code == 403
    admin = headers["admin"]
    created = client.post("/users", headers=admin, json=payload)
    assert created.status_code == 201
    assert created.json()["role"] == "teacher"
    assert created.json()["institutional_id"] == "TC-TEST-001"
    assert created.json()["position"] == "Оқытушы"
    assert "password_hash" not in created.json()
    path = f'/users/{created.json()["id"]}'
    profile = {key: value for key, value in payload.items() if key not in {"email", "password"}}
    updated = client.put(path, headers=admin, json={**profile, "name": "Updated Teacher", "active": True,
                                                     "group_id": None, "study_year": None,
                                                     "position": "Аға оқытушы"})
    assert updated.status_code == 200
    assert updated.json()["name"] == "Updated Teacher"
    assert updated.json()["position"] == "Аға оқытушы"
    assert client.delete(path, headers=admin).status_code == 204
    assert client.post("/auth/login", json={"email": payload["email"], "password": DEMO_PASSWORD}).status_code == 401


def test_patch_updates_only_supplied_field(client, headers, assignment):
    teacher = headers["teacher"]
    created = client.post("/assignments", json=assignment, headers=teacher)
    assert created.status_code == 201
    identifier = created.json()["id"]

    response = client.patch(f"/assignments/{identifier}", json={"title": "PATCH updated"}, headers=teacher)
    assert response.status_code == 200
    assert response.json()["title"] == "PATCH updated"
    assert response.json()["description"] == assignment["description"]
    assert response.json()["group_id"] == assignment["group_id"]


def test_items_patch_alias_and_not_found(client, headers, assignment):
    teacher = headers["teacher"]
    created = client.post("/items", json=assignment, headers=teacher)
    identifier = created.json()["id"]
    changed = client.patch(f"/items/{identifier}", json={"description": "Only description changed"}, headers=teacher)
    assert changed.status_code == 200
    assert changed.json()["description"] == "Only description changed"
    assert client.patch("/items/999999", json={"title": "Missing"}, headers=teacher).status_code == 404


def test_patch_rejects_empty_payload(client, headers, assignment):
    created = client.post("/assignments", json=assignment, headers=headers["teacher"])
    response = client.patch(f'/assignments/{created.json()["id"]}', json={}, headers=headers["teacher"])
    assert response.status_code == 422


def test_patch_requires_authentication(client):
    assert client.patch("/items/1", json={"title": "No auth"}).status_code == 401


def test_assignment_search_filter(client, headers):
    response = client.get("/items", params={"search": "REST API"}, headers=headers["student"])
    assert response.status_code == 200
    assert all("REST API" in row["title"] or "REST API" in row["description"] for row in response.json())


def test_items_supports_get_by_id_put_patch_delete(client, headers, assignment):
    teacher = headers["teacher"]
    created = client.post("/items", json=assignment, headers=teacher)
    assert created.status_code == 201
    identifier = created.json()["id"]
    path = f"/items/{identifier}"

    assert client.get(path, headers=teacher).status_code == 200
    replacement = {**assignment, "title": "PUT replacement"}
    updated = client.put(path, json=replacement, headers=teacher)
    assert updated.status_code == 200
    assert updated.json()["title"] == "PUT replacement"
    assert client.patch(path, json={"title": "PATCH replacement"}, headers=teacher).json()["title"] == "PATCH replacement"
    assert client.delete(path, headers=teacher).status_code == 204
    assert client.get(path, headers=teacher).status_code == 404
