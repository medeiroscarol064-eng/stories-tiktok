"""Baixa os stories novos de um perfil e guarda em novos/.

Tenta os sites na ordem: se o primeiro não trouxer nada, tenta o próximo.
"""
import hashlib
import json
import os
import pathlib
import time
from urllib.parse import parse_qs, urlparse

import requests
from playwright.sync_api import sync_playwright

PERFIL = os.environ["PERFIL"].strip().lstrip("@")
LINK_STORIES = f"https://www.instagram.com/stories/{PERFIL}/"

# (nome, página, campo de texto, seletor dos links de download)
SITES = [
    ("FastDL", "https://fastdl.app/pt/story-saver",
     "input[placeholder*='link']", "a[href*='media.fastdl.app/get']"),
    ("SaveClip", "https://saveclip.app/pt9/instagram-story-download",
     "input[placeholder*='URL']", "a[href*='snapcdn']:not(.dl-thumb)"),
]

PASTA = pathlib.Path("novos")
PASTA.mkdir(exist_ok=True)
VISTOS = pathlib.Path("vistos.json")
vistos = set(json.loads(VISTOS.read_text())) if VISTOS.exists() else set()


def extensao(url, texto):
    nome = parse_qs(urlparse(url).query).get("filename", [""])[0].lower()
    if nome.endswith(".mp4") or "video" in texto or "vídeo" in texto:
        return ".mp4"
    return ".jpg"


def pegar_links(p, nome, pagina, campo_sel, link_sel):
    nav = p.chromium.launch(headless=True)
    pg = nav.new_page(locale="pt-BR")
    try:
        pg.goto(pagina, timeout=60000)
        campo = pg.locator(campo_sel).first
        campo.wait_for(timeout=30000)
        campo.fill(LINK_STORIES)
        botao = pg.locator("button[type='submit']").first
        if botao.count():
            botao.click()
        else:
            campo.press("Enter")
        links = []
        limite = time.time() + 60
        while time.time() < limite:
            pg.wait_for_timeout(4000)
            links = pg.eval_on_selector_all(
                link_sel, "els => els.map(e => [e.href, e.innerText.toLowerCase()])")
            if links:
                pg.wait_for_timeout(3000)  # espera carregar todos
                links = pg.eval_on_selector_all(
                    link_sel, "els => els.map(e => [e.href, e.innerText.toLowerCase()])")
                break
        print(f"{nome}: {len(links)} links")
        if not links:  # mostra o que apareceu na tela, para diagnóstico
            texto = pg.inner_text("body").replace("\n", " | ")
            i = max(texto.find("Limpar"), 0)
            print("  tela:", texto[i:i + 400])
        return [(url, extensao(url, txt)) for url, txt in links]
    except Exception as e:
        print(f"{nome}: falhou ({str(e)[:100]})")
        return []
    finally:
        nav.close()


def baixar(links):
    novos = 0
    for link, ext in links:
        try:
            r = requests.get(link, timeout=120)
            r.raise_for_status()
        except Exception as e:
            print("download falhou:", str(e)[:100])
            continue
        if len(r.content) < 5000:  # não é mídia
            continue
        h = hashlib.sha1(r.content).hexdigest()
        if h in vistos:
            continue
        vistos.add(h)
        (PASTA / f"{int(time.time())}_{novos:02d}_{h[:8]}{ext}").write_bytes(r.content)
        novos += 1
    return novos


with sync_playwright() as p:
    links = []
    for site in SITES:
        links = pegar_links(p, *site)
        if links:
            break

n = baixar(links)
VISTOS.write_text(json.dumps(sorted(vistos)))
print(f"{n} stories novos baixados")
