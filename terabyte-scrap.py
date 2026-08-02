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


def executar_extracao() -> list:
    """Função principal com tratamento de falhas e retry."""
    max_tentativas = 2
    dados_produtos = []

    for tentativa in range(1, max_tentativas + 1):
        driver = None

        try:
            log_mensagem(f"Tentativa {tentativa} de {max_tentativas}")

            driver = inicializar_driver()

            url = "https://www.terabyteshop.com.br/hardware/hard-disk/hd-sata-iii"
            log_mensagem(f"Acessando a URL: {url}")
            driver.get(url)

            log_mensagem("Aguardando o carregamento completo da página.")
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CLASS_NAME, "product-item__box"))
            )

            log_mensagem("Extraindo informações dos produtos.")
            produtos = driver.find_elements(By.CLASS_NAME, "product-item__box")

            for produto in produtos:
                try:
                    titulo = produto.find_element(By.CLASS_NAME, "product-item__name").text
                    url_produto = produto.find_element(
                        By.CLASS_NAME, "product-item__image"
                    ).get_attribute("href")

                    # Tentar extrair preço - múltiplas estratégias
                    preco_atual = "N/A"
                    
                    # Estratégia 1: Classe product-item__new-price (preço à vista)
                    try:
                        price_container = produto.find_element(
                            By.CLASS_NAME, "product-item__new-price"
                        )
                        price_span = price_container.find_element(By.TAG_NAME, "span")
                        preco_texto = price_span.text.strip()
                        if preco_texto:
                            preco_atual = formatar_preco(preco_texto)
                    except NoSuchElementException:
                        pass
                    
                    # Estratégia 2: Procurar qualquer span com R$ no card
                    if preco_atual == "N/A":
                        try:
                            produto_text = produto.text
                            precos_encontrados = re.findall(r'R\$\s*\d{1,3}(?:\.\d{3})*,\d{2}', produto_text)
                            if precos_encontrados:
                                # Pega o menor preço (geralmente o à vista)
                                menores_precos = sorted(precos_encontrados, 
                                    key=lambda x: float(x.replace("R$", "").replace(".", "").replace(",", ".")))
                                preco_atual = formatar_preco(menores_precos[0])
                        except Exception:
                            pass

                    # Estratégia 3: Procurar em elementos com classes de preço
                    if preco_atual == "N/A":
                        try:
                            for classe_preco in ["preco", "price", "valor", "new-price", "card-price"]:
                                els = produto.find_elements(By.CSS_SELECTOR, f"[class*='{classe_preco}']")
                                for el in els:
                                    texto = el.text.strip()
                                    if "R$" in texto:
                                        precos = re.findall(r'R\$\s*\d{1,3}(?:\.\d{3})*,\d{2}', texto)
                                        if precos:
                                            preco_atual = formatar_preco(precos[0])
                                            break
                                if preco_atual != "N/A":
                                    break
                        except NoSuchElementException:
                            pass

                    if preco_atual == "N/A":
                        log_mensagem(f"Produto sem preço visível: {titulo[:60]}")
                        continue

                    if preco_atual == "N/A":
                        log_mensagem(f"Produto sem preço válido: {titulo[:60]}")
                        continue

                    # Verificar disponibilidade
                    try:
                        disponibilidade = produto.find_element(
                            By.CLASS_NAME, "tbt_cart"
                        ).get_attribute("aria-label")
                        if disponibilidade and "comprar" not in disponibilidade.lower():
                            log_mensagem(f"Produto fora de estoque: {titulo[:60]}")
                            continue
                    except NoSuchElementException:
                        pass  # Se não achar o elemento, assume que está disponível

                    capacidade = extrair_capacidade(titulo)

                    # Filtro: excluir SSDs e HDs externos
                    if "SSD" in titulo.upper() or "EXTERNO" in titulo.upper():
                        log_mensagem(f"Produto excluído (não é HD interno): {titulo[:60]}")
                        continue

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
                except Exception as e:
                    log_mensagem(f"Erro ao extrair informações do produto: {e}")

            # Se chegou aqui sem erros, sai do loop de tentativas
            break

        except Exception as e:
            log_mensagem(f"Erro na tentativa {tentativa}: {str(e)}")
            if tentativa < max_tentativas:
                log_mensagem("Aguardando intervalo aleatorio para nova tentativa...")
                delay_aleatorio(3, 6)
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
    nome_arquivo_csv = "terabyte.csv"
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