"""Selenium tests for Lab Notes. Run: APP_URL=http://localhost:8080 pytest -v selenium/

Headless by default (set HEADED=1 to watch). Each test saves a screenshot to screenshots/selenium/
and deletes the notes it created, so repeated runs leave the database as they found it.
"""
import os
import uuid
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

APP_URL = os.environ.get("APP_URL", "http://localhost:8080")
SHOTS = Path(__file__).resolve().parent.parent / "screenshots" / "selenium"


@pytest.fixture
def driver(request):
    options = webdriver.ChromeOptions()
    if not os.environ.get("HEADED"):
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1280,900")
    options.add_argument("--no-sandbox")
    d = webdriver.Chrome(options=options)  # Selenium Manager fetches the driver
    d.get(APP_URL)
    yield d
    SHOTS.mkdir(parents=True, exist_ok=True)
    d.save_screenshot(str(SHOTS / f"{request.node.name}.png"))
    d.quit()


def wait(d):
    return WebDriverWait(d, 10)


def add_note(d, text):
    d.find_element(By.ID, "note-body").send_keys(text)
    d.find_element(By.ID, "note-submit").click()
    wait(d).until(EC.text_to_be_present_in_element((By.ID, "notes-list"), text))


def delete_note(d, text):
    d.find_element(By.XPATH, f"//li[div[starts-with(text(), '{text}')]]//button[@class='delete']").click()
    wait(d).until(lambda drv: text not in drv.find_element(By.ID, "notes-list").text)


def test_page_loads_and_shows_title(driver):
    assert driver.title == "Lab Notes"
    heading = wait(driver).until(EC.visibility_of_element_located((By.ID, "app-title")))
    assert heading.text == "Lab Notes"


def test_frontend_reaches_backend_and_database(driver):
    # Filled from GET /api/health: the backend's hostname, and "connected" after SELECT 1 on Postgres.
    wait(driver).until(EC.text_to_be_present_in_element((By.ID, "db-status"), "connected"))
    assert driver.find_element(By.ID, "served-by").text not in ("", "checking...", "unreachable")


def test_add_note_appears_in_list(driver):
    text = f"selenium-{uuid.uuid4().hex[:8]}"
    add_note(driver, text)
    delete_note(driver, text)


def test_note_persists_after_reload(driver):
    text = f"selenium-{uuid.uuid4().hex[:8]}"
    add_note(driver, text)
    driver.refresh()
    wait(driver).until(EC.text_to_be_present_in_element((By.ID, "notes-list"), text))
    delete_note(driver, text)


def test_delete_button_removes_note(driver):
    text = f"selenium-{uuid.uuid4().hex[:8]}"
    add_note(driver, text)
    delete_note(driver, text)
    assert text not in driver.find_element(By.ID, "notes-list").text
