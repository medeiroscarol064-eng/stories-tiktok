"""Baixa os stories novos de um perfil pelo SaveClip e guarda em novos/."""
import hashlib
import json
import os
import pathlib

import time

import requests
from playwright.sync_api import sync_playwright

PERFIL = os.environ["PERFIL"].strip().lstrip("@")
URL = "https://saveclip.app/pt9/instagram-story-download"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

PASTA = pathlib.Path("novos")
PASTA.mkdir(exist_ok=True)
VISTOS = pathlib.Path("vistos.json")
vistos = set(json.loads(VISTOS.read_text())) if VISTOS.exists() else set()


def pegar_links():
    with sync_playwright() as p:
        nav = p.chromium.launch(headless=True)
        pg = nav.new_page(user_agent=UA, locale="pt-BR")
        try:
            pg.goto(URL, timeout=60000)
            campo = pg.locator("input[placeholder*='URL']").first
            campo.fill(f"https://www.instagram.com/stories/{PERFIL}/")
            campo.press("Enter")

            links = []
            limite = time.time() + 60
            while time.time() < limite:
                pg.wait_for_timeout(3000)
                pg.mouse.wheel(0, 3000)  # rola para carregar todos os stories
                links = pg.eval_on_selector_all(
                    "a[href*='snapcdn']:not(.dl-thumb)",
                    "els => els.map(e => [e.href, e.innerText.toLowerCase()])")
                if links:
                    pg.wait_for_timeout(3000)
                    links = pg.eval_on_selector_all(
                        "a[href*='snapcdn']:not(.dl-thumb)",
                        "els => els.map(e => [e.href, e.innerText.toLowerCase()])")
                    break
            pg.screenshot(path="tela.png", full_page=True)  # para conferir se der erro
            return [(url, ".mp4" if "video" in txt or "vídeo" in txt else ".jpg")
                    for url, txt in links]
        finally:
            nav.close()


def baixar(links):
    novos = 0
    for link, ext in links:
        try:
            r = requests.get(link, headers={"User-Agent": UA}, timeout=120)
            r.raise_for_status()
        except Exception as e:
            print("falhou:", link[:80], e)
            continue
        if len(r.content) < 5000:  # resposta de erro, não é mídia
            continue
        h = hashlib.sha1(r.content).hexdigest()
        if h in vistos:
            continue
        vistos.add(h)
        (PASTA / f"{int(time.time())}_{novos:02d}_{h[:8]}{ext}").write_bytes(r.content)
        novos += 1
    return novos


links = pegar_links()
print(f"{len(links)} links encontrados")
n = baixar(links)
VISTOS.write_text(json.dumps(sorted(vistos)))
print(f"{n} stories novos baixados")
