"""Testa quais sites de stories abrem normalmente para o robô (sem disfarce)."""
from playwright.sync_api import sync_playwright

SITES = [
    "https://storiesig.info/",
    "https://fastdl.app/pt/story-saver",
    "https://snapinsta.app/pt/instagram-story-download",
    "https://anonyig.com/pt/",
    "https://indown.io/pt/insta-stories-download",
    "https://iqsaved.com/pt/story/",
    "https://www.storysaver.net/",
    "https://imginn.com/stories/virginia/",
    "https://insta-stories-viewer.com/virginia/",
    "https://mollygram.com/",
]
BLOQUEIO = ["just a moment", "verify you are human", "attention required",
            "checking your browser", "access denied", "verifique se você é humano"]

with sync_playwright() as p:
    nav = p.chromium.launch(headless=True)
    for url in SITES:
        pg = nav.new_page()
        try:
            resp = pg.goto(url, timeout=45000)
            pg.wait_for_timeout(8000)
            texto = pg.inner_text("body").lower()
            bloqueado = any(b in (pg.title().lower() + texto) for b in BLOQUEIO)
            campos = pg.locator("input[type='text'], input[type='search'], input:not([type])").count()
            midias = pg.locator("video, a[href*='.mp4'], a[download]").count()
            status = resp.status if resp else "?"
            print(f"{'BLOQUEADO' if bloqueado else 'ABRIU'} | {status} | campos={campos} "
                  f"midias={midias} | {url} | {pg.title()[:60]}")
        except Exception as e:
            print(f"ERRO | {url} | {str(e)[:80]}")
        finally:
            pg.close()
    nav.close()
