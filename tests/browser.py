"""Exercise the actual launcher in a fresh home. Requires Playwright and Chromium."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def point_on_map(page):
    # Locate a selectable point by its rendered color, independent of coordinates.
    return page.locator("canvas").evaluate("""canvas => {
      const ctx = canvas.getContext('2d')
      const {width:w, height:h} = canvas
      const pixels = ctx.getImageData(0,0,w,h).data
      const spots=[]; for(let y=10;y<h-10;y++) for(let x=10;x<w-10;x++){
        const i = (y*w+x)*4
        if(pixels[i+3]>215 && pixels[i+1]>215 && pixels[i+1]-pixels[i]>54 && pixels[i+2]>180)
          spots.push({x:x*canvas.clientWidth/w, y:y*canvas.clientHeight/h})
      }
      return spots;
    }""")


def exercise(page, url):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

    def intercept(route):
        if route.request.url.startswith(url):
            route.continue_()
        else:
            errors.append(route.request.url)
            route.abort()

    page.route("**/*", intercept)
    page.set_default_timeout(4000)
    page.goto(url)
    page.wait_for_selector("canvas")
    assert page.locator(".heat i").count() == 168
    for mode in ("codex", "claude"):
        page.click(f'[data-mode="{mode}"]')
        page.click("#plus")
        page.click("#reset")
        page.wait_for_timeout(120)
        pos = point_on_map(page)
        assert pos, "Missing map points"
        for pt in pos:
            page.locator("canvas").hover(position=pt)
            if page.locator(".orbitTip").is_visible():
                page.mouse.down()
                page.mouse.up()
                break
        else:
            raise AssertionError("Map points did not highlight")
        page.wait_for_selector("dialog[open]")
        page.keyboard.press("Escape")
        page.click('nav a[href="#chat"]')
        buttons = page.locator("[data-question]")
        expect(buttons).to_have_count(6)
        for button in buttons.all():
            question = button.inner_text()
            button.click()
            assert page.inner_text(".bubble") == question
            assert "Sample response" in page.text_content(".thread")
            sources = page.locator(".thread [data-note]")
            assert sources.count() >= 2
            for source in sources.all():
                title = source.inner_text()
                source.click()
                assert page.inner_text("#modalTitle") == title
                page.click(".close")
        buttons.first.click()
        for title in ("Rain changes the ranking", "Uncertainty in a storm",
                      "What was known at dispatch?", "Lag features", "Test the weather rule", "Test the weather rule"):
            question = page.text_content(".follow span").replace("Continue the conversation", "").strip()
            page.click(".follow")
            assert page.inner_text(".bubble") == question
            assert page.locator(".thread [data-note]").first.inner_text() == title
            for source in page.locator(".thread [data-note]").all():
                name = source.inner_text()
                source.click()
                assert page.inner_text("#modalTitle") == name
                page.click(".close")
        assert "validate the bike forecast" in page.inner_text(".thread")
        assert page.locator(".follow").count() == 0
        for _ in range(6):
            page.click(".earlier")
        assert "Where did we leave off" in page.inner_text(".thread")
        buttons.nth(1).click()
        for title in ("Rain changes the ranking", "What was known at dispatch?"):
            question = page.inner_text(".follow span").splitlines()[-1]
            page.click(".follow")
            assert page.inner_text(".bubble") == question
            for source in page.locator(".thread [data-note]").all():
                name = source.inner_text()
                source.click()
                assert page.inner_text("#modalTitle") == name
                page.click(".close")
            assert page.locator(".thread [data-note]").first.inner_text() == title
        page.click(".earlier")
        assert "24 rainy hours" in page.inner_text(".thread")
        page.click(".earlier")
        assert "6.1 bikes" in page.inner_text(".thread")
        page.click('nav a[href="#home"]')
        page.wait_for_selector("canvas")
    page.click('[data-filter="skill"]')
    page.wait_for_selector(".entry")
    assert page.locator(".entry").count() == 8
    page.click('[data-filter="all"]')
    assert page.locator(".entry").count() == 88
    page.click('[data-note="comparison"].entry')
    page.click("dialog [data-task]")
    page.click("dialog [data-project]")
    assert page.inner_text(".library h2").startswith("Bike demand")
    page.reload()
    page.click('nav a[href="#home"]')
    page.wait_for_selector("canvas")
    assert page.inner_text(".left .line small") == "1 / 4 done"
    page.click("#about")
    page.click("#restart")
    page.wait_for_selector('[data-mode="codex"][aria-pressed=true]')
    assert page.inner_text(".left .line small") == "0 / 4 done"
    for width in (320, 390, 740, 1001, 1280, 1440):
        page.set_viewport_size({"width": width, "height": 850})
        for tab in ("workspace", "chat", "home"):
            page.click(f'nav a[href="#{tab}"]')
            page.wait_for_selector(f'body[data-page="{tab}"]')
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (tab, width)
    page.click("#talk")
    page.wait_for_selector(".voiceStage")
    page.click(".vMute")
    assert page.inner_text(".vMute") == "Unmute"
    assert page.locator('.vTranscript p').count() == 14
    page.wait_for_selector('[data-phase="Listening"]')
    expect(page.locator(".vClock")).to_have_text("0:01")
    page.click(".vPlay")
    page.wait_for_selector('[data-phase="Paused"]')
    page.click(".vNext")
    assert 'still wins' in page.inner_text(".vWords")
    page.click(".vBack")
    assert 'get back' in page.inner_text(".vWords")
    page.locator(".vControls input").fill("5")
    assert 'won for the week' in page.inner_text(".vWords")
    page.click(".vPlay")
    page.wait_for_selector('[data-phase="Speaking"]')
    page.click(".vSource")
    page.wait_for_selector('[data-phase="Paused"]')
    assert page.inner_text("#modalTitle") == "Model comparison"
    page.click(".close")
    page.click(".vTranscript summary")
    lines = page.locator(".vTranscript button")
    current = page.locator(".vTranscript [aria-current=true]")
    expect(lines).to_have_count(14)
    expect(current).to_contain_text("0:04")
    lines.nth(6).press("Enter")
    expect(current).to_contain_text("0:28")
    expect(page.locator(".vWords")).to_have_text("So why don’t we just switch to the network whenever it rains?")
    expect(page.locator(".vSource strong")).to_have_text("What was known at dispatch?")
    expect(page.locator(".voiceStage")).to_have_attribute("data-phase", "Paused")
    lines.last.click()
    expect(current).to_contain_text("0:58")
    expect(page.locator(".vWho")).to_contain_text("Atlas")
    expect(page.locator(".vSource strong")).to_have_text("Test the weather rule")
    for width in (320, 390, 740, 1001, 1280, 1440):
        page.set_viewport_size({"width":width, "height":850})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    page.locator(".vControls input").fill("65.15")
    page.click(".vPlay")
    page.wait_for_selector('[data-phase="Complete"]')
    page.click(".vPlay")
    page.wait_for_selector('[data-phase="Listening"]')
    page.click('.vHead a')
    page.wait_for_selector("#talk")
    page.click('[data-mode="claude"]')
    assert "Opus" in page.inner_text("#talk")
    page.click("#talk")
    page.wait_for_selector('[data-phase="Listening"]')
    assert "Claude" in page.inner_text(".vHead")
    page.click(".vHead a")
    page.goto(url + "watch.html#forecast")
    expect(page.locator("#baseline")).to_have_text("6.10")
    expect(page.locator("#switched")).to_have_text("5.84")
    for width in (320, 390, 740, 1280):
        page.set_viewport_size({"width": width, "height": 780})
        assert page.locator("dialog").evaluate("el => el.scrollWidth <= el.clientWidth")
    for value, winner in (("63", "Switching"), ("64", "Lasso")):
        page.locator("#alarms").fill(value)
        assert page.inner_text("#decision").startswith(winner)
        assert page.inner_text("#baseline") != page.inner_text("#switched")
    page.locator("#alarms").fill("144")
    assert "Lasso cuts" in page.inner_text("#decision")
    page.locator("#missed").fill("7")
    page.locator("#alarms").fill("60")
    assert "equally" in page.inner_text("#decision")
    page.click("#retry")
    expect(page.locator("#switched")).to_have_text("5.84")
    page.click("dialog [data-note=switchtest]")
    expect(page.locator("#modalTitle")).to_have_text("Test the weather rule")
    page.keyboard.press("Escape")
    page.click("#forecast")
    page.keyboard.press("Escape")
    page.goto(url + "watch.html")
    page.click("#tour")
    page.wait_for_selector('[data-mode="claude"][aria-pressed=true]', timeout=7500)
    page.wait_for_selector('[data-phase="Listening"]', timeout=7500)
    page.click(".vTranscript summary")
    lines.nth(3).click()
    expect(current).to_contain_text("0:13")
    expect(page.locator(".voiceStage")).to_have_attribute("data-phase", "Speaking")
    expect(page.locator(".vSource strong")).to_have_text("Rain changes the ranking")
    page.click(".vPlay")
    page.wait_for_selector('[data-phase="Paused"]')
    assert not errors, errors


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        proc = subprocess.Popen([sys.executable, "-I", "-B", str(ROOT / "demo.py"), "--no-browser"],
                                cwd=temp, env={"HOME": temp, "PATH": os.defpath},
                                stdout=subprocess.PIPE, text=True)
        try:
            url = proc.stdout.readline().strip().split()[-1]
            browser = pw.chromium.launch()
            exercise(browser.new_page(reduced_motion="reduce"), url)
            browser.close()
            print("Passed: both maps, 28 guided turns, all citations, tasks, reset, voice replay and 24 layouts.")
        finally:
            proc.terminate()
            proc.wait(timeout=5)
