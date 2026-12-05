"""Verify the eight QA sections and their essential controls in Chromium."""
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from app.demo import DEMO_PASSWORD
from scripts.browser import CHROME

BASE = "http://127.0.0.1:8501"
OUT = Path("reports/final/screenshots")


def main():
    expect.set_options(timeout=25000)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("STUDYSUBMIT_CHROME", CHROME),
                                             args=["--disable-gpu"], headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, accept_downloads=True)
        page.goto(BASE + "/?view=login")
        page.get_by_label("Электрондық пошта", exact=True).fill("admin@study.local")
        page.get_by_label("Құпиясөз", exact=True).fill(DEMO_PASSWORD)
        page.get_by_role("button", name="Кіру", exact=True).click()
        page.get_by_test_id("stSidebar").get_by_text("Тестілеуді басқару орталығы", exact=True).click()
        page.get_by_role("tab", name="LAB 08 — Кешенді тексеріс").click()
        sections = [
            ("01 — Архитектура", "Интерфейс"),
            ("02 — REST API", "Swagger ашу"),
            ("03 — Дерекқор", "Транзакция кезеңі"),
            ("04 — Жүктеме", "100 пайдаланушы · QueuePool түзетуі"),
            ("05 — Қауіпсіздік", "Bandit ескертулері"),
            ("06 — Автоматты тесттер", "Backend кодын қамту"),
            ("07 — CI/CD", "Workflow жүктеу"),
            ("08 — Есептер", "№7 зертханалық есеп"),
        ]
        OUT.mkdir(parents=True, exist_ok=True)
        for index, (label, expected) in enumerate(sections):
            if index:
                select = page.get_by_test_id("stSelectbox").filter(has_text="Тексеру бағыты")
                select.get_by_role("combobox").click()
                page.get_by_role("option", name=label, exact=True).click()
            expect(page.get_by_role("heading", name=label, exact=True)).to_be_visible()
            expect(page.get_by_text(expected, exact=True).first).to_be_visible()
            expect(page.get_by_test_id("stException")).to_have_count(0)
            if index in {1, 2, 3, 4, 5, 6, 7}:
                names = {1:"17-testing-api", 2:"18-testing-database", 3:"19-testing-load",
                         4:"20-testing-security", 5:"21-testing-pytest", 6:"22-testing-ci", 7:"23-testing-reports"}
                page.locator('[data-testid="stMain"]').evaluate("(element) => element.scrollTop = 400")
                page.screenshot(path=OUT / f"{names[index]}.png", timeout=45000)
            print(f"PASS: {label}", flush=True)
        with page.expect_download() as downloading:
            page.get_by_role("button", name="№7 зертханалық есеп", exact=True).click()
        assert downloading.value.suggested_filename == "Lab_07_Report.docx"
        assert downloading.value.path().stat().st_size > 0
        print("PASS: DOCX download", flush=True)
        browser.close()


if __name__ == "__main__":
    main()
