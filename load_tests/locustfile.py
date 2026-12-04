from locust import HttpUser, between, task
from scripts.seed import DEMO_PASSWORD


class Student(HttpUser):
    wait_time = between(.35, 1.2)

    def on_start(self):
        with self.client.post("/auth/login", json={"email": "student@study.local", "password": DEMO_PASSWORD}, catch_response=True, timeout=12) as response:
            if response.ok:
                self.client.headers["Authorization"] = "Bearer " + response.json()["access_token"]

    @task(4)
    def assignments(self):
        self.client.get("/assignments", timeout=8)

    @task(2)
    def progress(self):
        self.client.get("/dashboard", timeout=8)

    @task
    def submissions(self):
        self.client.get("/submissions", timeout=8)

    def on_stop(self):
        if "Authorization" in self.client.headers:
            self.client.delete("/auth/session", timeout=3)
