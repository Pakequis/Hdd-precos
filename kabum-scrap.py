import csv
import re
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import os

from src.utils import (
    log_mensagem,
    delay_aleatorio,
    formatar_preco,
    extrair_capacidade,
    calcular_preco_por_gb,
    formatar_preco_por_gb,
)


def inicializar_driver() -> webdriver.Chrome:
    """Configura e inicializa o ChromeDriver com tratamento de falhas."""
    log_mensagem("Inicializando configurações do navegador no modo incógnito.")
    options = webdriver.ChromeOptions()
    options.add_argument("--incognito")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    options.page_load_strategy = "eager"

    log_mensagem("Instalando e iniciando o ChromeDriver.")
    servico = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=servico, options=options)
    driver.set_page_load_timeout(30)
    driver.set_script_timeout(30)
    return driver


def extrair_produtos_da_pagina(driver: webdriver.Chrome, dados_produtos: list) -> int:
    """Extrai produtos da página atual e adiciona à lista."""
    log_mensagem("Extraindo informações dos produtos.")

    # Tenta múltiplos seletores para encontrar cards de produto
    cards = []
    for seletor in [
        "//a[contains(@href, '/produto/')]",
        "//a[contains(@class, 'productLink')]",
        "//div[contains(@class, 'productCard')]//a",
    ]:
        cards = driver.find_elements(By.XPATH, seletor)
        if cards:
            log_mensagem(f"Cards encontrados com seletor: {seletor}")
            break

    log_mensagem(f"Cards de produto encontrados: {len(cards)}")

    novos_produtos = 0
    for card in cards:
        try:
            # Tenta múltiplos seletores para o título
            titulo = ""
            for sel_titulo in [
                (By.CSS_SELECTOR, "span.text-sm.text-left.text-gray-800"),
                (By.CSS_SELECTOR, "span[class*='text-sm'][class*='text-left']"),
                (By.CSS_SELECTOR, "h2, h3, h4, span[class*='title'], span[class*='name']"),
                (By.TAG_NAME, "h2"),
                (By.TAG_NAME, "h3"),
            ]:
                try:
                    titulo_el = card.find_element(*sel_titulo)
                    titulo = titulo_el.text.strip()
                    if titulo:
                        break
                except NoSuchElementException:
                    continue

            if not titulo:
                continue

            # Filtro flexível: aceita "HD", "HDD", "Hard Disk", etc.
            if not re.search(r"\bHD\b", titulo, re.IGNORECASE):
                log_mensagem(f"Produto ignorado (não parece ser HD): {titulo[:60]}")
                continue

            url_produto = card.get_attribute("href")
            if url_produto and not url_produto.startswith("http"):
                url_produto = f"https://www.kabum.com.br{url_produto}"

            # Tenta múltiplos seletores para o preço
            preco_atual = "N/A"
            for sel_preco in [
                (By.CSS_SELECTOR, "span.text-base.font-semibold.text-gray-800"),
                (By.CSS_SELECTOR, "span[class*='price']"),
                (By.CSS_SELECTOR, "div[class*='price'] span"),
                (By.CSS_SELECTOR, "span[class*='cardPrice']"),
            ]:
                try:
                    price_spans = card.find_elements(*sel_preco)
                    if len(price_spans) >= 2:
                        valor_texto = price_spans[1].text.strip()
                    elif len(price_spans) == 1:
                        valor_texto = price_spans[0].text.strip()
                    else:
                        continue
                    if valor_texto:
                        preco_atual = formatar_preco(f"R$ {valor_texto}")
                        break
                except NoSuchElementException:
                    continue

            if preco_atual == "N/A":
                log_mensagem(f"Produto sem preço: {titulo[:60]}")
                continue

            capacidade = extrair_capacidade(titulo)
            preco_por_gb = calcular_preco_por_gb(preco_atual, capacidade)
            preco_por_gb_formatado = formatar_preco_por_gb(preco_por_gb)

            dados_produtos.append({
                "preco": preco_atual,
                "preco_por_gb": preco_por_gb_formatado,
                "preco_por_gb_valor": round(preco_por_gb, 2) if isinstance(preco_por_gb, float) else "",
                "capacidade": capacidade,
                "titulo": titulo,
                "url": url_produto,
            })
            log_mensagem(f"Produto extraído: {titulo[:60]}")
            novos_produtos += 1

        except (NoSuchElementException, TimeoutException) as e:
            log_mensagem(f"Erro ao extrair informações do produto: {e}")

    return novos_produtos


def executar_extracao() -> list:
    """Função principal com tratamento de falhas, retry e paginação."""
    max_tentativas = 2
    dados_produtos = []

    for tentativa in range(1, max_tentativas + 1):
        driver = None

        try:
            log_mensagem(f"Tentativa {tentativa} de {max_tentativas}")

            driver = inicializar_driver()

            base_url = (
                "https://www.kabum.com.br/hardware/disco-rigido-hd"
                "?page_number={page}&page_size=30"
                "&facet_filters=eyJrYWJ1bV9wcm9kdWN0IjpbInRydWUiXSw"
                "iSW50ZXJmYWNlIjpbIlNBVEEiXX0="
            )
            pagina_atual = 1
            max_paginas = 10

            while pagina_atual <= max_paginas:
                url = base_url.replace("{page}", str(pagina_atual))
                log_mensagem(f"\n--- Página {pagina_atual} ---")
                log_mensagem(f"Acessando a URL: {url}")
                driver.get(url)

                log_mensagem("Aguardando o carregamento completo da página.")
                try:
                    WebDriverWait(driver, 25).until(
                        EC.presence_of_element_located(
                            (By.XPATH, "//a[contains(@href, '/produto/')]")
                        )
                    )
                except TimeoutException:
                    log_mensagem("Timeout aguardando produtos. Tentando scroll...")
                    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                    time.sleep(4)
                    # Tenta mais uma vez
                    try:
                        WebDriverWait(driver, 10).until(
                            EC.presence_of_element_located(
                                (By.XPATH, "//a[contains(@href, '/produto/')]")
                            )
                        )
                    except TimeoutException:
                        log_mensagem("Ainda sem produtos após scroll. Fim da paginação.")
                        break

                # Scroll suave para carregar imagens/lazy loading
                for _ in range(3):
                    driver.execute_script("window.scrollBy(0, 500);")
                    time.sleep(0.5)
                time.sleep(2)

                novos = extrair_produtos_da_pagina(driver, dados_produtos)
                log_mensagem(f"Produtos novos nesta página: {novos}")

                if novos == 0:
                    log_mensagem("Nenhum produto encontrado nesta página. Fim da paginação.")
                    break

                pagina_atual += 1

                if pagina_atual <= max_paginas:
                    delay_aleatorio(3, 5)

            if dados_produtos:
                break

        except Exception as e:
            log_mensagem(f"Erro na tentativa {tentativa}: {str(e)}")
            if tentativa < max_tentativas:
                log_mensagem("Aguardando 5 segundos para nova tentativa...")
                time.sleep(5)
        finally:
            if driver:
                log_mensagem("Fechando o navegador.")
                try:
                    driver.quit()
                except Exception:
                    pass

    log_mensagem(f"Extração finalizada após {max_tentativas} tentativas.")
    log_mensagem(f"Total de produtos extraídos: {len(dados_produtos)}")
    if not dados_produtos:
        log_mensagem("Nenhum produto foi extraído.")

    return dados_produtos


# ============================================================
# EXECUÇÃO PRINCIPAL
# ============================================================
dados_produtos = executar_extracao()

if dados_produtos:
    log_mensagem("Salvando os dados extraídos em arquivo CSV.")
    nome_arquivo_csv = "kabum.csv"
    caminho_arquivo_csv = os.path.join(os.getcwd(), nome_arquivo_csv)

    fieldnames = [
        "preco", "preco_por_gb", "preco_por_gb_valor",
        "capacidade", "titulo", "url",
    ]
    with open(caminho_arquivo_csv, "w", encoding="utf-8", newline="") as arquivo_csv:
        writer = csv.DictWriter(
            arquivo_csv, fieldnames=fieldnames, quoting=csv.QUOTE_ALL
        )
        writer.writeheader()
        writer.writerows(dados_produtos)

    log_mensagem(f"Dados salvos com sucesso em: {caminho_arquivo_csv}")
else:
    log_mensagem("Nenhum dado para salvar.")

log_mensagem("Processo concluído.")