"""Launch installed Chromium without account data, services or external requests."""
from patchright.sync_api import sync_playwright

with sync_playwright() as runtime:
    browser = runtime.chromium.launch(headless=True)
    page = browser.new_page()
    page.set_content('<title>video-editing-base</title><p id="ready">ready</p>')
    assert page.title() == 'video-editing-base'
    assert page.locator('#ready').inner_text() == 'ready'
    browser.close()
print('PASS: headless Chromium launch, DOM interaction and clean shutdown.')
