import subprocess
import sys
import os
from src.utils import log_mensagem


def executar_script(nome_script: str, arquivo_log: str, timeout: int = 120) -> bool:
    """Executa um script Python com captura de saída e tratamento de erros.

    Args:
        nome_script: Nome do arquivo .py a executar.
        arquivo_log: Caminho do arquivo de log.
        timeout: Tempo máximo de execução em segundos.

    Returns:
        True se o script executou com sucesso, False caso contrário.
    """
    log_mensagem(f"Iniciando execução do script: {nome_script}", arquivo_log)
    try:
        processo = subprocess.run(
            ["python", nome_script],
            capture_output=True,
            text=True,
            timeout=timeout
        )
        if processo.stdout:
            for linha in processo.stdout.strip().split("\n"):
                if linha.strip():
                    log_mensagem(f"[{nome_script}] {linha.strip()}", arquivo_log)
        if processo.returncode != 0:
            log_mensagem(
                f"ERRO: {nome_script} retornou código {processo.returncode}",
                arquivo_log
            )
            if processo.stderr:
                for linha in processo.stderr.strip().split("\n"):
                    if linha.strip():
                        log_mensagem(
                            f"[{nome_script}:erro] {linha.strip()}", arquivo_log
                        )
            return False
        return True
    except subprocess.TimeoutExpired:
        log_mensagem(
            f"ERRO: {nome_script} excedeu o tempo limite de {timeout} segundos",
            arquivo_log
        )
        return False
    except FileNotFoundError:
        log_mensagem(
            f"ERRO: {nome_script} não encontrado no diretório atual", arquivo_log
        )
        return False
    except Exception as e:
        log_mensagem(
            f"ERRO inesperado ao executar {nome_script}: {str(e)}", arquivo_log
        )
        return False


# ============================================================
# Configuração dos scripts
# ============================================================
scripts_extracao = [
    "pichau-scrap.py",
    "kabum-scrap.py",
    "terabyte-scrap.py",
]

scripts_pos_processamento = [
    ("gera-csv-final.py", "Consolidação CSV"),
    ("valida-csv.py", "Validação dos dados"),
    ("gera-html.py", "Geração da página HTML"),
]

arquivo_log = "execution.log"

# ============================================================
# Limpar o conteúdo do arquivo de log no início
# ============================================================
with open(arquivo_log, "w", encoding="utf-8") as log_file:
    log_file.write("Log de execução iniciado\n")

log_mensagem("=" * 60, arquivo_log)
log_mensagem(" PIPELINE DE EXTRAÇÃO DE PREÇOS - HDs", arquivo_log)
log_mensagem("=" * 60, arquivo_log)

# ============================================================
# ETAPA 1: Extração dos dados das lojas
# ============================================================
log_mensagem("", arquivo_log)
log_mensagem("--- ETAPA 1/4: Extração dos dados das lojas ---", arquivo_log)

resultados_extracao: list[tuple[str, bool]] = []
for script in scripts_extracao:
    sucesso = executar_script(script, arquivo_log)
    resultados_extracao.append((script, sucesso))
    if not sucesso:
        log_mensagem(
            f"⚠️  {script} falhou, mas a pipeline continuará com os dados disponíveis.",
            arquivo_log
        )

# ============================================================
# ETAPA 2: Consolidação dos CSVs
# ============================================================
log_mensagem("", arquivo_log)
log_mensagem("--- ETAPA 2/4: Consolidação dos arquivos CSV ---", arquivo_log)

csv_consolidado = executar_script("gera-csv-final.py", arquivo_log)
if not csv_consolidado:
    log_mensagem(
        "ERRO CRÍTICO: Falha na consolidação dos CSVs. Pipeline abortada.",
        arquivo_log
    )
    sys.exit(1)

# ============================================================
# ETAPA 3: Validação dos dados
# ============================================================
log_mensagem("", arquivo_log)
log_mensagem("--- ETAPA 3/4: Validação dos dados ---", arquivo_log)

validacao_ok = executar_script("valida-csv.py", arquivo_log)

# ============================================================
# ETAPA 4: Geração da página HTML
# ============================================================
log_mensagem("", arquivo_log)
log_mensagem("--- ETAPA 4/4: Geração da página HTML ---", arquivo_log)

html_gerado = executar_script("gera-html.py", arquivo_log)

# ============================================================
# RESUMO FINAL
# ============================================================
log_mensagem("", arquivo_log)
log_mensagem("=" * 60, arquivo_log)
log_mensagem(" RESUMO DA EXECUÇÃO", arquivo_log)
log_mensagem("=" * 60, arquivo_log)

for script, sucesso in resultados_extracao:
    status = "✅" if sucesso else "❌"
    log_mensagem(f"  {status} Extração: {script}", arquivo_log)

# Verificar arquivos finais usando as variáveis booleanas
log_mensagem("", arquivo_log)
if html_gerado and os.path.exists("pagina.html"):
    log_mensagem("  ✅ Página HTML gerada: pagina.html", arquivo_log)
else:
    log_mensagem("  ❌ Página HTML NÃO foi gerada", arquivo_log)
    html_gerado = False

if csv_consolidado and os.path.exists("dados.csv"):
    log_mensagem("  ✅ Dados consolidados: dados.csv", arquivo_log)
else:
    log_mensagem("  ❌ Dados consolidados NÃO foram gerados", arquivo_log)
    csv_consolidado = False

if validacao_ok:
    log_mensagem("  ✅ Validação executada com sucesso", arquivo_log)
else:
    log_mensagem("  ⚠️  Validação reportou problemas (ver inconsistencias.csv)", arquivo_log)

log_mensagem("", arquivo_log)
log_mensagem("Pipeline concluída.", arquivo_log)