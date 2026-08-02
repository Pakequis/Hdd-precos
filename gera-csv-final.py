import os
import csv
from datetime import datetime
from src.utils import log_mensagem

# Pega o diretório onde o script está localizado
pasta_atual = os.path.dirname(os.path.abspath(__file__))

log_mensagem("Iniciando a concatenação dos arquivos CSV...")

# Lista para armazenar todas as linhas
linhas_totais = []

# Nomes descritivos dos CSVs das lojas
arquivos_csv = ["pichau.csv", "kabum.csv", "terabyte.csv"]

# Itera pelos arquivos na pasta
for nome_arquivo in arquivos_csv:
    caminho_arquivo = os.path.join(pasta_atual, nome_arquivo)
    if os.path.exists(caminho_arquivo):
        log_mensagem(f"Lendo o arquivo: {nome_arquivo}")
        with open(caminho_arquivo, mode='r', encoding='utf-8') as arquivo_csv:
            leitor = csv.reader(arquivo_csv)
            # Pega o cabeçalho do primeiro arquivo
            if not linhas_totais:
                linhas_totais.append(next(leitor))  # Adiciona o cabeçalho
            else:
                next(leitor)  # Ignora o cabeçalho dos outros arquivos
            # Adiciona os dados ao resultado final
            linhas_totais.extend(leitor)
    else:
        log_mensagem(f"Arquivo não encontrado (pulado): {nome_arquivo}")

if not linhas_totais:
    log_mensagem("Nenhum arquivo CSV de loja foi encontrado para consolidar.")
    exit(1)

log_mensagem("Todos os arquivos foram lidos e concatenados.")

# Escreve os dados concatenados no novo arquivo 'dados.csv'
caminho_saida = os.path.join(pasta_atual, 'dados.csv')
log_mensagem("Salvando os dados extraídos em arquivo CSV...")
with open(caminho_saida, mode='w', encoding='utf-8', newline='') as arquivo_csv:
    escritor = csv.writer(arquivo_csv)
    escritor.writerows(linhas_totais)

log_mensagem(f'Arquivo "dados.csv" foi gerado com sucesso na pasta: {pasta_atual}')