import pytest

from scripts.seed import DEMO_PASSWORD

DEMO = "student@study.local"


@pytest.mark.parametrize(("email", "password", "status"), [
    (DEMO, "", 422), (DEMO, "Wrong-o123!", 401), ("unknown@study.local", DEMO_PASSWORD, 401),
    ("broken-email", DEMO_PASSWORD, 422),
])
def test_login_errors(client, email, password, status):
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == status
    assert DEMO_PASSWORD not in response.text
    assert "password_hash" not in response.text


def test_weak_registration(client):
    response = client.post("/auth/register", json={"email": "new@study.local", "password": "weak", "name": "New Student", "group_id": 1})
    assert response.status_code == 422
    assert "weak" not in response.text


@pytest.mark.parametrize("path", ["/items", "/audit", "/users", "/submissions/1/file",
                                   "/notifications", "/activity/history"])
def test_requires_authentication(client, path):
    assert client.get(path).status_code == 401


def test_student_role_boundary(client, headers):
    assert client.get("/users", headers=headers["student"]).status_code == 403
    assert client.post("/catalog/subjects", headers=headers["student"], json={"name": "Forbidden"}).status_code == 403


def test_sessions_and_redacted_audit(client, headers, caplog):
    response = client.post("/auth/login", json={"email": DEMO, "password": DEMO_PASSWORD})
    assert response.json()["user"]["email"] == DEMO
    token = response.json()["access_token"]
    assert "password_hash" not in response.text
    authorization = {"Authorization": f"Bearer {token}"}
    assert client.get("/auth/me", headers=authorization).status_code == 200
    assert client.delete("/auth/session", headers=authorization).status_code == 204
    assert client.get("/auth/me", headers=authorization).status_code == 401
    for text in (client.get("/audit", headers=headers["admin"]).text, caplog.text):
        assert token not in text and DEMO_PASSWORD not in text


def test_other_students_file(client, headers):
    registration = client.post("/auth/register", json={"email": "other@study.local", "password": DEMO_PASSWORD,
                                                       "name": "Other Student", "group_id": 1})
    assert registration.status_code == 201
    assert registration.json()["name"] == "Other Student"
    token = client.post("/auth/login", json={"email": "other@study.local", "password": DEMO_PASSWORD}).json()["access_token"]
    assert client.get("/submissions/1/file", headers={"Authorization": f"Bearer {token}"}).status_code == 404
    assert client.get("/submissions/1/file", headers=headers["student"]).headers["x-content-type-options"] == "nosniff"


@pytest.mark.parametrize("filename", ["payload.html", "invalid.pdf"])
def test_disallowed_upload(client, headers, filename):
    assert client.post("/submissions/4", headers=headers["student"], files={"file": (filename, b"invalid", "text/plain")}).status_code == 400


def test_upload_limit(client, headers):
    response = client.post("/submissions/4", headers=headers["student"],
                           files={"file": ("large.pdf", b"%PDF-" + bytes(10 * 1024 * 1024))})
    assert response.status_code == 413


def test_benign_apostrophe_in_search(client, headers):
    response = client.get("/assignments", params={"search": "O’Reilly's"}, headers=headers["student"])
    assert response.status_code == 200
    assert response.json() == []


def test_user_content_is_returned_as_json(client, headers, assignment):
    response = client.post("/items", headers=headers["teacher"], json={**assignment, "title": "<study example>"})
    assert response.status_code == 201
    assert response.headers["content-type"] == "application/json"
    assert response.json()["title"] == "<study example>"
