"""Módulo compartilhado com funções utilitárias para os scrapers."""

import random
import re
import time
from datetime import datetime
from typing import Union


def delay_aleatorio(min_segundos: int = 3, max_segundos: int = 5) -> None:
    """Aguarda um intervalo aleatorio entre requisições.

    Simula comportamento humano para nao sobrecarregar os servidores das lojas
    e evitar bloqueios por excesso de requisicoes.

    Args:
        min_segundos: Valor minimo do intervalo em segundos (padrao: 3).
        max_segundos: Valor maximo do intervalo em segundos (padrao: 5).
    """
    intervalo = random.uniform(min_segundos, max_segundos)
    log_mensagem(f"Aguardando {intervalo:.1f} segundos (delay aleatorio)...")
    time.sleep(intervalo)


def log_mensagem(mensagem: str, arquivo_log: str = None) -> None:
    """Função para registrar mensagens de log com data e hora no terminal e em um arquivo.

    Args:
        mensagem: Mensagem a ser registrada.
        arquivo_log: Caminho opcional para arquivo de log. Se fornecido, a mensagem
                     também será escrita no arquivo.
    """
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    mensagem_completa = f"[{agora}] {mensagem}"
    print(mensagem_completa)
    if arquivo_log:
        with open(arquivo_log, "a", encoding="utf-8") as log_file:
            log_file.write(mensagem_completa + "\n")


def formatar_preco(preco: str) -> str:
    """Converte texto de preço para o formato padronizado R$ 1.234,56.

    Args:
        preco: String contendo o preço (ex: "R$ 1.234,56" ou "1.234,56")

    Returns:
        Preço formatado como "R$ 1.234,56" ou "N/A" se não for possível converter.
    """
    try:
        preco_limpo = re.search(r"[\d.,\s]+", preco.replace("R$", "").replace("\xa0", ""))
        if not preco_limpo:
            return "N/A"
        valor_str = preco_limpo.group(0).strip()
        valor_float = float(valor_str.replace(".", "").replace(",", "."))
        return f"R$ {valor_float:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except (ValueError, AttributeError):
        return "N/A"


def extrair_capacidade(titulo: str) -> str:
    """Extrai a capacidade do disco (ex.: 1TB, 500GB) do título.

    Args:
        titulo: Título do produto contendo a capacidade.

    Returns:
        Capacidade como string (ex: "1TB", "500GB") ou "N/A".
    """
    capacidade = re.search(r"(\d+TB|\d+GB)", titulo, re.IGNORECASE)
    return capacidade.group(1) if capacidade else "N/A"


def calcular_preco_por_gb(preco: str, capacidade: str) -> Union[float, str]:
    """Calcula o preço por GB a partir do preço e da capacidade.

    Usa conversão binária: 1 TB = 1024 GB.

    Args:
        preco: Preço formatado como "R$ 1.234,56".
        capacidade: Capacidade como "1TB" ou "500GB".

    Returns:
        Valor float do preço por GB ou "N/A" se não for possível calcular.
    """
    try:
        preco_float = float(preco.replace("R$", "").replace(".", "").replace(",", "."))
        if "TB" in capacidade.upper():
            capacidade_gb = int(re.search(r"\d+", capacidade).group(0)) * 1024
        elif "GB" in capacidade.upper():
            capacidade_gb = int(re.search(r"\d+", capacidade).group(0))
        else:
            return "N/A"
        return preco_float / capacidade_gb
    except (ValueError, AttributeError):
        return "N/A"


def formatar_preco_por_gb(valor: Union[float, str]) -> str:
    """Formata o valor do preço por GB para exibição.

    Args:
        valor: Valor float ou "N/A".

    Returns:
        String formatada como "R$ 0,12" ou "N/A".
    """
    if isinstance(valor, float):
        return f"R$ {valor:.2f}".replace(".", ",")
    return "N/A"


def extrair_nome_loja(url: str) -> str:
    """Extrai o nome da loja a partir da URL do produto.

    Args:
        url: URL completa do produto.

    Returns:
        Nome da loja com capitalização (ex: "Kabum", "Pichau").
    """
    from urllib.parse import urlparse
    dominio = urlparse(url).netloc
    partes_dominio = dominio.split('.')
    tlds_br = ['com', 'br', 'org', 'net', 'gov', 'edu']
    for i in range(len(partes_dominio) - 1, 0, -1):
        if partes_dominio[i] not in tlds_br:
            return partes_dominio[i].capitalize()
    return partes_dominio[0].capitalize()


def validar_preco(preco: str) -> bool:
    """Valida o formato do preço (R$ xxx,yy).

    Args:
        preco: String do preço para validar.

    Returns:
        True se o formato for válido, False caso contrário.
    """
    return re.match(r"^R\$ \d{1,3}(\.\d{3})*,\d{2}$", preco) is not None


def validar_preco_por_gb(preco_por_gb: str) -> bool:
    """Valida o formato do preço por GB (R$ x,xx).

    Args:
        preco_por_gb: String do preço por GB para validar.

    Returns:
        True se o formato for válido, False caso contrário.
    """
    return re.match(r"^R\$ \d{1,3},\d{2}$", preco_por_gb) is not None


def validar_capacidade(capacidade: str) -> bool:
    """Valida se a capacidade contém 'GB' ou 'TB'.

    Args:
        capacidade: String da capacidade para validar.

    Returns:
        True se for uma capacidade válida, False caso contrário.
    """
    return re.match(r"^\d+(GB|TB)$", capacidade, re.IGNORECASE) is not None


def validar_url(url: str) -> bool:
    """Valida se a URL começa com 'http'.

    Args:
        url: String da URL para validar.

    Returns:
        True se a URL for válida, False caso contrário.
    """
    return url.startswith("http")