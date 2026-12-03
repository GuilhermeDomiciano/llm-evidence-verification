# Metodologia de coleta — despesa por função de Palmas/TO (SICONFI)

- **Fonte:** API de dados abertos do SICONFI, Tesouro Nacional.
- **Relatório:** RREO, Anexo 02 (Demonstrativo da Execução das Despesas por Função/Subfunção), bimestre 6 (fechamento do exercício).
- **Ente:** município de Palmas/TO, código IBGE 1721000.
- **Exercícios:** 2017–2025.
- **Data da coleta:** 2026-11-27. A prefeitura pode retificar relatórios; este retrato vale para essa data.
- **Recorte:** bloco "Total das Despesas Exceto Intra-Orçamentárias", nível de função.
- **Colunas:** dotação inicial, dotação atualizada, despesas empenhadas até o bimestre e despesas liquidadas até o bimestre.

## Como função e subfunção foram separadas

A API não marca a hierarquia: todas as linhas têm o mesmo código de conta, e cada função vem seguida das suas subfunções. Uma linha é tratada como função quando o seu valor é igual, ao centavo e nas quatro colunas ao mesmo tempo, à soma das linhas que a seguem. As colunas omitem linhas zeradas, então as linhas são alinhadas como sequência antes da soma. Ao final, a soma das funções precisa ser igual ao total (I) em cada coluna. Um exercício que não fecha assim é recusado, nunca gravado pela metade.

Os exercícios 2015 e 2016 foram recusados por essa regra: o bloco não começa pelo total (I) no formato dos anos seguintes.

## URLs consultadas

- https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo?an_exercicio=2017&nr_periodo=6&co_tipo_demonstrativo=RREO&no_anexo=RREO-Anexo%2002&id_ente=1721000
- https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo?an_exercicio=2018&nr_periodo=6&co_tipo_demonstrativo=RREO&no_anexo=RREO-Anexo%2002&id_ente=1721000
- https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo?an_exercicio=2019&nr_periodo=6&co_tipo_demonstrativo=RREO&no_anexo=RREO-Anexo%2002&id_ente=1721000
- https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo?an_exercicio=2020&nr_periodo=6&co_tipo_demonstrativo=RREO&no_anexo=RREO-Anexo%2002&id_ente=1721000
- https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo?an_exercicio=2021&nr_periodo=6&co_tipo_demonstrativo=RREO&no_anexo=RREO-Anexo%2002&id_ente=1721000
- https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo?an_exercicio=2022&nr_periodo=6&co_tipo_demonstrativo=RREO&no_anexo=RREO-Anexo%2002&id_ente=1721000
- https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo?an_exercicio=2023&nr_periodo=6&co_tipo_demonstrativo=RREO&no_anexo=RREO-Anexo%2002&id_ente=1721000
- https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo?an_exercicio=2024&nr_periodo=6&co_tipo_demonstrativo=RREO&no_anexo=RREO-Anexo%2002&id_ente=1721000
- https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo?an_exercicio=2025&nr_periodo=6&co_tipo_demonstrativo=RREO&no_anexo=RREO-Anexo%2002&id_ente=1721000
