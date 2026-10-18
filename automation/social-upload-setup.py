#!/usr/bin/env python3
"""Interactive login preparation only; this program cannot upload a video."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
REPO = ROOT / "tools/social-auto-upload"
ACCOUNT = "hujohnclip_"
STATE = ROOT / "social-upload-setup-state.json"
sys.path.insert(0, str(REPO))


def record(platform, status, **details):
    state = json.loads(STATE.read_text()) if STATE.exists() else {"platforms": {}}
    state["platforms"][platform] = {
        "status": status, "checked_at": datetime.now(timezone.utc).isoformat(), **details
    }
    temp = STATE.with_suffix(".tmp")
    temp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    temp.replace(STATE)


async def login_browser(platform):
    # Use separate sessions; never read the user's existing browser profile.
    if platform == "youtube":
        from patchright.async_api import async_playwright
        url = "https://studio.youtube.com"
    else:
        from playwright.async_api import async_playwright
        url = "https://www.tiktok.com/login?lang=en"
    account_file = REPO / "cookies" / f"{platform}_{ACCOUNT}.json"
    account_file.parent.mkdir(mode=0o700, exist_ok=True)
    async with async_playwright() as driver:
        browser = await driver.chromium.launch(headless=False, channel="chrome")
        try:
            context = await browser.new_context(
                **({"storage_state": str(account_file)} if account_file.exists() else {})
            )
            page = await context.new_page()
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
            print(f"\n請在新 Chrome 視窗登入 {platform} 的 @{ACCOUNT}。")
            if platform == "youtube":
                print("如有多個頻道，請切換至 hujohnclip_，再進入 YouTube Studio。")
            else:
                print("登入後請在帳戶選單確認用戶名稱是 hujohnclip_。")
            answer = await asyncio.to_thread(
                input, f"確認已登入正確帳戶後，在此輸入 {ACCOUNT} 再按 Enter（輸入 s 跳過）："
            )
            if answer.strip() != ACCOUNT:
                record(platform, "login_not_completed")
                return False
            if platform == "youtube":
                await page.goto(url, wait_until="domcontentloaded", timeout=60000)
                await page.wait_for_url("**/channel/**", timeout=30000)
                channel_id = page.url.split("/channel/", 1)[1].split("/", 1)[0].split("?", 1)[0]
                if channel_id != "UCbsxIbg9Y2h7BO1vcB3ZxUQ":
                    record(platform, "wrong_channel", observed_channel_id=channel_id)
                    print("頻道 ID 不符，未保存登入狀態。請重新登入並切換正確頻道。")
                    return False
                status = "identity_verified"
            else:
                cookies = await context.cookies("https://www.tiktok.com")
                if not any(c["name"] in {"sessionid", "sessionid_ss", "sid_tt"} and c["value"] for c in cookies):
                    record(platform, "login_not_detected")
                    print("未偵測到 TikTok 登入狀態，請重新登入。")
                    return False
                status = "session_saved_identity_confirmed_by_user"
            await context.storage_state(path=str(account_file))
            account_file.chmod(0o600)
            record(platform, status, account=ACCOUNT, account_file=str(account_file))
            print(f"{platform} 登入狀態已保存。尚未測試影片上傳。")
            return True
        finally:
            await browser.close()


def login_bilibili():
    print("\nBilibili：請按終端提示選擇 QR 登入，用已登入 hujohnclip_ 的 Bilibili App 掃碼。")
    result = subprocess.run(
        [sys.executable, str(REPO / "sau_cli.py"), "bilibili", "login", "--account", ACCOUNT],
        cwd=REPO,
    )
    account_file = REPO / "cookies" / f"bilibili_{ACCOUNT}.json"
    if result.returncode or not account_file.exists():
        record("bilibili", "login_not_completed", exit_code=result.returncode)
        return False
    account_file.chmod(0o600)
    # Verify the authenticated user through the platform; never print cookies.
    import requests
    saved = json.loads(account_file.read_text())
    cookies = {c["name"]: c["value"] for c in saved.get("cookie_info", {}).get("cookies", [])}
    response = requests.get(
        "https://api.bilibili.com/x/web-interface/nav", cookies=cookies,
        headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.bilibili.com/"},
        timeout=30,
    )
    response.raise_for_status()
    data = response.json().get("data", {})
    if not data.get("isLogin") or str(data.get("mid")) != "3632309030881791":
        record("bilibili", "identity_not_verified")
        print("未能核實正確 Bilibili UID，暫不啟用發布。")
        return False
    record("bilibili", "identity_verified", uid=str(data["mid"]), account_file=str(account_file))
    print("Bilibili 登入及 UID 已核實。尚未測試影片上傳。")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", nargs="?", choices=["all", "youtube", "tiktok", "bilibili", "status"], default="all")
    args = parser.parse_args()
    if args.platform == "status":
        print(STATE.read_text() if STATE.exists() else "尚未登入任何平台。")
        return
    os.umask(0o077)
    print("social-auto-upload 三平台設置｜只登入，不上傳影片")
    for platform in (["youtube", "tiktok", "bilibili"] if args.platform == "all" else [args.platform]):
        try:
            if platform == "bilibili":
                login_bilibili()
            else:
                asyncio.run(login_browser(platform))
        except KeyboardInterrupt:
            record(platform, "interrupted")
            print("\n已停止設置；可稍後重新開啟繼續。")
            return
        except Exception as error:
            # Avoid exception strings that might include authentication data.
            record(platform, "setup_failed", error_type=type(error).__name__)
            print(f"{platform} 設置未完成（{type(error).__name__}），請返回聊天協助處理。")
    print("\n設置階段結束。請返回聊天告訴我已完成，我會檢查實際登入狀態。")


if __name__ == "__main__":
    main()
