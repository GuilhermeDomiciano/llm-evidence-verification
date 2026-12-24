# Documentação da Coleta de Dados — para Materiais e Métodos

Artigo: *Modelagem Temporal das Internações por Gravidez, Parto e Puerpério em Palmas/TO: Análise por Faixa Etária (2008–2025)*

Documento gerado em 2026-06-03. Registra **o que foi feito, como e por quê** na obtenção dos dados, de forma reproduzível. Serve de base para redigir a seção de Métodos (subseções de Fonte de Dados, Procedimentos e Ferramentas).

---

## 1. Resumo executivo (1 parágrafo para o artigo)

> Os dados foram obtidos dos microdados do Sistema de Informações Hospitalares do SUS (SIH/SUS), grupo AIH Reduzida (RD), disponibilizados publicamente pelo DATASUS via FTP. Foram processados todos os arquivos mensais do estado do Tocantins de janeiro de 2008 a dezembro de 2025 (216 arquivos). De cada arquivo, selecionaram-se as internações classificadas no Capítulo XV da CID-10 (O00–O99, gravidez/parto/puerpério) cujas pacientes eram **residentes em Palmas/TO** (código IBGE 172100, campo `MUNIC_RES`). Os registros foram agregados por ano, mês (competência de processamento) e faixa etária, resultando em **78.403 internações** — número compatível com a tabulação pública do TABNET (78.702; diferença de −0,4%, atribuível a reprocessamentos do DATASUS). Todo o processo foi automatizado em Python e é integralmente reproduzível.

## 2. Fonte de dados

- **Sistema:** SIH/SUS — Sistema de Informações Hospitalares do SUS.
- **Grupo:** RD (AIH Reduzida) — contém o diagnóstico principal (`DIAG_PRINC`), município de residência e de internação, idade e datas.
- **Provedor:** DATASUS (Departamento de Informática do SUS), Ministério da Saúde.
- **Acesso:** FTP público — `ftp://ftp.datasus.gov.br/dissemin/publicos/SIHSUS/200801_/Dados/`
- **Arquivos:** `RD{UF}{AA}{MM}.dbc` (ex.: `RDTO0801.dbc` = TO, jan/2008). Formato `.dbc` (DBF comprimido com algoritmo PKWare/blast, padrão DATASUS).
- **Base legal:** dados públicos sob a Lei nº 12.527/2011 (Acesso à Informação).

## 3. Recortes aplicados

| Dimensão | Critério | Campo SIH-RD |
|---|---|---|
| Diagnóstico | Capítulo XV da CID-10 (O00–O99) | `DIAG_PRINC` inicia em "O" |
| Localidade | Município de **residência** = Palmas (172100) | `MUNIC_RES` |
| Período | jan/2008 a dez/2025 | competência de processamento |
| Estratificação | faixa etária | `IDADE` + `COD_IDADE` |

**Decisão de localidade (residência × internação):** adotou-se **residência** (ver `decisoes.md > D-003`). Mede a saúde obstétrica da população de Palmas e é coerente com o argumento demográfico da Introdução (crescimento de 46,48% da população). Por internação (`MUNIC_MOV`) o total seria 109.129 (+38,7%), pois Palmas é polo de referência e recebe gestantes do interior — esse contraste é usado como achado secundário na Discussão.

**Decisão de competência (processamento × internação):** adotou-se **processamento** (mês do arquivo), padrão da tabulação do TABNET, o que permite a checagem de reprodutibilidade contra o número público.

## 4. Pipeline de extração (procedimento reproduzível)

Implementado em `extrair_dados_sih.py`. Cinco etapas:

1. **Download.** Para cada mês de 2008–2025, baixa-se o arquivo `RD{UF}{AA}{MM}.dbc` do FTP do DATASUS (via `ftplib`), com até 4 tentativas por arquivo. Os `.dbc` brutos são preservados em `dados/sih_dbc/` (fonte primária auditável; re-execuções usam o cache).
2. **Descompressão.** Cada `.dbc` é convertido em `.dbf` com a biblioteca `pyreaddbc` (`dbc2dbf`).
3. **Leitura.** O `.dbf` é lido em `DataFrame` com `dbfread` (codificação latin-1).
4. **Filtragem.** Selecionam-se as linhas com `DIAG_PRINC` iniciando em "O" (Cap. XV) e `MUNIC_RES` = 172100 (Palmas).
5. **Agregação.** Calcula-se a faixa etária a partir de `IDADE`/`COD_IDADE` e contam-se as internações por (ano, mês, faixa etária). Saída em `dados/internacoes_mensal_faixa.csv` e `dados/internacoes_anual.csv`.

Cada execução registra log detalhado em `dados/extracao.log` (download, nº de linhas, contagens por Cap. XV e por Palmas, distribuição de faixas, erros com traceback).

### Conversão de idade (etapa 5, detalhe)
`COD_IDADE` indica a unidade de `IDADE`: 4=anos, 3=meses, 2=dias, 0/1=horas/minutos. Converte-se tudo para anos antes de classificar nas faixas: <10, 10–14, 15–19, 20–24, 25–29, 30–34, 35–39, 40–49, 50+.

## 5. Ferramentas computacionais

| Ferramenta | Uso | Versão |
|---|---|---|
| Python | linguagem | 3.12 |
| ftplib (stdlib) | download do FTP do DATASUS | — |
| pyreaddbc | descompressão .dbc → .dbf | 2.0.4 |
| dbfread | leitura de .dbf | — |
| pandas | manipulação e agregação | — |
| (próxima etapa) Statsmodels / Prophet / Matplotlib | modelagem e visualização | — |

> **Nota importante sobre reprodutibilidade:** a tabulação manual no TABNET não era reproduzível pela equipe — o total variava conforme escolhas implícitas (internação × residência, competência de processamento × internação) e reprocessamentos do DATASUS. A migração para os microdados RD com parâmetros fixados e versionados em código resolveu isso: qualquer pessoa que rode o script obtém o mesmo resultado. Tentou-se inicialmente a biblioteca PySUS, abandonada por devolver, de forma inconsistente, o grupo SP (sem diagnóstico) em vez do RD (ver `decisoes.md > D-002`).

## 6. Validação (checagem de sanidade)

Comparação do total anual extraído (residência) com a tabulação pública do TABNET:

| | Extraído (residência) | TABNET público |
|---|---|---|
| Total 2008–2025 | 78.403 | 78.702 |
| Diferença | — | −0,4% |
| Cobertura | 216/216 meses (12/ano) | — |

Diferença de 0,4% é compatível com reprocessamentos retroativos do DATASUS, confirmando a validade da extração.

## 7. Figuras sugeridas para o artigo ("como pegamos os dados")

Para a seção de Métodos, sugere-se **um fluxograma do pipeline de extração** (Figura — Fluxo de obtenção e processamento dos dados). Diagrama em Mermaid (renderizável em PNG):

```mermaid
flowchart TD
    A["FTP DATASUS<br/>SIHSUS/200801_/Dados/"] -->|"RD-TO 2008–2025<br/>(216 arquivos .dbc)"| B["Download via ftplib<br/>cache local em sih_dbc/"]
    B --> C["Descompressão .dbc → .dbf<br/>(pyreaddbc)"]
    C --> D["Leitura em DataFrame<br/>(dbfread, latin-1)"]
    D --> E{"Filtros"}
    E -->|"DIAG_PRINC inicia em 'O'<br/>(Cap. XV CID-10)"| F["Internações obstétricas"]
    F -->|"MUNIC_RES = 172100<br/>(residentes de Palmas)"| G["Internações de Palmas"]
    G --> H["Faixa etária<br/>(IDADE/COD_IDADE)"]
    H --> I["Agregação por<br/>ano × mês × faixa"]
    I --> J["internacoes_mensal_faixa.csv<br/>78.403 internações"]
    J --> K["Análise temporal<br/>(descritiva + Prophet/SARIMA)"]
```

Sugestões adicionais de figuras/tabelas para Resultados (a gerar na etapa de análise):
- **Tabela:** distribuição por faixa etária (% do total).
- **Figura:** série histórica mensal 2008–2025 com tendência e o efeito da pandemia.
- **Figura:** decomposição sazonal (componentes tendência + sazonalidade).
- **Figura:** projeção 2026–2030 com intervalos de confiança.

> Captura de tela do TABNET **não é recomendada** como figura, pois o método final não usa o TABNET (usa os microdados). O fluxograma acima representa fielmente o que foi feito.

## 8. Arquivos do projeto (rastreabilidade)

| Arquivo | Conteúdo |
|---|---|
| `extrair_dados_sih.py` | script de extração (versionável) |
| `dados/sih_dbc/RD*.dbc` | microdados brutos (216 arquivos) |
| `dados/internacoes_mensal_faixa.csv` | base analítica (ano, mês, faixa, internações) |
| `dados/internacoes_anual.csv` | totais anuais |
| `dados/internacoes_anual_tabnet_original.csv` | número original do TABNET (checagem) |
| `dados/extracao.log` | log detalhado da extração |
| `dados/resumo_extracao.txt` | resumo + checagem de sanidade |
| `decisoes.md` | decisões metodológicas (D-001 a D-003) |
