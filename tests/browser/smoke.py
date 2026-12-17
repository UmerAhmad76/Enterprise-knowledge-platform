"""Browser smoke against running API and frontend (local demo corpus)."""
import os

from playwright.sync_api import sync_playwright, expect

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(
        executable_path=os.getenv("CHROMIUM_PATH") or None,
        headless=True, args=["--no-sandbox"],
    )
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("http://localhost:5173")
    page.get_by_label("Workspace").fill("acme")
    page.get_by_label("Work email").fill("alice@acme.test")
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_text("How can I help you today?")).to_be_visible()
    page.get_by_label("Your question").fill("How many days of annual leave do employees get?")
    page.get_by_role("button", name="Send", exact=True).click()
    expect(page.locator(".answer")).to_contain_text("twenty days", timeout=15000)
    page.get_by_role("button", name="Leave Policy").click()
    expect(page.locator(".citation-detail")).to_contain_text("twenty days")
    page.get_by_role("button", name="Not helpful").click()
    expect(page.get_by_role("button", name="Not helpful")).to_have_attribute("aria-pressed", "true")
    page.get_by_placeholder("What was wrong? (optional)").fill("Smoke test feedback")
    page.get_by_role("button", name="Send comment").click()
    expect(page.get_by_text("Thanks, your comment was saved.")).to_be_visible()
    page.get_by_role("button", name="Sign out").click()
    page.get_by_label("Workspace").fill("acme")
    page.get_by_label("Work email").fill("bob@acme.test")
    page.get_by_role("button", name="Continue").click()
    page.get_by_label("Your question").fill("When are salary reviews held?")
    page.get_by_role("button", name="Send", exact=True).click()
    expect(page.locator(".answer")).to_contain_text("every March", timeout=15000)
    expect(page.get_by_role("button", name="Salary Reviews")).to_be_visible()
    assert not errors, errors
    browser.close()
print("Browser smoke: PASS (login, chat, citation, feedback, logout, second user)")
