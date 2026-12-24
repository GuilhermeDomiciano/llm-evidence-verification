# Busca bibliográfica documentada para a lacuna da seção 2.8 (item A12)

Responde ao item A12 de `relatorios/plano-pontos-fracos.md`: a lacuna da seção 2.8 estava apoiada só "na literatura revisada", sem busca registrada. Este arquivo fixa o protocolo antes da execução, registra cada busca com números e classifica os trabalhos incluídos. É uma busca curta e documentada, não uma revisão sistemática completa.

## 1. Protocolo (escrito antes da execução, 2 dez. 2026)

### 1.1 Pergunta

Existe, entre 2020 e 2026, trabalho que proponha e avalie uma arquitetura (ou sistema) que, sobre respostas de modelos de linguagem, (C1) decomponha a resposta em afirmações, (C2) verifique a atribuição de cada afirmação a uma fonte, (C3) opere sobre tabelas ou valores numéricos, (C4) retenha ou marque a afirmação sem lastro antes de exibi-la e (C5) seja avaliada contra geração aumentada por recuperação com citação sob as mesmas condições (mesmo modelo, mesmas perguntas, mesmas fontes)?

O trabalho que reunir C1 a C5 ocupa a lacuna. A trilha de auditoria (C6) é registrada como coluna complementar, mas não entra no critério de ocupação, porque a lacuna formulada no pedido não a exige.

### 1.2 Bases

- **Semantic Scholar**, pela API pública de busca em lote (`/graph/v1/paper/search/bulk`), que aceita operadores booleanos e busca em título e resumo.
- **OpenAlex**, pela API pública (`/works?filter=title_and_abstract.search:...`), como segunda base indexada com operadores booleanos.
- **ACL Anthology**, pela busca na web restrita ao domínio `aclanthology.org` (a Anthology não oferece API de busca; a busca do próprio site é um buscador web).

Google Scholar não foi usado: não tem API e bloqueia consulta automatizada.

### 1.3 Strings

As três strings cobrem as três peças da lacuna, cada uma cruzada com a verificação. Uma rodada piloto no Semantic Scholar (2 dez. 2026) serviu só para calibrar o tamanho: uma versão mais ampla de S1 devolveu 2.642 registros, impraticável para triagem por título; as versões abaixo foram fixadas depois disso e antes da triagem.

- **S1 (atribuição + tabela)**: `(attribution | attributed | citation | citations) + ("language model" | "language models" | LLM | LLMs) + (table | tables | tabular) + (verification | verify | verifier | "fact-checking")`
- **S2 (decomposição + retenção ou marca)**: `("claim decomposition" | "atomic claims" | "atomic facts" | subclaims | "atomic claim") + (abstain | abstention | flag | flagging | filter | reject | revise | revision | "unsupported claims") + (attribution | evidence | verification)`
- **S3 (afirmação numérica)**: `("numerical claims" | "numerical claim" | "numeric claims" | "numerical facts" | "statistical claims") + (verification | "fact-checking" | verify) + (LLM | LLMs | "language model" | "language models")`

Sintaxe do Semantic Scholar: `|` = OU, `+` = E. No OpenAlex, a mesma lógica com `OR`/`AND`. Na ACL Anthology, versão em linguagem natural de cada string (registrada na seção 2).

### 1.4 Período e idioma

2020 a 2026; inglês e português.

### 1.5 Critérios

Inclusão (todos):
- I1. Propõe método, sistema ou arquitetura (não só conjunto de dados ou levantamento) que atua sobre a saída de um modelo de linguagem ou sobre afirmações em linguagem natural.
- I2. Atende a pelo menos dois de C1 a C4.

Exclusão:
- E1. Fora do período.
- E2. Levantamento (*survey*) ou posição sem sistema.
- E3. Verificação de fatos sobre conhecimento aberto da web, sem fonte registrada que a resposta deveria seguir, e sem tabela ou número.
- E4. Tabela usada só como entrada de perguntas e respostas, sem verificar afirmação.
- E5. Duplicata ou versão anterior de trabalho já incluído.

### 1.6 Triagem e extração

Triagem em duas etapas: título; depois resumo dos que passaram pelo título. Para cada incluído, abre-se a página do trabalho (ACL Anthology, arXiv ou editora) para extrair C1 a C6. A triagem foi feita por uma única pessoa (o agente de apoio à pesquisa, sob supervisão do autor), sem segundo avaliador: limitação declarada.

### 1.7 Snowballing (Wohlin, 2014)

Um nível, para trás e para frente, a partir de três trabalhos já citados no TCC: ALCE (GAO, T. et al., 2023), RARR (GAO, L. et al., 2023) e TabVer (ALY; VLACHOS, 2024). Para trás: lista de referências do trabalho (via Semantic Scholar `/references`). Para frente: trabalhos que o citam (via Semantic Scholar `/citations`), restritos a 2020 a 2026. Como os três têm centenas de citações, a etapa para frente filtra primeiro por título com os mesmos termos das strings (tabela, numérico, decomposição, atribuição, abstenção) e só então aplica os critérios.

## 2. Registro da execução (2 dez. 2026, entre 20h e 22h, horário de Brasília)

### 2.1 Busca em bases

| Base | String | Resultados | Observação |
| --- | --- | ---: | --- |
| Semantic Scholar (API bulk, 2020 a 2026) | S1 | 48 | |
| Semantic Scholar | S2 | 49 | |
| Semantic Scholar | S3 | 44 | |
| OpenAlex (title_and_abstract.search, 2020 a 2026) | S1 | 392 | duas páginas de 200 |
| OpenAlex | S2 | 97 | |
| OpenAlex | S3 | 91 | |
| **Subtotal das bases** | | **721** | **567 registros únicos** após remover duplicatas por título normalizado |
| ACL Anthology (busca web restrita ao domínio) | S1 em linguagem natural: "attribution verification LLM tables claims citation" | 6 páginas únicas | busca web não informa total; registra-se o que foi devolvido |
| ACL Anthology | S2: "atomic claim decomposition abstain flag unsupported claims attribution verification" | 5 | |
| ACL Anthology | S3: "numerical claim verification large language model generated answers tables" | 2 novas (MATSA e TabVer repetidos) | |

Triagem dos 567 registros das bases:

- por título: 516 excluídos, 51 passaram;
- por resumo: dos 51, 17 excluídos e **34 incluídos**.

Motivos de exclusão no resumo (17): E3, verificação de fatos da web sem fonte registrada: 7 (AFEV, NuFact, *Explainable Numerical Claim Verification*, *Towards Robust Numerical Claim Verification*, *A Controlled Study of Evidence Quality*, e as visões gerais da tarefa de afirmações numéricas do CheckThat! 2025 e 2026); E2, síntese gerada por máquina ou análise sem sistema: 3 (dois relatórios automáticos do Zenodo e *The Alignment Bottleneck*); I1 não atendido, só *benchmark* ou artefato: 3 (DiligenceProv, pacote do *Source of Authority Layer*, artefato *Grounded Reasons*); E4: 1 (FD-SCoPE); descrição insuficiente: 1 (LLMin8); sem resumo: 1 (FaithGate); E5: 1 (*A Dual Layer Approach*, SSRN, sem resumo e sobreposto ao incluído *Dual-Layer Framework*). Os artigos individuais das equipes do CheckThat! já tinham sido excluídos no título pelo mesmo motivo (E3).

Na ACL Anthology, das 13 páginas únicas, 1 trabalho novo foi incluído (REZGUI; SAEED; PAPOTTI, 2021, *Automatic Verification of Data Summaries*); os demais eram levantamentos, tutoriais, conjuntos de dados ou duplicatas.

A decisão por registro está em `relatorios/busca-bibliografica-lacuna-triagem.tsv` (567 linhas: número, ano, base e string, identificador, título, decisão).

**Achado fora do protocolo.** A busca web devolveu, fora do domínio da ACL, o protocolo *Proof-Carrying Numbers* (SOLATORIO, 2025, arXiv:2509.06902). Ele não veio das bases nem do *snowballing*, mas é relevante para a lacuna e foi aberto e classificado. Fica marcado como achado incidental.

### 2.2 Snowballing de 1 nível (Semantic Scholar, `/references` e `/citations`)

| Semente | Para trás (referências) | No período | Incluídos | Para frente (citações) | No período | Após filtro de título | Incluídos novos |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ALCE (GAO, T. et al., 2023) | 57 | 41 | 2 | 1.047 | 1.018 | 123 | 12 |
| RARR (GAO, L. et al., 2023) | 117 | 51 | 3 novos (mais 1 sobreposto ao ALCE) | 434 | 431 | 33 (17 já vistos) | 2 |
| TabVer (ALY; VLACHOS, 2024) | 84 | 50 | 8 | 5 | 5 | 1 | 0 |
| **Total** | 258 | 142 | **13** | 1.486 | 1.454 | 157 | **14** |

Filtro de título da etapa para frente: expressão regular com `table|tabular|numer|number|financ|quantit|statistic|atomic|decompos|sub-claim|abstain|abstention|flag|block|govern|audit|provenance|gate|guard`. Os trabalhos que passaram no filtro e já tinham sido incluídos pela busca em bases (CiteAlign-Table, FinGround, ProvenanceGuard, RSAT, *Beyond fabrication*, *Attributable by Construction*, ARE) foram contados uma vez só. Limitação: o filtro de título pode perder trabalho relevante com título genérico.

### 2.3 Totais

| Etapa | Incluídos |
| --- | ---: |
| Bases (Semantic Scholar e OpenAlex) | 34 |
| ACL Anthology (novos) | 1 |
| *Snowballing* para trás | 13 |
| *Snowballing* para frente (novos) | 14 |
| Achado incidental | 1 |
| **Total** | **63** |

### 2.4 Ressalvas sobre a qualidade do corpus

1. **Muitos registros de 2026 não passaram por revisão por pares.** Dos 34 incluídos pelas bases, 9 são depósitos no Zenodo, SSRN ou Research Square, e vários outros são *preprints* do arXiv. Foram mantidos porque o objetivo é saber se alguém já propôs a integração, e não medir a força da evidência.
2. **Dois trabalhos têm datas incompatíveis com os dados que usam.** Wu, Bai e Zhou (*Journal of Advanced Computing Systems*, v. 3, n. 3, p. 65-84, publicado em 20 mar. 2023) usam os *SEC Financial Statement Data Sets* de 2023 T1 e T2; Zhang, Meng e Zhou (mesmo periódico, v. 3, n. 2, p. 60-76, publicado em 15 fev. 2023) usam 2023 T1 a T4. Os conjuntos trimestrais da SEC só são liberados depois do fim de cada trimestre, então esses dados não existiam nas datas de publicação declaradas. Um terceiro artigo do mesmo periódico (n.º 425 da triagem) também foi incluído. Os três entram no quadro com a ressalva, mas **não devem ser citados na monografia** sem conferência do periódico. É relevante porque Wu, Bai e Zhou, se fosse confiável, seria o trabalho mais próximo da comparação C5 em tabelas.
3. **Um trabalho não pôde ser aberto na editora.** EvidenceBound (GATLA; SHRIVASTAVA, 2026, IEEE, DOI 10.1109/gaiss66401.2026.11779710): a página do IEEE Xplore veio vazia e a busca web não encontrou outra cópia. A classificação usa o resumo completo do registro no OpenAlex. Não deve ser citado antes de o autor abrir o texto (portal CAPES).

## 3. Quadro de classificação

Legenda: **S** = sim; **P** = parcial; **N** = não ou não descrito; **?** = não foi possível determinar pela página aberta. C1 decompõe em afirmações; C2 verifica atribuição a uma fonte; C3 opera sobre tabela ou números; C4 retém, bloqueia ou marca a afirmação sem lastro antes da exibição; C5 avaliado contra RAG com citação nas mesmas condições; C6 trilha de auditoria. Fonte da classificação: **A** = página do trabalho aberta (arXiv, ACL Anthology, editora); **R** = resumo devolvido pela API (Semantic Scholar ou OpenAlex).

### 3.1 Os mais próximos da lacuna (pelo menos C3 ou C5, e pelo menos três critérios S ou P)

| Trabalho | C1 | C2 | C3 | C4 | C5 | C6 | Fonte | O que falta em relação à lacuna |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FinGround (GUO; WU; YIU, 2026), arXiv:2604.23588, ACL 2026 Industry | S | S | S | P | P | N | A | Afirmação sem lastro é reescrita por LLM (ou removida no modo só-marca), não retida nem marcada por código para o leitor; compara com RAG simples sob recuperação igualada, mas o RAG de base não gera citações; sem trilha |
| EvidenceBound (GATLA; SHRIVASTAVA, 2026), IEEE GAISS | S | S | P | P | S | P | R | Mais próximo em C5: compara geração livre, citação pedida por *prompt*, RAG e geração verificada com o mesmo modelo local. Fontes são registros estruturados de segurança, não tabelas numéricas; 9 variantes de um único incidente sintético; não mede exatidão; página da editora não abriu |
| GuidelineGuard (FAR POOR, 2026), *Computation* 14(9) | S | S | N | S | P | P | A | Auditor descarta, marca ou se abstém antes da exibição, comparado a RAG de passagem única com o mesmo modelo e corpus; não opera sobre tabelas ou números; registro em tuplas arquivadas, sem trilha encadeada |
| Wu, Bai e Zhou (2023), JACS 3(3) | P | S | S | P | S | P | A | Compara sem RAG, RAG com citação e RAG verificado em tabelas da SEC com verificação por código; **datas incompatíveis com os dados (seção 2.4)**; correção antes de finalizar, sem marca ao leitor |
| Zhang, Meng e Zhou (2023), JACS 3(2) | ? | S | S | ? | S | N | A | Mesma ressalva de datas; RAG textual com citação contra RAG com verificador numérico |
| FinVerify (GUAN et al., 2026), arXiv:2611.20423 | P | S | S | S | N | N | A | Aceita, rejeita ou se abstém por validadores determinísticos e Z3; compara com resposta direta e juiz LLM, não com RAG com citação |
| VeriFin (HALL; SHOME; EIERS, 2026), arXiv:2608.10213 | P | S | S | S | N | N | A | Aceita, rejeita ou se abstém com Z3 sobre fatos XBRL; base de comparação é juiz LLM |
| Proof-Carrying Numbers (SOLATORIO, 2025), arXiv:2509.06902 | S | P | S | S | N | N | A | Marca por código na camada de apresentação, com falha fechada (número não verificado aparece como não verificado); protocolo formal, sem avaliação empírica |
| ProvenanceGuard (ALVAREZ et al., 2026), arXiv:2606.18037 | S | S | P | S | N | P | A | Bloqueia ou libera a resposta inteira; bases sem atribuição de fonte, não RAG com citação |
| VERITYGATE (GUPTA, 2026), GroundLM 2026, p. 56-71 | P | S | S | S | N | N | A | Rejeita afirmações que falham em IDs, entidades e números de evidência estruturada; compara modelos, não contra RAG |
| Nam, Jeong e Kim (2026), arXiv:2606.09500 | N | P | P | S | N | S | A | Portões determinísticos com parada em falha e trilha reexecutável na preparação de manuscritos; não decompõe a saída em afirmações; base é revisor LLM |
| Norton (2026), Zenodo 10.5281/zenodo.21511582 | S | S | S | S | N | N | A | Portão binário determinístico sobre números com pacotes sintéticos; sem comparação com RAG; artigo de trabalho sem revisão por pares |
| CLAIR-Fin (2026), FinNLP 2026 | S | S | S | P | N | P | R | Livro-razão de afirmações e cadeia de custódia entre agentes; sem comparação com RAG com citação |
| LEDGERMIND (2026), arXiv:2607.28374 | P | S | S | S | N | S | R | Livro-razão de evidências em agentes multimodais de perguntas visuais |
| CiteAlign-Table (2026), CIKM 2026 | P | S | S | P | N | N | R | Verifica fidelidade de citação a tabelas (linha, célula, aritmética); verificador, não arquitetura de exibição |
| EvidenceLens (2026), arXiv:2606.23724 | S | S | S | P | N | N | R | Protótipo de análise visual: marca para inspeção humana, não retém |

### 3.2 Demais incluídos

| Trabalho (ano, identificador) | C1 | C2 | C3 | C4 | C5 | C6 | Fonte |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CBVF, *Case-Based Verification Framework* (2026, 10.59543/jidmis.v3.1730) | S | S | N | P | N | N | R |
| *Dual-Layer Framework for LLM Hallucination Mitigation* (2026, Zenodo 23616051) | S | S | N | P | N | N | R |
| Pipeline de relatório de autoavaliação com mapeamento de evidências (2026, Zenodo 23169140) | P | S | S | P | N | P | R |
| ARE, *Atomic Fact Decomposition Helps Attributed QA* (2024, 10.1109/TKDE.2025.3608716) | S | S | N | P | N | N | R |
| CAMS, *Attributable by Construction* (2026, arXiv:2606.23989) | S | S | N | P | N | P | R |
| QA biomédico com abstenção seletiva, BioASQ (2026, Zenodo 21633968) | S | S | N | S | N | P | R |
| *Beyond fabrication: Misattributed numbers* (2026, arXiv:2610.38691) | S | S | S | N | N | N | R |
| FreeGuard, *Claim level graph reasoning* (2026, 10.1007/s10791-026-10667-z) | S | S | N | S | N | N | R |
| Cross-Provider Fact Mesh (2026, Zenodo 19061104) | S | N | S | S | N | N | R |
| HallDetect, *Decomposed Entailment* (2026, arXiv:2608.05823) | S | S | N | S | N | N | R |
| EGAA, *Evidence-Gated Agent Architecture* (2026, Zenodo 22871292) | P | N | P | S | N | N | R |
| *Lightweight Hallucination Detection for Financial Trading* (2026, 10.1051/itmconf/20269005009) | S | S | S | ? | N | N | R |
| MATSA (2024, 10.18653/v1/2024.emnlp-demo.26) | N | S | S | N | N | N | R |
| MedRAGChecker (2026, arXiv:2601.06519) | S | S | N | P | N | N | R |
| MoCA-Agent (2026, arXiv:2606.11537) | S | S | S | P | N | N | R |
| PAVE (2026, arXiv:2603.20673) | S | S | N | S | P | P | R |
| ProvenanceTrace (2026, 10.1007/978-3-032-27997-2_5) | S | S | P | S | N | N | R |
| RSAT (2026, 10.18653/v1/2026.surgellm-1.7) | N | S | S | N | N | N | R |
| *Semantic Verifier for Post-hoc Answer Validation* (2024, JACS, 10.69987/jacs.2024.40306; mesma ressalva de periódico) | S | S | N | P | N | N | R |
| ComInsight, *Verifiable Atomic Insights for Table-to-Report* (2026, arXiv:2610.03525) | S | S | S | N | N | N | R |
| RDV, *Robust Dual-Verification* (2026, 10.1109/EITCE70137.2026.11634635) | N | S | S | S | N | N | R |
| GAVEL (2026, 10.18653/v1/2026.findings-acl.1789) | S | S | S | N | N | P | R |
| *Selective Abstraction* (2026, arXiv:2602.11908) | S | N | N | S | N | N | R |
| *Automatic Verification of Data Summaries* (REZGUI; SAEED; PAPOTTI, 2021, INLG, p. 271-275) | P | S | S | P | N | N | A |
| GopherCite, *Teaching language models to support answers with verified quotes* (2022, arXiv:2203.11147) | N | S | N | S | N | N | R |
| WiCE (2023) | S | S | N | N | N | N | R (título e lista de referências) |
| *Factual Error Correction for Abstractive Summarization Models* (2020) | N | S | N | P | N | N | R (título) |
| *Correcting Diverse Factual Errors ... via Post-Editing and Language Model Infilling* (2022) | N | S | N | P | N | N | R (título) |
| *Annotating and Modeling Fine-grained Factuality in Summarization* (2021) | P | S | N | N | N | N | R (título) |
| Dater, *LLMs are Versatile Decomposers* (2023) | S | P | S | N | N | N | R (título) |
| *Exploring Decomposition for Table-based Fact Verification* (2021) | S | S | S | N | N | N | R (título) |
| PASTA (2022) | N | S | S | N | N | N | R (título) |
| LogicalFactChecker (2020) | N | S | S | N | N | N | R (título) |
| *Program Enhanced Fact Verification* (2020) | N | S | S | N | N | N | R (título) |
| *Learning to Generate Programs for Table Fact Verification* (2022) | N | S | S | N | N | N | R (título) |
| *Learn to Combine Linguistic and Symbolic Information* (2020) | N | S | S | N | N | N | R (título) |
| *Double Graph Attention Network* (2023) | N | S | S | N | N | N | R (título) |
| *Verifiable Financial Enterprise QA via Inference-Time Grounding and Traceability* (2026, LREC FNP) | ? | S | ? | P | P | P | A (só resumo) |
| TraceBack (2026, arXiv:2602.13059) | S | S | S | N | N | N | R |
| *Calibrated Answer Repair* (2026, arXiv:2611.05166) | N | P | S | P | N | N | R |
| *Claim-Gated Source-Risk Auditing* (2026, arXiv:2609.29145) | P | S | N | S | N | S | R |
| GANDR (2026, arXiv:2609.10293) | S | S | N | P | N | S | R |
| *Evaluating and Guarding Citation Faithfulness* (2026, arXiv:2607.20527) | N | S | N | S | N | N | R |
| FinVeriQA (2026, arXiv:2611.25071) | N | S | S | ? | N | N | A |
| CEAG, *Detecting Citation Veneer* (2026, 10.7759/cureus.107729) | N | S | S | P | N | P | R |
| QASemConsistency (2026, 10.1162/tacl.a.598) | S | S | N | N | N | N | R |
| *Mitigating Hallucinations in Finance-Based Multi-Agent LLM Systems* (2026, 10.3390/electronics15194456) | P | S | S | P | N | N | R |

Os trabalhos de verificação de fatos sobre tabelas vindos do TabVer (2020 a 2023) foram classificados pelo título e pelo conhecimento da tarefa (TabFact/FEVEROUS): verificam afirmações escritas por pessoas contra uma tabela dada, sem modelo gerador, sem política de exibição e sem comparação com RAG. Não foram abertos um a um porque nenhum deles pode ocupar a lacuna (C4 e C5 são N pela natureza da tarefa).

## 4. Conclusão

**Nenhum dos 63 trabalhos reúne C1 a C5.** Nesse sentido estrito, a lacuna se sustenta. Mas o achado obriga a reescrevê-la, porque a formulação atual da seção 2.8 diz que as peças existem "em separado", e isso deixou de ser verdade para os pares e trios de peças:

1. **Decomposição + atribuição + tabelas/números já estão integradas** em pelo menos cinco trabalhos de 2026 (FinGround, FinVerify, VeriFin, VERITYGATE, Norton), quase todos no domínio financeiro. FinGround chega a C4 parcial e C5 parcial.
2. **A marca por código já tem precedente**: Proof-Carrying Numbers propõe exatamente que a camada de apresentação, e não o modelo, marque como não verificado todo número sem prova (falha fechada). Não tem avaliação empírica.
3. **Reter, marcar ou abster-se antes de exibir, comparando com RAG nas mesmas condições, já existe sobre texto** (GuidelineGuard, com corpus de diretrizes clínicas) e, com fonte estruturada, num estudo de viabilidade (EvidenceBound, um incidente sintético, um modelo).
4. **Trilha de auditoria** aparece em poucos (Nam, Jeong e Kim; GANDR; LEDGERMIND; *Claim-Gated*), nenhum deles com tabela numérica pública e comparação contra RAG com citação.

O que permanece sem ocupante é a **conjunção**: tabelas numéricas públicas como fonte registrada; política de exibição imposta por código que retém o contradito e marca o não verificado; trilha encadeada de cada decisão; e avaliação, com mais de um modelo, contra RAG com citação sob o mesmo modelo, as mesmas perguntas e as mesmas fontes, medindo o número sem fonte que chega ao leitor. A lacuna deve ser formulada como essa conjunção, e não como ausência das peças.

Consequências práticas para a monografia:

- trocar "as peças existem em separado" por "as peças já aparecem combinadas, em pares e trios";
- citar FinGround e Proof-Carrying Numbers como os precedentes mais próximos e dizer em que este trabalho difere de cada um (FinGround reescreve com LLM e compara com RAG sem citação; PCN não foi avaliado empiricamente);
- deixar explícito que a busca é curta, de 2 dez. 2026, com triagem por uma só pessoa e filtro de título no *snowballing* para frente;
- não citar Wu, Bai e Zhou (2023) nem EvidenceBound sem conferência (seção 2.4).

Limitações desta busca: uma rodada, sem segundo avaliador; Google Scholar não usado; ACL Anthology consultada por buscador web, sem contagem total; *snowballing* para frente filtrado por título; campo em movimento rápido (a maioria dos próximos é de 2026, vários sem revisão por pares).

## 5. Texto proposto para a seção 2.8

### 5.1 Parágrafo (substitui o último parágrafo da seção 2.8)

> Para verificar se essa combinação já havia sido proposta, foi feita, em 2 de dezembro de 2026, uma busca curta e documentada, com protocolo fixado antes da execução: três *strings* (atribuição com tabela, decomposição com retenção ou marca, e afirmação numérica), aplicadas ao Semantic Scholar e ao OpenAlex no período de 2020 a 2026, complementadas por busca na ACL Anthology e por *snowballing* de um nível, para trás e para frente, a partir de ALCE (GAO, T. et al., 2023), RARR (GAO, L. et al., 2023) e TabVer (ALY; VLACHOS, 2024). Dos 567 registros únicos das bases e das 1.712 referências e citações percorridas no *snowballing*, 63 trabalhos atenderam aos critérios de inclusão (Quadro X). Nenhum reúne as cinco propriedades que este trabalho combina. As peças, porém, já aparecem associadas. FinGround decompõe respostas sobre relatórios financeiros em afirmações, verifica cada uma contra texto e células de tabela, inclusive refazendo cálculos, e reescreve as sem lastro; a reescrita é feita por modelo de linguagem, e a comparação com RAG iguala a recuperação, mas o RAG de base não gera citações (GUO; WU; YIU, 2026). FinVerify e VeriFin aceitam, rejeitam ou se abstêm sobre afirmações numéricas por validadores determinísticos, comparados a um juiz baseado em modelo de linguagem (GUAN et al., 2026; HALL; SHOME; EIERS, 2026). O protocolo *Proof-Carrying Numbers* coloca a verificação na camada de apresentação, de modo que todo número sem prova aparece como não verificado, mas não traz avaliação empírica (SOLATORIO, 2025). GuidelineGuard retém ou marca, antes da exibição, a afirmação que um auditor não confirma, e é comparado a RAG de passagem única com o mesmo modelo e o mesmo corpus, mas opera sobre texto de diretrizes clínicas, e não sobre tabelas (FAR POOR, 2026). A lacuna que este trabalho ocupa é, portanto, a conjunção, e não as peças: tabelas numéricas públicas como fonte registrada, política de exibição imposta por código que retém o contradito e marca o não verificado, trilha encadeada de cada decisão e avaliação contra a recuperação com citação sob o mesmo modelo, as mesmas perguntas e as mesmas fontes. A busca foi feita por uma só pessoa, numa única rodada, e cobre um campo em que a maior parte dos trabalhos mais próximos é de 2026; a conclusão vale para esse recorte.

Observação sobre os números do parágrafo: 1.712 = 258 referências + 1.454 citações no período (a etapa para frente percorreu 1.486 citações, das quais 1.454 de 2020 a 2026). Se o autor preferir não somar etapas de natureza diferente, trocar por "e das referências e citações dos três trabalhos-semente".

### 5.2 Quadro curto (Quadro X)

**Quadro X** - Trabalhos mais próximos da combinação proposta, encontrados na busca de 2 dez. 2026

| Trabalho | Decompõe em afirmações | Verifica atribuição | Opera sobre tabela ou número | Retém ou marca antes de exibir | Comparado a RAG com citação nas mesmas condições |
| --- | --- | --- | --- | --- | --- |
| FinGround (GUO; WU; YIU, 2026) | Sim | Sim | Sim | Parcial (reescrita por modelo) | Parcial (RAG sem citação, recuperação igualada) |
| FinVerify (GUAN et al., 2026) | Parcial | Sim | Sim | Sim (aceita, rejeita ou se abstém) | Não |
| VeriFin (HALL; SHOME; EIERS, 2026) | Parcial | Sim | Sim | Sim (aceita, rejeita ou se abstém) | Não |
| *Proof-Carrying Numbers* (SOLATORIO, 2025) | Sim | Parcial | Sim | Sim (marca na apresentação) | Não (sem avaliação empírica) |
| GuidelineGuard (FAR POOR, 2026) | Sim | Sim | Não | Sim (descarta, marca ou se abstém) | Parcial (RAG de passagem única) |
| Este trabalho | Sim | Sim | Sim | Sim (retém o contradito, marca o não verificado) | Sim |

Fonte: elaborado pelo autor (2026), a partir das páginas dos trabalhos acessadas em 2 dez. 2026.

### 5.3 Referências novas (ABNT), todas acessadas em 2 dez. 2026

Abertas na página do trabalho e citadas no parágrafo ou no quadro:

FAR POOR, F. GuidelineGuard: an agentic retrieval-augmented generation framework with sentence-level citation auditing for guideline-grounded question answering. **Computation**, v. 14, n. 9, art. 210, 2026. DOI: 10.3390/computation14090210. Disponível em: https://www.mdpi.com/2079-3197/14/9/210. Acesso em: 2 dez. 2026. [A VERIFICAR: forma de entrada do sobrenome; a página lista a autora como "Farida Far Poor".]

GUAN, M. et al. FinVerify: a verification framework for financial agents. 2026. Preprint (arXiv:2611.20423). Trabalho aceito no NeurIPS 2026 Workshop "Who Verifies the Agents?". Disponível em: https://arxiv.org/abs/2611.20423. Acesso em: 2 dez. 2026.

GUO, D.; WU, J.; YIU, S. M. FinGround: detecting and grounding financial hallucinations via atomic claim verification. 2026. Preprint (arXiv:2604.23588). Trabalho aceito no ACL 2026 Industry Track. Disponível em: https://arxiv.org/abs/2604.23588. Acesso em: 2 dez. 2026.

HALL, B.; SHOME, S.; EIERS, W. VeriFin: a neurosymbolic framework for verifying LLM-generated financial claims. 2026. Preprint (arXiv:2608.10213). Disponível em: https://arxiv.org/abs/2608.10213. Acesso em: 2 dez. 2026.

SOLATORIO, A. V. Proof-Carrying Numbers (PCN): a protocol for trustworthy numeric answers from LLMs via claim verification. 2025. Preprint (arXiv:2509.06902). Disponível em: https://arxiv.org/abs/2509.06902. Acesso em: 2 dez. 2026.

Abertas e úteis se o autor quiser ampliar o quadro (não usadas no parágrafo):

ALVAREZ, A. et al. ProvenanceGuard: source-aware factuality verification for MCP-based LLM agents. 2026. Preprint (arXiv:2606.18037). Disponível em: https://arxiv.org/abs/2606.18037. Acesso em: 2 dez. 2026.

GUPTA, S. VERITYGATE: a four-gate schema-level faithfulness framework and paired benchmark for grounded LLM narrations over structured evidence. In: WORKSHOP ON GROUNDING LANGUAGE MODELS: LEARNING FAITHFULLY AND EFFICIENTLY (GROUNDLM), 1., 2026, Budapest. **Proceedings** [...]. [S. l.]: Association for Computational Linguistics, 2026. p. 56-71. DOI: 10.18653/2026.groundlm-1.5. Disponível em: https://aclanthology.org/2026.groundlm-1.5/. Acesso em: 2 dez. 2026.

NAM, Y.; JEONG, J.; KIM, N. Deterministic integrity gates for LLM-assisted clinical manuscript preparation: an auditable biomedical informatics architecture. 2026. Preprint (arXiv:2606.09500). Disponível em: https://arxiv.org/abs/2606.09500. Acesso em: 2 dez. 2026.

REZGUI, R.; SAEED, M.; PAPOTTI, P. Automatic verification of data summaries. In: INTERNATIONAL NATURAL LANGUAGE GENERATION CONFERENCE (INLG), 14., 2021. **Proceedings** [...]. [S. l.]: Association for Computational Linguistics, 2021. p. 271-275. Disponível em: https://aclanthology.org/2021.inlg-1.27/. Acesso em: 2 dez. 2026. [A VERIFICAR: local e número da edição; autores e páginas vieram do OpenAlex.]

Não citar sem conferência:

- GATLA, V.; SHRIVASTAVA, P. Evidence-bound SOC copilots: provenance-constrained incident triage and missing-evidence escalation. IEEE, 2026. p. 1-6. DOI: 10.1109/gaiss66401.2026.11779710. [A VERIFICAR: página do IEEE Xplore não abriu; dados do registro OpenAlex.]
- WU, Q.; BAI, J.; ZHOU, X. Evidence-grounded financial RAG: reducing numerical hallucination in LLM-generated corporate risk memos. **Journal of Advanced Computing Systems**, v. 3, n. 3, p. 65-84, 2023. DOI: 10.69987/JACS.2023.30306. [NÃO CITAR: data de publicação incompatível com os dados usados; ver seção 2.4.]
- WOHLIN, C. Guidelines for snowballing in systematic literature studies and a replication in software engineering. In: INTERNATIONAL CONFERENCE ON EVALUATION AND ASSESSMENT IN SOFTWARE ENGINEERING (EASE), 18., 2014, London. **Proceedings** [...]. New York: ACM, 2014. p. 1-10. DOI: 10.1145/2601248.2601268. [A VERIFICAR: ACM DL devolveu 403; dados do OpenAlex. Abrir antes de citar o método de *snowballing* na monografia.]
