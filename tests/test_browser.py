import json
import os
from threading import Thread

import pytest
from werkzeug.serving import make_server

from app import create_app
from tests.test_app import GIFTS, QUESTIONS
from tests.test_accounts import account_app

playwright = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def urls():
    local = create_app()
    proxied = create_app(behind_proxy=True)

    def dispatch(env, start):
        if env["PATH_INFO"].startswith("/christmas/"):
            env["PATH_INFO"] = env["PATH_INFO"].removeprefix("/christmas")
            env["HTTP_X_FORWARDED_PREFIX"] = "/christmas"
            env["HTTP_X_FORWARDED_PROTO"] = "http"
            return proxied(env, start)
        return local(env, start)

    server = make_server("127.0.0.1", 0, dispatch)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = f"http://127.0.0.1:{server.server_port}"
    yield origin + "/", origin + "/christmas/"
    server.shutdown()
    thread.join()
    server.server_close()


@pytest.fixture(scope="module")
def browser():
    with playwright.sync_playwright() as p:
        executable = os.environ.get("CHROMIUM_PATH")
        options = {"executable_path": executable} if executable else {}
        browser = p.chromium.launch(**options)
        yield browser
        browser.close()


def nav(page, route):
    page.locator(f'nav a[href="#{route}"]').click()


def answer(page, correct):
    prompt = page.locator(".prompt").inner_text()
    code = page.locator("pre").inner_text() if page.locator("pre").count() else None
    q = next(q for q in QUESTIONS if q["prompt"] == prompt and q.get("code") == code)
    choice = next(c for c in q["choices"] if (c["id"] == q["correctChoiceId"]) == correct)
    page.locator(f'input[value="{choice["id"]}"]').check()
    page.get_by_role("button", name="解答を確定").click()
    feedback = page.locator("#feedback")
    playwright.expect(feedback.get_by_role("heading")).to_have_text("正解" if correct else "不正解")
    for radio in page.get_by_role("radio").all():
        playwright.expect(radio).to_be_disabled()
    return q


def test_learning_and_storage(browser, urls):
    page = browser.new_page(reduced_motion="reduce", accept_downloads=True)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(urls[1])
    playwright.expect(page.get_by_role("heading", name="クリスマスカード")).to_be_visible()
    assert page.locator(".present-lid").evaluate("(e) => getComputedStyle(e).transitionDuration") == "0s"
    page.get_by_role("button", name="プレゼントを開く").click()
    playwright.expect(page.locator(".hero")).to_be_visible()
    nav(page, "records")
    playwright.expect(page.locator(".stat").nth(1)).to_contain_text("—")
    nav(page, "home")
    page.locator("#category").select_option("python")
    page.locator("#level").select_option("advanced")
    page.get_by_role("button", name="3問のクイズを始める").click()
    assert page.locator("fieldset").get_by_text("（正解）", exact=False).count() == 0
    page.get_by_role("button", name="お気に入りに登録").click()
    q = answer(page, False)
    assert page.get_by_role("button", name="解答を確定").count() == 0
    nav(page, "review")
    page.get_by_role("button", name="全1問を解く").click()
    assert answer(page, True)["id"] == q["id"]
    playwright.expect(page.locator("#feedback")).to_contain_text("1個獲得")
    page.get_by_role("button", name="結果を見る").click()
    playwright.expect(page.get_by_role("heading", name="セッション終了")).to_be_visible()
    nav(page, "review")
    playwright.expect(page.get_by_text("復習する問題はありません。")).to_be_visible()
    nav(page, "favorites")
    page.get_by_role("button", name="全1問を解く").click()
    answer(page, True)
    assert page.get_by_text("1個獲得", exact=False).count() == 0
    nav(page, "records")
    playwright.expect(page.locator(".stat").nth(1)).to_contain_text("66.7%")
    playwright.expect(page.locator(".stat").nth(2)).to_contain_text("0.5%")
    page.reload()
    playwright.expect(page.locator(".stat").first).to_contain_text("3 回")
    nav(page, "gacha")
    for _ in range(2):
        page.get_by_role("button", name="カードを引く").click()
    playwright.expect(page.locator("summary")).to_contain_text("2 / 41")
    nav(page, "settings")
    page.locator("#theme").select_option("sakura")
    page.locator("#reduced").check()
    playwright.expect(page.locator("body")).to_have_attribute("data-theme", "sakura")
    playwright.expect(page.locator("body")).to_have_attribute("data-motion", "reduced")
    with page.expect_download() as download:
        page.get_by_role("button", name="JSONをエクスポート").click()
    backup = download.value.path().read_bytes()
    assert json.loads(backup)["mastered"] == [q["id"]]
    page.get_by_role("button", name="学習データを初期化").click()
    assert page.locator("#theme").count() == 1
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="学習データを初期化").click()
    page.get_by_role("button", name="スキップ").click()
    nav(page, "settings")
    page.locator("#import-file").set_input_files(
        {"name": "bad.json", "mimeType": "application/json", "buffer": b"xyz"})
    playwright.expect(page.locator("#notice")).to_contain_text("読み取れない")
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#import-file").set_input_files(
        {"name": "backup.json", "mimeType": "application/json", "buffer": backup})
    playwright.expect(page.locator("#notice")).to_contain_text("取り込みました")
    nav(page, "favorites")
    page.get_by_role("button", name="お気に入りを解除").click()
    playwright.expect(page.get_by_text("お気に入りの問題はありません。")).to_be_visible()
    page.evaluate("localStorage.setItem('christmas-code-tree:v1', 'broken')")
    page.reload()
    playwright.expect(page.locator("#notice")).to_contain_text("読み込めませんでした")
    assert not errors
    page.close()


@pytest.mark.parametrize("width", [320, 390, 768, 1280])
def test_layout_and_keyboard(browser, urls, width):
    page = browser.new_page(viewport={"width": width, "height": 800})
    page.goto(urls[0])
    skip = page.get_by_role("button", name="スキップ")
    skip.focus()
    page.keyboard.press("Enter")
    playwright.expect(page.locator(".hero")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth") == width
    page.locator("#category").select_option("java")
    page.locator("#level").select_option("advanced")
    start = page.get_by_role("button", name="3問のクイズを始める")
    start.focus()
    page.keyboard.press("Enter")
    playwright.expect(page.locator("pre")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth") == width
    for route in ("review", "favorites", "records", "gacha", "settings"):
        nav(page, route)
        assert page.evaluate("document.documentElement.scrollWidth") == width
    page.close()


def test_progression_and_gift_pool(browser, urls):
    page = browser.new_page()
    page.goto(urls[0])
    page.get_by_role("button", name="スキップ").click()
    solved = {q["id"]: {"attempts": 1, "correct": 1, "lastCorrect": True,
                       "lastAt": "2026-12-06T00:00:00Z"} for q in QUESTIONS[:-1]}
    page.evaluate("""([solved, gifts]) => {
        const key = 'christmas-code-tree:v1';
        const state = JSON.parse(localStorage.getItem(key));
        state.history = solved;
        state.mastered = Object.keys(solved);
        state.readGifts = gifts;
        localStorage.setItem(key, JSON.stringify(state));
    }""", [solved, [g["id"] for g in GIFTS[:-1]]])
    page.reload()
    playwright.expect(page.locator(".ornament")).to_have_count(19)
    page.locator("#category").select_option(QUESTIONS[-1]["category"])
    page.locator("#level").select_option("advanced")
    page.get_by_role("button", name="2問のクイズを始める").click()
    assert answer(page, True)["id"] == QUESTIONS[-1]["id"]
    page.get_by_role("button", name="次の問題").click()
    assert answer(page, True)["id"] != QUESTIONS[-1]["id"]
    page.get_by_role("button", name="結果を見る").click()
    playwright.expect(page.get_by_text("2問中 2問正解しました。")).to_be_visible()
    nav(page, "home")
    playwright.expect(page.locator(".ornament")).to_have_count(20)
    playwright.expect(page.locator(".star")).to_be_visible()
    playwright.expect(page.locator(".celebration")).to_be_visible()
    nav(page, "gacha")
    page.get_by_role("button", name="カードを引く").click()
    playwright.expect(page.locator("#drawn")).to_contain_text(GIFTS[-1]["message"])
    page.get_by_role("button", name="カードを引く").click()
    playwright.expect(page.locator("summary")).to_contain_text("41 / 41")
    page.close()


def test_save_failure_is_recoverable(browser, urls):
    page = browser.new_page()
    page.add_init_script("""Storage.prototype.setItem = function () {
        throw new DOMException('Quota unavailable', 'QuotaExceededError');
    }""")
    page.goto(urls[0])
    page.get_by_role("button", name="スキップ").click()
    playwright.expect(page.locator("#notice")).to_contain_text("保存できません")
    playwright.expect(page.locator(".hero")).to_be_visible()
    page.close()


def test_seasonal_scenes_and_preview(browser, urls):
    page = browser.new_page(viewport={"width": 320, "height": 800}, reduced_motion="no-preference")
    page.goto(urls[0])
    page.get_by_role("button", name="スキップ").click()
    scenes = set()
    for theme in ("christmas", "new-year", "sakura", "knowledge"):
        nav(page, "settings")
        page.locator("#theme").select_option(theme)
        preview = page.locator(f'.theme-preview [data-scene="{theme}"]')
        playwright.expect(preview).to_be_visible()
        scenes.add(preview.locator("path").first.get_attribute("d"))
        assert page.evaluate("document.documentElement.scrollWidth") == 320
        nav(page, "home")
        playwright.expect(page.locator(f'.hero [data-scene="{theme}"]')).to_be_visible()
    assert len(scenes) == 4
    nav(page, "settings")
    particle = page.locator(".theme-preview .season-particle").first
    assert particle.evaluate("(e) => getComputedStyle(e).animationName") == "season-glimmer"
    page.locator("#reduced").check()
    assert particle.evaluate("(e) => getComputedStyle(e).animationName") == "none"
    page.reload()
    playwright.expect(page.locator('.theme-preview [data-scene="knowledge"]')).to_be_visible()
    page.close()


def test_accounts_across_desktop_and_mobile(browser, account_app):
    app, codes = account_app
    server = make_server("127.0.0.1", 0, app)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}"
    desktop, mobile, other = browser.new_page(), browser.new_page(viewport={"width": 390, "height": 800}), browser.new_page()

    def login(page, sid):
        page.goto(url)
        page.get_by_label("受講者番号").fill(sid)
        page.get_by_label("アクセスコード").fill(codes[sid])
        page.get_by_role("button", name="ログイン").click()

    try:
        login(desktop, "000001")
        desktop.get_by_role("button", name="スキップ").click()
        desktop.locator("#category").select_option("python")
        desktop.locator("#level").select_option("advanced")
        desktop.get_by_role("button", name="3問のクイズを始める").click()
        desktop.get_by_role("button", name="お気に入りに登録").click()
        answer(desktop, True)
        login(mobile, "000001")
        nav(mobile, "records")
        playwright.expect(mobile.locator(".stat").first).to_contain_text("1 回")
        nav(mobile, "favorites")
        mobile.get_by_role("button", name="お気に入りを解除").click()
        playwright.expect(mobile.get_by_text("お気に入りの問題はありません。")).to_be_visible()
        desktop.reload()
        nav(desktop, "favorites")
        playwright.expect(desktop.get_by_text("お気に入りの問題はありません。")).to_be_visible()
        login(other, "000002")
        other.get_by_role("button", name="スキップ").click()
        nav(other, "records")
        playwright.expect(other.locator(".stat").first).to_contain_text("0 回")
        mobile.get_by_role("button", name="ログアウト").click()
        playwright.expect(mobile.get_by_role("heading", name="ログイン")).to_be_visible()
    finally:
        for page in (desktop, mobile, other):
            page.close()
        server.shutdown()
        thread.join()
        server.server_close()
