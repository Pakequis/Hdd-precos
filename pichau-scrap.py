import csv
import re
import time
import os
import sys
import subprocess
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from src.utils import (
    log_mensagem,
    delay_aleatorio,
    formatar_preco,
    extrair_capacidade,
    calcular_preco_por_gb,
    formatar_preco_por_gb,
)


def extrair_produtos_da_pagina(driver: uc.Chrome, dados_produtos: list) -> int:
    """Extrai produtos da página atual e adiciona à lista."""
    cards = driver.find_elements(By.CLASS_NAME, "MuiCardContent-root")
    log_mensagem(f"Cards de produto encontrados: {len(cards)}")

    novos_produtos = 0
    for card in cards:
        try:
            card_text = card.text
            linhas = [l.strip() for l in card_text.split('\n') if l.strip()]

            if not linhas:
                continue

            titulo = linhas[0]

            if not re.search(r"\bHD\b", titulo, re.IGNORECASE):
                continue

            # Extrair URL do produto - o link está no elemento <a> ancestral do card
            url_produto = ""
            try:
                link_elem = card.find_element(By.XPATH, "./ancestor::a")
                href = link_elem.get_attribute("href")
                if href:
                    url_produto = href
            except NoSuchElementException:
                pass
            if not url_produto:
                try:
                    link_elem = card.find_element(By.XPATH, ".//a")
                    href = link_elem.get_attribute("href")
                    if href:
                        url_produto = href
                except NoSuchElementException:
                    pass

            # Extrair preço à vista (classe mui-12athy2-price_vista)
            preco_atual = "N/A"
            try:
                price_el = card.find_element(By.CLASS_NAME, "mui-12athy2-price_vista")
                preco_texto = price_el.text.strip()
                if preco_texto:
                    preco_atual = formatar_preco(preco_texto)
            except NoSuchElementException:
                precos_texto = re.findall(r'R\$\s*[\d.,]+', card_text)
                if len(precos_texto) >= 2:
                    preco_atual = formatar_preco(precos_texto[1])
                elif len(precos_texto) == 1:
                    preco_atual = formatar_preco(precos_texto[0])

            if preco_atual == "N/A":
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
            novos_produtos += 1

        except Exception as e:
            log_mensagem(f"Erro ao extrair produto: {e}")

    return novos_produtos


def executar_extracao() -> list:
    """Função principal usando undetected_chromedriver para bypassar Cloudflare."""
    max_tentativas = 2
    dados_produtos = []

    for tentativa in range(1, max_tentativas + 1):
        driver = None

        try:
            log_mensagem(f"Tentativa {tentativa} de {max_tentativas}")

            log_mensagem("Inicializando undetected_chromedriver...")
            # Detectar versão do Chrome automaticamente
            chrome_version = None
            try:
                resultado = subprocess.run(
                    ["wmic", "datafile", "where", "name='C:\\\\Program Files\\\\Google\\\\Chrome\\\\Application\\\\chrome.exe'",
                     "get", "Version", "/value"],
                    capture_output=True, text=True, timeout=5
                )
                match = re.search(r"Version=(\d+)", resultado.stdout)
                if match:
                    chrome_version = int(match.group(1))
                    log_mensagem(f"Versão do Chrome detectada: {chrome_version}")
            except Exception:
                log_mensagem("Não foi possível detectar a versão do Chrome via WMIC")

            driver = uc.Chrome(
                headless=False, use_subprocess=True,
                version_main=chrome_version
            )
            driver.set_page_load_timeout(60)
            driver.set_script_timeout(60)

            url = "https://www.pichau.com.br/hardware/hard-disk-e-ssd"
            log_mensagem(f"Acessando a URL: {url}")
            driver.get(url)

            log_mensagem("Aguardando elementos de produto carregarem...")
            try:
                WebDriverWait(driver, 20).until(
                    EC.presence_of_element_located((By.CLASS_NAME, "MuiCardContent-root"))
                )
                log_mensagem("Elementos MUI CardContent encontrados.")
            except TimeoutException:
                log_mensagem("Timeout aguardando MUI Cards, tentando continuar...")

            time.sleep(3)

            # =============================================================
            # EXTRAÇÃO COM PAGINAÇÃO
            # =============================================================
            pagina_atual = 1
            max_paginas = 20  # Limite de segurança

            while pagina_atual <= max_paginas:
                log_mensagem(f"\n--- Página {pagina_atual} ---")
                novos = extrair_produtos_da_pagina(driver, dados_produtos)
                log_mensagem(f"Produtos novos nesta página: {novos}")

                # Procurar botão "Próxima"
                try:
                    botoes_proxima = driver.find_elements(
                        By.XPATH,
                        "//button[contains(@class, 'MuiPaginationItem') "
                        "and contains(@class, 'MuiPaginationItem-next')]"
                    )
                    if not botoes_proxima:
                        botoes_proxima = driver.find_elements(
                            By.XPATH,
                            "//button[contains(@aria-label, 'Ir para a próxima página') "
                            "or contains(@aria-label, 'Próxima')]"
                        )

                    if not botoes_proxima:
                        log_mensagem("Botão 'Próxima' não encontrado. Fim da paginação.")
                        break

                    botao_proxima = botoes_proxima[0]

                    # Verificar se está desabilitado
                    classes = botao_proxima.get_attribute("class") or ""
                    if "disabled" in classes.lower() or "Mui-disabled" in classes:
                        log_mensagem("Botão 'Próxima' está desabilitado. Fim da paginação.")
                        break

                    log_mensagem("Clicando no botão 'Próxima'...")
                    driver.execute_script(
                        "arguments[0].scrollIntoView({block: 'center'});", botao_proxima
                    )
                    time.sleep(1)
                    botao_proxima.click()

                    # Aguardar carregar a nova página (com atraso aleatorio)
                    delay_aleatorio(3, 6)
                    WebDriverWait(driver, 15).until(
                        EC.presence_of_element_located((By.CLASS_NAME, "MuiCardContent-root"))
                    )
                    pagina_atual += 1

                except Exception as e:
                    log_mensagem(f"Erro ao navegar para próxima página: {e}")
                    break

            break  # Saiu do loop de tentativas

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


def main() -> None:
    """Função principal que orquestra a extração e salvamento."""
    dados_produtos = executar_extracao()

    if dados_produtos:
        log_mensagem("Salvando os dados extraídos em arquivo CSV.")
        nome_arquivo_csv = "pichau.csv"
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
        sys.exit(1)  # Sinaliza falha para o main.py

    log_mensagem("Processo concluído.")


# ============================================================
# EXECUÇÃO PRINCIPAL
# ============================================================
if __name__ == "__main__":
    main()
