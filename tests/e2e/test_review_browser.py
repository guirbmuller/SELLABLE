"""Review a simulated basket using only the keyboard."""
import os
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")


@pytest.mark.parametrize(("action", "decision"), [("Approve once", "APPROVED"), ("Deny", "DENIED")])
def test_decision_labels_and_focus(action, decision):
    html = (Path(__file__).resolve().parents[2] / "mcp_server" / "review.html").read_text(encoding="utf-8")
    decisions = []
    basket = dict(id="abc", mission="Books", amount=27500, expires=2000000000,
                  items=[dict(qty=1, name="Grid notebook", sku="PAD-21")])

    def respond(route):
        request = route.request
        if request.url == "http://localhost/":
            return route.fulfill(content_type="text/html", body=html)
        if request.url == "http://localhost/decide":
            decisions.append(request.post_data_json)
            return route.fulfill(json={})
        assert request.url == "http://localhost/reviews"
        state = decision if decisions else "PENDING"
        route.fulfill(json=dict(orders=[], audit=dict(ok=True), reviews=[dict(basket, state=state)]))

    with pw.sync_playwright() as p:
        browser = p.chromium.launch(channel=os.getenv("PLAYWRIGHT_CHANNEL"),
                                    executable_path=os.getenv("CHROMIUM_PATH"))
        page = browser.new_page()
        page.route("**/*", respond)
        page.goto("http://localhost/")
        page.keyboard.press("Tab")
        page.keyboard.type("sample")
        page.keyboard.press("Enter")
        button = page.get_by_role("button", name=f"{action} 1 × Grid notebook, Rs 275, abc")
        pw.expect(button).to_be_visible()
        for _ in range(8):
            page.keyboard.press("Tab")
            if button.evaluate("el => el === document.activeElement"):
                break
        pw.expect(button).to_be_focused()
        page.keyboard.press("Enter")
        pw.expect(page.get_by_role("status")).to_be_focused()
        assert decisions == [{"id": "abc", "decision": decision}]
        browser.close()
