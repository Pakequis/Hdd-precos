# HD Preços - Encontre o Melhor Custo por GB

## Visão Geral

Pipeline automatizada que extrai preços de HDs internos de 3 lojas brasileiras (Pichau, Kabum e Terabyte), calcula o custo por GB de cada produto e gera uma comparação interativa para identificar qual HD oferece o melhor custo-benefício.

## Objetivo do Projeto

O objetivo principal deste projeto é auxiliar o consumidor a identificar qual HD interno possui o melhor custo por GB no mercado brasileiro. Para isso, a pipeline coleta preços de HDs nas principais lojas online, calcula automaticamente o preço por gigabyte de cada produto e apresenta os resultados em um dashboard interativo, ordenado pelo custo-benefício de cada modelo.

## Funcionalidades

- Extração automatizada com Selenium e `undetected_chromedriver`
- Cálculo automático do custo por GB de cada HD
- Consolidação dos CSVs individuais em um único arquivo
- Validação de dados (formato e consistência)
- Dashboard HTML interativo com ordenação por custo-benefício, preço, capacidade e loja
- Tratamento de falhas com retry e logging detalhado
- Detecção automática da versão do Chrome

## Estrutura do Projeto

| Arquivo | Descrição |
|---------|-----------|
| `main.py` | Orquestrador que executa a pipeline completa |
| `pichau-scrap.py` | Scraper da Pichau (`undetected_chromedriver`) |
| `kabum-scrap.py` | Scraper do Kabum (Selenium) |
| `terabyte-scrap.py` | Scraper do Terabyte (Selenium) |
| `gera-csv-final.py` | Concatena CSVs das lojas em `dados.csv` |
| `valida-csv.py` | Valida os dados e gera `inconsistencias.csv` |
| `gera-html.py` | Gera dashboard HTML interativo |
| `src/utils.py` | Funções utilitárias compartilhadas |
| `docs/CODE_REVIEW.md` | Análise de código e recomendações |

## Como Foi Desenvolvido

A aplicação foi inicialmente desenvolvida manualmente para extrair preços de HDs das lojas Pichau, Kabum e Terabyte. Posteriormente, o projeto foi revisado, corrigido e finalizado com o auxílio do **Cline**, uma ferramenta de codificação assistida por IA integrada ao VS Code, utilizando os seguintes modelos gratuitos:

- Deepseek v4 Flash
- Cline-free GLM 5.2
- Laguna-s 2.1 Free
- Step 3.7 Flash

O Cline foi utilizado para revisão de código, correção de bugs, refatoração (como a extração de funções comuns para `src/utils.py`), melhoria da robustez dos scrapers e finalização da documentação do projeto.

## Como Executar

### Requisitos

- Python 3.8+
- Google Chrome instalado

### Instalação

```bash
pip install -r requirements.txt
```

### Execução

```bash
python main.py
```

### O que a pipeline faz

1. **Extração** - coleta produtos das 3 lojas (com retry de 2 tentativas por loja)
2. **Consolidação** - concatena os CSVs individuais em `dados.csv`
3. **Validação** - verifica formato dos campos e consistência dos dados
4. **Geração HTML** - cria `pagina.html` com tabela interativa e ordenável por custo-benefício (preço por GB)

### Saídas geradas

| Arquivo | Descrição |
|---------|-----------|
| `dados.csv` | Dados consolidados de todas as lojas |
| `pagina.html` | Dashboard interativo com ordenação |
| `inconsistencias.csv` | Registros com problemas detectados na validação |
| `execution.log` | Log detalhado de toda a execução |

## Detalhes Técnicos dos Scrapers

### Pichau

- **Desafio**: Proteção rígida do Cloudflare que bloqueia conexões do Selenium padrão.
- **Solução**: Uso de `undetected_chromedriver` (`uc.Chrome`), rodando com subprocesso no modo não-headless, com detecção automática da versão do Chrome instalado.
- **Extração**: Baseada em classes estáveis como `MuiCardContent-root` para os cards de produtos e `.mui-12athy2-price_vista` para preços à vista.
- **Paginação**: Automática até 20 páginas.

### Kabum

- **Extração**: Usa o Selenium tradicional configurado no modo incógnito e com User-Agent customizado.
- **Layout**: Utiliza Tailwind CSS e localiza elementos pelos seletores `span.text-sm.text-left.text-gray-800` para títulos e spans consecutivos para o preço.
- **Paginação**: Automática até 10 páginas.

### Terabyte

- **Extração**: Usa o Selenium padrão. Localiza produtos com a classe `product-item__box`.
- **Preço**: Captura o preço à vista dentro de spans sob a classe `product-item__new-price`.
- **Filtros**: Verifica disponibilidade em estoque e exclui SSDs e HDs externos.

## Aviso sobre a Vida Útil dos Scrapers

**ATENÇÃO**: Este projeto depende da estrutura HTML atual dos sites da Pichau, Kabum e Terabyte. As lojas atualizam seus layouts, classes CSS, seletores e proteções anti-bot com frequência, o que pode fazer com que os scrapers parem de funcionar a qualquer momento sem aviso prévio.

Se a extração falhar ou retornar poucos produtos, verifique:

- Se os sites-alvo mudaram sua estrutura (inspecione manualmente as páginas)
- Se o Chrome foi atualizado para uma versão incompatível com o `undetected_chromedriver`
- Se há proteções adicionais (CAPTCHA, Cloudflare, bloqueio por IP)

A manutenção periódica dos seletores e estratégias de extração pode ser necessária para manter o projeto funcionando.

## Considerações sobre o Uso

Este projeto foi pensado para ser uma ferramenta de consulta e comparação de preços, respeitando as lojas e os dados que coleta. Algumas considerações importantes:

- **Apenas dados públicos**: O projeto acessa somente páginas de produtos que qualquer pessoa pode ver sem fazer login, sem quebrar nenhuma proteção ou acessar áreas restritas.
- **Respeito aos servidores**: Para não sobrecarregar os sites das lojas, o projeto usa intervalos aleatórios entre as requisições, simulando uma navegação mais natural.
- **Sem dados pessoais**: São coletados apenas informações comerciais (preços e especificações de produtos), nunca dados de usuários ou clientes.
- **Uso informativo**: Os dados são apresentados para fins de comparação de custo-benefício e pertencem às respectivas lojas.
- **Diretrizes das lojas**: O acesso foi verificado conforme as regras publicadas nos `robots.txt` de cada site e ajustado quando necessário.

Se você for usar ou modificar este projeto, mantenha essas práticas para continuar respeitando as lojas e os usuários.

## Diagnóstico e Solução de Problemas

| Problema | Solução |
|----------|---------|
| Chrome abre e fecha instantaneamente na Pichau | Verifique se a versão do Chrome instalada é compatível; o pipeline tenta detectar automaticamente |
| Timeouts nas extrações | O pipeline possui mecanismo de retry (2 tentativas por loja) com intervalo |
| Loja sem dados extraídos | A pipeline continua com os dados das demais lojas e registra a falha no log |

## Licença

Este projeto está licenciado sob a licença MIT - veja o arquivo [LICENSE](LICENSE) para mais detalhes.

## Autor

[Rodrigo Feliciano](https://www.github.com/pakequis)