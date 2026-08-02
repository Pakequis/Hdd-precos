import csv
import os
from datetime import datetime
from src.utils import log_mensagem, validar_preco, validar_preco_por_gb, validar_capacidade, validar_url

# Nome do arquivo CSV gerado anteriormente
arquivo_csv = "dados.csv"
log_mensagem(f"Abrindo o arquivo CSV: {arquivo_csv}")

# Nome do arquivo para inconsistências
arquivo_inconsistencias = "inconsistencias.csv"

inconsistencias = []

# Abrir o arquivo CSV e validar os campos
if os.path.exists(arquivo_csv):
    with open(arquivo_csv, "r", encoding="utf-8") as arquivo:
        leitor = csv.DictReader(arquivo)
        log_mensagem("Arquivo CSV aberto com sucesso.")

        for linha, produto in enumerate(leitor, start=1):
            log_mensagem(f"Validando produto na linha {linha}: {produto['titulo']}")
            erros = []

            # Validar campos de formato
            if not validar_preco(produto["preco"]):
                erros.append("Preço inválido")
            if not validar_preco_por_gb(produto["preco_por_gb"]):
                erros.append("Preço por GB inválido")
            if not validar_capacidade(produto["capacidade"]):
                erros.append("Capacidade inválida")
            if not produto["titulo"]:
                erros.append("Título vazio")
            if not validar_url(produto["url"]):
                erros.append("URL inválida")

            # Validação de consistência: preço por GB calculado vs informado
            try:
                preco_por_gb_valor = produto.get("preco_por_gb_valor", "")
                if preco_por_gb_valor:
                    # Verificar se o valor numérico condiz com o valor formatado
                    valor_formatado = float(
                        produto["preco_por_gb"]
                        .replace("R$ ", "")
                        .replace(",", ".")
                    )
                    valor_bruto = float(preco_por_gb_valor)
                    if abs(valor_formatado - valor_bruto) > 0.01:
                        erros.append(
                            f"Inconsistência preço/GB: formatado={valor_formatado} vs bruto={valor_bruto}"
                        )
            except (ValueError, KeyError):
                pass

            # Registrar inconsistências
            if erros:
                log_mensagem(f"Inconsistências encontradas na linha {linha}: {'; '.join(erros)}")
                produto["erros"] = "; ".join(erros)
                inconsistencias.append(produto)
else:
    log_mensagem(f"Erro: O arquivo {arquivo_csv} não foi encontrado.")
    exit(1)

# Salvar as inconsistências em um novo arquivo CSV, se houver
if inconsistencias:
    log_mensagem("Salvando inconsistências detectadas.")
    with open(arquivo_inconsistencias, "w", encoding="utf-8", newline="") as arquivo:
        campos = ["preco", "preco_por_gb", "preco_por_gb_valor", "capacidade", "titulo", "url", "erros"]
        escritor = csv.DictWriter(arquivo, fieldnames=campos, quoting=csv.QUOTE_ALL)
        escritor.writeheader()
        escritor.writerows(inconsistencias)
    log_mensagem(f"Inconsistências salvas no arquivo: {arquivo_inconsistencias}")
else:
    log_mensagem("Nenhuma inconsistência foi encontrada.")

log_mensagem("Validação concluída.")