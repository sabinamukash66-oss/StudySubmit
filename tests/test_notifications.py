from scripts.seed import DEMO_PASSWORD


def test_role_notifications_follow_course_events_and_stay_private(client, headers, assignment):
    created = client.post("/assignments", headers=headers["teacher"], json=assignment)
    assert created.status_code == 201
    assignment_id = created.json()["id"]

    student_items = client.get("/notifications", headers=headers["student"]).json()
    posted = next(item for item in student_items if item["kind"] == "assignment_posted"
                  and item["related_id"] == assignment_id)
    assert posted["target_page"] == "Тапсырмалар"
    assert posted["read_at"] is None
    assert client.get("/notifications", headers=headers["teacher"]).json() == []
    assert client.post(f"/notifications/{posted['id']}/read", headers=headers["teacher"]).status_code == 404

    uploaded = client.post(f"/submissions/{assignment_id}", headers=headers["student"],
                           files={"file": ("work.pdf", b"%PDF-1.4")})
    assert uploaded.status_code == 201
    teacher_items = client.get("/notifications", headers=headers["teacher"]).json()
    submitted = next(item for item in teacher_items if item["kind"] == "submission_created")
    assert submitted["target_page"] == "Жіберілген жұмыстар"
    assert "work" in submitted["message"]

    graded = client.put(f"/submissions/{uploaded.json()['id']}/grade", headers=headers["teacher"],
                        json={"score": 94, "comment": "Жақсы орындалған жұмыс"})
    assert graded.status_code == 200
    student_items = client.get("/notifications", headers=headers["student"]).json()
    result = next(item for item in student_items if item["kind"] == "submission_graded")
    assert "94/100" in result["message"]
    assert result["target_page"] == "Бағалар журналы"

    assert client.post("/notifications/read-all", headers=headers["student"]).status_code == 200
    assert all(item["read_at"] for item in client.get("/notifications", headers=headers["student"]).json())
    assert any(item["read_at"] is None for item in client.get("/notifications", headers=headers["teacher"]).json())


def test_login_history_is_personal_and_records_login_logout(client, headers):
    login = client.post("/auth/login", json={"email": "student@study.local", "password": DEMO_PASSWORD})
    assert login.status_code == 200
    token = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert any(item["event"] == "login" for item in client.get("/activity/history", headers=token).json())
    assert client.delete("/auth/session", headers=token).status_code == 204

    student_history = client.get("/activity/history", headers=headers["student"]).json()
    assert {item["event"] for item in student_history} >= {"login", "logout"}
    assert client.get("/activity/history", headers=headers["teacher"]).json() == []
