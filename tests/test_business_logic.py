import pytest

from app.database.models import now


def test_dashboard_from_database(client, headers):
    result = client.get("/dashboard", headers=headers["student"]).json()
    assert result["assignments"] == 8
    assert result["submissions"] == 3
    assert result["average"] == 91.0


def test_complete_submission_workflow(client, headers, assignment):
    item = client.post("/assignments", headers=headers["teacher"], json=assignment).json()
    upload = client.post(f'/submissions/{item["id"]}', headers=headers["student"],
                         files={"file": ("work.pdf", b"%PDF-1.4")})
    assert upload.status_code == 201
    identifier = upload.json()["id"]
    assert client.get(f"/submissions/{identifier}/file", headers=headers["teacher"]).content == b"%PDF-1.4"
    assert client.put(f"/submissions/{identifier}/grade", headers=headers["teacher"],
                      json={"score": 97, "comment": "Good"}).status_code == 200
    assert client.get("/submissions", headers=headers["student"]).json()[0]["score"] == 97
    assert client.delete(f'/assignments/{item["id"]}', headers=headers["teacher"]).status_code == 409


@pytest.mark.parametrize(("score", "status"), [(0, 200), (100, 200), (-1, 422), (101, 422), (9.5, 422)])
def test_grade_boundary(client, headers, score, status):
    assert client.put("/submissions/1/grade", headers=headers["teacher"], json={"score": score}).status_code == status


def test_assignment_deadline(client, headers, assignment):
    response = client.post("/items", headers=headers["teacher"], json={**assignment, "deadline": now().isoformat()})
    assert response.status_code == 400


def test_duplicate_submission(client, headers):
    response = client.post("/submissions/1", headers=headers["student"], files={"file": ("copy.pdf", b"%PDF-1.4")})
    assert response.status_code == 409


def test_admin_cannot_deactivate_self(client, headers):
    identifier = client.get("/auth/me", headers=headers["admin"]).json()["id"]
    result = client.put(f"/users/{identifier}", headers=headers["admin"], json={"name": "Administrator", "role": "admin", "active": False})
    assert result.status_code == 400
