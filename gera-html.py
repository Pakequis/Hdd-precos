import csv
import re
from src.utils import log_mensagem, extrair_nome_loja


def extrair_valor_preco(preco_str: str) -> float:
    """Extrai o valor numérico de uma string de preço no formato brasileiro.

    Ex: 'R$ 1.234,56' -> 1234.56
    """
    try:
        return float(preco_str.replace("R$", "").replace(".", "").replace(",", ".").strip())
    except (ValueError, AttributeError):
        return 0.0


def extrair_valor_capacidade(capacidade_str: str) -> int:
    """Converte capacidade para valor numérico em GB para ordenação.

    Ex: '1TB' -> 1024, '500GB' -> 500
    """
    match = re.match(r"(\d+)\s*(TB|GB)", capacidade_str, re.IGNORECASE)
    if not match:
        return 0
    valor = int(match.group(1))
    unidade = match.group(2).upper()
    if unidade == "TB":
        return valor * 1024
    return valor


def gerar_html(arquivo_csv: str, arquivo_html: str) -> None:
    """Ler o arquivo CSV e gerar o HTML com ordenação interativa.

    Args:
        arquivo_csv: Caminho para o arquivo CSV de entrada.
        arquivo_html: Caminho para o arquivo HTML de saída.
    """
    log_mensagem("Iniciando geração do arquivo HTML.")
    with open(arquivo_csv, 'r', encoding='utf-8') as csv_file:
        reader = csv.DictReader(csv_file)
        linhas = list(reader)

    with open(arquivo_html, 'w', encoding='utf-8') as html_file:
        html_file.write("""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Tabela de Preços - HDs</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        table { width: 100%; border-collapse: collapse; margin-top: 15px; }
        th, td { padding: 10px; text-align: left; border: 1px solid #ddd; }
        tr:nth-child(even) { background-color: #f2f2f2; }
        th {
            background-color: #4CAF50;
            color: white;
            cursor: pointer;
            user-select: none;
        }
        th:hover { background-color: #45a049; }
        .ordem-indicator { font-size: 0.8em; margin-left: 5px; }
        .controls {
            margin: 15px 0;
            padding: 10px;
            background: #f9f9f9;
            border: 1px solid #ddd;
            border-radius: 4px;
        }
        .controls label {
            margin-right: 20px;
            cursor: pointer;
        }
        .controls input { margin-right: 5px; }
        a { color: #1a73e8; text-decoration: none; }
        a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <h1>Tabela de Preços - HDs</h1>
    <p>Selecione o critério de ordenação:</p>
    <div class="controls">
        <label><input type="radio" name="sort" value="0" onchange="sortTable(0)"> Preço</label>
        <label><input type="radio" name="sort" value="1" checked onchange="sortTable(1)"> Preço por GB</label>
        <label><input type="radio" name="sort" value="2" onchange="sortTable(2)"> Capacidade</label>
        <label><input type="radio" name="sort" value="3" onchange="sortTable(3)"> Loja</label>
    </div>
    <table id="dados">
        <thead>
            <tr>
                <th data-col="0">Preço <span class="ordem-indicator"></span></th>
                <th data-col="1">Preço por GB <span class="ordem-indicator"></span></th>
                <th data-col="2">Capacidade <span class="ordem-indicator"></span></th>
                <th data-col="3">Loja <span class="ordem-indicator"></span></th>
                <th data-col="4">Título <span class="ordem-indicator"></span></th>
            </tr>
        </thead>
        <tbody>
""")

        for linha in linhas:
            nome_loja = extrair_nome_loja(linha['url'])

            # Extrair valores numéricos para ordenação
            preco_valor = extrair_valor_preco(linha['preco'])
            preco_gb_valor = linha.get('preco_por_gb_valor', '')
            if not preco_gb_valor:
                preco_gb_valor = extrair_valor_preco(linha['preco_por_gb'])
            capacidade_valor = extrair_valor_capacidade(linha['capacidade'])

            html_file.write(f"""            <tr>
                <td data-sort-value="{preco_valor}">{linha['preco']}</td>
                <td data-sort-value="{preco_gb_valor}">{linha['preco_por_gb']}</td>
                <td data-sort-value="{capacidade_valor}">{linha['capacidade']}</td>
                <td data-sort-value="{nome_loja.lower()}">{nome_loja}</td>
                <td><a href="{linha['url']}">{linha['titulo']}</a></td>
            </tr>
""")

        html_file.write("""        </tbody>
    </table>
    <footer style="margin-top: 20px; padding: 15px; background: #f9f9f9; border: 1px solid #ddd; border-radius: 4px; font-size: 0.85em; color: #555;">
        <p><strong>Aviso:</strong> Os dados exibidos nesta página são de caráter informativo, coletados de fontes publicamente acessíveis para fins de comparação de preços. As informações pertencem às respectivas lojas. Preços e disponibilidade podem sofrer alterações sem aviso prévio.</p>
    </footer>
    <script>
        let currentColumn = 1;
        let currentOrder = 'asc';

        function sortTable(columnIndex) {
            let table = document.getElementById("dados");
            let tbody = table.tBodies[0];
            let rows = Array.from(tbody.rows);

            // Alternar ordem se clicar na mesma coluna
            if (columnIndex === currentColumn) {
                currentOrder = currentOrder === 'asc' ? 'desc' : 'asc';
            } else {
                currentColumn = columnIndex;
                currentOrder = 'asc';
                document.querySelector(`input[name="sort"][value="${columnIndex}"]`).checked = true;
            }

            rows.sort((a, b) => {
                let sortA = a.cells[columnIndex].getAttribute('data-sort-value');
                let sortB = b.cells[columnIndex].getAttribute('data-sort-value');

                // Tentar converter para número (colunas 0, 1, 2)
                let numA = parseFloat(sortA);
                let numB = parseFloat(sortB);

                if (!isNaN(numA) && !isNaN(numB)) {
                    return currentOrder === 'asc' ? numA - numB : numB - numA;
                }

                // Fallback para string (colunas 3, 4)
                if (sortA < sortB) return currentOrder === 'asc' ? -1 : 1;
                if (sortA > sortB) return currentOrder === 'asc' ? 1 : -1;
                return 0;
            });

            rows.forEach(row => tbody.appendChild(row));

            // Atualizar indicador visual nos cabeçalhos
            document.querySelectorAll('th .ordem-indicator').forEach(el => el.textContent = '');
            const header = document.querySelector(`th[data-col="${columnIndex}"] .ordem-indicator`);
            if (header) {
                header.textContent = currentOrder === 'asc' ? '▲' : '▼';
            }
        }

        // Ordena a tabela na inicialização por "Preço por GB" (ascendente)
        window.onload = function() {
            sortTable(1);
        };
    </script>
</body>
</html>
""")

    log_mensagem("Arquivo HTML gerado com sucesso.")


# Gerar o HTML e exibir no log
gerar_html('dados.csv', 'pagina.html')