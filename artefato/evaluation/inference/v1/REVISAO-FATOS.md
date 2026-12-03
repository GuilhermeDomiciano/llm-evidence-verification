# Revisão dos fatos sintéticos (Fase 5, D-139)

Para cada fato: a **premissa** é o trecho da fonte; as três frases devem ser, nesta ordem, **sustentada** pela premissa, **contradita** por ela e **sem base** nela (mesmo assunto, mas a premissa não diz). Aprovar = trocar `author_approved` para `true` no `facts.json` do domínio; corrigir = editar a frase ali. Nenhum limiar é escolhido antes de todos aprovados.

## siconfi

### S01
> - **Fonte:** API de dados abertos do SICONFI, Tesouro Nacional.

- sustentada: Os dados vêm da API de dados abertos do SICONFI, do Tesouro Nacional.
- contradita: Os dados vêm do portal da transparência da prefeitura de Palmas.
- sem base: A API do SICONFI é atualizada diariamente pelo Tesouro Nacional.

### S02
> - **Relatório:** RREO, Anexo 02 (Demonstrativo da Execução das Despesas por Função/Subfunção), bimestre 6 (fechamento do exercício).

- sustentada: O relatório usado é o RREO, no anexo da execução das despesas por função e subfunção.
- contradita: O relatório usado é o Relatório de Gestão Fiscal, e não o RREO.
- sem base: O RREO é publicado pela prefeitura no seu site oficial.

### S03
> - **Relatório:** RREO, Anexo 02 (Demonstrativo da Execução das Despesas por Função/Subfunção), bimestre 6 (fechamento do exercício).

- sustentada: Os valores são do bimestre de fechamento do exercício.
- contradita: Os valores são do primeiro bimestre do exercício.
- sem base: Os valores do fechamento costumam ser maiores que os do meio do ano.

### S04
> - **Ente:** município de Palmas/TO, código IBGE 1721000.

- sustentada: O ente analisado é o município de Palmas, no Tocantins.
- contradita: O ente analisado é o governo do estado do Tocantins.
- sem base: Palmas é a capital mais nova do Brasil.

### S05
> - **Data da coleta:** 2026-11-27. A prefeitura pode retificar relatórios; este retrato vale para essa data.

- sustentada: A prefeitura pode retificar os relatórios depois da coleta.
- contradita: Os relatórios coletados não podem mais ser retificados pela prefeitura.
- sem base: A prefeitura retificou o relatório da função Habitação depois da coleta.

### S06
> - **Data da coleta:** 2026-11-27. A prefeitura pode retificar relatórios; este retrato vale para essa data.

- sustentada: O retrato dos dados vale para a data da coleta.
- contradita: Os dados refletem os valores atualizados em tempo real.
- sem base: A coleta foi feita num fim de semana.

### S07
> - **Recorte:** bloco "Total das Despesas Exceto Intra-Orçamentárias", nível de função.

- sustentada: O recorte exclui as despesas intraorçamentárias.
- contradita: O recorte inclui as despesas intraorçamentárias.
- sem base: As despesas intraorçamentárias de Palmas são pequenas.

### S08
> - **Recorte:** bloco "Total das Despesas Exceto Intra-Orçamentárias", nível de função.

- sustentada: Os valores estão no nível de função.
- contradita: Os valores estão no nível de programa de governo.
- sem base: O nível de função é o mais usado pelos tribunais de contas.

### S09
> - **Colunas:** dotação inicial, dotação atualizada, despesas empenhadas até o bimestre e despesas liquidadas até o bimestre.

- sustentada: Entre as colunas estão a dotação inicial e a dotação atualizada.
- contradita: O corpus não traz a dotação inicial.
- sem base: A dotação atualizada inclui os créditos suplementares.

### S10
> - **Colunas:** dotação inicial, dotação atualizada, despesas empenhadas até o bimestre e despesas liquidadas até o bimestre.

- sustentada: As despesas liquidadas são as acumuladas até o bimestre.
- contradita: As despesas liquidadas são apenas as do último mês do bimestre.
- sem base: A liquidação acontece depois do empenho.

### S11
> A API não marca a hierarquia: todas as linhas têm o mesmo código de conta, e cada função vem seguida das suas subfunções. Uma linha é tratada como função quando o seu valor é igual, ao centavo e nas quatro colunas ao mesmo tempo, à soma das linhas que a seguem. As colunas omitem linhas zeradas, então as linhas são alinhadas como sequência antes da soma. Ao final, a soma das funções precisa ser igual ao total (I) em cada coluna. Um exercício que não fecha assim é recusado, nunca gravado pela metade.

- sustentada: A API não marca a hierarquia entre função e subfunção.
- contradita: A API indica explicitamente quais linhas são funções e quais são subfunções.
- sem base: A separação entre função e subfunção foi revisada por um contador.

### S12
> Os exercícios 2015 e 2016 foram recusados por essa regra: o bloco não começa pelo total (I) no formato dos anos seguintes.

- sustentada: Alguns exercícios anteriores foram recusados pela regra de separação.
- contradita: Todos os exercícios disponíveis na API foram aceitos.
- sem base: Os exercícios recusados tinham erros de digitação da prefeitura.

### S13
> reporting_gap_rule Valores do RREO podem ser retificados pela prefeitura; o corpus vale para a data de coleta e não sustenta afirmação sobre exercício fora de 2017-2025.

- sustentada: O corpus não sustenta afirmações sobre exercícios fora do período coletado.
- contradita: O corpus sustenta afirmações sobre qualquer exercício.
- sem base: O período coletado é o único disponível na API.

### S14
> provenance API de dados abertos do SICONFI (Tesouro Nacional), coletada em 2026-11-27 pelo comando collect-siconfi.

- sustentada: A coleta foi feita por um comando do próprio projeto.
- contradita: A coleta foi feita à mão, copiando valores do site.
- sem base: O comando de coleta roda automaticamente toda semana.

## internacoes-v2

### I01
> - **Sistema:** SIH/SUS — Sistema de Informações Hospitalares do SUS.

- sustentada: Os dados vêm do Sistema de Informações Hospitalares do SUS.
- contradita: Os dados vêm do Sistema de Informações sobre Nascidos Vivos.
- sem base: O SIH/SUS cobre também internações da rede privada não conveniada.

### I02
> - **Grupo:** RD (AIH Reduzida) — contém o diagnóstico principal (`DIAG_PRINC`), município de residência e de internação, idade e datas.

- sustentada: O grupo de arquivos usado é o da AIH Reduzida.
- contradita: O grupo de arquivos usado é o de procedimentos ambulatoriais.
- sem base: A AIH Reduzida omite o custo das internações.

### I03
> - **Provedor:** DATASUS (Departamento de Informática do SUS), Ministério da Saúde.

- sustentada: O provedor dos dados é o DATASUS, do Ministério da Saúde.
- contradita: O provedor dos dados é o IBGE.
- sem base: O DATASUS atualiza os arquivos todo mês.

### I04
> - **Acesso:** FTP público — `ftp://ftp.datasus.gov.br/dissemin/publicos/SIHSUS/200801_/Dados/`

- sustentada: O acesso aos dados é por FTP público.
- contradita: O acesso aos dados exige cadastro e senha.
- sem base: O FTP do DATASUS fica fora do ar com frequência.

### I05
> - **Base legal:** dados públicos sob a Lei nº 12.527/2011 (Acesso à Informação).

- sustentada: Os dados são públicos, sob a Lei de Acesso à Informação.
- contradita: Os dados são sigilosos e exigem autorização especial para uso.
- sem base: A pesquisa foi aprovada por um comitê de ética.

### I06
> **Decisão de localidade (residência × internação):** adotou-se **residência** (ver `decisoes.md > D-003`). Mede a saúde obstétrica da população de Palmas e é coerente com o argumento demográfico da Introdução (crescimento de 46,48% da população). Por internação (`MUNIC_MOV`) o total seria 109.129 (+38,7%), pois Palmas é polo de referência e recebe gestantes do interior — esse contraste é usado como achado secundário na Discussão.

- sustentada: A localidade considerada é o município de residência da paciente.
- contradita: A localidade considerada é o município onde ocorreu a internação.
- sem base: A maioria das internações de residentes ocorre em Palmas.

### I07
> **Decisão de competência (processamento × internação):** adotou-se **processamento** (mês do arquivo), padrão da tabulação do TABNET, o que permite a checagem de reprodutibilidade contra o número público.

- sustentada: O ano segue a competência de processamento.
- contradita: O ano segue a data em que a internação ocorreu.
- sem base: A competência de processamento atrasa os registros em alguns meses.

### I08
> | Diagnóstico | Capítulo XV da CID-10 (O00–O99) | `DIAG_PRINC` inicia em "O" |

- sustentada: São consideradas as internações com diagnóstico principal no capítulo de gravidez, parto e puerpério da CID.
- contradita: São consideradas as internações de qualquer diagnóstico.
- sem base: As internações por parto cesáreo são a maior parte do recorte.

### I09
> 2. **Descompressão.** Cada `.dbc` é convertido em `.dbf` com a biblioteca `pyreaddbc` (`dbc2dbf`).

- sustentada: Os arquivos são descomprimidos com a biblioteca pyreaddbc.
- contradita: Os arquivos são lidos diretamente, sem descompressão.
- sem base: A biblioteca pyreaddbc é mantida pelo próprio DATASUS.

### I10
> 5. **Agregação.** Calcula-se a faixa etária a partir de `IDADE`/`COD_IDADE` e contam-se as internações por (ano, mês, faixa etária). Saída em `dados/internacoes_mensal_faixa.csv` e `dados/internacoes_anual.csv`.

- sustentada: As internações são contadas por ano, mês e faixa etária.
- contradita: As internações são contadas por hospital de atendimento.
- sem base: As faixas etárias seguem o padrão do IBGE.

### I11
> `COD_IDADE` indica a unidade de `IDADE`: 4=anos, 3=meses, 2=dias, 0/1=horas/minutos. Converte-se tudo para anos antes de classificar nas faixas: <10, 10–14, 15–19, 20–24, 25–29, 30–34, 35–39, 40–49, 50+.

- sustentada: A idade é convertida para anos antes da classificação nas faixas.
- contradita: A idade é usada como vem no arquivo, sem conversão de unidade.
- sem base: Há internações com idade registrada em horas por erro de digitação.

### I12
> > **Nota importante sobre reprodutibilidade:** a tabulação manual no TABNET não era reproduzível pela equipe — o total variava conforme escolhas implícitas (internação × residência, competência de processamento × internação) e reprocessamentos do DATASUS. A migração para os microdados RD com parâmetros fixados e versionados em código resolveu isso: qualquer pessoa que rode o script obtém o mesmo resultado. Tentou-se inicialmente a biblioteca PySUS, abandonada por devolver, de forma inconsistente, o grupo SP (sem diagnóstico) em vez do RD (ver `decisoes.md > D-002`).

- sustentada: A tabulação manual no TABNET não era reproduzível pela equipe.
- contradita: A tabulação manual no TABNET era plenamente reproduzível.
- sem base: O TABNET foi descontinuado pelo DATASUS.

### I13
> Diferença de 0,4% é compatível com reprocessamentos retroativos do DATASUS, confirmando a validade da extração.

- sustentada: A diferença em relação ao TABNET é compatível com reprocessamentos retroativos do DATASUS.
- contradita: A diferença em relação ao TABNET indica um erro na extração.
- sem base: Os reprocessamentos do DATASUS são anunciados com antecedência.

### I14
> reporting_gap_rule Setembro de 2018 a setembro de 2019 não sustenta afirmações epidemiológicas de tendência, aumento, queda, mínimo, máximo ou causalidade.

- sustentada: Há um período do corpus que não sustenta afirmações de tendência ou de causalidade.
- contradita: Todo o período do corpus sustenta afirmações de tendência e de causalidade.
- sem base: A lacuna de registro foi causada por uma greve de servidores.

### I15
> provenance Artigo anterior do autor; o TCC reutiliza somente corpus agregado, não resultados analíticos.

- sustentada: O TCC reutiliza só o corpus agregado do artigo anterior, e não os resultados analíticos.
- contradita: O TCC reutiliza os resultados analíticos do artigo anterior.
- sem base: O artigo anterior foi publicado em periódico científico.

### I16
> 1. **Download.** Para cada mês de 2008–2025, baixa-se o arquivo `RD{UF}{AA}{MM}.dbc` do FTP do DATASUS (via `ftplib`), com até 4 tentativas por arquivo. Os `.dbc` brutos são preservados em `dados/sih_dbc/` (fonte primária auditável; re-execuções usam o cache).

- sustentada: Os arquivos brutos baixados são preservados como fonte primária auditável.
- contradita: Os arquivos brutos são apagados depois da extração.
- sem base: Os arquivos brutos ocupam pouco espaço em disco.

### I17
> NOTA: com 12/12 meses, diferença residual de total é por LOCALIDADE

- sustentada: Com todos os meses presentes, a diferença residual de total se deve à localidade e a reprocessamentos.
- contradita: A diferença residual de total se deve a meses faltando na extração.
- sem base: A diferença residual vai desaparecer na próxima atualização.
