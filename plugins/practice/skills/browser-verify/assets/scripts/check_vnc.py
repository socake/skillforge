"""Check the actual noVNC canvas over the local SSH tunnel without screenshots."""

import os
from pathlib import Path

from bv import connect, sync_playwright

os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1,localhost"
with sync_playwright() as pw:
    browser, _ = connect(pw, "local")
    try:
        port = int(os.getenv("BV_VNC_PORT", "6080"))
        password = Path(
            os.getenv(
                "BV_VNC_PASSWORD_FILE",
                Path(__file__).resolve().parents[1] / ".secrets/vnc_password",
            )
        )
        page = browser.new_page()
        page.goto(
            f"http://127.0.0.1:{port}/vnc.html?autoconnect=1&resize=scale",
            timeout=15000,
        )
        field = page.locator("#noVNC_password_input")
        field.wait_for(state="visible", timeout=15000)
        field.fill(password.read_text().strip())
        field.press("Enter")
        page.wait_for_function(
            '()=>Array.from(document.querySelectorAll("canvas")).some(c=>c.width===2560&&c.height===1440)',
            timeout=15000,
        )
        print("PASS noVNC 2560x1440")
    finally:
        browser.close()
