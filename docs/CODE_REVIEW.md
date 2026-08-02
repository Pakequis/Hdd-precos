# CODE REVIEW - Pipeline de Extração de Preços de HDs

## RESUMO GERAL

| Arquivo | Linhas | Complexidade | Saúde |
|---------|--------|-------------|-------|
| `main.py` | 137 | Média | Boa |
| `pichau-scrap.py` | 244 | Alta | Regular |
| `kabum-scrap.py` | 227 | Alta | Regular |
| `terabyte-scrap.py` | 217 | Alta | Regular |
| `gera-csv-final.py` | 42 | Baixa | Boa |
| `valida-csv.py` | 79 | Média | Boa |
| `gera-html.py` | 129 | Média | Regular |

---

## PROBLEMAS CRÍTICOS (Devem ser corrigidos)

### 1. Duplicação massiva de código entre scrapers
**Arquivos:** `kabum-scrap.py`, `pichau-scrap.py`, `terabyte-scrap.py`
**Severidade:** ALTA

As funções `formatar_preco()`, `extrair_capacidade()`, `calcular_preco_por_gb()`, e `log_mensagem()` são **copiadas e coladas** nos 3 scraper com **exatamente o mesmo código**. Isso viola o princípio DRY (Don't Repeat Yourself) e causa:
- Manutenção 3x mais trabalhosa
- Risco de correções serem aplicadas apenas em um arquivo
- Dificuldade de evolução

**Sugestão:** Extrair para um módulo compartilhado `src/utils.py`.

### 2. Versão hardcoded do Chrome na Pichau (obsoleto em dias)
**Arquivo:** `pichau-scrap.py` (linha 138)
```python
driver = uc.Chrome(headless=False, use_subprocess=True, version_main=150)
```
**Severidade:** ALTA

A versão `150` do Chrome foi hardcoded. O Chrome atualiza automaticamente e em ~2 semanas essa versão estará desatualizada, quebrando o scraper da Pichau. A documentação já alerta sobre isso na linha 42 do `PROJECT_DOCUMENTATION.md`.

**Sugestão:** Usar `version_main=None` (deixa o undetected_chromedriver detectar automaticamente) ou detectar dinamicamente.

### 3. Cálculo incorreto de capacidade: 1TB = 1000GB em vez de 1024GB
**Arquivos:** Todos os scrapers (função `calcular_preco_por_gb`)
```python
capacidade_gb = int(re.search(r"\d+", capacidade).group(0)) * 1000  # 1TB = 1000GB
```
**Severidade:** MÉDIA

O padrão da indústria para HDs é 1TB = 1024GB (binário), não 1000GB (decimal). Isso causa imprecisão de ~2.4% no preço por GB.

**Sugestão:** Usar `* 1024` para conversão correta.

### 4. Saída formatada como string dificulta ordenação
**Arquivos:** Todos os scrapers e `gera-html.py`
**Severidade:** MÉDIA

O preço por GB é salvo como `"R$ 0,12"` (string formatada) em vez de `0.12` (número). Isso impede ordenação numérica correta no HTML sem um parsing complexo.

**Sugestão:** Salvar o valor numérico bruto em uma coluna adicional (ex: `preco_por_gb_valor`) e manter a string formatada para exibição.

---

## PROBLEMAS DE MANUTENIBILIDADE

### 5. Nomes de arquivos CSV mágicos e inconsistentes
**Severidade:** MÉDIA

```python
# pichau-scrap.py → "1.csv"
# kabum-scrap.py → "2.csv"
# terabyte-scrap.py → "3.csv"
# gera-csv-final.py → espera arquivos com nome numérico + .csv
```

Não há uma convenção clara. Se a ordem de execução mudar no `main.py`, os números podem não corresponder às lojas. O `gera-csv-final.py` usa a lógica `nome_arquivo.split('.')[0].isdigit()` que é frágil.

**Sugestão:** Usar nomes descritivos como `pichau.csv`, `kabum.csv`, `terabyte.csv`.

### 6. Watchdog implementado manualmente com threads
**Arquivos:** `kabum-scrap.py` (linhas 138-148), `terabyte-scrap.py` (linhas 90-101)
**Severidade:** MÉDIA

O watchdog com `threading.Timer` + `threading.Event` é uma solução caseira para timeout. O Selenium já oferece `driver.set_page_load_timeout()` e `WebDriverWait` que são suficientes na maioria dos casos.

**Sugestão:** Remover o watchdog e confiar nos timeouts nativos do Selenium, simplificando o código.

### 7. Tratamento genérico de exceções com `except: pass`
**Severidade:** MÉDIA

Diversos blocos `except:` sem especificar a exceção, como em:
```python
except:
    pass  # ou log_mensagem genérico
```

Isso esconde erros inesperados (por exemplo, `AttributeError`, `TypeError`) que poderiam indicar problemas reais.

**Sugestão:** Especificar a exceção esperada (`except NoSuchElementException:`) ou, no mínimo, logar o erro.

### 8. Lógica de filtro de produtos inconsistente
**Severidade:** MÉDIA

- **Kabum:** Filtra apenas produtos começando com "HD" (linha 69)
- **Pichau:** Filtra apenas produtos começando com "HD" (linha 69)
- **Terabyte:** Filtra excluindo produtos com "SSD" ou "EXTERNO" (linha 153)

Se uma loja nomear produtos como "HDD" ou "Hard Disk", o scraper da Kabum/Pichau pode ignorar.

**Sugestão:** Usar uma expressão regular mais flexível ou centralizar a lógica de filtro.

---

## MELHORIAS SUGERIDAS

### 9. Criar módulo compartilhado `src/utils.py`
**Severidade:** MELHORIA

Extrair para um módulo comum:
- `formatar_preco()` - formato brasileiro padronizado
- `extrair_capacidade()` - regex para TB/GB
- `calcular_preco_por_gb()` - cálculo numérico
- `log_mensagem()` - logging padronizado
- Constantes (user-agent, timeouts)

### 10. `main.py`: Melhorar resumo final
**Severidade:** MELHORIA

O resumo final (linhas 115-134) verifica a existência de `pagina.html` e `dados.csv`, mas esses arquivos podem ser de execuções anteriores. Melhor usar variáveis booleanas que indicam se cada etapa foi bem-sucedida.

### 11. `valida-csv.py`: Validação superficial
**Severidade:** MELHORIA

A validação atual apenas verifica **formato** (regex), mas não **consistência** dos dados:
- Preço por GB calculado confere com preço / capacidade?
- Capacidade está coerente com o título?
- Há URLs duplicadas?

### 12. `gera-html.py`: Checkboxes para ordenação são anti-intuitivos
**Severidade:** MELHORIA

O uso de checkboxes para ordenação é incomum. O comportamento "apenas um checkbox pode estar marcado" é melhor implementado com `radio buttons` ou um `<select>`.

### 13. Falta de tipagem (type hints)
**Severidade:** MELHORIA

Nenhuma função usa type hints (`def formatar_preco(preco: str) -> str:`). Isso dificulta o entendimento e o autocomplete em IDEs.

### 14. `execution.log` sem rotação
**Severidade:** MELHORIA

O `execution.log` é sobrescrito a cada execução. Se houver múltiplas execuções, o log é perdido. Sugestão: usar logging com rotação (`logging.handlers.RotatingFileHandler`) ou adicionar timestamp ao nome.

### 15. Configurações espalhadas
**Severidade:** MELHORIA

Timeouts (20s, 30s, 60s), URLs, limites de páginas, User-Agent estão hardcoded em cada script. Sugestão: centralizar em um arquivo de configuração ou dicionário.

---

## MÉTRICAS DO CÓDIGO

| Métrica | Valor |
|---------|-------|
| Total de linhas | ~1.075 |
| Arquivos analisados | 7 |
| Funções duplicadas (`formatar_preco`, `extrair_capacidade`, etc.) | 3 funções × 3 scrapers = 9 definições idênticas |
| `except:` sem especificar exceção | ~15 ocorrências |
| Números mágicos (timeouts, limites) | ~25 valores hardcoded |
| Strings mágicas | ~12 literais soltos no código |

---

## PONTOS POSITIVOS

1. **Pipeline bem estruturada** - `main.py` organiza a execução em etapas claras
2. **Watchdog de timeout** - Boa ideia (embora implementação seja complexa)
3. **Tratamento de retry** - Todas as extrações têm 2 tentativas com intervalo
4. **Logging detalhado** - Mensagens claras durante toda a execução
5. **Tratamento de produtos fora de estoque** - Terabyte scraper verifica disponibilidade
6. **Documentação** - `PROJECT_DOCUMENTATION.md` explica desafios e soluções

---

## RECOMENDAÇÕES PRIORITÁRIAS

### Imediatas (1-2 dias)
1. Extrair funções comuns para `src/utils.py` (elimina duplicação)
2. Remover `version_main=150` hardcoded na Pichau (usa detecção automática)
3. Usar nomes descritivos para CSVs (`pichau.csv`, `kabum.csv`, `terabyte.csv`)

### Curtíssimo prazo (1 semana)
4. Centralizar configurações (timeouts, URLs, User-Agent) em um dicionário/config
5. Substituir `except: pass` por exceções específicas com logging
6. Adicionar type hints nas funções

### Médio prazo (2-4 semanas)
7. Adicionar validação de consistência no `valida-csv.py`
8. Melhorar UI do HTML (radio buttons em vez de checkboxes)
9. Salvar valor numérico bruto do preço por GB para ordenação precisa