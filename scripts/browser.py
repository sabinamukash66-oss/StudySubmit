"""Browser acceptance check against the local demonstration deployment."""
import os
import re
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

from scripts.seed import DEMO_PASSWORD

ROOT = Path("reports/screenshots")
BASE = "http://127.0.0.1:8501"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    expect.set_options(timeout=25000)
    errors = []
    with sync_playwright() as runner:
        browser = runner.chromium.launch(executable_path=os.getenv("STUDYSUBMIT_CHROME", CHROME), headless=True, args=["--disable-gpu"])
        page = browser.new_page(viewport={"width": 1440, "height": 1050})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.set_default_timeout(20000)

        def capture(name):
            expect(page.get_by_test_id("stException")).to_have_count(0)
            if name in {"03-registration", "04-teacher", "08-admin", "10-student", "11-student-mobile"}:
                expect(page.get_by_test_id("stMetricValue").first).to_be_visible()
            page.wait_for_function("!document.querySelector('[data-testid=stSkeleton]')", timeout=20000)
            page.screenshot(path=ROOT / f"{name}.png", timeout=90000)
            print(f"PASS: {name}", flush=True)

        def enter(email):
            page.goto(BASE + "/?view=login")
            page.get_by_label("Электрондық пошта").fill(email)
            page.get_by_label("Құпиясөз", exact=True).fill(DEMO_PASSWORD)
            page.get_by_role("button", name="Кіру", exact=True).click()
            expect(page.get_by_text(re.compile("Сәлем,"))).to_be_visible()

        def nav(label):
            page.locator('[data-testid="stSidebar"]').get_by_text(label, exact=True).click()

        def exit_session():
            page.get_by_role("button", name="Шығу", exact=True).click()
            expect(page.get_by_role("link", name="Тіркелу", exact=True)).to_be_visible()

        page.goto(BASE)
        expect(page.get_by_role("heading", name=re.compile("Жаңа мүмкіндіктер"))).to_be_visible()
        page.wait_for_function("document.querySelector('.ss-art')?.naturalWidth > 0", timeout=15000)
        capture("01-landing-desktop")
        mobile = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        mobile.goto(BASE)
        expect(mobile.get_by_role("heading", name=re.compile("Жаңа мүмкіндіктер"))).to_be_visible()
        mobile.screenshot(path=ROOT / "02-landing-mobile.png", timeout=90000)
        if mobile.evaluate("document.documentElement.scrollWidth > innerWidth"):
            raise AssertionError("Mobile landing has horizontal overflow")
        mobile.close()
        page.get_by_role("link", name="Тіркелу", exact=True).click()
        email = f"browser-{uuid4().hex[:8]}@study.local"
        page.get_by_label("Аты-жөніңіз").fill("Сынақ Студент")
        page.get_by_label("Электрондық пошта").fill(email)
        page.get_by_label("Құпиясөз", exact=True).fill(DEMO_PASSWORD)
        page.get_by_role("button", name="Тіркелу", exact=True).click()
        expect(page.get_by_text("Сәлем, Сынақ!")).to_be_visible()
        capture("03-registration")
        exit_session()

        enter("teacher@study.local")
        capture("04-teacher")
        nav("Тапсырмалар")
        page.get_by_text("Жаңа тапсырма құру", exact=True).click()
        title = "Браузердегі оқу сынағы " + datetime.now().strftime("%H%M%S")
        form = page.get_by_test_id("stForm").first
        form.get_by_label("Тапсырма атауы").fill(title)
        form.get_by_label("Сипаттама").fill("Жүктеу мен баға қоюдың тексерілген оқу сценарийі.")
        form.get_by_label("Сипаттама").press("Tab")
        form.get_by_role("button", name="Сақтау", exact=True).evaluate("button => button.click()")
        expect(page.get_by_text(re.compile(title))).to_be_visible()
        capture("05-assignment")
        exit_session()

        enter(email)
        nav("Тапсырмалар")
        page.get_by_text(re.compile(title)).click()
        box = page.get_by_test_id("stExpander").filter(has_text=title)
        box.locator('input[type="file"]').set_input_files(str(Path("scripts/sample.pdf").resolve()))
        expect(box.get_by_text("sample.pdf", exact=True)).to_be_visible()
        box.get_by_role("button", name="Жұмысты жіберу", exact=True).evaluate("button => button.click()")
        box.get_by_text("Жұмыс жіберілді", exact=True).wait_for()
        capture("06-submission")
        exit_session()

        enter("teacher@study.local")
        nav("Жіберілген жұмыстар")
        page.get_by_text("Жіберілген жұмысты таңдаңыз", exact=True).wait_for()
        page.get_by_test_id("stForm").get_by_label("Баға").fill("96")
        page.get_by_label("Оқытушы пікірі").fill("Браузерлік тексерістен өтті.")
        page.get_by_label("Оқытушы пікірі").press("Tab")
        page.get_by_role("button", name="Бағаны сақтау").evaluate("button => button.click()")
        expect(page.get_by_text("Баға сақталды.", exact=True)).to_be_visible()
        capture("07-grade")
        exit_session()

        enter("admin@study.local")
        capture("08-admin")
        nav("Testing Control Center")
        page.get_by_role("tab", name=re.compile("LAB 08")).click()
        expect(page.get_by_role("heading", name="01 — System Architecture")).to_be_visible()
        capture("09-testing-center")
        exit_session()

        enter("student@study.local")
        expect(page.get_by_text("Сәлем, Айару!")).to_be_visible()
        capture("10-student")
        page.set_viewport_size({"width": 390, "height": 844})
        capture("11-student-mobile")
        mobile_sidebar = page.get_by_test_id("stExpandSidebarButton")
        if mobile_sidebar.is_visible():
            mobile_sidebar.click()
        nav("Тапсырмалар")
        expect(page.get_by_role("heading", name="Тапсырмалар", exact=True)).to_be_visible()
        page.goto("http://127.0.0.1:8000/docs")
        expect(page.get_by_role("heading", name=re.compile("StudySubmit")).first).to_be_visible()
        capture("12-swagger")
        browser.close()
    if errors:
        raise AssertionError(errors)
    print("PASS: desktop/mobile, registration, all roles, assignment, upload, grade, Testing Control Center, Swagger")


if __name__ == "__main__":
    main()
