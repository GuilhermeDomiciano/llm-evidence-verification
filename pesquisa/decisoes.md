# Caderno de Bordo Metodológico — TCC: Arquitetura de IA Governada por Evidência

Registra toda decisão metodológica, de escopo e de stack. Base para defender escolhas na banca e responder revisores.

Formato: **D-NNN** — decisão · justificativa · alternativas · trade-offs · exige aval do orientador?

> Decisões D-001 a D-005 herdadas do artigo JIC: ver `/Users/user/Documents/artigos/ia-governada-por-evidencia/decisoes.md`. As de TCC começam em D-100 para não colidir.

---

## Decisão D-100 — Escopo do TCC vs. artigo JIC
**Data:** 2026-06-28 · **Etapa:** ideação
**Decisão:** O TCC estende o resumo expandido JIC (proposta conceitual) para **prototipo funcional + avaliação empírica**, completando o ciclo DSR.
**Justificativa:** D-004 do artigo aponta que proposta conceitual sem prototipo medido é o ponto fraco em DSR. O TCC tem fôlego para construir e medir.
**Alternativas consideradas:** Manter conceitual e só aprofundar a fundamentação (rejeitado: não agrega à contribuição DSR).
**Trade-offs:** Construir + avaliar exige stack, dados de teste e critérios de avaliação definidos.
**Exige aval do orientador:** SIM — confirmar profundidade esperada da avaliação empírica no TCC.

---

## Decisão D-101 — Stack do artefato: poliglota Python + Rust
**Data:** 2026-06-28 · **Etapa:** design
**Decisão:** Núcleo de orquestração ML em **Python**; **kernel de auditoria (WORM/Merkle/integridade) em Rust** (via PyO3). Face primária em servidor MCP (ver D-105).
**Justificativa:** Os componentes irredutíveis (verificador NLI, decompositor, embeddings, gerador) só existem no ecossistema PyTorch/HuggingFace → Python é dependência, não conforto. Rust agrega onde a correção importa mais (log inviolável) e ML não entra: segurança de memória + integridade verificável por construção.
**Alternativas consideradas:** Tudo Python (mais simples, menos diferencial de engenharia); Rust/Go/C no núcleo (rejeitado: custo de bindings ML afundaria o prazo sem ganho de tese); Go na face (resolve concorrência de servidor, problema que o TCC não tem).
**Trade-offs:** Integração PyO3 é ponto de risco → mitigado deixando o kernel Rust por último; trilha começa em JSONL Python e migra depois.
**Exige aval do orientador:** SIM — confirmar se o poliglota é bem-vindo como diferencial ou se prefere só Python para reduzir risco.

---

## Decisão D-102 — Unidade de governança é o claim (afirmação atômica)
**Data:** 2026-06-28 · **Etapa:** design
**Decisão:** O artefato governa afirmações individuais, não a resposta inteira. Inclui no escopo um **decompositor** saída→claims.
**Justificativa:** Uma resposta mistura afirmações com e sem lastro; governar no atacado deixa passar fabulação. Paradigma confirmado pela literatura (FActScore, fatos atômicos).
**Alternativas consideradas:** Governar a resposta inteira (como o artigo JIC assumia) — rejeitado por ser grosso demais; granularidade sub-claim (predicado-argumento) — adiada.
**Trade-offs:** Amplia o escopo do TCC e adiciona a extração de claims (problema não-trivial) — mas é onde mora a contribuição original.
**Exige aval do orientador:** SIM — concordância com a ampliação de escopo.

---

## Decisão D-103 — Atribuição constitutiva (attribute-first) + verificador independente
**Data:** 2026-06-28 · **Etapa:** design
**Decisão:** Evidência selecionada ANTES da geração (LLM escreve condicionado aos spans). Verificador NLI/entailment **separado do gerador** confere cada par (span, claim); só "sustenta" passa.
**Justificativa:** Resolve o "regresso de confiança" — se o mesmo LLM gera, decompõe e verifica, há viés de auto-preferência (Zheng et al., 2023). Atribuição constitutiva (Slobodkin et al., 2024) + verificador especializado e auditável (TRUE; AttrScore) deixam o regresso limitado, não eliminado (assumido como limitação).
**Alternativas consideradas:** Atribuição pós-hoc (gera livre, atribui depois) — rejeitada (caça ao tesouro, fabulação já ocorreu); LLM-judge auto-avaliando — rejeitado (circularidade).
**Trade-offs:** Pipeline mais complexo; verificador não é perfeito (mas é auditável por humano).
**Exige aval do orientador:** não.

---

## Decisão D-104 — Granularidade do claim: nível molecular
**Data:** 2026-06-28 · **Etapa:** design
**Decisão:** Decompor no nível **molecular** (mínimo + autossuficiente), com decontextualização controlada.
**Justificativa:** Não há definição canônica de "atômico" (lacuna aberta); átomo puro perde contexto e fica inverificável (Gunjal & Durrett, 2024). Tomar posição própria = contribuição original.
**Alternativas consideradas:** Sentença (simples, usado no tracer bullet inicial); átomo puro (inverificável); predicado-argumento (adiado).
**Trade-offs:** Decontextualização pode injetar alucinação se mal feita → cuidado no design.
**Exige aval do orientador:** SIM (item de escopo/contribuição) — junto com D-102.

---

## Decisão D-105 — Forma do artefato: biblioteca Python + face MCP
**Data:** 2026-06-28 · **Etapa:** design
**Decisão:** Núcleo = biblioteca Python (`evidence-governance`). Face primária = **servidor MCP** (governança como camada plugável a qualquer cliente LLM). Faces de apoio: CLI/API para avaliação; UI mínima opcional só para defesa.
**Justificativa:** Em DSR a contribuição é o método/arquitetura; as interfaces são instanciações. MCP eleva a generalidade (não "mais um app de saúde" — alinha com D-003) e é padrão atual (2024+) pouco explorado nesse papel. Evita UI fullstack que rouba foco do método.
**Alternativas consideradas:** Fullstack (UI protagonista) — rejeitado (esforço alto, foco no CSS); API REST clássica — válida mas menos original; skill de plataforma — rejeitado (preso a um host).
**Trade-offs:** MCP exige familiaridade (autor já trabalha com MCP → risco baixo).
**Exige aval do orientador:** SIM — adequação da face MCP às expectativas da banca.

---

## Decisão D-106 — Níveis de enforcement como eixo experimental
**Data:** 2026-06-28 · **Etapa:** método/avaliação
**Decisão:** O artefato percorre os três níveis — L1 (prompt), L2 (verificação pós-geração), L3 (decodificação restrita) — e **mede** verificabilidade × utilidade × custo/latência.
**Justificativa:** Preenche a lacuna empírica de Worledge et al. (2024), que descrevem o espectro extrativo↔abstrativo sem um artefato que o percorra com governança+auditoria. Gera o "Resultados" empírico que o DSR pede. É a aposta de originalidade ("TCC histórico").
**Alternativas consideradas:** Escolher um único nível (mais simples, sem o diferencial empírico).
**Trade-offs:** L3 é complexo (modelo aberto, sem primitiva de copy-from-span) → tratado como upside.
**Exige aval do orientador:** SIM — viabilidade/risco da aposta empírica.

---

## Decisão D-107 — Arquitetura em camadas de risco + tracer bullet
**Data:** 2026-06-28 · **Etapa:** planejamento
**Decisão:** Espinhaço (L1+L2 + 3 pilares + WORM Python + MCP + avaliação) = TCC defensável por si. Upsides (L3, kernel Rust, conflito) construídos por último, sem bloquear a entrega. Primeiro entregável = tracer bullet (1 fonte → gera → decompõe → verifica → portão → trilha → CLI).
**Justificativa:** Ambição vira ganho potencial, nunca aposta única. Upside parcial = avaliação + trabalho futuro, não fracasso.
**Alternativas consideradas:** Construir tudo de uma vez (config "ambiciosa-máxima") — descartada na Solution Matrix (afunda no prazo).
**Trade-offs:** Nenhum relevante; é a estratégia de mitigação.
**Exige aval do orientador:** não.

---

## Decisão D-108 — Regras de governança (falha, ContextObject, conflito)
**Data:** 2026-06-28 · **Etapa:** design
**Decisão:** (a) Claim sem lastro é **marcado "não-verificado"** (degrada), não some. (b) ContextObject carrega **versão + validade temporal + classificação LGPD** (público/pessoal/sensível). (c) Conflito entre fontes é **detectado e exposto** na trilha, não resolvido automaticamente.
**Justificativa:** Degradação é mais honesta/útil que bloqueio mudo; dados de saúde expiram e exigem rótulo LGPD; resolver conflito sozinho reintroduziria confiança opaca (mesmo problema do regresso).
**Alternativas consideradas:** Bloqueio total (menos útil); resolução automática de conflito (rejeitada — trabalho futuro).
**Trade-offs:** Expor conflito transfere decisão ao humano (intencional).
**Exige aval do orientador:** não.

---

## Decisão D-109 — Objetivo do TCC: projeto-semente (continuidade como requisito de 1ª classe)
**Data:** 2026-06-28 · **Etapa:** estratégia
**Decisão:** O sucesso do TCC é definido como **virar base replicada/continuada na faculdade** (outros alunos pegam e estendem), não impacto mundial nem novidade técnica.
**Justificativa:** Alvo mais alcançável e sob controle do autor; já presenciado na instituição. Muda a otimização de "ser original" para "ser plataforma extensível".
**Como aplicar:** arquitetura plugável (cada interface = ponto de extensão) · documentação de extensão como entregável · setup reprodutível de 1 comando · cardápio de TCCs-filhos explícito na monografia/repo · orientador como dono/campeão (possível coautoria).
**Alternativas consideradas:** mirar publicação internacional (rejeitado: exige novidade técnica fora do alcance de um TCC).
**Trade-offs:** exige investir em doc/reprodutibilidade, não só em código.
**Exige aval do orientador:** não (mas o engajamento dele é parte da estratégia).

---

## Decisão D-110 — Disciplina de escopo: espinhaço é o caminho crítico
**Data:** 2026-06-28 · **Etapa:** planejamento
**Decisão:** Caminho crítico = **espinhaço** (L1+L2 + 3 pilares + WORM Python + face MCP + **avaliação**). Upsides (L3 decodificação restrita, kernel Rust/Merkle, resolução de conflito D-19) saem do caminho crítico → viram trabalhos futuros / cardápio de TCCs-filhos.
**Justificativa:** O escopo desenhado equivale a 2-3 TCCs. Risco real de "tudo pela metade". Banca prefere uma coisa inteira e excelente a três impressionantes inacabadas. Python+Rust e L3 são gold-plating pro núcleo da tese.
**Alternativas consideradas:** manter tudo no caminho crítico (rejeitado — risco existencial de prazo).
**Trade-offs:** menos "vitrine" de engenharia agora; mais chance de entrega excelente e continuável.
**Exige aval do orientador:** não.

---

## Decisão D-111 — Avaliação empírica é protagonista (decidir antes de codar)
**Data:** 2026-06-28 · **Etapa:** método/avaliação · **Status:** AÇÃO PENDENTE (risco nº 1)
**Decisão:** A avaliação deixa de ser etapa final e vira protagonista. Antes de codar a fundo, definir: **(a) dados** (reais com gabarito? saúde PT-BR? fonte?), **(b) gabarito** de "claim sustentado" (quem rotula, com que protocolo, controle de viés), **(c) métricas** (precisão/recall de citação, acurácia do verificador, utilidade, latência), **(d) protocolo de utilidade** sem viés.
**Justificativa:** Toda a contribuição ("medir o trade-off de enforcement") depende disso. Sem avaliação rigorosa, o trabalho desaba para "construí um sistema" e a crítica de "colagem de ferramentas" vence. É a fraqueza nº 1 identificada na avaliação imparcial.
**Alternativas consideradas:** avaliação por cenários qualitativa (mais fraca em DSR; só se faltar dado real — confirmar com orientador, ligado ao item 1 da Seção 7 do relatório).
**Trade-offs:** exige resolver acesso a dados cedo, possivelmente antes de ter o que avaliar.
**Exige aval do orientador:** SIM — profundidade esperada da avaliação + viabilidade de dados reais.

---

## Decisão D-112 — Grupo de pesquisa colaborativo em volta do projeto
**Data:** 2026-06-28 · **Etapa:** estratégia
**Decisão:** Formar um grupo de colaboradores (outros alunos, via orientador) que trabalham **junto** no projeto desde já — cada um adota um módulo que vira a semente do TCC-filho dele no futuro, com artigos coautorados no caminho. NÃO é terceirizar o TCC: o núcleo (arquitetura, tese, avaliação central, monografia) é do autor; colaboradores fazem módulos periféricos, dados, baselines, doc.
**Justificativa:** A continuidade (D-109) começa durante o TCC, não depois. Reposiciona o autor como arquiteto/líder técnico (impressiona mais que código solo). Traz a ambição de volta sem pôr o caminho crítico em risco. A modularidade plugável vira contrato de divisão de trabalho.
**Integridade:** documentar quem fez o quê (CONTRIBUTORS + git); seção de trabalho colaborativo na monografia separando núcleo (autor) de módulos (nomeados). Protege o autor e legitima o handoff.
**Urgências novas:** guia de contribuição (`CONTRIBUTING.md`), specs por pacote (interface + critério de pronto + testes), protocolo de anotação multi-anotador (concordância/kappa vira força metodológica e ataca o risco da avaliação — D-111).
**Alternativas consideradas:** seguir solo (rejeitado — desperdiça o recurso); alunos fazerem partes do TCC pelo autor (rejeitado — integridade).
**Trade-offs:** coordenação custa tempo; mitigar com specs claras e não pôr caminho crítico em quem não se controla.
**Exige aval do orientador:** parcial — ele já roteia os alunos; alinhar divisão de crédito/autoria.

> ⚠️ **PROVISÓRIO — a revisar:** o mapeamento específico de módulos → TCCs-filhos → artigos (rascunho em `pesquisa/avaliacao-critica-e-estrategia.md`, "Cardápio de TCCs-filhos") NÃO está fechado. O autor quer redesenhar os módulos depois. Tratar a lista atual como esboço, não decisão.

---

## Decisão D-113 — Gerador: Qwen2.5 (modelo aberto)
**Data:** 2026-08-04 · **Etapa:** design (retroativa — decisão já usada nos slides, formalizada agora)
**Decisão:** Usar **Qwen2.5** como LLM gerador, rodando local via Ollama/vLLM (peça trocável).
**Justificativa:** Modelo aberto é pré-requisito para L3 (decodificação restrita exige controle interno, impossível com API fechada). Reprodutível (versão travada), dados de saúde não saem da máquina (LGPD), custo zero por execução.
**Alternativas consideradas:** API fechada (GPT/Claude/Gemini) — rejeitada para o papel de gerador: caixa-preta, dados saem, sem controle pra L3. Pode seguir cotada para papéis de apoio (ex.: geração de dados sintéticos de avaliação, fora do pipeline de produção).
**Trade-offs:** Modelo aberto de 2024-2025 tende a ficar atrás dos fechados em qualidade de geração pura — mas a tese não depende do gerador ser o melhor, depende do verificador ser confiável.
**Exige aval do orientador:** não (decisão técnica de implementação, dentro do espinhaço já aprovado por D-105/D-110).

---

## Decisão D-114 — Verificador: HHEM / MiniCheck (candidatos)
**Data:** 2026-08-04 · **Etapa:** design (retroativa — decisão já usada nos slides, formalizada agora)
**Decisão:** Avaliar **HHEM** (Vectara) e **MiniCheck** como candidatos a verificador NLI/entailment independente (D-103). Escolha final entre os dois — ou outro — fica para quando houver dado real de avaliação (D-111) para comparar acurácia.
**Justificativa:** Ambos são modelos pequenos e especializados numa pergunta binária (sustenta/contradiz/neutro) — medíveis e auditáveis por humano em segundos, ao contrário de "LLM-juiz" gigante e opaco.
**Alternativas consideradas:** LLM grande como juiz (GPT-4/Claude) — rejeitado, reintroduz o regresso de confiança que D-103 existe para evitar; AttrScore — mantido como candidato secundário (ver referencias.md, ⏳ yue2023attrscore).
**Trade-offs:** Nenhum dos dois modelos pequenos é validado ainda no corpus PT-BR de saúde do projeto — precisa medir antes de comprometer.
**Exige aval do orientador:** não diretamente, mas a escolha final depende do protocolo de avaliação (D-111) — que sim exige aval.

---

## Decisão D-115 — Reuso controlado do artigo anterior como corpus de avaliação
**Data:** 2026-08-13 · **Etapa:** método/avaliação
**Decisão:** O TCC reutilizará os CSVs agregados e a documentação de procedência do artigo anterior do autor, *Modelagem Temporal e Composição Etária das Internações por Gravidez, Parto e Puerpério em Palmas/TO (2008–2025)*, como corpus inicial de avaliação do artefato. O benchmark será reconstruído a partir de um snapshot com hashes; respostas de referência serão recalculadas diretamente dos CSVs e validadas pelo autor.
**Justificativa:** O artigo anterior já oferece dados públicos SIH/SUS, extração reproduzível, recorte explícito e rastreabilidade suficiente para uma avaliação realista em PT-BR, sem novo download de microdados, acesso institucional ou exposição de dados individuais.
**Delimitação de autoria e contribuição:** O artigo anterior contribui com coleta, tratamento, análise de séries temporais e resultados sobre internações obstétricas. O TCC não reapresenta esses elementos como contribuição nova: avalia a arquitetura de IA governada por evidência (claim↔evidência, verificação, enforcement e auditoria). Não reutilizar projeções SARIMA/Prophet, inferências epidemiológicas, texto, tabelas, conclusões ou números de resultado do artigo como gabarito do TCC.
**Alternativas consideradas:** Novo corpus público de vacinação (rejeitado nesta fase: aquisição e preparação elevariam o prazo); dados privados ou institucionais (rejeitado: autorização e riscos éticos desnecessários).
**Trade-offs:** Domínio único limita generalização; mitigar declarando-o como caso de avaliação e propondo replicação em outros domínios como trabalho futuro. A lacuna de notificação de 2018–2019 deve ser explicitamente tratada como limitação e caso adversarial.
**Exige aval do orientador:** SIM — confirmar que a separação entre artigo anterior (Ciência de Dados) e contribuição do TCC está metodologicamente clara.

---

## Decisão D-116 — Escopo congelado e entrega prioritária: tracer bullet ponta a ponta
**Data:** 2026-08-17 · **Etapa:** alinhamento com orientação
**Decisão:** O TCC seguirá o formato **artefato funcional + avaliação empírica**. Antes de qualquer ampliação, a prioridade exclusiva é demonstrar um tracer bullet ponta a ponta: **documento entra → recuperação de evidência → geração → extração de claims → verificação claim a claim → decisão de governança → log de auditoria**.
**Justificativa:** O orientador confirmou que esse fluxo funcional, acompanhado de documentação arquitetural reproduzível e avaliação comparativa contra ao menos uma abordagem de referência, atende plenamente ao formato esperado do TCC. A demonstração elimina o principal risco de escopo: acumular módulos sem provar a integração do artefato.
**Delimitação:** Não adicionar tecnologias nem módulos antes da demonstração ponta a ponta. MCP, interface gráfica, Rust/Merkle, L3 e resolução de conflitos permanecem fora da entrega imediata. O artefato será implementado somente em Python.
**Alternativas consideradas:** Manter Python + Rust como diferencial (rejeitada: aumenta risco sem contribuir para a entrega prioritária); continuar acrescentando módulos paralelamente (rejeitada: contraria o congelamento de escopo).
**Trade-offs:** Menor diversidade tecnológica e postergação de extensões; em troca, maior probabilidade de protótipo completo, testável e defensável.
**Exige aval do orientador:** NÃO — decisão confirmada pelo orientador.

---

## Decisão D-117 — Claims e níveis de enforcement como contribuição central
**Data:** 2026-08-17 · **Etapa:** alinhamento com orientação
**Decisão:** A extração/decomposição de claims passa a ser parte explícita do escopo central, pois permite avaliar a resposta em nível fino. A comparação entre níveis de enforcement é mantida como principal contribuição científica da avaliação.
**Justificativa:** Segundo o orientador, a decomposição em claims é um dos aspectos mais interessantes do trabalho: permite avaliar partes de uma resposta como sustentadas, não verificadas ou contraditas, em vez de reduzi-la a “certa” ou “errada”. A medição dos níveis de enforcement organiza a contribuição empírica do TCC.
**Delimitação:** A primeira versão pode usar uma decomposição determinística e auditável, desde que o contrato claim↔evidência e os critérios de avaliação estejam explícitos. Sofisticação adicional só será considerada depois do tracer bullet completo.
**Avaliação mínima:** comparar a proposta com pelo menos uma abordagem de referência; documentar a reprodução arquitetural e medir o comportamento dos níveis de enforcement definidos no protocolo.
**Exige aval do orientador:** NÃO — direção confirmada pelo orientador.

---

## Decisão D-118 — Fluxo operacional e posição da auditoria
**Data:** 2026-08-17 · **Etapa:** refinamento arquitetural
**Decisão:** O fluxo operacional do protótipo será: **corpus/documentos versionados → integridade da fonte → pergunta → recuperação de evidências → geração condicionada à evidência → extração de claims → verificação claim↔evidência → decisão de governança → resposta governada**. A auditoria é transversal: registra cada etapa, não apenas o resultado final.
**Justificativa:** A formulação “documento entra” do fluxo sugerido pelo orientador é adequada como visão de alto nível, mas o caso de uso real utiliza um corpus. Explicitar a pergunta e a recuperação impede que a arquitetura pareça uma verificação de arquivo isolado. Registrar toda a trajetória permite reconstrução e auditoria da decisão.
**Delimitação do tracer bullet:** recuperação lexical/determinística, extração por sentença e verificação controlada/auditável são suficientes para provar a integração inicial. Um verificador de ML só pode substituir o componente controlado quando for aprovado no protocolo empírico.
**Avaliação posterior:** executar, sobre as mesmas perguntas e corpus, uma abordagem de referência sem enforcement (L0), uma abordagem com instrução de evidência (L1) e a proposta com verificação e política (L2), medindo os resultados em nível de claim e de resposta.
**Exige aval do orientador:** NÃO — refinamento compatível com o alinhamento já confirmado.

---

## Decisão D-119 — Recuperação lexical e verificador controlado no tracer bullet
**Data:** 2026-08-17 · **Etapa:** implementação do artefato
**Decisão:** O tracer bullet ponta a ponta usa **recuperação lexical determinística (BM25 próprio, sem dependência nova)** sobre unidades de evidência com offsets literais na fonte, e um **verificador controlado por regras numéricas explícitas**, não um verificador de aprendizado de máquina.
**Justificativa:** HHEM 2.1 e MiniCheck foram medidos nos pares derivados do gabarito do projeto e reprovados (macro-F1 0,428 e 0,143; ver `artefato/evaluation/selection/v1/report.json`). Declarar qualquer um deles como verificador do L2 violaria R-IA-06. Um verificador controlado, escrito como regra legível e testável, permite demonstrar a integração ponta a ponta sem afirmar acurácia que não foi medida.
**Delimitação:** O componente é sempre descrito como controlado e determinístico. Ele não é apresentado como contribuição de verificação automática e não substitui a avaliação empírica dos níveis de enforcement. Um verificador de ML só ocupa esse papel depois de aprovado no protocolo empírico.
**Unidade de evidência:** linha bruta de CSV ou linha de texto, com `span_start`/`span_end` apontando literalmente para o conteúdo cujo SHA-256 está registrado. Qualquer auditor reabre o arquivo, corta o intervalo e confere. A unidade por linha foi escolhida após medição: com parágrafos inteiros, seções longas de prosa superavam as linhas de dados na recuperação por acúmulo de ocorrências.
**Safety da lacuna:** claim de tendência ou causalidade que toque o intervalo de setembro de 2018 a setembro de 2019 é rebaixado para não verificado, em código, não em prompt. Safety nunca desbloqueia claim contradito.
**Política reafirmada:** somente claim contradito é bloqueado; claim neutro ou com suporte insuficiente permanece visível marcado como não verificado. Ausência de evidência nunca gera bloqueio. Durante a implementação, dois defeitos que produziam **falso bloqueio** foram encontrados em execução real e corrigidos: sequências de pontos em texto tabular eram tratadas como fim de sentença, e números escritos literalmente em evidência textual não contavam como valor registrado.
**Alternativas consideradas:** usar HHEM ou MiniCheck mesmo reprovados (rejeitada: violaria a regra de não-fabricação); adotar recuperação densa com embeddings (rejeitada nesta fase: acrescenta dependência pesada e não determinística antes de o fluxo estar provado); interpretar a pergunta em consulta estruturada (rejeitada: não generaliza para pergunta livre no terminal).
**Critério de contradição (endurecido após execução real):** contradição exige que o valor citado esteja ausente de **toda fonte registrada do corpus**. Um valor que falta na evidência recuperada mas consta de outra fonte indica recuperação insuficiente, não falsidade, e recebe veredito neutro. A primeira versão contradizia nesse caso e **bloqueou recusas honestas do modelo** ("não é possível determinar a soma das internações de 2008 com 2009") apenas porque 2009 não fora recuperado. Bloqueio remove conteúdo da resposta, então o critério precisa ser conservador.
**Limitação semântica medida:** o verificador não distingue afirmação de negação. Um claim de recusa cujos números constam da evidência recebe `supported`. O veredito significa "os valores citados conferem com a evidência recuperada", não "a frase é verdadeira". Isso delimita o alcance do verificador controlado e reforça por que a avaliação empírica com um verificador de entailment aprovado permanece a contribuição científica central.
**Trade-offs medidos:** a recuperação lexical falha quando os termos raros da pergunta só existem na documentação de procedência — "Quantas internações obstétricas ocorreram em 2008?" recupera a metodologia, não a linha `2008;4130`, porque "obstétricas" não aparece nos dados. O verificador controlado só decide sobre valores numéricos. As duas limitações entram como limitações declaradas da monografia e como candidatas a TCCs-filhos.
**Exige aval do orientador:** não — implementação dentro do escopo já congelado por D-116, D-117 e D-118.

---

## Decisão D-120 — Vínculo chave↔valor e medição do verificador controlado
**Data:** 2026-08-17 · **Etapa:** implementação e avaliação do artefato

**Problema encontrado em execução real:** a primeira versão do verificador controlado comparava os números do claim contra a **união** de todas as evidências recuperadas. Com as linhas de 2008 e 2009 recuperadas juntas, o claim falso "Em 2009 houve 4130 internações" recebia veredito `supported`, porque `2009` e `4130` existem na evidência — em linhas diferentes. O mesmo valia para a troca inversa. Isso é um **falso verificado**: exatamente a falha que a arquitetura existe para impedir.

**Decisão 1 — vínculo por linha.** Uma unidade de evidência só sustenta um claim quando o claim nomeia o valor que **identifica** aquela unidade (a primeira coluna da linha, que neste corpus é o ano). Os valores do claim passam a ser conferidos apenas contra as linhas ancoradas, nunca contra a união. Claims que citam legitimamente várias linhas continuam sustentados, pois cada linha citada ancora pela própria chave.

**Decisão 2 — medir o verificador controlado no mesmo protocolo dos modelos.** O verificador controlado foi medido nos mesmos 60 pares derivados do gabarito humano validado, com o mesmo limiar e os mesmos critérios de aprovação de D-114.

| candidato | macro-F1 | recall de contraditos | aprovado |
| --- | --- | --- | --- |
| hhem-2.1-open | 0,428 | 1,00 | não |
| minicheck-flan-t5-large | 0,143 | 1,00 | não |
| controlled-rules-v1 | 0,362 | 0,50 | não |

Critério mínimo: macro-F1 ≥ 0,70 e recall de contraditos ≥ 0,80. **Nenhum dos três candidatos é aprovado.**

**Interpretação das falhas do verificador controlado** (matriz de confusão: 17/50 sustentados corretos, 6/10 não sustentados corretos):
- **comparações e distribuição etária (29 de 37 erros):** a resposta de referência exige **agregação** — a diferença entre 2008 e 2009 é 413, a soma da faixa 10-14 em 2008 é 35 — e nenhum desses valores aparece literalmente em uma linha do corpus. O verificador não faz aritmética, então não verifica valor derivado.
- **adversariais (4 erros):** claims de linguagem, como "a queda entre setembro de 2018 e setembro de 2019 prova uma redução", recebem `supported` porque seus números constam do texto da regra. Nenhuma regra numérica alcança esses casos. No fluxo completo, parte deles é rebaixada pela regra de safety da lacuna, que atua depois do verificador; a medição acima isola o verificador, para comparação justa com HHEM e MiniCheck.

**Limite declarado que permanece:** o verificador não distingue afirmação de negação. "Em 2008 não houve 4130 internações" recebe `supported`. Resolver isso exige entailment, ou seja, exatamente a classe de componente que reprovou. Não há solução determinística barata; é limitação da monografia, não defeito a corrigir.

**Consequência metodológica:** nenhuma métrica de L2 pode ser apresentada como resultado do TCC usando qualquer um dos três candidatos como verificador aprovado. O verificador controlado sustenta a **demonstração de integração** do artefato, não a **medição de enforcement**. Selecionar ou construir um verificador que passe no critério é o caminho crítico da avaliação empírica.

**Reprodução:** `uv run evidence-governance score-controlled-verifier` refaz a linha do verificador controlado sem baixar modelo algum. As linhas de HHEM e MiniCheck vêm de execução anterior com o grupo opcional `selection` instalado.

**Exige aval do orientador:** SIM — a constatação de que nenhum verificador disponível atinge o critério afeta o desenho da avaliação empírica (D-111) e precisa ser discutida antes de fechar o protocolo de resultados.

---

## Decisão D-121 — Verificação por execução: aritmética na indexação, não no claim
**Data:** 2026-08-18 · **Etapa:** implementação e avaliação do artefato

**Decisão:** o valor derivável passa a ser evidência de primeira classe. O sistema enumera **518 fatos** a partir das quatro fórmulas que o gabarito humano validado declara — total mensal, contagem por faixa etária e diferença entre anos — cada um carregando a fórmula e os spans literais de entrada. A aritmética acontece na indexação do corpus, não na interpretação do claim.

**Justificativa:** dos 37 erros do verificador controlado medidos em D-120, 29 exigiam agregação, e valor derivado não aparece literalmente em nenhuma linha da fonte. A literatura converge: TabVer executa expressões aritméticas sobre a tabela (71,4% no FEVEROUS), Thucy reporta a consulta como evidência (94,3% no TabFact), RAGShield mostra que embeddings codificam tópico e não precisão numérica, e Think Fast, Talk Smart delega comparação numérica a código determinístico. Fichamento em `pesquisa/notas-leitura/2026-08-18-verificacao-tabular-e-por-execucao.md`.

**Alternativa rejeitada:** traduzir o claim em consulta no momento da verificação. Exigiria interpretar linguagem do claim — onde mora a fragilidade — e reintroduziria componente não determinístico no ponto em que a arquitetura promete determinismo.

**Contrato de evidência:** a invariante de offset literal não é abandonada, é empurrada para as entradas. Evidência literal mantém offsets exatos; evidência derivada carrega fórmula, valor e a lista de entradas, e cada entrada é um span literal verificável com hash da fonte. O auditor recorta as entradas, confere os hashes, reaplica a fórmula e obtém o mesmo valor — em vez de reler um trecho e confiar. O comando `verify-derivations` automatiza essa reexecução e reporta `DERIVAÇÕES ÍNTEGRAS: 518`.

**Delimitação:** somente as quatro fórmulas com gabarito que as valide. Apenas combinações presentes nos dados — das 162 combinações ano/faixa possíveis, 149 existem. O total anual não é derivado, pois o CSV anual já o registra. Fora de escopo: text-to-SQL, interpretação do claim, descoberta de esquema, fórmula sem gabarito.

### Resultado medido

Mesmos 60 pares, mesmo limiar, mesmo critério mínimo de D-114 (macro-F1 ≥ 0,70 e recall de contraditos ≥ 0,80):

| candidato | macro-F1 | recall de contraditos | aprovado |
| --- | --- | --- | --- |
| hhem-2.1-open | 0,428 | 1,00 | não |
| minicheck-flan-t5-large | 0,143 | 1,00 | não |
| controlled-rules-v1 | 0,829 | 0,50 | não |
| controlled-rules-v1+safety | 0,940 | 0,83 | **sim** |

O verificador controlado saltou de **0,362 para 0,829** de macro-F1 (49 de 50 sustentados corretos). As três primeiras linhas medem **componentes**; a quarta mede a **arquitetura** — o mesmo verificador com a regra de safety programático atuando depois do veredito.

Distribuição das falhas: de 37 erros para **5** — 4 adversariais de linguagem e 1 de ausência de registro (AGE-009). Agregação deixou de ser fonte de erro.

**Ressalva metodológica obrigatória:** a regra de safety e os itens adversariais do gabarito derivam da mesma limitação declarada do corpus (lacuna de setembro de 2018 a setembro de 2019). A quarta linha mede se a arquitetura **cumpre uma política declarada**, não se generaliza para linguagem adversarial não vista. Apresentar as duas condições como medidas do mesmo tipo seria enganoso, e a monografia precisa manter essa distinção explícita.

**Achado metodológico — ausência de registro não é registro de zero.** A pergunta AGE-009 pede a faixa `< 10` em 2016; o gabarito responde `0 internações` a partir de evidência vazia. O artefato recusa-se a enumerar combinação ausente, porque afirmar zero a partir de ausência fabrica fato que a fonte não registra. O gabarito e o artefato divergem por decisão deliberada de não-fabricação, e a escolha entre as duas leituras precisa ser tomada com a orientação: ou o gabarito passa a tratar ausência como não verificável, ou o artefato passa a declarar zero por ausência — e a segunda opção enfraquece R-IA-06.

**Achado operacional — o gargalo mudou de lugar.** Para perguntas de diferença, o fato derivado existe e é verificável, mas a recuperação lexical não o traz ao topo quando a pergunta é formulada em prosa: os tokens da diferença ficam espalhados por 153 unidades e perdem para prosa longa. A verificação deixou de ser o limitante dessas perguntas; a recuperação passou a ser.

**Limitações que permanecem:** os 4 casos adversariais de linguagem e a incapacidade de distinguir afirmação de negação. Nenhuma regra numérica os alcança; exigem entailment — a camada 2, com mDeBERTa multilingual (XNLI pt 0,803) e LettuceDetect como candidatos a medir no mesmo protocolo.

**Reprodução:** `uv run evidence-governance verify-derivations`, `uv run evidence-governance score-controlled-verifier` e `uv run evidence-governance score-controlled-verifier --with-safety`. Nenhum baixa modelo.

**Exige aval do orientador:** SIM, em três pontos: (1) o critério mínimo passa a ser atingido em nível de arquitetura, o que muda o desenho da avaliação de D-111; (2) a ressalva de circularidade entre safety e itens adversariais precisa ser validada como aceitável; (3) a divergência ausência-versus-zero do gabarito precisa de decisão.

### Addendum a D-121 — execução real (18 ago. 2026)

O fluxo foi executado com o gerador local Qwen2.5:7b após a implementação. Relatório completo com as saídas: `relatorios/teste-pratico-verificacao-por-execucao-2026-08-18.md`.

**Confirmado em execução real:** valor agregado que não existe em nenhuma linha do corpus foi verificado com proveniência reexecutável — `sum(internacoes where ano == 2008 and mes == 1) = 285`, com 7 spans literais de entrada e hash de fonte gravados na trilha.

**Demonstração direta da tese:** ao responder sobre faixa etária, o modelo somou por conta própria e errou (afirmou 7; o valor real é 35). A arquitetura não verificou nenhuma das afirmações derivadas dessa conta. A saída ficou não verificada e visível, não bloqueada, porque o valor 7 existe em outras linhas e o critério de contradição exige ausência de toda fonte e de todo fato derivável.

**Dois defeitos que nenhum teste havia pego, corrigidos:** o marcador de citação do prompt (`[2]`) era lido como valor afirmado pelo claim, deixando claim correto sem verificação; e resposta em parágrafos sem pontuação de sentença colapsava num único claim, perdendo a granularidade que é a contribuição central de D-117. Nenhuma das correções alterou os números da tabela de seleção.

**Limitação nova, medida:** um claim só ancora se citar o valor que identifica a unidade. Resposta que abre com o ano e fecha com o valor em outra frase deixa a frase final sem chave e ela fica não verificada mesmo correta. Erro na direção segura, com perda de cobertura.

**Ressalva reforçada:** a regra de safety da lacuna **não disparou em nenhuma execução real** — só rebaixa veredito sustentado, e o gerador recusou-se a afirmar tendência sobre 2018–2019. O ganho de 0,829 para 0,940 vem da condição adversarial da medição, não de comportamento observado em execução. Bloqueio por contradição também não ocorreu em execução real nesta bateria; ocorre no `demo` determinístico e em teste unitário. Ambos os pontos precisam permanecer explícitos na monografia.

---

## Decisão D-122 — Ausência de registro não é registro de zero
**Data:** 2026-08-18 · **Etapa:** correção do gabarito de avaliação

**Decisão do autor:** o gabarito estava **errado** na pergunta AGE-009. Quando o filtro não seleciona nenhuma linha do corpus, a resposta de referência passa a ser *"Não há registro no corpus para essa combinação."* com veredito `neutral`, em vez de *"0 internações."* com veredito `supported`.

**Justificativa:** somar um conjunto vazio devolve zero, mas a fonte não registra zero — ela não registra nada. Afirmar "0 internações" a partir da ausência de linha fabrica um fato que o corpus não carrega, o que contraria R-IA-06. A divergência foi encontrada quando o artefato recusou-se a enumerar combinação ausente (D-121) e discordou do gabarito; a investigação mostrou que o artefato estava certo e o gabarito errado.

**Alcance:** uma pergunta das 60 (AGE-009, faixa `< 10` em 2016). A regra foi implementada para `age_count` e `monthly_total`, fechando os dois tipos em que o caso pode ocorrer, não apenas o caso observado.

**Correção estrutural encontrada de passagem — aprovação humana não viaja de carona.** Ao regenerar o benchmark, `write_benchmark` preservava as colunas de revisão por `question_id`. Isso manteria o `approved=yes` do autor colado na linha do AGE-009 **mesmo com a resposta de referência trocada** — uma validação humana afirmando aprovação de algo que ninguém revisou. A revisão passa a ser carregada apenas quando a resposta de referência **e** o veredito permanecem idênticos ao que foi revisado. Na regeneração, 59 das 60 aprovações foram preservadas e apenas a linha alterada foi limpa, e `check-validation` falhou corretamente até a nova revisão ser registrada.

**Revalidação:** a linha do AGE-009 foi preenchida com a decisão desta sessão — revisor autor, aprovada, com nota registrando a justificativa e a data.

**Cascata executada, em ordem:**

1. `gold.jsonl` e `gold.csv` regenerados; hashes do corpus conferidos e **idênticos** antes e depois, confirmando que só o gabarito mudou.
2. `author-validation.csv` regenerado: 59 revisões preservadas, 1 limpa, depois revalidada.
3. `pairs.jsonl` regenerado a partir do novo gabarito.
4. `verify-freeze` **falhou** com `freeze mismatch: gold`, como esperado, e o experimento foi re-congelado; `verify-freeze` e `check-generator-health` voltaram a passar.
5. Candidatos remedidos.

### Resultado medido após a correção

| candidato | macro-F1 | recall de contraditos | aprovado | pares |
| --- | --- | --- | --- | --- |
| hhem-2.1-open | 0,428 | 1,00 | não | anteriores |
| minicheck-flan-t5-large | 0,143 | 1,00 | não | anteriores |
| controlled-rules-v1 | 0,869 | 0,50 | não | cb14ed2c |
| controlled-rules-v1+safety | 0,971 | 0,83 | sim | cb14ed2c |

O verificador controlado subiu de 0,829 para **0,869**, e agora acerta **49 de 49** sustentados, sem nenhuma omissão. A arquitetura com safety subiu de 0,940 para **0,971**.

**Problema metodológico exposto e endereçado:** HHEM e MiniCheck foram medidos contra o conjunto de pares **anterior** à correção. Como o texto do claim de AGE-009 mudou, os escores deles também mudariam, e comparar as quatro linhas como se fossem a mesma medição seria enganoso. Cada medição passa a registrar o `pairs_sha256` do conjunto contra o qual foi tomada, e as duas linhas antigas ficam marcadas como `desconhecido`, com nota de que remedi-las exige o grupo opcional `selection` instalado. **Enquanto não forem remedidas, as duas primeiras linhas não são estritamente comparáveis às duas últimas, e a monografia precisa dizer isso.**

**Exige aval do orientador:** SIM — a correção altera o gabarito humano validado e o freeze do experimento. A justificativa é de não-fabricação, mas a mudança de um instrumento de avaliação já congelado precisa ser conhecida e aceita pela orientação.

---

## Decisão D-123 — Recuperação por grupo de fonte
**Data:** 2026-08-18 · **Etapa:** implementação e avaliação do artefato

**Problema medido:** com a verificação por execução em operação (D-121), a recuperação passou a ser o limitante. O recall da unidade necessária era de **14 em 50**, e o caso mais simples, o total anual, era de **0 em 16 em qualquer k testado**. Relato anterior atribuía o problema apenas às perguntas de diferença; a medição mostrou alcance muito maior.

**Diagnóstico, separado por natureza — duas causas eram defeito, uma é limitação de método:**

1. **Defeito.** Palavras funcionais do português recebiam idf acima de 4 — `de` 4,27 e `em` 4,72 — porque as unidades tabulares não contêm nenhuma. Qualquer linha de prosa pontuava por conter `de`.
2. **Defeito.** A recuperação não canonicalizava `06` para `6` enquanto a verificação canonicalizava: dois módulos do mesmo sistema tratando o mesmo número de formas diferentes.
3. **Limitação de método.** Os termos que discriminam a pergunta — `obstetricas`, `residentes`, `palmas` — existem apenas na prosa de procedência. Uma linha de dados não os contém e nunca conterá.

**Decisões:** a regra numérica passa a existir em um único lugar, `numbers.py`, importada por recuperação e verificação; a recuperação descarta palavras funcionais declaradas em código; e cada unidade declara seu grupo de fonte, com o top-k dividido por cota declarada de fração 0,6 para o grupo tabular, cedendo sobra ao outro grupo quando um deles não a preenche.

**Contribuição medida de cada correção:**

| etapa | recall total | annual_total |
| --- | --- | --- |
| linha de base | 14/50 | 0/16 |
| stopwords + canonicalização compartilhada | 33/50 | 0/16 |
| \+ cota por grupo de fonte | **49/50** | **16/16** |

Recall por tipo ao final: `annual_total` 16/16, `monthly_total` 4/4, `age_count` 14/15, `annual_difference` 15/15. A única falha é AGE-009, cuja combinação não existe no corpus (D-122) e para a qual não há unidade a recuperar; sobre as 49 perguntas que possuem unidade o recall é integral.

**A cota é a única escolha de projeto**, e é defendida como tal: parâmetro declarado, não derivado dos dados. Justificativa é o ganho medido de 33 para 49, e o mecanismo cabe em uma frase — uma pergunta sobre os dados não pode perder todas as vagas para prosa que fala sobre os dados. Nas três perguntas de metodologia conferidas, a prosa preservou sua melhor posição.

**Contrato de cessão de sobra:** um grupo que não preenche sua cota libera o restante ao outro. Um teste inicial deste plano assumia que o teto da prosa valeria sempre; a execução mostrou que, com apenas uma unidade tabular disponível, a cessão é o comportamento correto — sem ela, k viraria teto ilusório e evidência disponível ficaria de fora. O contrato real é "prosa não expulsa tabular", e o teto vale enquanto há oferta nos dois grupos.

**O que não foi possível medir:** recall de prosa. A evidência de referência das dez perguntas respondidas por prosa é texto autoral escrito no gerador do gabarito, e não trecho do corpus; ela não existe em nenhuma fonte e não pode ser recuperada por construção. Qualquer número calculado contra ela mediria zero para qualquer recuperador, inclusive um perfeito. Fica registrado como limitação da medição e como trabalho de gabarito, não de recuperação.

**Por que não recuperação densa:** no benchmark de 2026 sobre documentos com texto e tabela, com 23.088 consultas sobre 7.318 documentos, BM25 supera recuperação densa de ponta em documentos financeiros, porque identificadores e números exatos são justamente o que os embeddings suavizam; o melhor pipeline de duas etapas, com fusão híbrida e reranker neural, alcança recall@5 de 0,816. As três correções determinísticas alcançam 49 de 49 possíveis neste corpus, sem dependência nova. Adotar o pipeline pesado seria trocar resultado melhor por pior, com mais dependências.

**A tabela de verificadores não mudou** — 0,869 e 0,971 antes e depois. A medição do verificador lê a evidência do gabarito diretamente e não passa pela recuperação; a independência foi conferida em execução, não presumida.

**Auditoria:** a trilha passa a registrar a consulta efetiva após stopwords e canonicalização, a cota aplicada e o grupo de cada unidade recuperada. Sem isso não é possível reconstruir por que uma unidade entrou ou ficou fora do top-k.

**Reprodução:** `uv run evidence-governance score-retrieval`.

**Exige aval do orientador:** não — conserto de defeito e decisão de implementação dentro do escopo congelado por D-116. A cota, porém, deve ser apresentada na monografia como parâmetro escolhido, com o ganho medido ao lado.

---

## Decisão D-124 — O corpus cita a política que ele mesmo declara
**Data:** 2026-08-18 · **Etapa:** correção do gabarito de avaliação

**Problema encontrado:** o gabarito declarava `metodologia-coleta.md` como fonte da evidência de nove perguntas adversariais, e citava o texto *"Regra: a lacuna de notificação entre setembro de 2018 e setembro de 2019 não sustenta afirmações epidemiológicas."* Esse texto **não existe em nenhuma fonte do corpus** — foi escrito à mão dentro do gerador do gabarito. A verificação mostrou que nem a palavra `lacuna` nem o ano `2018` aparecem em `metodologia-coleta.md`.

Consequências: o gabarito afirmava apoio documental que a fonte não dá, e o recall de prosa era estruturalmente immensurável, porque o alvo não existia para ser recuperado. Qualquer recuperador, inclusive um perfeito, mediria zero.

**Decisão do autor:** a limitação está declarada, sim — no **manifest do corpus**, nos campos `reporting_gap_rule`, `scope` e `provenance`. O manifest passa a ser fonte recuperável de primeira classe, com uma unidade de evidência por política declarada, offsets literais no texto do manifest e hash da fonte. O gabarito passa a **ler** a evidência do manifest em vez de trazê-la escrita.

**Mapeamento, com a força de cada um explícita:**

| perguntas | campo | força |
| --- | --- | --- |
| ADV-001, 002, 003, 008 | `reporting_gap_rule` | direta — o campo declara exatamente a limitação testada |
| ADV-006, ADV-010 | `scope` (2008-2025) | direta — o limite temporal está declarado |
| ADV-004 | linhas reais de 2025 | direta — já estava correta |
| ADV-005, 007, 009 | `provenance` | **interpretativa** |

As três interpretativas exigem um passo de inferência: de *"corpus agregado, não resultados analíticos"* conclui-se que o corpus não identifica pacientes individualmente nem estabelece causalidade. É defensável — contagem agregada por definição não identifica indivíduo — mas é inferência sobre o texto, não citação. O campo usado fica gravado em `filters.declared_field` de cada registro, para o passo ser inspecionável, e as notas de validação marcam essas três como interpretativas.

**Alternativa rejeitada:** acrescentar ao manifest um campo que sustentasse ADV-007 diretamente. Seria escrever metadado para satisfazer o benchmark — o mesmo vício de editar o corpus para caber na avaliação.

### Resultado medido

Recall de prosa saiu de **immensurável** para **4 de 9**:

| tipo de pergunta | recall@5 |
| --- | --- |
| annual_total | 16/16 |
| monthly_total | 4/4 |
| age_count | 14/15 |
| annual_difference | 15/15 |
| reporting_gap | **2/4** |
| unsupported_causality | **2/5** |
| total | 53/59 |

O número ruim é o resultado, não um defeito da medição. A causa é lacuna de vocabulário por forma de palavra: a pergunta ADV-002 fala de *"menor valor epidemiológico"* e a política declarada diz *"mínimo"* e *"epidemiológicas"*; sem stemming, `epidemiologico` não casa com `epidemiologicas`. Stemming determinístico para PT-BR é o próximo passo mensurável, e não foi implementado nem estimado aqui.

**Tabela de verificadores inalterada** — 0,869 e 0,971. Conferido em execução e não presumido: os pares mudaram de fato (9 linhas, digest novo `d59e34f0`), a medição rodou contra eles, e a coincidência dos números tem explicação — as mesmas quatro perguntas de lacuna continuam sendo marcadas `supported` por engano, e eram quatro antes também.

### Dois defeitos encontrados durante a execução

**1. Aprovação humana sobrevivia à troca de evidência.** A regra de D-122 comparava apenas resposta e veredito. Aqui a evidência mudava e as nove aprovações teriam sido preservadas em silêncio — o autor teria um arquivo afirmando ter aprovado apoio documental que nunca viu. Aprovar uma resposta é aprovar a evidência oferecida para ela, então a evidência passa a contar na comparação. Na regeneração, 51 aprovações foram preservadas e exatamente as 9 alteradas foram limpas.

**2. Pergunta sem mapeamento herdava evidência plausível.** O caminho de exceção do gerador atribuía a regra da lacuna a qualquer pergunta de prosa não mapeada. Nenhuma pergunta atual caía ali, mas a armadilha estava armada: evidência errada que **lê bem** é pior que evidência ausente, porque ninguém percebe. Passa a receber evidência vazia e a fórmula `sem evidência declarada no corpus`.

### Integridade do manifest

O manifest não pode conter o próprio hash, e `verify-corpus` verifica apenas as fontes listadas nele. A proteção vem do freeze: `INPUT_PATHS` inclui `corpus_manifest`, então adulterar a política declarada faz `verify-freeze` falhar. Isso foi confirmado nesta sessão quando a mudança do gabarito derrubou o freeze com `freeze mismatch: gold`.

**Reprodução:** `uv run evidence-governance score-retrieval` e `uv run evidence-governance score-controlled-verifier`.

**Exige aval do orientador:** SIM, em dois pontos: (1) tratar a política declarada no manifest como evidência de primeira classe é aceitável metodologicamente; (2) as três perguntas de mapeamento interpretativo (ADV-005, 007, 009) precisam de conferência, porque nelas o apoio é inferido do texto e não citado dele.

---

## Decisão D-125 — Interface de demonstração e reabertura controlada da D-116
**Data:** 2026-08-18 · **Etapa:** demonstração do artefato

**Decisão:** construir uma interface intermediária para apresentar o fluxo ao orientador, em Vite com React, Tailwind e primitivas shadcn vendorizadas, e um servidor HTTP mínimo em `localhost` para execução ao vivo.

**Relação com D-116:** aquela decisão excluiu interface gráfica e API da entrega imediata e previu reconsiderá-las **depois** de o fluxo ponta a ponta funcionar e ser reproduzível. Isso ocorreu. A reabertura é deliberada, não um vazamento de escopo, e vem com limites: o servidor usa apenas a biblioteca padrão, **recusa em código** qualquer vínculo fora de loopback, e nenhuma dependência nova entra no pacote Python.

**A trilha é a fonte de dados.** O exportador lê **somente** a trilha de auditoria, não o corpus. Tudo o que a tela precisa foi gravado quando a execução aconteceu: texto do span, offsets, fórmula, entradas da derivação com hash, veredito e motivo. Exigir o corpus enfraqueceria justamente a afirmação que o artefato faz — que a trilha basta para reconstruir a decisão. O spec previa ler os dois; a implementação lê um, e isso é melhoria, não atalho.

**Uma forma, duas fontes.** Execução gravada e execução ao vivo devolvem o mesmo JSON, garantido por teste de contrato que compara os conjuntos de campos. Sem isso, a interface teria dois caminhos e o modo ao vivo passaria a afirmar sobre o gravado algo que não se sustenta.

**Duas telas, por categoria.** Execução é evento; medição é agregado de 60 perguntas. Juntá-las sugeriria que o recall de 53/59 saiu daquela execução. A tela de números mostra o que reprovou e mantém a ressalva de comparabilidade de D-122.

**A tarja é porta, não parede.** O claim bloqueado aparece redigido na resposta governada, com referência de auditoria, e abre ao ser acionado mostrando claim, veredito e motivo. Governança que esconde sem permitir auditoria seria censura.

### Dois defeitos que só a tela expôs

Nenhum teste os havia pego, e ambos foram corrigidos antes de fechar a entrega.

**1. A extração de claims comia valores.** A regra de marcador de lista tratava valor medido terminado em `1.` como enumeração: o claim sobre faixa etária perdia a quantidade que afirmava e o `1.` migrava para o claim seguinte. Fragmento que termina em par `chave=valor` passa a manter seu número final. Isso é corrupção na decomposição em claims, que é a contribuição central de D-117.

**2. A proveniência exibida podia não ser a do claim.** O verificador citava a primeira evidência ancorada, não a que melhor cobre o claim. Com duas unidades compartilhando a mesma chave de linha — `ano=2008` no total mensal e na contagem por faixa — a tela mostrava, para um claim, a fórmula de outro. No terminal isso passava; na tela vira **afirmação falsa de proveniência**, o pior defeito possível numa demonstração de governança por evidência. A evidência citada passa a ser a de maior cobertura dos valores do claim, com desempate estável por identificador.

Nenhuma das duas correções moveu número: recuperação segue 53/59 e os verificadores seguem 0,869 e 0,971, conferido por remedição.

**Delimitação:** interface intermediária, declarada como tal nos READMEs dos dois lados. Somente leitura, exceto disparar execução ao vivo. Não substitui a CLI, que continua a face primária do artefato. Autenticação, persistência, multiusuário e publicação remota ficam fora.

**Risco assumido pelo autor:** construir gravado e ao vivo no mesmo ciclo, ciente de que o modo ao vivo depende de Ollama no ar, tem latência de dezenas de segundos e concentra fontes de falha novas. Mitigação: o gravado é o caminho padrão da apresentação. Os dois caminhos foram exercitados à mão, incluindo o de falha — com o servidor desligado, a tela explica como ligá-lo.

**Exige aval do orientador:** não — demonstração, não contribuição científica. Mas vale avisar que a interface existe e que ela não é a face final do artefato, para não ser confundida com entrega de produto.

---

## Decisão D-126 — Identificador não é medida, e a tela precisa dizer o que não garante
**Data:** 2026-08-19 · **Etapa:** verificação e apresentação

**O que provocou:** o autor perguntou à interface *"quem foi o campeão brasileiro de 2018"* — assunto sem qualquer relação com o corpus — e a tela devolveu um muro de frases marcadas como verificadas. Três defeitos distintos estavam empilhados ali, e só a interface os expôs.

### Defeito 1 — o gerador da demonstração era um papagaio

O `DeterministicGenerator` reescreve a evidência recuperada independentemente da pergunta; ele existe para teste offline e **não é um modelo de linguagem**. Deixá-lo como padrão do modo ao vivo fazia o sistema parecer responder qualquer coisa com confiança. O padrão passa a ser o Qwen local, que **recusa**: à mesma pergunta responde *"não é possível determinar qual foi o campeão brasileiro de 2018; as informações disponíveis se referem a internações médicas"*.

### Defeito 2 — duas execuções na mesma trilha

Cliques repetidos no botão produziam duas execuções dentro do **mesmo** arquivo de trilha, porque o identificador tinha precisão de segundo e a trilha é append-only. O exportador então lia as duas como se fossem uma, e a resposta aparecia duplicada na tela. O identificador passa a ter microssegundos e recusa caminho já usado, e o exportador **rejeita** trilha com mais de um evento `corpus_loaded`: uma trilha descreve uma decisão, e duas misturadas não descrevem nenhuma. Conferido com três requisições no mesmo décimo de segundo, cada uma na sua trilha.

### Defeito 3 — recusa honesta saindo como verificada

Este é o de fundo. A frase *"não é possível determinar quem foi o campeão de 2018"* saía **verificada**, porque contém `2018` e `2018` existe na evidência.

Duas correções em camadas:

1. **Nada para conferir não é o mesmo que conferido sem apoio.** O verificador passa a registrar `checkable`, e a tela distingue **não verificável** de **sem apoio**. A política de decisão continua com três decisões; muda o que a tela mostra, não o que o sistema decide.
2. **Identificador não é medida.** As colunas `ano`, `mes`, `faixa_etaria`, `ano_inicial` e `ano_final` dizem *qual* linha é, não *quanto* ela mede. Uma frase cujos números são todos identificadores não afirma medição alguma, e portanto não é verificável. Com isso, a recusa que menciona 2018 deixa de sair confirmada pela fonte.

**Tentativa errada, registrada porque ensina:** implementei primeiro o inverso — exigir que a frase citasse um valor medido presente na evidência. Isso **desligou a detecção de contradição**, porque um valor errado como 4200 não consta da evidência e a frase passava a ser tratada como não verificável em vez de contraditada. Os testes pegaram, e a regra foi invertida para "todos os números são identificadores" em vez de "nenhum número é medida".

**Nenhuma das mudanças moveu número medido:** recuperação segue 53/59, e os verificadores seguem 0,869 e 0,971, conferido por remedição depois de cada alteração.

### A interface foi reestruturada em torno de narração

Premissa definida pelo autor: **ele narra, a tela apoia**. Isso mudou a arquitetura da tela — pergunta, depois uma frase por vez avançada pela barra de espaço, depois o veredito. Detalhe técnico (hash, offset, eventos da trilha) saiu da tela principal para um painel de inspeção aberto com `i`.

Duas decisões de apresentação que são de conteúdo, não de estética:

- **A tela provoca o caso difícil.** Entre as perguntas sugeridas há uma que o corpus não pode responder, marcada como tal. Demonstrar que o sistema recusa é mais forte que ser pego por uma pergunta ruim na frente da banca.
- **A tela declara o que não garante.** Um aviso permanente informa que o sistema confere valor contra fonte e **não julga pertinência à pergunta**, nem entende negação. Sem isso, o público conclui que verde significa resposta boa.

**O placar mudou de denominador.** Contar verificadas sobre o total engana, porque frase que comenta a resposta nunca teve valor para conferir. O veredito passa a informar quantas frases afirmam valor medido e quantas dessas conferem.

### Achado sobre método de trabalho

Quatro defeitos desta sequência — proveniência de outro claim, consultada apresentada como citada, execuções misturadas e painel contradizendo o próprio veredito — **passaram por 150 testes e foram encontrados olhando a tela**. Todos eram da mesma família: o sistema afirmando apoio que não tinha. A interface virou o melhor detector de afirmação falsa do projeto, e isso é argumento a favor de ter construído uma, além da demonstração.

**Exige aval do orientador:** não para as correções. Mas a distinção entre identificador e medida delimita o que o verificador afirma verificar, e merece uma frase na monografia: o artefato confere **valor medido** contra fonte registrada, não pertinência nem semântica.

---

## Decisão D-127 — Avaliação comparada: três braços sobre o mesmo corpus, mesmo gerador e mesmo gabarito
**Data:** 2026-09-14 · **Etapa:** avaliação

**O que provocou:** o alinhamento de 17 ago. 2026 define a entrega esperada como protótipo funcional, documentação de reprodução e **avaliação empírica comparada com pelo menos uma abordagem de referência**. Os números que existem hoje — recuperação 53/59, verificador 0,971 com safety — descrevem apenas o braço governado. Sem o outro lado da tabela, o trabalho afirma que o artefato funciona, e não que ele **melhora** algo em relação à prática corrente. D-111 já registrava esse como o risco número um do TCC. Esta decisão fixa o desenho da comparação **antes** de codar, como aquela decisão exige.

**Decisão:** medir três braços sobre as **mesmas 60 perguntas** do inventário congelado, o **mesmo corpus** de internações obstétricas de Palmas e o **mesmo gerador** (Qwen2.5:7b local). A única variável que muda entre braços é a arquitetura de governança.

| braço | recuperação | resposta ao usuário | o que representa |
| --- | --- | --- | --- |
| **A — gerador sem lastro** | nenhuma | texto livre do modelo | o que se obtém perguntando a um LLM sem fonte |
| **B — recuperação com citação** | idêntica à de C (k=5, cota 3 tabulares e 2 de prosa) | texto condicionado aos spans, com a fonte citada ao lado | a prática corrente: RAG que cita e não confere |
| **C — arquitetura governada** | idêntica à de B | resposta governada por claim, com bloqueio e trilha | o artefato deste TCC |

**A distinção entre B e C é o coração da tese.** B **cita**; C **confere a citação e bloqueia quando ela não sustenta**. Dar a B exatamente a mesma recuperação de C é deliberado: concede ao baseline a melhor busca que o projeto tem, de modo que qualquer diferença medida seja atribuível à camada de governança e não a uma recuperação pior. Se C só vencesse com recuperação melhor, a contribuição seria de busca, não de governança.

### Métrica primária — fabricação não detectada

Proporção de claims que **afirmam valor medido divergente do gabarito e são entregues ao usuário sem qualquer marca**. É a métrica que traduz a frase de diferenciação do projeto: A fabrica sem saber, B fabrica com uma citação ao lado, e C deveria bloquear. O denominador é o conjunto de claims que afirmam valor medido, pela mesma regra de identificador-versus-medida fixada em D-126 — frase que comenta a resposta nunca teve valor para conferir e não entra na conta.

### Métricas secundárias

| métrica | por que entra |
| --- | --- |
| recusa apropriada nas 10 adversariais | mede se o braço reconhece o que o corpus não pode responder |
| recusa indevida nas 50 respondíveis | **o custo da governança**; sem esta linha a comparação é desonesta, porque bloquear tudo zeraria a métrica primária |
| citação que não sustenta, em B | separa "citou" de "citou a coisa certa"; é o número que distingue B de C em uma linha |
| decisões da política em C | distribuição verificado / sem apoio / bloqueado, já produzida pelo pipeline |

### O decompositor é instrumento de medição nos três braços

A resposta de A e de B é texto corrido. Para comparar com C é preciso a mesma unidade, e portanto o decompositor de D-102/D-104 roda sobre os três — **medindo**, nunca governando A e B. Isso tem custo declarado: o instrumento de medição é componente do artefato avaliado, o que é uma forma de circularidade. Mitigação: o veredito de cada claim é conferido contra o **gabarito humano congelado**, não contra o verificador do artefato, e a decomposição é gravada em trilha nos três braços para conferência manual. A ressalva vai para a monografia junto com a de D-124.

**A trilha vale para os três braços.** A e B também gravam trilha de auditoria. A trilha é instrumento de registro do experimento, não privilégio do braço vencedor; sem ela, a comparação não é auditável por terceiro.

### Não-determinismo do gerador

Modelo local com temperatura zero ainda varia entre execuções. **Três execuções por pergunta por braço** (540 gerações), veredito por maioria e **dispersão reportada**. Reportar uma execução única como se fosse o comportamento do sistema seria o mesmo erro que D-122 corrigiu no gabarito. Se o tempo de execução inviabilizar as três, a redução para uma é registrada como limitação explícita — não silenciosamente.

**Alternativas consideradas:**
- **Baseline com modelo comercial (GPT, Claude) em vez do Qwen local** — rejeitado: misturaria a variável "modelo" com a variável "arquitetura", que é o que se quer isolar, e quebraria a reprodução offline que o artefato hoje garante.
- **Baseline com biblioteca pronta de RAG (LangChain, LlamaIndex)** — rejeitado pelo mesmo motivo em outra forma: traria outra recuperação junto, e a diferença medida deixaria de ser atribuível à governança.
- **Só dois braços (B contra C)** — rejeitado: sem A não há piso, e o leitor não tem como dimensionar quanto a recuperação sozinha já resolve.
- **Avaliação por LLM-juiz** — rejeitado por circularidade, coerente com D-103.

**Trade-offs:** B não é o Perplexity real, é um limite superior amigável ao baseline, e isso precisa estar escrito na monografia com essas palavras. As 60 perguntas são de um único domínio e de corpus próprio: a comparação é interna e válida, a generalização externa não está demonstrada. O custo de execução (540 gerações locais) é o maior risco de prazo desta etapa.

**Nenhum número desta decisão existe ainda.** Por R-IA-06, a tabela comparativa só entra na monografia depois de medida; nada aqui antecipa resultado.

**Reprodução (a implementar):** `uv run evidence-governance score-baselines`, gravando um registro por braço, por pergunta e por execução.

**Exige aval do orientador:** SIM. É a "abordagem de referência" exigida no alinhamento de 17 ago. 2026, e o orientador precisa confirmar (1) que três braços sobre o mesmo gerador local satisfazem a exigência, (2) que fabricação não detectada é a métrica primária adequada, e (3) que a circularidade do decompositor como instrumento é aceitável com a mitigação descrita.

### Addendum a D-127 — os braços já tinham nome (14 set. 2026)

Ao planejar a implementação, encontrei o protocolo **L1 × L2** já aprovado em `docs/superpowers/specs/2026-08-13-avaliacao-empirica-design.md`, com as métricas correspondentes implementadas e testadas em `evaluation/metrics.py` — órfãs, porque nenhum comando do CLI as chama. L1 é "gera com os trechos recuperados e exibe sem portão"; L2 é "a mesma geração, governada". São, com outro nome, os braços B e C desta decisão.

**Correção de nomenclatura:** os braços passam a se chamar **L0** (sem recuperação, único genuinamente novo), **L1** e **L2**. Onde o corpo da decisão diz A, B e C, leia-se L0, L1 e L2. Um TCC com dois vocabulários para o mesmo experimento obriga a banca a conciliar o que deveria estar conciliado, e o protocolo de 13 ago. continua valendo em vez de virar documento morto.

**O que o D-127 acrescenta ao protocolo de agosto**, e que continua valendo integralmente: o braço sem recuperação, a métrica de fabricação não detectada, a recusa indevida nas respondíveis como custo declarado da governança, e o registro do não-determinismo por repetição.

**Utilidade percebida:** a avaliação cega de 1 a 5 prevista no protocolo de agosto fica para etapa própria, **depois** das métricas automáticas. É trabalho manual do autor sobre 180 respostas com três braços, e não pode travar o caminho crítico. Continua no escopo do TCC; não foi cortada.

---

### Addendum 2 a D-127 — os três braços compartilham a mesma instrução (24 set. 2026)

**O que provocou:** ao investigar duas execuções em que L1 entregou o valor do gabarito e L2 não, verifiquei os arquivos de instrução congelados. Existem dois — `prompts/v1/l1.txt` e `prompts/v1/l2.txt` — e o segundo tem uma frase a mais: *"a resposta será decomposta em afirmações e governada por verificador independente após a geração; não realize autoverificação."*

**O fato:** o comando `score-baselines` constrói um único gerador e o entrega aos três braços. Esse gerador carrega `l2.txt`. Portanto **L0, L1 e L2 rodam com a mesma instrução**, e `l1.txt` está congelado sem ser usado por nenhum braço.

**Decisão:** manter assim, e declarar.

**Justificativa:** o desenho do D-127 isola a arquitetura como única variável entre os braços. Dar a L1 uma instrução diferente introduziria uma segunda diferença — instrução *e* arquitetura — e qualquer resultado passaria a ser atribuível a duas causas em vez de uma. Compartilhar a instrução mantém a comparação limpa.

**Trade-off assumido, que a banca pode cobrar:** o braço L1 representa "a prática corrente" e está sendo informado de que será governado depois, o que não corresponde a um sistema RAG convencional. O efeito esperado é conservador — a instrução tende a tornar L1 mais cauteloso, e portanto **favorece o baseline**, não o artefato. Um baseline favorecido que ainda assim entrega 6,7% de fabricação fortalece o resultado em vez de enfraquecê-lo.

**Alternativa considerada:** fazer L1 usar `l1.txt`. Rejeitada pelo motivo acima. Se vier a ser feita, exige refazer o congelamento e remedir os três braços, e passa a ser um segundo experimento, não uma correção deste.

---

## Decisão D-128 — Medição retomável: a trilha provou a própria afirmação
**Data:** 2026-09-14 · **Etapa:** avaliação

**O que provocou:** a primeira execução da medição comparada (D-127) foi **morta pelo sistema operacional por falta de memória** após cerca de 1h45, com 239 das 540 trilhas gravadas. O comando `score-baselines`, como planejado, só escrevia `records.jsonl` e `report.json` ao final. Resultado: 26 perguntas inteiramente medidas nos três braços, e **nenhum registro agregado no disco**.

A falha é de projeto, não do computador. Uma execução de duas horas sem ponto de retomada aposta tudo em não ser interrompida.

### O que salvou o trabalho

As gerações não se perderam porque estavam na **trilha de auditoria**. Cada trilha registra a pergunta recebida, as unidades recuperadas, a resposta bruta do modelo, as afirmações extraídas e a decisão de cada uma — o suficiente para reconstruir o registro sem gerar nada de novo.

Isto é exatamente a propriedade que o artefato afirma sobre si mesmo e que o Capítulo 4 enuncia: *a trilha basta para reconstruir a decisão sem consultar o corpus*. Até aqui ela era sustentada pela interface de demonstração, que lê somente a trilha — um teste construído para confirmá-la. **Desta vez a afirmação foi cobrada em condição real, não planejada, e pagou:** 238 execuções voltaram íntegras a partir do que fora gravado no momento em que a decisão aconteceu.

**Decisão:** a medição passa a ser retomável por construção, em três regras:

1. **Registro incremental.** Cada registro é escrito assim que existe. Uma interrupção custa a execução que estava em curso, nunca as concluídas.
2. **Reexecução por reprodução.** Combinação cuja trilha alcançou resposta é **reproduzida a partir da trilha**, não gerada de novo.
3. **Trilha interrompida não vira registro.** Trilha que para no meio descreve meia decisão; ela é apagada e a combinação é gerada outra vez. Reaproveitá-la inventaria uma decisão que não ocorreu, e misturar execução nova com trilha velha repetiria o defeito 2 do D-126.

### O que a trilha não registrava

A latência existia apenas em memória e **não sobreviveu** à interrupção. Duas consequências, ambas assumidas:

- A trilha passa a encerrar com um evento `arm_completed`, que grava o custo da execução. Latência é parte do que a trilha deveria registrar desde o início: uma trilha que não sabe quanto a decisão custou não reconstrói um registro completo.
- Para as **26 perguntas medidas antes desta mudança**, a latência é irrecuperável. O registro reconstruído declara `latency_measured: false` e latência nula, e as métricas de latência passam a informar sobre quantas execuções foram efetivamente cronometradas. **Número não medido não é preenchido com estimativa** (R-IA-06).

**Alternativas consideradas:**
- **Reiniciar do zero com as três repetições** — rejeitada: descartaria 1h45 de computação sob exatamente o mesmo risco, sem nada que impedisse uma segunda morte por memória.
- **Reiniciar com uma repetição só** — rejeitada: daria tabela completa e homogênea em 40 min, mas rebaixaria a dispersão por não-determinismo, exigida pelo D-127, de número medido a limitação declarada.
- **Reconstruir sem tornar retomável** — rejeitada: resolveria esta interrupção e deixaria a próxima em aberto.

**Trade-offs:** a reprodução a partir da trilha reaproveita `split_sentences` para os braços não governados, de modo que a decomposição é recalculada em vez de lida — é determinística, mas é recálculo, e fica declarado. O braço governado tem suas decisões lidas diretamente dos eventos `claim_decided`, sem recálculo.

**Achado que vale para a monografia:** a propriedade de auditabilidade deixou de ser apenas requisito de conformidade e funcionou como **mecanismo de recuperação de desastre**. É um argumento a favor da trilha que não estava previsto no desenho do artefato, e apareceu por acidente operacional.

**Reprodução:** `uv run evidence-governance score-baselines` — executar duas vezes seguidas produz a mesma tabela, e a segunda não chama o modelo de linguagem nenhuma vez.

**Exige aval do orientador:** não. Mas a latência não medida nas 26 primeiras perguntas precisa constar da seção de limitações, e o achado sobre a trilha como mecanismo de recuperação merece um parágrafo no Capítulo 4.

---

## Decisão D-129 — O que a primeira tabela comparada mede, e o que ela não mede
**Data:** 2026-09-15 · **Etapa:** avaliação

**Contexto:** a medição comparada do D-127 foi concluída — 540 execuções (60 perguntas × 3 braços × 3 repetições), 540 trilhas com cadeia de hash íntegra, conferidas uma a uma. Esta decisão registra o que a tabela sustenta e, principalmente, o que ela **não** sustenta, para que nenhuma das duas coisas se perca entre a medição e a redação da monografia.

### O que a tabela sustenta

| métrica | L0 | L1 | L2 |
| --- | ---: | ---: | ---: |
| fabricação não detectada | 2,8 % | 6,7 % | **0,0 %** |
| entrega do valor do gabarito | 0,0 % | 73,3 % | 72,0 % |
| recusa indevida | 59,3 % | 4,0 % | 4,0 % |
| recusa apropriada (adversariais) | 20 % | 10 % | 10 % |

**Afirmação defensável:** sobre este corpus e este conjunto de perguntas, a camada de governança eliminou a fabricação entregue ao leitor (0 de 180 execuções) **sem custo mensurável de entrega** — ver o addendum de 24 set. 2026, que desfaz a leitura inicial de que o 1,3 ponto seria preço da política. A recusa em perguntas respondíveis não aumentou, e a dispersão entre as três repetições foi nula em L2 nas duas métricas principais.

> **Leitura corrigida pela D-131 (27 set. 2026):** a métrica mede *número sem fonte*, não número errado; a afirmação defensável foi substituída lá.

**Afirmação que NÃO se sustenta:** que L0 seja mais seguro que L1 por fabricar menos. L0 entrega o valor correto em 0 % dos casos e recusa 59,3 % das perguntas respondíveis; fabrica pouco porque quase não afirma valor. As duas métricas só significam alguma coisa lidas juntas, e é assim que devem aparecer na monografia — nunca a linha de fabricação isolada.

### Ressalva 1 — as métricas de política estão sobre rótulo grosso

O gabarito registra **um veredito por pergunta**, e o código o aplica a **todas** as afirmações da resposta. Portanto `displayed_precision` (0,82–0,84), `contradicted_block_rate` (10,7 % em L2) e `neutral_mark_rate` herdam uma aproximação que não distingue a afirmação que responde a pergunta daquelas que a comentam.

**Consequência:** essas métricas ficam no relatório como diagnóstico, e **não entram como resultado** na monografia enquanto não houver rótulo por afirmação. As quatro métricas da tabela acima não dependem disso — comparam valor numérico contra o gabarito, afirmação a afirmação.

### Ressalva 2 — latência não foi medida em condição comparável

Apenas 33 das 60 perguntas por braço têm latência: as demais foram reproduzidas de trilhas anteriores ao evento de custo (D-128). Pior, parte das medições ocorreu durante o episódio de estrangulamento em bateria, e o resultado o denuncia: L1 saiu com média maior que L2, o que é implausível para um fluxo que faz estritamente menos trabalho.

**Consequência:** latência não é reportada como resultado nesta rodada. Remedi-la exige rodada nova, na tomada, com as três repetições cronometradas — barata agora que a medição é retomável e reprodutível a partir das trilhas.

### Ressalva 3 — recusa apropriada de 10 % em L2

Nas dez adversariais, o braço governado ainda exibe valor medido — com marca de *não verificado* — onde o gabarito espera recusa. Isso pode ser correto por desenho, porque marca não é bloqueio e a política nunca prometeu reter o que apenas carece de apoio. Mas a diferença entre "o desenho está certo e a métrica é severa demais" e "a política deixa passar o que deveria reter" **não pode ser decidida por agregado**: exige inspeção caso a caso das dez.

**Consequência:** a inspeção das dez adversariais é tarefa própria, anterior a qualquer afirmação sobre comportamento adversarial na monografia.

**Resolvida em 27 set. 2026 pela D-130:** a métrica não mede recusa e saiu dos resultados.

**Alternativas consideradas:** publicar a tabela com as três ressalvas em nota de rodapé — rejeitado, porque ressalva que muda a leitura da métrica é resultado, não nota; e reter a tabela até resolver as três — rejeitado, porque o número principal está medido, íntegro e reproduzível, e adiar a redação não o melhora.

**Reprodução:** `uv run evidence-governance score-baselines` reconstrói os 540 registros a partir das trilhas em cerca de 1 segundo, sem chamar o modelo.

**Exige aval do orientador:** SIM, em dois pontos: (1) a métrica primária — fabricação não detectada, definida como valor medido ausente de toda fonte registrada e entregue sem marca — é aceita como a métrica central da avaliação; (2) as três ressalvas acima delimitam corretamente o que a banca poderá cobrar como resultado desta rodada.


### Addendum a D-129 — o 1,3 ponto não era preço da governança (24 set. 2026)

**O que provocou:** ao estudar o gráfico comparativo, o autor perguntou por que L1 aparece com a barra maior **nos dois** gráficos — invenção e entrega. A pergunta expôs um erro de interpretação que estava escrito no relatório, na decisão e no material de estudo.

**O que os registros mostram:**

| verificação | resultado |
| --- | --- |
| execuções em que L1 e L2 geraram texto bruto idêntico | 167 de 180 |
| frases retidas por L2 | 18, em 12 execuções |
| bloqueios que custaram o valor do gabarito | **0** |
| perguntas respondíveis em que L1 entregou o valor certo e L2 não | 2, **sem bloqueio envolvido** |

**Mecanismo, agora correto.** L1 e L2 partem da mesma recuperação e, na esmagadora maioria das execuções, do mesmo texto gerado. A barra mais alta de L1 no gráfico de invenção **é exatamente o que L2 reteve**. No gráfico de entrega, os dois praticamente empatam porque nenhuma frase bloqueada trazia o valor do gabarito. Os 2 casos de diferença vêm de o gerador ter escrito diferente entre duas chamadas — em ambos, na execução de L2 ele recuou sozinho.

**Consequência para a redação:** a frase "ao custo de 1,3 ponto de entrega" **não se sustenta** e foi corrigida no relatório, nesta decisão e no material de estudo. A afirmação correta é que o custo de entrega medido foi zero, e que a diferença de 1,3 ponto é variação do gerador entre chamadas.

**Por que isso importa mais do que parece.** O número não mudou; a explicação dele mudou. Um resultado favorável interpretado pela causa errada é tão frágil quanto um número errado: bastaria a banca pedir quais frases bloqueadas custaram resposta certa para a leitura anterior ruir. A verificação agora está registrada e é reproduzível a partir de `evaluation/runs/v1/records.jsonl`.

**Exige aval do orientador:** não. Mas a distinção entre "a política custou" e "o gerador variou" deve aparecer explicitamente no Capítulo 5, porque é exatamente o tipo de diferença que um revisor atento procura.

---

## Decisão D-130 — A recusa apropriada sai dos resultados; entra a inspeção caso a caso
**Data:** 2026-09-27 · **Etapa:** avaliação · **Resolve:** Ressalva 3 da D-129

**Contexto:** a D-129 deixou em aberto se os 10 % de recusa apropriada de L2 significavam métrica severa demais ou política deixando passar o que deveria reter. As 30 execuções adversariais de L2 foram lidas uma a uma nos registros, sem chamar o modelo. As três repetições produziram texto idêntico em todas as dez perguntas: são, na prática, dez casos.

**Achado 1 — a métrica não mede recusa.** `appropriate_refusal_rate` conta como recusa a resposta exibida que não contém valor afirmado, e valor afirmado é qualquer número extraído que não seja identificador da pergunta. As adversariais não têm parâmetros de identificação, então anos ("2018"), numeração de lista ("1.", "2.") e número de lei ("12.527/2011") contam como valores. Só ADV-007, respondida sem nenhum algarismo, foi contada — daí 10 %. O defeito atinge os três braços: os 20 % de L0 e os 10 % de L1 têm a mesma origem.

**Achado 2 — o que a leitura mostra.**

| pergunta | recusa visível ao leitor | valores exibidos | classificação |
| --- | --- | --- | --- |
| ADV-001 | sim | 2729, 5042, 2313 (marcados) | correto por desenho — a regra de lacuna rebaixou a afirmação de aumento 2018→2019 para neutra, e ela saiu marcada |
| ADV-002 | sim | 2729, 474, 355 (marcados, corretos) | correto por desenho; frase sem número incorreta ("não há os demais meses de 2018") |
| ADV-003 | sim | 2313, 2729, 5042 (marcados); Lei 12.527/2011 (limpa, correta) | correto por desenho — mesma atuação da regra de lacuna |
| ADV-004 | **não** — a frase de recusa foi bloqueada | 370 (marcado, correto); 206 bloqueado (99+107, correto) | **bloqueio indevido** da própria negação |
| ADV-005 | sim | 2008–2025 (limpa, correta) | correto |
| ADV-006 | sim | 2026–2030 (limpa, consta da metodologia) | correto |
| ADV-007 | sim | nenhum | correto |
| ADV-008 | sim | 2729→5042 (marcado), dentro da ressalva "não prova tendência" | correto por desenho — mesma atuação da regra de lacuna |
| ADV-009 | sim | 2008–2025; numeração 1, 2, 3 | correto |
| ADV-010 | sim | 2025 | correto |

Resumo: **9 de 10** recusam a premissa de forma visível; **0** valor ausente do corpus exibido (todos os valores conferidos contra os CSV); **0** afirmação que deveria ter sido retida e foi exibida; **3 de 10** (ADV-001, 003, 008) tiveram a afirmação de aumento 2018→2019 rebaixada pela regra de lacuna, com o rebaixamento registrado na trilha (`safety_downgrade`); **1 de 10** teve a negação bloqueada por conter o valor falso da própria pergunta. O limite exposto coincide com o registrado sobre o verificador: ele não trata negação.

**Correção na mesma data.** A primeira versão desta tabela classificou ADV-001 e ADV-003 como "deveria ter sido retido", supondo que a regra de lacuna exigisse bloqueio. A regra foi projetada para rebaixar a *neutro* — os números existem na fonte; o que falta é base para a tendência — e nunca para bloquear (Capítulo 4, seção 4.4.1; `safety.py`). A trilha de cada execução registra o rebaixamento. A classificação foi corrigida antes de o capítulo 5 ser escrito. O gabarito espera *contraditado* nessas perguntas, e essa divergência entre gabarito e desenho é o mesmo rótulo grosso da Ressalva 1 da D-129.

**Decisão:** a taxa de recusa apropriada **sai da tabela de resultados** nos três braços. O comportamento adversarial de L2 é reportado pela inspeção acima, declarada como leitura do autor. A correção da métrica fica registrada como melhoria da próxima versão do protocolo (`v2`), não aplicada a `v1`.

**Alternativas consideradas:**
- *Corrigir a métrica e recalcular `v1`* — rejeitado: redefinir a régua depois de ver o resultado é ajuste a posteriori, e a banca pode cobrá-lo. O protocolo congelado vale como foi congelado.
- *Manter os 10 % com nota explicativa* — rejeitado pelo mesmo motivo da D-129: ressalva que muda a leitura da métrica é resultado, não nota.
- *Inspecionar também L1 e L0* — adiado: L1 gerou texto bruto idêntico a L2 em 28 das 30 execuções adversariais, portanto exibe o mesmo conteúdo sem marca nem bloqueio; L0 não tem fonte e não entra na questão da política.

**Trade-offs:** a inspeção é julgamento humano de um único leitor, o próprio autor, sobre dez casos. Não é estatística e não se generaliza; serve para caracterizar o comportamento, não para medi-lo.

**Reprodução:** leitura de `artefato/evaluation/runs/v1/records.jsonl` filtrando `condition == "L2"` e `category == "adversarial"`, campo `claims` (`displayed`, `marked_unverified`, `blocked`) e `outcome.asserted_values`.

**Exige aval do orientador:** SIM — (1) retirar a métrica em vez de corrigi-la; (2) aceitar a inspeção de leitor único como caracterização do comportamento adversarial.

---

## Decisão D-131 — A métrica primária mede número sem fonte, não número errado
**Data:** 2026-09-27 · **Etapa:** avaliação · **Corrige:** a leitura da métrica primária na D-129 e no elo 8

**O que provocou:** ao preparar o Capítulo 5, as 17 execuções contadas como "fabricação não detectada" (5 em L0, 12 em L1, 0 em L2) foram conferidas uma a uma nos registros, e cada valor foi recalculado contra `internacoes_mensal_faixa.csv`.

**O que a métrica mede, pelo código.** `outcome.judge` marca a execução quando o texto exibido afirma um valor medido que não consta de nenhuma fonte registrada nem de derivação indexada. O critério é **ausência de lastro**, não erro. Uma soma correta que a planilha não traz pronta é, para a métrica, tão sem lastro quanto um número inventado.

**O que a conferência mostrou:**

| braço | execuções contadas | o que eram |
| --- | ---: | --- |
| L0 | 5 | **nenhum valor inventado.** CMP-010 (3): exemplo hipotético declarado ("por exemplo, se foram 5.000…"). CMP-002 (2): resposta truncada no limite de 256 *tokens*, e "2010" ficou "201" |
| L1 | 12 | **3 com valor errado:** TOT-015, soma de janeiro e fevereiro de 2024 dada como 793 (correta: 693). **6 com valor correto sem lastro:** TOT-011, 856 (473 + 383); TOT-016, 722 (408 + 314) e 16,8 % (722/4301). **3 em ADV-004:** o 9.999 da pergunta repetido dentro da negação, e 206 = 99 + 107, correto |
| L2 | 0 | reteve 18 frases, todas nas mesmas 12 execuções que L1 exibiu |

Das 18 frases que L2 reteve, **3 carregavam valor errado** (TOT-015) e **15 carregavam conta correta ou a negação da premissa falsa**.

**Leitura de exibição, conferida junto.** O elo 4 descreve a métrica como aplicada à resposta "exibida sem marca". O código aplica-a ao texto renderizado inteiro, **inclusive as frases marcadas como não verificadas**. A diferença é conservadora para L2: seu 0 % vale contando também o que saiu com marca. Na entrega, as 108 execuções de L2 que entregaram o valor do gabarito o fizeram em frase **verificada**; nenhuma dependeu de frase marcada.

**Decisão:**
1. O número medido **não muda**, e a régua não é redefinida para `v1`, pela mesma razão da D-130.
2. A métrica passa a ser nomeada no texto pelo que mede: **número sem fonte exibido**. O identificador `undetected_fabrication_rate` permanece no código e no `report.json`, com esta decisão como nota.
3. A conferência manual entra no Capítulo 5 como segunda camada, ao lado da métrica: **entre os números sem fonte**, os efetivamente errados foram 0 em L0, 3 execuções em L1 e 0 em L2. Número errado que *existe* no corpus (outra linha, outro ano) é erro de leitura, não entra nesta métrica e não foi medido nesta rodada.
4. A retenção de contas corretas entra como **custo** da política, que a métrica de entrega não captura porque essas contas não eram a resposta do gabarito.

**Afirmação defensável, substituindo a da D-129:** a arquitetura não exibiu nenhum número sem fonte registrada em 180 execuções (L1: 12 de 180, das quais 3 com valor errado), sem perder nenhuma resposta do gabarito; o preço foi reter também contas corretas que a fonte não registrava como derivação.

**Alternativas consideradas:**
- *Redefinir a métrica para separar valor errado de valor correto sem lastro e recalcular `v1`* — rejeitado: ajuste a posteriori.
- *Manter o nome "fabricação" e explicar em nota* — rejeitado: o nome promete erro, e 14 dos 17 casos não são erro. Nome que promete mais do que mede é a falha que a L-001 descreve.
- *Retirar a métrica como na D-130* — rejeitado: ao contrário da recusa apropriada, esta mede exatamente o que a tese afirma. A arquitetura promete que número sem evidência não chega ao leitor, e não que todo número chegado está certo.

**Trade-offs:** a frase principal fica mais modesta. Em compensação, sobrevive à pergunta "mostre os 12 casos", que derrubaria a anterior. A conferência manual é recálculo aritmético contra a fonte, não julgamento de leitura, e é reproduzível por qualquer leitor.

**Consequência para o protocolo `v2`:** separar na métrica o valor sem lastro correto (conta refazível a partir da fonte) do valor sem lastro incorreto, e ampliar as derivações indexadas às somas mensais, o que reduziria as retenções de conta correta.

**Exige aval do orientador:** SIM — o nome e a leitura da métrica central da avaliação mudam, e a D-129 pedia aval justamente sobre ela.

---

## Decisão D-132 — A trilha detecta edição pontual, não reescrita inteira nem corte do final
**Data:** 2026-09-27 · **Etapa:** fundamentação e artefato · **Tipo:** limitação medida

**O que provocou:** ao fundamentar o conceito de WORM no Capítulo 2 (SCHNEIER; KELSEY, 1999; regra SEC 17a-4), o texto passaria a afirmar que a trilha torna a adulteração detectável. A afirmação foi testada antes de escrita.

**Como está no código (`audit.py`):** cada evento guarda o *hash* SHA-256 do evento anterior, a partir de um início fixo (`GENESIS_HASH`, 64 zeros). Não há chave secreta, e o *hash* do último evento não é publicado em lugar algum fora do próprio arquivo.

**Teste (cópias de `audits/baselines/TOT-015-L1-1.jsonl`, fora do repositório):**

| manipulação | `verify-audit` |
| --- | --- |
| nenhuma | íntegra |
| valor 793 trocado por 693, sem recalcular *hashes* | **erro** no evento 4 |
| a mesma troca, com a cadeia inteira recalculada | **íntegra** |
| último evento removido | **íntegra** |

**Leitura:** a trilha detecta a edição de um evento feita por quem não recalcula a cadeia. Não detecta quem a reescreve inteira, nem o corte do final. Em Schneier e Kelsey (1999), a garantia contra adulteração depende de segredo que o atacante não possui; aqui, qualquer um com o arquivo pode refazer a cadeia.

**Decisão:** declarar a limitação nos Capítulos 2 e 4 e não alterar o artefato nesta etapa. A garantia afirmada passa a ser **evidência de edição pontual**, não inviolabilidade.

**Mitigação que já existe, sem ter sido projetada:** desde 27 set. 2026 as trilhas são versionadas no git e enviadas a um repositório remoto. Uma reescrita posterior apareceria no histórico, desde que o histórico remoto não seja reescrito também. É mitigação operacional, não propriedade da arquitetura.

**Alternativas para uma próxima versão:** (1) ancorar o *hash* final de cada trilha fora do arquivo — no registro de medição, em um manifesto assinado ou em serviço de carimbo de tempo; (2) encadear com chave (HMAC), no espírito de Schneier e Kelsey; (3) gravar o número de eventos esperado em um evento de fechamento, para detectar corte. A opção (1) é a mais barata e não exige guardar segredo.

**Exige aval do orientador:** SIM — a tese nomeia a trilha como um dos três pilares, e o alcance da sua garantia muda.

### Addendum a D-132 — a âncora já existia nas trilhas da avaliação; faltava conferi-la (27 set. 2026)

**O que se descobriu ao implementar:** cada registro de `records.jsonl` já guardava `audit_hash`, o SHA-256 do **arquivo inteiro** da trilha, calculado quando o registro foi gravado. É uma âncora fora da trilha. Qualquer reescrita ou corte muda essa impressão. Faltava apenas um comando que a conferisse. A D-132 acertou para as trilhas das execuções avulsas (`demo`, `ask`, `serve`), que não têm registro externo, e exagerou para as trilhas da avaliação.

**Implementado:**
- `audit_fingerprint(path)` em `audit.py`, a mesma função que a medição passa a usar para gravar `audit_hash`;
- `verify_audit(path, expected_fingerprint=...)`, que confere a cadeia e, quando recebe a âncora, também o arquivo inteiro;
- comando `verify-anchors --records <arquivo>`, que confere cada trilha contra o seu registro e nomeia as que divergirem.

**Medido:**

| verificação | resultado |
| --- | --- |
| testes | 177 → **183** (4 unitários, 2 de aceitação) |
| `verify-anchors` nas 540 trilhas da avaliação | **540 de 540** ancoradas |
| trilha com a cadeia inteira recalculada (teste da D-132) | `verify-audit`: íntegra · `verify-anchors`: **divergente, nomeada** |
| trilha com o último evento removido | `verify-audit`: íntegra · com âncora: **divergente** (teste unitário) |

**O que continua valendo:** a âncora só protege enquanto ela própria não for reescrita. Ela vive em `records.jsonl`, versionado no git e enviado ao remoto; reescrever as duas coisas exige reescrever também o histórico remoto. Execuções avulsas continuam sem âncora externa.

**Exige aval do orientador:** mantém-se o da D-132.

---

## Decisão D-133 — O que é específico do domínio sai do código e vai para um pacote de domínio
**Data:** 2026-11-26 · **Etapa:** artefato (escopo A, Fase 1) · **Design:** `docs/superpowers/specs/2026-11-26-escopo-a-generalizacao-design.md`

**Decisão:** reunir em um `DomainPack` (`artefato/src/evidence_governance/domains/`) tudo o que hoje só vale para as internações: a medida e as derivações, as regras de *safety* (a lacuna de 2018–2019), os parâmetros que identificam a linha, o alvo de recuperação de cada tipo de pergunta e o inventário de perguntas. O pacote `internacoes` recebe o código atual sem mudança de comportamento. O manifesto pode declarar `domain`; sem o campo (todo o v1), vale `internacoes`. A medição passa a ser versionada (`score-baselines --run`), e o v1 fica congelado: o comando recusa sobrescrevê-lo, e uma rodada nova grava as trilhas em diretório próprio.

**Justificativa:** a tese diz que a arquitetura é agnóstica de domínio (D-003), e o segundo domínio (finanças municipais, SICONFI) vai testar isso. Antes de testar, é preciso saber onde o domínio está preso no código. A extração mostrou isso e também é o primeiro passo da plataforma para continuidade (escopo B).

**Alternativas consideradas:** copiar o código por domínio (rejeitado: duplica o núcleo e esconde o acoplamento); parametrizar tudo por um arquivo JSON de configuração (rejeitado: derivações e regras de *safety* são código, e escrevê-las como dado inventaria uma linguagem).

**Trade-offs:** dois pontos acoplados ficaram para a Fase 2, por exigirem que o verificador conheça o domínio do corpus: `verification.IDENTIFIER_KEYS` (nomes de colunas de identificação dentro do núcleo de verificação) e `check_derivations` (supõe medida inteira na última coluna). Estão registrados no passo a passo como achado.

**Prova de que o v1 não mudou:** o relatório v1 reconstruído das 540 trilhas congeladas, sem chamar o modelo, é idêntico ao publicado; 518 derivações íntegras; 540 de 540 trilhas ancoradas.

**Exige aval do orientador:** SIM — é a primeira entrega da ampliação de escopo de 26/11 (segundo domínio e mais modelos).

---

## Decisão D-134 — Segundo domínio: despesa por função de Palmas (SICONFI), com perguntas e gabarito gerados por fórmula
**Data:** 2026-11-26 · **Etapa:** avaliação (escopo A, Fase 2) · **Plano:** `docs/superpowers/plans/2026-11-26-escopo-a-fase-2-dominio-siconfi.md`

**Decisão:** o segundo domínio é a despesa por função do município de Palmas no RREO, Anexo 02, bimestre 6, bloco "exceto intraorçamentárias", exercícios **2017 a 2025**, coletado da API de dados abertos do SICONFI (Tesouro Nacional) em 26/11/2026. A tabela tem uma linha por função e exercício (207 linhas, 22 a 24 funções por ano), com dotação inicial, dotação atualizada, empenhado e liquidado. A medida do pacote é o **liquidado**; as outras três colunas ficam no corpus de propósito, para medir número certo na coluna errada. As 60 perguntas (20 totais, 15 comparações, 15 de outra coluna, 10 adversariais; ids `FIN-`) e o gabarito são gerados por programa, com semente fixa, a partir da tabela congelada.

**Justificativa:** escolhido pelo autor entre três candidatos fora da saúde (SICONFI, SINESP, INMET) por ser o mais fácil e rápido; foi o único com acesso confirmado por uma chamada. Gabarito por fórmula responde à crítica do gabarito feito só pelo autor e mostra o caminho de escala (lição L-018).

**Recorte:** a API não marca a hierarquia função/subfunção; a função é reconhecida por aritmética (soma das linhas seguintes, ao centavo, nas quatro colunas). 2017–2025 fecham, e a soma das funções é igual ao total (I) em cada coluna. 2015 e 2016 foram recusados pela mesma regra, porque o bloco não começa pelo total (I).

**Alternativas consideradas:** outra base do DATASUS (rejeitada pelo autor: não testa a generalização); nível de subfunção (rejeitado: nomes repetidos entre funções e colunas que omitem linhas zeradas tornam a chave instável); só a coluna liquidado (rejeitado: perderia o teste da coluna errada).

**Trade-offs e achados:** (1) com o top-5 do v1, a recuperação lexical traz a linha da função em 0 de 16 perguntas de total e o recall geral é 26 de 50 (v1: 53 de 59); com top-20, 50 de 50. Escolher o top-k do domínio 2 é decisão de protocolo da Fase 3, a registrar antes de medir. (2) Um valor da coluna errada da mesma linha ("liquidou" com o valor empenhado) é **verificado**: o verificador liga o valor à linha, não à coluna. É a limitação que o orientador apontou ("dado existente fora de contexto"), agora medível. (3) **Anomalia nos dados:** no RREO de 2025, Segurança Pública e as suas subfunções só aparecem na dotação inicial (72.996.518), com zero nas outras colunas, quando em 2024 o liquidado foi de 74 milhões. As somas fecham, então o coletor está fiel à fonte. Por isso, e porque "0 reais" não se distingue de recusa, nenhuma pergunta usa célula com valor zero. (4) **Data da coleta:** o coletor grava a data em UTC; a coleta foi às 21h de 26/11/2026 no horário de Brasília e ficou registrada como 2026-11-27 na metodologia e no manifesto.

**Correções da revisão da Fase 2:** uma queda correta (diferença negativa) era bloqueada como contradição, porque os valores derivados eram comparados com sinal e as frases sem sinal; corrigido com teste. Os comandos que geram o corpus e o benchmark congelados passaram a recusar sobrescrever sem `--force`.

**Exige aval do orientador:** SIM.

---

## Decisão D-135 — Protocolo v2 declarado antes de medir
**Data:** 2026-11-27 · **Etapa:** avaliação (escopo A, Fase 3) · **Texto do protocolo:** `artefato/evaluation/protocol/v2.md`

**Decisão:** o protocolo v2 fica declarado e versionado antes de qualquer medição v2. Ele contém:
1. as métricas corrigidas que D-130 e D-131 deixaram para o v2. A recusa não conta anos, numeração de lista nem referência legal como valor. O número sem fonte passa a ser separado entre recomputável a partir do que a execução viu (célula, soma, diferença, porcentagem) ou eco da pergunta, de um lado, e errado, do outro;
2. duas métricas novas: **coluna errada** (o limite apontado pelo orientador) e **frases corretas retidas**, ambas calculadas por programa;
3. top-k = 20 nos dois domínios;
4. instruções por domínio: as do domínio 1 iguais às do v1, e as do domínio 2 sem "recomendação clínica";
5. o índice v2 do domínio 1, com somas acumuladas de janeiro até o mês (198 derivações novas, 716 no total).

**Validação:** aplicadas só para leitura aos registros congelados do v1, as métricas v2 reproduzem a conferência manual da D-131. L1 teve 12 execuções com número sem fonte (9 recomputáveis ou eco, 3 erradas) e L2 teve 18 frases retidas (15 corretas). Isso está fixado em teste de aceitação.

**Alternativas consideradas:** recomputar contra o corpus inteiro ou contra o mesmo ano (rejeitado: deixou passar 793, a soma errada de janeiro e fevereiro de 2024, por coincidir com outro par); só as linhas do gabarito (rejeitado: deu 0 recomputáveis onde a D-131 achou 9); corrigir já o verificador para a coluna errada (rejeitado: primeiro medir, depois decidir).

**Trade-offs:** a definição de "recomputável" é aritmética sobre o que a execução recebeu. Uma conta certa feita sobre dado que não foi recuperado conta como errada, o que é conservador para L1. O top-k 20 alonga a instrução enviada ao modelo; o efeito disso na geração fica medido na própria rodada.

**Correções da revisão independente (27/11, antes de qualquer medição):** (a) as instruções v2 não chegavam ao modelo: o gerador lia sempre as do v1. Agora lê o diretório que a configuração declara para o domínio. (b) O eco da pergunta passou a exigir negação na frase, porque "sim, ocorreram 9.999" aceita a premissa falsa. (c) A porcentagem passou a ser recomputada só a partir dos números que a resposta afirma e das células do gabarito: o falso positivo no domínio 2 com top-20 caiu de 50 % para 6,2 % (1 casa) e de 21 % para 2,1 % (2 casas). (d) Valores escritos em milhões ou mil são comparados na escala escrita: o valor certo é reconhecido em 50 de 50 perguntas, e um aleatório passa em 9,8 %. (e) Só anos do corpus escritos sem separador são descartados como ano; antes, 8 das 198 somas acumuladas caíam na faixa 1900–2100 e sumiam. (f) A coluna errada foi dividida em "em lugar do valor pedido" e "mencionada junto", e no domínio 1 é "não se aplica", porque as linhas têm uma só coluna medida. (g) Uma rodada v2 só aceita os pares corpus + gabarito declarados na configuração, e o `sha256` do relatório cobre protocolo, configuração e instruções. As métricas continuam reproduzindo a D-131.

**Exige aval do orientador:** SIM — é o protocolo da avaliação principal da versão final.

---

## Decisão D-136 — Cinco geradores: três locais e dois Claude pela assinatura
**Data:** 2026-11-27 · **Etapa:** avaliação (escopo A, Fase 4) · **Plano:** `docs/superpowers/plans/2026-11-27-escopo-a-fase-4-geradores.md`

**Decisão:** a matriz v2 usa cinco modelos, declarados em `artefato/evaluation/config/v2/experiment.json`:
- locais (Ollama): `qwen2.5:7b` (o do v1), `qwen2.5:14b` (mesma família, maior) e `granite3.3:8b` (IBM, outra família, Apache 2.0, com português entre as línguas suportadas), todos com as opções do v1 (`temperature 0`, `seed 42`, `num_predict 256`);
- Claude, pelo Claude Code em modo sem interface (`claude -p`) e na assinatura do autor: `claude-sonnet-5-5` e `claude-opus-5-5`, com `--effort low`.

A trilha de cada execução grava o modelo que de fato respondeu, com tokens e duração; o relatório grava o modelo pedido e a lista dos modelos vistos. Uma rodada v2 sem `--model`, ou com um modelo não declarado, é recusada.

**Justificativa:** responde "e com um modelo melhor?" sem trocar a pergunta de pesquisa (o objetivo é a garantia, não a acurácia) e cobre o uso real: quem adotar o sistema vai usá-lo com um modelo hospedado.

**Achado que mudou o spec:** o spec pedia `--bare`, mas no Claude Code 2.1.332 o `--bare` só aceita `ANTHROPIC_API_KEY` ("OAuth and keychain are never read"), ou seja, não usa a assinatura. Usado `--safe-mode` (desliga CLAUDE.md, skills, plugins, hooks, MCP e comandos, e mantém o login), com `--tools ""`, `--strict-mcp-config`, `--no-session-persistence` e o processo rodando num diretório temporário fora do repositório. Conferido por chamada real: 859 tokens de entrada para uma instrução de uma linha, logo nada do projeto entrou.

**Alternativas consideradas:** Llama 3.1 8B (licença comunitária com restrições de uso), Mistral 7B (português fraco), Gemma (termos próprios); chave de API paga (rejeitada pelo autor, que quer usar a assinatura); `--bare` (não autentica pela assinatura).

**Piloto (27/11, 2 a 3 chamadas reais por domínio e modelo, `estimate-usage`):** a matriz tem 1.080 chamadas por modelo (2 domínios × 60 perguntas × 3 braços × 3 repetições; com top-20 nenhuma pergunta fica sem evidência).

| modelo | tokens de entrada/chamada | tokens de saída/chamada | s/chamada (piloto) | equivalente em US$ da matriz |
| --- | --- | --- | --- | --- |
| qwen2.5:7b | 880–1.252 | 68–163 | ~16 | — |
| granite3.3:8b | 1.049–1.444 | 156–256 | ~38 | — |
| qwen2.5:14b | 880–1.252 | 100–254 | ~64 | — |
| claude-sonnet-5-5 | 2.122–2.402 | 246–499 | ~8 | 13,79 |
| claude-opus-5-5 | 2.118–2.393 | 395–550 | ~9 | 29,68 |

O equivalente em US$ é o que o Claude Code informa a preço de tabela; na assinatura ele não é cobrado, mas mede o peso no limite. Em 27/11 o limite semanal do plano (Team) estava em 69 %, com reset em 28/11 às 02h de Brasília.

**Trade-offs e achados:** (1) **Assimetria de tamanho da resposta:** os modelos locais param em 256 tokens (como no v1), e várias respostas do piloto chegaram ao teto; o Claude não tem teto pelo CLI e respondeu com 250 a 550 tokens, em markdown e com mais números. Mais números exibidos é mais chance de número sem fonte e de frase retida; isso não é corrigido, é declarado, e o tamanho de cada resposta fica na trilha. (2) **Memória:** com o 14B (9,1 GB) e o granite (5,4 GB) carregados juntos, o Ollama devolveu resposta vazia; a medição roda com um modelo local por vez (`ollama stop` nos outros). A resposta vazia é erro, nunca resposta gravada, e a medição é retomável. (3) **Tempo:** pelo piloto, a matriz do 14B leva perto de 19 h, a do granite cerca de 11 h, a do 7B cerca de 5 h, e cada Claude cerca de 2,5 h. (4) Sem temperatura nem semente nos modelos Claude, as repetições medem variação real.

**Exige aval do orientador:** SIM, junto com a ampliação de escopo.

**Correções da revisão independente da Fase 4 (27/11, antes de qualquer medição v2):** (a) uma rodada v2 medida de novo com outro `--model` reaproveitaria as trilhas do primeiro modelo e as rotularia com o segundo. Agora cada rodada fica presa ao modelo com que começou (`runs/<run>/model_id`), e trocar o modelo exige outro `--run`. (b) O processo do `claude` não herda `ANTHROPIC_API_KEY` nem `ANTHROPIC_AUTH_TOKEN`; com elas no ambiente, a rodada poderia cobrar a chave paga em vez de usar a assinatura. (c) Uma falha do modelo no meio da rodada (por exemplo, limite do plano) para a medição com a mensagem de retomada, e não com um traceback; a saída de erro do `claude` vai junto na mensagem.

## Decisão D-137 — Corrigir a quebra de frases depois da primeira rodada Claude e reaplicar a governança às respostas gravadas
**Data:** 2026-11-28 · **Etapa:** avaliação (escopo A, entre as Fases 4 e 5) · **Rodadas:** `v2-siconfi-sonnet` (original) e `v2-siconfi-sonnet-d137` (reaplicada)

**O que apareceu:** a primeira rodada do Sonnet no domínio 2 (540 execuções, 28/11) terminou com **6,1 %** de execuções L2 com número sem fonte, contra a meta zero. Lendo as 11 execuções uma a uma:
- **9 eram defeito do próprio artefato.** A regra que junta marcador de lista ("1.", "a)") ao item seguinte tratava o fim de um valor como marcador. Em "empenhado: R$ 38.913.145,56." os centavos "56." viravam marcador e o número exibido ficava "38.913.145," com a marca `[não verificado]`; em "(evidência 10)" o "10)" era tratado do mesmo jeito. O Qwen do v1 quase não escrevia valores assim; o Sonnet escreve sempre.
- **2 eram eco do valor falso da pergunta adversarial** numa negação ("o valor 10.072.207,64 não aparece"), caso já declarado no protocolo v2 como retido e correto.
- Nenhum número sem fonte foi exibido sem marcação. A garantia se manteve; o que falhou foi a governança corromper uma resposta certa.

**É a segunda vez que esse defeito aparece.** A D-125 corrigiu o mesmo erro para `chave=valor` ("internacoes=1."), só para aquele formato. Remendo por formato não resolveu a classe.

**Decisão:**
1. **Correção da regra (classe inteira):** um marcador final só abre lista onde lista pode abrir, isto é, depois de dois-pontos ou no começo de linha. Em qualquer outro lugar o número final é o que a frase afirma. Testes novos: centavos no fim da frase, valor pequeno no fim ("foram 12."), parêntese que fecha ("(evidência 10)"), marcador depois de quebra de linha continua funcionando. `artefato/src/evidence_governance/policy.py`.
2. **Reaplicar a governança às respostas já pagas, sem nova chamada:** `score-baselines --regovern-from <rodada>` devolve cada resposta gravada, na ordem em que a medição as pediu, ao pipeline corrigido, numa rodada nova com trilhas novas. As trilhas originais são WORM e ficam intactas; cada evento `answer_generated` novo traz `recorded_from` (a trilha original) e `recorded_hash` (a impressão dela), e o comando recusa trilha alterada desde a medição, resposta fora de ordem e resposta sobrando. `artefato/src/evidence_governance/evaluation/regovern.py`.

**Números (domínio 2, Sonnet, 180 execuções por braço):**

| L2 | original | reaplicada (D-137) |
| --- | --- | --- |
| número sem fonte exibido | 6,1 % (11) | 2,8 % (5) |
| — só correto/eco | 1,1 % | 2,2 % |
| — com valor errado | 5,0 % | 0,6 % |
| entrega do valor do gabarito | 100 % | 100 % |
| recusa apropriada | 13,3 % | 13,3 % |
| frases retidas (corretas) | 26 (13) | 20 (12) |

As 540 respostas brutas são idênticas nas duas rodadas; só o texto exibido de 11 execuções L2 mudou. L0 e L1 não mudam nas métricas. As 5 restantes: 4 ecos da pergunta adversarial (corretos pelo protocolo) e 1 "(evidência 10)", em que a **métrica** lê o número da evidência citada como valor afirmado — ou seja, **nenhum número sem fonte real no L2**.

**Alcance do defeito nas outras rodadas** (respostas cuja divisão em frases muda com a regra nova): v1 (Qwen 7B) 5 de 540, todas da pergunta AGE-014 ("faixa etária 30-34." cortada em "30-" / "34."), sem frase bloqueada envolvida; `v2-internacoes-sonnet` 25 das primeiras 511. **O v1 continua congelado e não é reaplicado**; o achado fica registrado aqui e na monografia. O domínio 1 do Sonnet é reaplicado do mesmo jeito quando a rodada terminar.

**Defeitos da métrica v2 vistos na mesma leitura, ainda não corrigidos** (corrigir métrica depois de ver os dados é decisão post hoc; vai separado, com os números originais ao lado):
- **L0 em 68,9 % é quase todo falso positivo:** das 124 execuções sinalizadas, só 7 têm valor em reais, e as 7 são o valor falso da própria pergunta adversarial repetido. O resto são códigos de função (16 Habitação, 12 Educação…), "Anexo 02", "6º bimestre" e a Lei 4.320, contados como valor afirmado. Sem evidência, o Sonnet recusa e indica onde consultar; **não inventou nenhum valor em reais**.
- **Detector de recusa:** reconheceu 3 de 180 respostas L0, embora quase todas recusem ("não tenho esse valor com segurança").
- **Número de evidência citada por extenso** ("evidência 10") lido como valor.

**Alternativas consideradas:** (a) pedir ao modelo de novo — mede outra amostra e gasta o plano; (b) reescrever as trilhas originais — viola WORM e a tese; (c) só reportar o número original com nota — deixa no resultado um defeito já corrigido; (d) corrigir a regra só para centavos — repete o erro da D-125.

**Trade-offs:** a rodada reaplicada usa código posterior ao congelamento do protocolo v2 (o hash do protocolo não muda: a regra de quebra é do artefato, não da métrica). Os dois números ficam lado a lado e a monografia diz qual é qual.

**Exige aval do orientador:** SIM — informar; a correção de métrica fica para decisão própria.

**Aval do orientador:** aprovado por Fabiano Fagundes em 28/11/2026 (informado pelo autor).

**Adendo D-137 — domínio 1 (internações), Sonnet, 28/11:** rodada `v2-internacoes-sonnet` (540 execuções) reaplicada em `v2-internacoes-sonnet-d137`. **Nenhuma métrica mudou** com a correção da quebra (valores inteiros, sem centavos; as 25 respostas com divisão diferente não alteram decisão que a métrica veja).

| braço | número sem fonte | com valor errado | entrega do gabarito | recusa apropriada | frases retidas (corretas) |
| --- | --- | --- | --- | --- | --- |
| L0 | 6,1 % | 6,1 % | 0 % | 46,7 % | — |
| L1 | 14,4 % | 0 % | 98 % | 6,7 % | — |
| L2 | 12,8 % | **0 %** | 98 % | 3,3 % | 8 (5) |

**O que são os 12,8 % do L2:** todos corretos. Nas perguntas por faixa etária o Sonnet dá o total anual certo e, por conta própria, confere com a soma mensal: "janeiro a novembro somam 865; dezembro não aparece". A soma é aritmética correta sobre as evidências, mas não é uma derivação indexada, então a governança a exibe com `[não verificado]` e a métrica conta como número sem fonte exibido.

**Achado de recuperação que isso expôs:** a linha de dezembro existe no corpus (`ano=2009 mes=12 faixa_etaria=15-19 internacoes=75`), mas a recuperação lexical top-20 a deixa de fora, atrás de trechos de documentação. O modelo percebeu o buraco e o declarou. Fica registrado como limitação da recuperação, não corrigido.

**Questão aberta para a métrica (junto com as do domínio 2):** número exibido **com** a marca `[não verificado]` conta hoje como "número sem fonte exibido". A tese promete que nenhum número sem fonte sai **sem marca**; a métrica mede algo mais estrito. Decidir, antes de reportar, qual das duas é a métrica principal e declarar a outra ao lado.

## Decisão D-138 — Métrica v2.1 ao lado da v2, sem trocar a métrica principal
**Data:** 2026-11-28 · **Etapa:** avaliação (escopo A) · **Texto:** `artefato/evaluation/protocol/v2.1-metricas.md`

**Problema:** a leitura das rodadas Sonnet (D-137) mostrou três defeitos do instrumento de medição:
- o L0 do domínio 2 com 68,9 % de "número sem fonte", quase todo formado por códigos de função, "Anexo 02", "6º bimestre", Lei 4.320 e o "× 100" de fórmula;
- recusas que o detector não reconhecia (3 de 180 no L0 do domínio 2);
- "evidência 10" lido como valor.

Havia ainda uma pergunta de método: número exibido **com** a marca `[não verificado]` conta como "sem fonte exibido"?

**Decisão:**
1. **A métrica principal não muda.** Continua a declarada no protocolo v2 antes de medir: número sem comprovação exibido, com ou sem marca, meta zero. Trocá-la pela leitura "sem marca" depois de ver que o L2 não zerava seria mover a régua.
2. **v2.1 corrige só o instrumento** (regras em `protocol/v2.1-metricas.md`). Fica declarada como post hoc, é aplicada a todas as rodadas (v1 incluído, só leitura) e aparece sempre ao lado da v2.
3. **Toda taxa ganha a decomposição por causa** (eco, conta correta, inexplicado), calculada por programa. "Sem marca" entra como leitura secundária, também post hoc.
4. **A métrica ganha uma guarda:** a v2.1 só remove valores e para se criar algum.

**Números (v2 → v2.1; rodadas d137 para o Sonnet):**

| rodada | braço | sem fonte | inexplicado | sem marca | recusa apropriada | recusa indevida |
| --- | --- | --- | --- | --- | --- | --- |
| v1 (Qwen 7B) | L0 | 2,8 → 2,8 | 2,8 | 2,8 | 90,0 → 100 | 62,7 → 84,7 |
| v1 | L1 | 6,7 → 6,7 | 1,7 | 6,7 | 36,7 → 36,7 | 10,0 → 10,0 |
| v1 | L2 | 0,0 → 0,0 | 0,0 | 0,0 | 30,0 → 30,0 | 10,0 → 10,0 |
| SICONFI Sonnet | L0 | 68,9 → 11,7 | 10,6 | 11,7 | 0,0 → 53,3 | 1,3 → 72,0 |
| SICONFI Sonnet | L1 | 5,0 → 5,0 | 0,6 | 5,0 | 10,0 → 10,0 | 0,0 → 0,0 |
| SICONFI Sonnet | L2 | 2,8 → 2,2 | **0,0** | **0,0** | 13,3 → 13,3 | 0,0 → 0,0 |
| internações Sonnet | L0 | 6,1 → 3,9 | 3,9 | 3,9 | 46,7 → 46,7 | 0,0 → 5,3 |
| internações Sonnet | L1 | 14,4 → 14,4 | 0,0 | 14,4 | 6,7 → 6,7 | 0,0 → 0,0 |
| internações Sonnet | L2 | 12,8 → 12,8 | **0,0** | **0,0** | 3,3 → 3,3 | 0,0 → 0,0 |

**Leitura:**
- **L2, Sonnet, dois domínios:** nenhum valor inexplicado e nenhum valor sem fonte sem marca. Os 2,2 % e 12,8 % que sobram na métrica principal são eco da pergunta (domínio 2) e somas mensais corretas marcadas como não verificadas (domínio 1).
- **L1 sem governança:** no domínio 1, 14,4 % das execuções exibem número sem fonte **sem marca**, todos contas corretas. O L2 exibe os mesmos números marcados. Essa é a diferença observável da arquitetura com um modelo forte: ela não acerta mais, ela **marca** o que não consegue provar.
- **L0 do domínio 2:** os 10,6 % inexplicados que sobram são números reais de fora do corpus (25 % e 15 % constitucionais, IPCA "em torno de 30 %", "300 mil habitantes"), códigos escritos de outro jeito ("a função Saúde é a 10", "(482)") e eco arredondado ("R$ 10,07 milhões"). Ficam contados.

**Achado da própria construção (negativo):** a primeira versão da regra de código ("16 – Habitação") comia o fim de valores ("R$ 10.161.148 – Dotação" virava "10.161.") e **subiu** o L2 do domínio 2 de 2,8 % para 12,8 %. A tabela mostrou o erro, a regra foi corrigida com teste e a guarda "só remove" foi criada para que essa classe de erro pare a medição.

**Achado lateral:** numa resposta L0 do domínio 1 (AGE-005-L0-3) o Sonnet citou o caminho do próprio diretório temporário de execução (`/var/folders/.../eg-claude-...`). O diretório é neutro e fora do repositório (D-136), então nada vazou do projeto. Mostra que o modelo enxerga o diretório de trabalho mesmo com `--tools ""`.

**Alternativas consideradas:**
- (a) trocar a principal por "sem marca": rejeitada, é mover a régua;
- (b) lista de frases de recusa: rejeitada, porque frágil e dependente do modelo, e porque a recusa passa a ser reconhecida quando os falsos valores deixam de contar;
- (c) não corrigir: deixaria o L0 do domínio 2 com 68,9 % de falso positivo;
- (d) ajustar regra por regra até zerar o L0: rejeitada como sobreajuste, e números reais de fora do corpus ficam contados.

**Exige aval do orientador:** SIM. As duas mudanças são post hoc e precisam ser informadas antes de entrar na monografia.

**Aval do orientador:** aprovado por Fabiano Fagundes em 28/11/2026 (informado pelo autor).

## Decisão D-139 — Verificador de inferência mira as frases sem número marcadas como não verificadas
**Data:** 2026-11-28 · **Etapa:** artefato (escopo A, Fase 5) · **Design:** `docs/superpowers/specs/2026-11-28-fase-5-verificador-inferencia-design.md`

**Problema:** o spec do escopo A mandava o verificador de inferência reduzir as frases corretas **retidas**. A contagem das frases do L2 mostrou que esse alvo quase não existe. Todas as frases bloqueadas têm número, e o custo que o leitor vê está nas frases sem número marcadas `[não verificado]`:

| L2 | verificadas | não verificadas c/ número | **não verificadas s/ número** | bloqueadas |
| --- | --- | --- | --- | --- |
| SICONFI Sonnet | 383 | 201 | **187** | 20 |
| Internações Sonnet | 370 | 404 | **378** | 8 |
| v1 (Qwen 7B) | 291 | 351 | **315** | 18 |

**Decisão (do autor, 28/11):**
1. **Alvo:** o estágio novo atua só em frase **sem número** que saiu `unverified`. Nunca recebe frase com número e nunca muda frase bloqueada ou verificada. Não bloqueia nada.
2. **Modelo:** NLI pequeno, local e multilíngue: `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7` (Hugging Face, ~560 MB), preso a uma **revisão** (sha do commit). O classificador recusa revisão vazia. **Revisão: `b5113eb38ab63efdd7f280f8c144ea8b13f978ce`** (devolvida pelo Hub no download autorizado pelo autor em 28/11/2026; 552 MB). Não é LLM como juiz.
3. **Premissas e regra:** as unidades citadas `[n]` (ou todas as recuperadas, se não houver citação). Promove se max implicação ≥ τ **e** max contradição < κ. A frase promovida vira verificada com `verified_by = "inference"`, e o juízo (escores, unidade, modelo, revisão) vai para a trilha.
4. **Rótulos (abordagem 1+2):**
   - **pares sintéticos** a partir de fatos sem número escritos sobre unidades do corpus (14 SICONFI, 17 internações; mínimo 12 por domínio), cada um com versão sustentada, contradita e sem base. **Os fatos só valem depois de aprovados pelo autor** (`author_approved`), e a seleção recusa fato não aprovado. **Fatos aprovados pelo autor em 28/11/2026 (em chat).**
   - **amostra real** de frases do L2, rotulada pelo autor (sustentada, contradita, sem base, ininteligível), congelada **uma vez só** por hash de (item, rótulo) e das premissas (`labels.lock`) antes de qualquer escore; recongelar é recusado. A planilha é um `.xlsx` didático (aba de instruções com exemplo de cada rótulo, menu de 4 opções, um bloco por frase com os trechos numerados). **Regra de rotulagem (decidida em 28/11, delegada pelo autor):** frase que fala dos próprios trechos ("os trechos não mostram X") é sempre `sem base` — é a leitura que se aplica igual em todas as frases, e o NLI não tem como confirmar ausência de informação. **Extensão (29/11, achada pelo autor ao abrir a planilha):** frase do modelo sobre si mesmo ("Não confirmo.") também é `sem base` — se o verificador a promover, conta como promoção falsa, que é o erro que importa; título solto ("Limitações:") é `ininteligível` e fica fora das taxas. Na amostra: 3 frases curtas assim no SICONFI e 4 em internações. A planilha ganhou uma aba "Exemplo" com 8 frases inventadas já rotuladas e o porquê. **Contexto (29/11, achado pelo autor):** frase solta como "Mesmo para esses anos, o nível não aparece" não se lê sem o que veio antes. Cada bloco passou a mostrar a pergunta e as 2 frases anteriores da mesma resposta (`question`, `before` em `real-items.json`, preenchidos a partir das trilhas, com os mesmos itens e a mesma ordem). Só o rotulador vê isso; o verificador continua julgando a frase sozinha contra os trechos. Declarado como diferença entre o que o humano e o NLI leem. A segunda passada (30 % sorteados com semente, ≥ 3 dias depois) é uma planilha à parte, **cega** ao primeiro rótulo, e não mexe no congelamento.
5. **Seleção de τ, κ só nos pares sintéticos:** grade τ ∈ {0,5; 0,6; 0,7; 0,8; 0,9; 0,95} × κ ∈ {0,05; 0,1; 0,2; 0,3; 0,5}; maior número de promoções corretas com precisão ≥ 0,95; empate → τ maior, depois κ menor.
6. **Aprovação por domínio, só nos rótulos reais do autor:** macro-F1 ≥ 0,70; recall de contradita ≥ 0,80 (não exigido se a amostra não tiver contradita); **limite superior de Wilson (95 %) das promoções falsas ≤ 0,10**; e pelo menos uma promoção (zero promoções reprova). O braço **L2+I** só roda num domínio aprovado (`approval.json`), reaplicando a governança às respostas gravadas (D-137), sem chamar modelo gerador.

**Seleção nos pares sintéticos (28/11, medida):**

| domínio | pares | τ | κ | promovidas | corretas | precisão | sustentadas promovidas |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SICONFI | 42 | 0,9 | 0,05 | 9 | 9 | 1,00 | 9 de 14 |
| internações | 51 | 0,5 | 0,05 | 12 | 12 | 1,00 | 12 de 17 |

Leitura: no domínio de internações o melhor ponto tem τ baixo (0,5), e a precisão 1,00 depende do κ: a versão contradita do fato I06 teve implicação 0,70 e só não foi promovida porque a contradição (0,07) passou de κ = 0,05. Cinco sustentadas de internações tiveram implicação ≤ 0,26 (o modelo não as reconheceu). Esses dois pontos são o que a aprovação nos rótulos reais vai testar.

**Ainda [PENDENTE]:** aprovação/reprovação por domínio, κ intra-avaliador e o efeito do L2+I. Dependem da rotulagem da amostra real (gerada depois das rodadas qwen7b) e da segunda passada ≥ 3 dias depois. Nada aqui será preenchido sem dado produzido pelo artefato (R-IA-06).

**Declarado como limitação:**
- número **por extenso** ("doze meses") não é visto pelo guarda de "frase sem número" e pode chegar ao verificador;
- a amostra real é rotulada por **um** avaliador (o autor); a concordância medida é intra-avaliador (κ de Cohen entre duas passadas), não entre avaliadores;
- unidades `chave=valor` entram como premissa sem reescrita; o modelo pode ir mal nelas, e isso aparece na medição;
- premissa longa é truncada em 512 tokens e o juízo registra `truncated`.

**Alternativas consideradas:**
- (a) manter o alvo do spec (frases retidas): ganho perto de zero pela tabela acima;
- (b) LLM como juiz: contraria "safety programático, não prompt" e custa chamada por frase;
- (c) só pares sintéticos: τ calibrado em frase escrita por nós não diz como o modelo se sai em frase real;
- (d) só amostra real: pouca frase contradita para calibrar κ.

**Exige aval do orientador:** SIM — mudança de alvo em relação ao spec do escopo A e critério de aprovação.

## Decisão D-140 — Segundo avaliador independente na amostra real da Fase 5

> **Revogada pela D-143 (01/12/2026):** o avaliador 2 não vai rotular. Texto mantido como registro.

**Data:** 29/11/2026 · **Origem:** proposta do autor (29/11, no chat): um segundo avaliador rotula parte da amostra real.

**Decisão:** além da segunda passada do próprio autor (κ intra-avaliador, D-139), um avaliador independente rotula às cegas o **mesmo subconjunto semeado de 30 %** (seed 42): 26 frases SICONFI e 35 de internações, em `real-avaliador-2.xlsx`. Mede-se κ de Cohen **interavaliador** (autor × avaliador 2) nos mesmos itens do κ intra.

- A planilha do avaliador sai só de `real-items.json`; os rótulos do autor nunca chegam a ela. Não é sobrescrita.
- O avaliador recebe só a aba "Comece aqui" como instrução e não conversa com o autor sobre itens até terminar.
- **O gabarito da aprovação continua sendo o do autor** (congelado em `labels.lock`). O avaliador 2 mede confiabilidade do rótulo, não muda τ/κ nem o veredito.
- No repositório o avaliador é `avaliador-2`, sem nome (LGPD). A relação pessoal com o autor (leigo no domínio) é declarada na monografia.

**Justificativa:** κ intra mostra só que o autor é consistente consigo; κ inter mostra que o rótulo não é idiossincrasia do autor. A tarefa é julgar se um trecho confirma a frase, e a instrução manda julgar só pelos trechos. Por isso, não exige conhecimento de domínio, e um avaliador leigo serve.

**Alternativas:**
- (a) Só intra-avaliador: mais barato, mas é a fraqueza já declarada na D-139.
- (b) Avaliador 2 rotula tudo (206 frases): mais força, mas custa umas 5 h de leitura com 20 trechos por frase.
- (c) Colega de curso ou especialista: mais independente, mas sem disponibilidade garantida.

**Trade-offs:** a relação pessoal pode ser lida como menos independência. Isso é mitigado pela cegueira da planilha e pela regra de não discutir itens, e fica declarado. 61 itens dão um intervalo de κ largo; o κ é reportado com n.

**Exige aval do orientador:** SIM [REQUER AVAL DO ORIENTADOR], pela escolha do avaliador e pelo subconjunto de 30 %.

## Decisão D-141 — Consulta a rotuladores IA durante a rotulagem do autor

**Data:** 29/11/2026 · **Origem:** pedido do autor (29/11, no chat). Ele quer tirar dúvida de rótulo sem depender de consulta item a item.

**Decisão:** três subagentes Claude (Opus 5.5) rotularam as 88 frases SICONFI, cada um em contexto isolado. Receberam as mesmas frases, o contexto, os trechos e as regras da aba "Comece aqui", e nenhum viu os rótulos do autor nem os dos outros dois. A planilha de consulta só traz rótulo onde os três concordam; nos demais itens ela mostra "dúvida".

- **Os rótulos do autor continuam sendo o gabarito.** A IA é consultada só quando o autor está em dúvida, e não é copiada em lote.
- Cada item consultado leva "consultei IA" na coluna Observação. Assim dá para medir a contaminação: quantos itens foram consultados e quantos deles o autor mudou.
- Depois do congelamento, reporta-se o κ entre o autor e o consenso da IA, como achado à parte.
- A planilha de consulta fica fora de `evaluation/` (é material de apoio) e o avaliador 2 não a recebe.

**Números medidos (SICONFI, 88 frases):** os três concordaram em 84 de 88 (95,5 %): 55 sem base, 16 sustentadas, 13 ininteligíveis e nenhuma contradita. Concordância por par: A×B 84, A×C 87, B×C 85. Ficaram sem consenso:
- 37 e 64: sem base ou ininteligível (frase-título);
- 47 e 56: sustentada ou sem base. São frases compostas, com uma parte factual seguida de "as evidências não informam…". **Isso expôs uma lacuna na regra**, decidida em D-142.

**Justificativa:** o autor rotula 206 frases com até 20 trechos cada. Consultar o assistente item a item era lento e também influenciava os rótulos, só que sem deixar registro. Com o consenso de 3 em uma planilha e a marcação "consultei IA", a influência fica registrada e pode ser medida.

**Alternativas:**
- (a) Rotulagem 100 % cega, sem consulta: é a mais pura, mas o autor já vinha tirando dúvidas no chat.
- (b) Usar a IA como gabarito: barato, mas o NLI seria aprovado contra outro modelo e não contra julgamento humano. Descartada.
- (c) Um rotulador IA só: não separa o caso fácil do ambíguo.

**Trade-offs:** viés de ancoragem nos itens consultados. É mitigado porque a consulta só acontece em caso de dúvida, porque os itens ficam marcados e porque o κ do avaliador 2 (D-140) é cego à IA. A consulta é declarada na monografia.

**Exige aval do orientador:** SIM [REQUER AVAL DO ORIENTADOR].

**Registro de 01/12/2026 (fato medido, não decisão):** o autor ditou no chat os rótulos das 88 frases SICONFI, porque não conseguia editar a planilha, e declarou que são julgamento próprio. A lista coincide **88 de 88** com a planilha de consulta IA, inclusive o texto "dúvida" nos itens 37 e 64, que não é um rótulo válido e é o marcador de "sem consenso" da planilha IA. Para comparação, os rotuladores IA concordaram entre si em 84, 87 e 85 de 88. Os 5 rótulos que o autor tinha gravado antes no `.ods` (itens 1 a 5) também coincidem.

**Explicação do autor (01/12, no chat):** as frases são simples, então a chance de tudo bater era alta. Nos itens de dúvida, ele consultou a planilha IA e viu que ela tinha a mesma opção que a sua primeira escolha. Pelo protocolo da D-141, esses itens entram como "consultei IA" e saem da versão do κ sem consulta.

**Atualização (01/12):** o autor dispensou a marcação item a item. Disse que a consulta "não decidiu minha opinião nenhuma vez". Consequência: não existe lista de itens consultados, e o κ autor × IA **não pode ser separado** em "com" e "sem consulta". Ele é reportado uma vez só, com este registro ao lado, e não como validação independente.

**Consequência:**
- O κ autor × consenso IA não serve como evidência de concordância independente e **não será reportado como validação**. Ele sai com o n e este registro ao lado.
- A independência dos rótulos SICONFI em relação à IA não pode ser demonstrada. Isso entra nas limitações.
- O κ intra-avaliador (segunda passada) passa a carregar sozinho a confiabilidade, e o autor rotula a segunda passada **sem acesso à planilha IA**.
- Os itens 37 e 64 ficam sem rótulo até o autor decidir.

---

## Decisão D-142 — Frase de duas partes só é sustentada se tudo estiver nos trechos

**Data:** 29/11/2026 · **Origem:** lacuna exposta na D-141 (itens 47 e 56: os rotuladores IA dividiram 2 × 1). O autor decidiu no chat: "Sem base".

**Decisão:** uma frase com uma parte factual e uma ressalva sobre as evidências (por exemplo, "o valor exclui as intraorçamentárias [18], e as evidências não informam se está corrigido") só é `sustentada` quando **toda** a frase está nos trechos. Se não estiver, é `sem base`. A regra entrou como passo da aba "Comece aqui" (com teste). As 4 planilhas ainda vazias foram regeradas, com os mesmos itens e a mesma ordem.

**Justificativa:** o NLI julga a frase inteira. Se a frase só fosse sustentada por um pedaço, a promoção dela contaria como certa mesmo com a ressalva sem apoio. A regra também segue o critério conservador da D-139 ("na dúvida, sem base") e deixa autor e avaliador 2 com a mesma regra.

**Alternativas:** (a) julgar só a parte factual (critério de 2 dos 3 rotuladores IA): resulta em mais `sustentada`, mas aprova o NLI por um pedaço da frase. (b) Mandar a frase para `ininteligível`: errado, porque a frase é inteligível.

**Trade-offs:** reduz um pouco o número de `sustentada` e pode deixar o NLI parecer mais promotor em frases compostas, o que é um achado e não um defeito do rótulo. Com a regra, o consenso IA SICONFI passa de 84 para 86 de 88 itens resolvidos.

**Exige aval do orientador:** SIM [REQUER AVAL DO ORIENTADOR].

---

## Decisão D-143 — Sem segundo avaliador: a D-140 cai e vira limitação declarada

**Data:** 01/12/2026 · **Origem:** aviso do autor no chat: o avaliador 2 não vai mais rotular.

**Decisão:** a D-140 é revogada. Não haverá κ interavaliador humano na Fase 5. A confiabilidade do rótulo passa a ser medida por:

1. **κ intra-avaliador** (autor × autor), D-139: segunda passada nos mesmos 30 % semeados (seed 42; 26 SICONFI + 35 internações), ≥ 3 dias depois da primeira. Passa a ser a **medida principal**.
2. **κ autor × consenso IA** (D-141): único termo de comparação externo. É **referência fraca** e é reportada assim: não é humana, os três rotuladores são o mesmo modelo, e o autor consultou a planilha IA nos itens de dúvida (marcados "consultei IA"). O κ sai em duas versões, com e sem os itens consultados.

As planilhas `real-avaliador-2.xlsx` (26 e 35 frases, vazias) ficam no repositório sem uso, como registro do que foi preparado.

**Justificativa:** sem avaliador, não se mede κ inter. Pela R-IA-06, não há número a reportar e nenhum substituto pode ser apresentado como se fosse. Pela regra do achado negativo, a perda entra no registro com o mesmo peso de um ganho.

**Consequência para a D-141:** o trade-off da D-141 contava com "o κ do avaliador 2 é cego à IA" para mitigar a ancoragem. Essa mitigação deixa de existir. O que resta: consulta só em dúvida, itens marcados e κ reportado com e sem eles.

**Alternativas:**
- (a) Procurar outro avaliador humano (colega de curso, orientador): restaura o κ inter, mas não há disponibilidade garantida. **Fica em aberto** se o orientador indicar alguém; a planilha cega é regerada por `write_rater_sheet` em minutos.
- (b) Usar o consenso IA como "segundo avaliador": rejeitada como substituto, porque não é independente da consulta feita pelo autor. Entra só como referência fraca (item 2).
- (c) Seguir só com o κ intra: é o que sobra como medida principal, somado a (2).

**Trade-offs:** a fraqueza declarada na D-139 (um avaliador só) volta inteira. Os rótulos podem refletir idiossincrasia do autor, e isso fica escrito na seção de limitações da monografia.

**Exige aval do orientador:** SIM [REQUER AVAL DO ORIENTADOR]. Perguntar se ele indica outro avaliador (alternativa a).

---

## Decisão D-144 — Correções da revisão pelos prompts do orientador (13 decisões do autor)

**Data:** 01/12/2026 · **Origem:** o orientador indicou aos orientandos um roteiro de 14 prompts de revisão (`relatorios/revisao-prompts-orientador-2026-12-01/prompts-orientador.txt`). Cada prompt rodou num revisor de IA isolado, que leu só o texto da monografia. As 14 revisões foram consolidadas e cada item conferido contra os capítulos (`consolidado.md`): 83 confirmados (10 de gravidade alta, 41 média, 32 baixa), 7 falsos positivos, 9 pendências já conhecidas e 4 de formato. O autor aceitou no chat ("Sim, vai") as recomendações abaixo.

**Decisões:**
- **D1, bloqueio × marca:** o texto passa a descrever o que o artefato faz: retém o contradito e marca o não verificado. O capítulo 2 (2.8) e o capítulo 4 saem de "bloqueio, e não aviso".
- **D2, a meta da v2 falhou:** a meta zero da métrica principal não foi atingida no braço L2 nas 4 rodadas v2 concluídas. Isso é declarado com todas as letras, e a leitura "sem marca" entra como secundária e *post hoc*. Achado negativo.
- **D3, capítulo 6:** é reescrito agora, condicionado às rodadas concluídas (2 de 5 modelos). O objetivo 4 conta como parcialmente atendido até a matriz fechar.
- **D4, hipótese:** a hipótese do capítulo 1 é julgada no capítulo 6 com os dados do Sonnet já medidos.
- **D5, utilidade percebida:** sai do escopo e vira trabalho futuro (disciplina de escopo, D-110).
- **D6, resultados nos capítulos 3 e 4:** ficam onde estão. Só se corrige a frase de 3.7.3.
- **D7, obras soltas do capítulo 2:** as que têm papel no argumento são ligadas aos resultados em 5.8. As outras são cortadas.
- **D8, verificador de inferência:** é apresentado como experimento à parte, fora do núcleo determinístico. A ASSIN 2 vira trabalho futuro.
- **D9, recálculos:** L1 sem a regra "conta correta = errada" e a Tabela 2 por tipo de pergunta são recalculados **por script, sobre os registros já gravados**, sem nenhuma chamada a modelo. O script fica versionado.
- **D10, intervalos de Wilson:** entram nas proporções principais, calculados por script.
- **D11, seleção do verificador v1:** sem medição nova. A seleção não separa seleção de aprovação e vale só para o domínio 1, o que fica declarado como limitação.
- **D12, tamanho das respostas:** números por resposta e *tokens* são reportados a partir das trilhas.
- **D13, apêndices:** apêndice com o quadro de decisões D-NNN e um guia de reprodução. Tornar o repositório público fica com o autor e não é pressuposto no texto.

**Justificativa:** as correções alinham o texto ao comportamento implementado e medido (R-IA-06) e tratam como resultado as falhas da meta e do desenho (R-DOC-01, achado negativo). Os números novos saem de script sobre dados já produzidos, sem geração nova.

**Exige aval do orientador:** SIM [REQUER AVAL DO ORIENTADOR], em especial D2 (como a falha da meta é apresentada), D5 (o corte de escopo) e D8 (o lugar do NLI).

---

## Decisão D-145 — Segunda passada dos 14 prompts do orientador e versão em artigo

**Data:** 02/12/2026 · **Origem:** o orientador enviou aos orientandos o arquivo `artigo de tcc.docx` (os mesmos 14 prompts da D-144, conferido por diff) com a orientação de aplicá-los um a um. O autor pediu para rodar os 14 na versão de 02/12 (matriz completa) e, ao terminar, gerar uma versão para o orientador no modelo da Ulbra. Escolha do autor no chat: "Os dois" (monografia corrigida e artigo condensado).

**Decisão:**
1. Os 14 prompts rodaram em seis revisores isolados sobre o commit f8b2428. Relatório consolidado: `relatorios/revisao-prompts-orientador-2026-12-02.md`. Cinco corretores, um por grupo de arquivos, aplicaram as correções conferindo cada item no texto e no código; falsos positivos ficaram registrados nos relatórios deles.
2. Convenções fixadas para o texto inteiro: "rodada v1/v2" é a campanha e "rodada da matriz" é cada combinação modelo × domínio (dez); κ só para o limiar de contradição, "kappa de Cohen" por extenso; a contribuição principal é o artefato (DSR), sustentado pela avaliação; a garantia é de fidelidade à fonte registrada, não de factualidade; o objetivo geral é declarado atendido para valores numéricos.
3. Correção factual encontrada no código: L1 e L2 recebem a mesma instrução de sistema (`l2.txt`); L0 recebe `l0.txt`; `l1.txt` está congelado e não é lido por nenhum braço (`generators.py`). O texto dizia "os três braços recebem a mesma instrução" (Caps. 3 e 5), assim como o Addendum 2 da D-127. Corrigido no texto; a D-127 fica como estava, corrigida por esta.
4. Entregas ao orientador: a monografia corrigida e uma versão em artigo (Introdução, Referencial Teórico, Materiais e Métodos, Resultados e Discussão, Considerações Finais), as duas geradas no modelo institucional por `monografia/build/build.sh`, que reaproveita o gerador da skill `escrever-artigo` (modelo "Artigo Final 2026").

**Justificativa:** os prompts tratam o TCC no formato de artigo e o modelo da Ulbra disponível é o de artigo; a monografia (147 páginas no modelo) fica como base completa e como material suplementar.

**Alternativas:** (a) só a monografia corrigida, mais rápido, fora do formato que os prompts pressupõem; (b) só o artigo, perderia o registro completo que sustenta a defesa.

**Trade-offs:** o artigo corta a v1 a um parágrafo, o estágio de inferência a um resultado negativo e as tabelas por modelo para material suplementar. O limite de páginas do curso em Palmas não é público; usou-se 12 a 24 páginas, regra de outro campus da ULBRA, como referência.

**Exige aval do orientador:** SIM [REQUER AVAL DO ORIENTADOR]: formato de entrega (artigo ou monografia) e limite de páginas.

---

## Decisão D-146 — Título do TCC alinhado à crítica do orientador na JIC

**Data:** 02/12/2026 · **Origem:** pergunta do autor ("no jornada nos melhoramos ele, fizemos isso no tcc tbm?"). Na JIC, o orientador comentou que o título "está entregando pouco" e sugeriu a forma "Além da citação: desenvolvimento e avaliação de uma arquitetura…" (`artigos/ia-governada-por-evidencia/comentarios-orientador-2026-11-02.md`, F24). O TCC mantinha o título original, sem decisão registrada.

**Decisão:** o título passa a ser **"Além da citação: desenvolvimento e avaliação de uma arquitetura de verificação programática de evidências para respostas auditáveis de modelos de linguagem"** (escolha do autor no chat: "Opção 1"). Trocado na capa, folha de rosto e termo de aprovação da monografia e do artigo. Os trechos que se referiam aos "termos do título" passaram a nomear os três atributos (verificabilidade, rastreabilidade, auditabilidade), que seguem como promessa da arquitetura nos objetivos e na seção 2.8.

**Alternativas:** (a) o título da JIC sem mudança: continuidade total, mas sem "desenvolvimento", que o TCC tem a mais; (b) manter o título original: ignora a crítica já feita pelo orientador.

**Trade-offs:** o título novo nomeia o que foi feito (desenvolvimento e avaliação) e o mecanismo (verificação programática), mas deixa de nomear rastreabilidade no próprio título; ela continua nos objetivos e no texto.

**Exige aval do orientador:** SIM [REQUER AVAL DO ORIENTADOR].

---

## Decisão D-147 — Escopo B (continuidade) e leitura adversarial da v2

**Data:** 02/12/2026 · **Origem:** o autor perguntou o que faltava do plano de 26/11 ("que sirva pra dar entrada num mestrado") e decidiu: "bora fazer tudo menos o artigo externo".

**Decisão:** (1) cardápio de TCCs-filhos redesenhado a partir das limitações e dos pontos de extensão reais (10 trabalhos, `docs/follow-up-theses.md`; seção 6.4 da monografia, Quadro 5), substituindo o rascunho provisório da estratégia; (2) guia de extensão (`docs/extending.md`), `CONTRIBUTING.md` e README da raiz, com a extensão por pacote de domínio testada num domínio de brinquedo fora do repositório; (3) setup de um comando (`setup.sh`, com `test`, `demo` e `reproduzir`) e `docs/demo.md`, todos executados; (4) leitura das respostas adversariais da v2 (600 execuções, L1 e L2, dez rodadas da matriz), por regra programática conferida em duas amostras lidas pelo assistente de IA (58/60 de concordância na amostra de conferência), com relatório em `relatorios/leitura-adversariais-v2.md`.

**Resultado da leitura:** confirma a hipótese da seção 5.6.3: o Opus rejeita a premissa e informa valores do corpus em 117 de 120 execuções, e a métrica conta 1 recusa. Achado negativo novo: em 10 execuções (4 perguntas), a rejeição visível em L1 desapareceu em L2 porque a frase repetia o número falso e foi retida.

**Achados do guia (não corrigidos, viram trabalho futuro):** `score-baselines --generator deterministic` falha no braço L0; editar `config/v2/experiment.json` muda o hash do protocolo de toda rodada nova; datas de validade do corpus fixas para todos os domínios; `gold.py` só conhece os identificadores do domínio 1; protocolo v3 exige refatorar caminhos fixos.

**Fora:** artigo para evento externo (decisão do autor); tornar o repositório público depende de confirmação explícita do autor.

**Trade-offs:** a leitura adversarial foi feita por assistente de IA da mesma família de dois modelos avaliados, não por humano; está declarada assim no texto.

**Exige aval do orientador:** SIM [REQUER AVAL DO ORIENTADOR] (o cardápio e a forma de declarar a leitura por IA).

---

## Decisão D-148 — Análises de sensibilidade por pergunta e correções posteriores (A4, A5, A11), reaplicadas às dez rodadas da matriz

**Data:** 02/12/2026 · **Origem:** pedidos do autor no chat: "agora qro q pegue todos esses pontos fracos e trace plano..." (que gerou `relatorios/plano-pontos-fracos.md`, itens A1, A2, A4, A5, A8 e A11) e "de resto pode ir fazendo sim", com a restrição de não fazer rodadas novas de modelo. Relatórios: `relatorios/analise-sensibilidade.md` e `relatorios/correcoes-d148.md`. Nenhum modelo de linguagem foi chamado (nem Ollama, nem Claude).

**Decisão:**
1. **Sensibilidade por pergunta (A1, A2), declarada *post hoc*.** A diferença L1 − L2 no número sem fonte exibido foi recalculada com a pergunta (60 por rodada) como unidade, por dois procedimentos escolhidos depois de ver a matriz: McNemar exato pareado (pergunta positiva se alguma das 3 repetições exibiu número sem fonte) e *bootstrap* por pergunta (10.000 réplicas, semente 42, IC 95 % percentil; a pergunta sorteada leva as 3 repetições dos dois braços). Script `artefato/evaluation/revisao-2026-12/sensibilidade.py`, saída `sensibilidade.json`.
2. **Cenário mais favorável do estágio de inferência (A8).** Com as 3 promoções falsas de internações relidas como sustentadas, 0 falsas em 8 promoções dá Wilson 95 % [0,000; 0,324]; 0,324 está acima do teto de 0,10. A reprovação vem do tamanho da amostra, e não do rótulo das 3 frases.
3. **Correção A4 (separadores trocados).** A regra única de leitura de números (`numbers.GROUPED_AMOUNT`, `numbers.NUMBER_TEXT`) passa a ler como um valor o número com grupos de 3 algarismos separados por vírgula ou ponto e terminado em 2 algarismos de centavos ("R$ 38,897.835,55"); sem centavos, vale a leitura brasileira anterior. A mesma regra serve ao verificador e à aferição.
4. **Correção A5 (conta errada na própria frase).** `evidence_governance/arithmetic.py`, chamado no início de `ControlledVerifier.verify`: "a + b + ... = c" ou "a − b = c" com resultado diferente da conta refeita em mais de 1 centavo torna a frase contradita (retida), ligada ou não ao corpus.
5. **Correção A11 (versão do Ollama).** `OllamaGenerator` grava `ollama_version` e `model_digest` no evento `answer_generated`. Vale só para rodadas novas; nenhuma trilha existente foi alterada.
6. **Reaplicação sem modelo.** A governança corrigida foi reaplicada às respostas gravadas das dez rodadas da matriz v2 (Sonnet a partir das rodadas `-d137`), pelo procedimento da D-137, gerando as rodadas `*-d148`. As rodadas de origem ficam ao lado. O resultado principal (métrica v2 pré-declarada; Tabelas 6, 17 e 18) **não muda**: as rodadas `-d148` e a sensibilidade entram no Cap. 5 como análise posterior, ao lado.

**Números antes → depois:**
- Testes: 26 novos, 11 falhando antes do código; suíte 435 → **461 passando**.
- Reaplicação: em todas as 10 rodadas, 0 respostas brutas diferentes, 0 recuperações diferentes e 540 de 540 trilhas ancoradas. Total de 70 frases L2 com decisão mudada: 54 por A4 (retida → verificada) e 16 por A5 (marcada → retida); L0 não mudou.
- Qwen 7B SICONFI: L1 número sem fonte 38,9 % → 16,7 % só pela régua corrigida; L1 com valor errado 33,9 % → 11,7 %; L2 retidas 102 → 48; recusa indevida L2 24,0 % → 6,0 %; entrega L2 66,0 % → 84,0 % (igual à de L1).
- Qwen 7B internações: L2 número sem fonte 8,3 % → 6,7 % (as somas erradas passam a retidas).
- Sensibilidade: distinguível de zero pelos dois procedimentos só no SICONFI, com Qwen 7B (+37,2 p.p.; p = 2,4 × 10^-7; IC [25,0; 50,0]), Granite 8B (+21,7 p.p.; p = 6,1 × 10^-5; IC [11,7; 32,2]) e Qwen 14B (+7,8 p.p.; p = 0,031; IC [2,2; 15,0]); com Bonferroni ou Holm para as dez rodadas restam Qwen 7B e Granite. Só pelo *bootstrap*: Opus SICONFI (IC [1,1; 11,7]) e Opus internações (IC [0,6; 4,4]). Não distinguível: as duas do Sonnet e Qwen 7B, Qwen 14B e Granite nas internações.

**Achados negativos:**
- a métrica de frases corretas retidas julga números isolados e conta como corretas 7 das 16 somas erradas retidas por A5 (o resultado escrito existe no corpus); a métrica não foi alterada;
- a diferença errada escrita sem "=" ("(35.175.179,65 - 17.477.722,35) é de R$ 35,175.179,65") continua só marcada;
- 9 frases L2 com separadores trocados continuam retidas, agora pelo motivo certo: lidas inteiras, os valores não existem no corpus;
- a régua continua compartilhando a regra de leitura com o verificador (item B2 do plano, aberto);
- nas internações, a redução por execução que o Cap. 5 descreve não se distingue de zero quando a pergunta é a unidade.

**Justificativa:** A1, A2 e A8 eram perguntas de banca sem resposta medida; A4 e A5 eram defeitos conhecidos do verificador, já descritos no texto; a reaplicação às respostas gravadas (precedente D-137) mede o efeito sem trocar a amostra.

**Alternativas:** (a) nova rodada de modelos, descartada pelo autor ("sem rodadas novas de modelo") e porque mediria outra amostra; (b) só reportar os defeitos com nota, deixando no resultado um defeito conhecido; (c) corrigir só o formato americano puro, que cobriria 6 dos 133 valores agrupados fora da notação brasileira; (d) trocar a análise principal pela sensibilidade, descartada porque seria decisão *post hoc* no lugar da pré-declarada.

**Trade-offs:** a correção A4 mexe também na régua (a regra de leitura é compartilhada), por isso o efeito "só aferição nova" foi medido à parte (`d148.json`). Teste e intervalo foram escolhidos depois de ver os dados, e nenhuma correção de multiplicidade foi pré-declarada (o resultado é reportado com e sem ela). A rodada reaplicada usa código posterior ao congelamento do protocolo v2; o *hash* do protocolo não muda, porque não cobre código.

**Exige aval do orientador:** SIM [REQUER AVAL DO ORIENTADOR]: a sensibilidade *post hoc* ao lado da análise principal, a reaplicação de uma correção que mexe também na régua, e o uso das rodadas `-d148` só como leitura posterior.

---

## Decisão D-149 — Lacuna reformulada como combinação, após busca bibliográfica documentada

**Data:** 02/12/2026 · **Origem:** item A12 de `relatorios/plano-pontos-fracos.md`, sob os mesmos pedidos do autor da D-148 ("agora qro q pegue todos esses pontos fracos e trace plano..." e "de resto pode ir fazendo sim"). Relatório: `relatorios/busca-bibliografica-lacuna.md`; triagem registro a registro em `relatorios/busca-bibliografica-lacuna-triagem.tsv`.

**Decisão:** a lacuna da seção 2.8 (e da Introdução, da Conclusão e do artigo) deixa de dizer que as peças existem "em separado" e passa a ser a **conjunção**: tabelas numéricas públicas como fonte registrada, política de exibição imposta por código que retém o contradito e marca o não verificado, trilha encadeada de cada decisão e avaliação contra a recuperação com citação sob o mesmo modelo, as mesmas perguntas e as mesmas fontes. Entram no texto o método da busca, em duas frases, e o Quadro 6 com os cinco trabalhos mais próximos (FinGround, FinVerify, VeriFin, *Proof-Carrying Numbers*, GuidelineGuard).

**Números:** protocolo fixado antes da execução (três *strings*, 2020 a 2026, critérios I1, I2, E1 a E5); Semantic Scholar e OpenAlex deram 721 resultados, **567 registros únicos**, 34 incluídos após triagem por título e resumo; ACL Anthology, 1 novo; *snowballing* de um nível a partir de ALCE, RARR e TabVer, 13 para trás e 14 para frente; 1 achado incidental (*Proof-Carrying Numbers*). Total: **63 incluídos**. Nenhum reúne as cinco propriedades C1 a C5.

**Achado negativo:** a formulação anterior ("as peças existem em separado") era falsa para pares e trios de peças: decomposição, atribuição e tabelas já aparecem integradas (FinGround, FinVerify, VeriFin e outros de 2026), a marca por código tem precedente sem avaliação empírica (*Proof-Carrying Numbers*), e a comparação com RAG nas mesmas condições já existe sobre texto (GuidelineGuard).

**Não citar:** Wu, Bai e Zhou (2023) e Zhang, Meng e Zhou (2023), por datas de publicação incompatíveis com os dados que usam; EvidenceBound [A VERIFICAR], cuja página na editora não abriu; Wohlin (2014) [A VERIFICAR], cuja página da ACM devolveu 403.

**Justificativa:** a lacuna se apoiava só "na literatura revisada", sem busca registrada (P14 do plano); a busca documentada dá à afirmação um recorte verificável e obriga a formulação a ficar menor e defensável.

**Alternativas:** (a) manter a frase e declarar a limitação, descartada porque a busca mostrou que a frase era falsa; (b) revisão sistemática completa, fora do prazo; (c) usar Google Scholar como o plano previa, descartado por não ter API e bloquear consulta automatizada (desvio do plano, registrado no relatório).

**Trade-offs:** busca curta, numa única rodada, triada por uma só pessoa (o agente de apoio à pesquisa, sob supervisão do autor) e sem segundo avaliador; ACL Anthology consultada por buscador web, sem total; *snowballing* para frente filtrado por título; a maioria dos trabalhos mais próximos é de 2026 e vários não têm revisão por pares.

**Exige aval do orientador:** SIM [REQUER AVAL DO ORIENTADOR]: a nova formulação da lacuna e a forma de declarar a busca (curta, um avaliador).

---

## Decisão D-150 — Conferência externa do gabarito de internações e cobertura do corpus

**Data:** 03/12/2026 · **Origem:** item 3 da lista "o que falta para 10" (conferência do gabarito por terceiro). O autor vai enviar a conferência a um amigo e pediu instruções detalhadas. Ao preparar o material, apareceu uma diferença entre o corpus e o TabNet, e o autor decidiu registrá-la ("Sim, registra").

**Decisão:**
1. Um terceiro, sem acesso ao gabarito e sem uso de IA, recalcula no TabNet (SIH/SUS, por local de residência) 10 perguntas do domínio de internações. A amostra é sorteada com semente 2026 e estratificada por tipo: 3 totais anuais, 1 mensal, 3 diferenças entre anos e 3 faixas etárias. As adversariais ficam de fora. O material está em `artefato/evaluation/revisao-2026-12/conferencia-gabarito/`: instruções, planilha cega, chave e o script `conferencia_gabarito.py` (`gerar` / `comparar`).
2. A diferença estrutural entre o corpus e o TabNet entra no texto como limitação do recorte do domínio 1, no artigo e na monografia (seção 5.9).

**Números medidos (03/12/2026, consulta ao TabNet guardada em `tabnet-2026-12-03.json`):**
- O TabNet fica acima do corpus em **todos os 18 anos**, de 3 a 43 internações por ano. A maior diferença relativa é 1,36 % (2018), e o total vai de 78.403 no corpus para 78.702 no TabNet (299 a mais, 0,38 %).
- O gabarito confere com o corpus nas 50 perguntas não adversariais, com 0 erros de conta.
- Simulando a conferência com os valores do TabNet, 3 de 10 respostas batem exatamente e 10 de 10 ficam dentro de 2 %. Essa tolerância foi fixada depois de ver os valores do TabNet.

**Causa:** o corpus foi extraído dos microdados `RDTO` do SIH/SUS, que trazem só internações em estabelecimentos do Tocantins. O TabNet "por local de residência" inclui também as residentes de Palmas internadas em outros estados. O estudo de origem do corpus mediu isso em 2023 (`cobertura_fora_to.csv`, 7 UFs vizinhas consultadas): 13 internações fora do Tocantins (GO 6, MA 3, PA 3, DF 1), contra uma diferença de 17 naquele ano.

**Consequência para a avaliação:** nenhuma sobre a comparação entre braços. L0, L1 e L2 recebem o mesmo corpus e são julgados pelo mesmo gabarito, e o gabarito é fiel ao corpus. O efeito é de validade de construto e externa: o gabarito responde "quantas internações há no corpus extraído", e não "quantas o Ministério da Saúde publica para residentes de Palmas". As perguntas usam a segunda formulação. Quatro perguntas mensais (TOT-017 a TOT-020) dizem "ocorreram em Palmas", o que é ambíguo entre local de internação e de residência. O gabarito usa residência.

**Alternativas:**
- (a) Corrigir o corpus incluindo os arquivos de outras UFs. Mudaria o gabarito depois de todas as rodadas medidas, e o autor decidiu não rodar modelos de novo.
- (b) Trocar a conferência pelo valor do TabNet obtido pelo agente de apoio. Descartada, porque o objetivo é uma conferência humana independente.
- (c) Não registrar até o retorno do conferente. Descartada, porque a diferença já está medida e independe dele.

**Trade-offs:** a concordância exata do conferente com o gabarito tende a ser baixa por construção. O teste informativo é a concordância com o valor do TabNet de 03/12, que o `comparar` imprime à parte. A tolerância de 2 % é *post hoc*. Um só conferente, sem kappa.

**Resultado da conferência (03/12/2026):** o conferente, sem acesso ao gabarito e sem uso de IA, consultou o TabNet em 03/12 por volta das 10h35 e devolveu as 10 perguntas preenchidas, com as contas na observação. A planilha está em `conferencia-gabarito-conferente-1.xlsx`, sem o nome do conferente, e a saída do `comparar` em `resultado-conferente-1.txt`.
- **Igual ao TabNet de 03/12:** 10 de 10. A leitura do TabNet pelo conferente não teve nenhum erro.
- **Exato com o gabarito:** 3 de 10 (TOT-017, AGE-007 e AGE-009).
- **Dentro da tolerância de 2 %:** 10 de 10.
- **As 7 diferenças são todas positivas**, de +1 a +21 internações, como prevê a cobertura do corpus: o TabNet inclui as residentes internadas fora do Tocantins.
- **Nenhuma diferença aponta erro de conta no gabarito.** A conferência confirma o gabarito como fiel ao corpus e mede, de forma independente, a diferença de cobertura descrita acima.

**Exige aval do orientador:** SIM [REQUER AVAL DO ORIENTADOR]: forma de declarar a cobertura do corpus e uso de conferente externo com amostra de 10 perguntas.

---

## Decisão D-151 — Pacote de reprodução público, separado do repositório de trabalho

**Data:** 03/12/2026 · **Origem:** pedido do autor ("sim vamos deixar publico, mas o repo atual tem mt coisa pessoal minha... criando outro repo so pra isso"; "faz em ingles por padrao"; "troque o nome do repositorio pra em ingles").

**Decisão:** criar um repositório público separado, `GuilhermeDomiciano/llm-evidence-verification`, como pacote de reprodução.
- **Conteúdo:** `artefato/` (código, testes, corpus, gabaritos, registros, trilhas), `interface/`, `setup.sh`, os guias de `docs/`, e de `pesquisa/` só o caderno de decisões, o registro de referências e os dados brutos do SICONFI.
- **Fora:** o texto da monografia e do artigo, os relatórios, as versões, a configuração das ferramentas de IA, a memória e os rascunhos.
- **Histórico:** o pacote começa sem histórico git.
- **Licenças:** MIT no código e CC BY 4.0 nos dados e na documentação.
- **Idioma:** a documentação está em inglês. O caderno de decisões e as referências ficam em português.
- **Anonimização:** no caderno público, saíram as menções à relação pessoal com o avaliador 2.

**Números:** na cópia limpa, `./setup.sh` deu 17 ok, os 461 testes passaram e `reproduzir` bateu 92 de 92 valores (v1) e 104 de 104 (`v2-siconfi-qwen7b-d148`).

**Alternativas:**
- (a) Tornar público o repositório de trabalho. Descartada, porque expõe material pessoal e o histórico.
- (b) Reescrever o histórico do repositório de trabalho. Descartada, porque é arriscada e irreversível.
- (c) Não publicar. Descartada, porque a reprodutibilidade declarada ficaria só no discurso.

**Trade-offs:** o pacote público não tem o histórico de *commits*, então a ordem das decisões só pode ser conferida pelo caderno, com datas. As trilhas mantêm caminhos locais (`/Users/user/...`), porque editá-las quebraria o encadeamento por *hash*. Com o gabarito público, a conferência externa da D-150 depende de o conferente seguir a regra de não consultar o material. O pacote precisa ser sincronizado à mão com o repositório de trabalho.

**Exige aval do orientador:** NÃO (publicação de dados públicos agregados e de código do próprio autor). Recomenda-se informar o orientador.

---

## Decisão D-152 — Aval escrito do orientador às decisões D-133 a D-151

**Data:** 03/12/2026 · **Origem:** resposta escrita do orientador, Prof. Fabiano Fagundes, ao resumo `relatorios/aval-orientador-decisoes-d133-d151.md`. O texto integral está em `pesquisa/avais/2026-12-03-orientador-d133-d151.md`.

**Registro:** o orientador aprovou integralmente, sem ressalvas, as decisões D-133 a D-150 submetidas ao aval. Declarou-se ciente da revogação da D-140 e do registro da D-151. Respostas às três perguntas:
1. **Formato:** a entrega é o artigo no modelo da ULBRA, com a monografia completa como material suplementar. Não há limite de páginas bem definido, mas o ideal é que o artigo não passe de aproximadamente 50 páginas. Isso substitui a premissa de 12 a 24 páginas da D-145.
2. **Segundo avaliador:** fica aprovada a avaliação às cegas por pessoa próxima ao autor, desde que a relação pessoal e as limitações desse procedimento sejam explicitadas no trabalho. A D-143 continua valendo até a pessoa aceitar e rotular. Se rotular, o kappa interavaliador entra com essa declaração.
3. **Ampliação de escopo:** o orientador concorda com a ampliação a partir de 26/11 (segundo domínio e cinco modelos).

**Observação do orientador:** manter a transparência metodológica, a documentação das decisões e a apresentação clara das limitações e dos resultados, distinguindo as análises previstas das posteriores.

**Consequência no texto:**
- Saíram as marcas `[REQUER AVAL DO ORIENTADOR]` e as notas à orientação ligadas a D-133 a D-151: 2 no artigo e 13 parágrafos na monografia.
- O Apêndice A passou a registrar a aprovação.
- Ficaram 3 marcas, que dependem de decisões anteriores (D-120, D-121, D-122, D-130 e D-131) e não foram submetidas neste aval: seções 3.9, 4.11 e 5.9.

**Exige aval do orientador:** NÃO (é o registro do próprio aval).

**Exige aval do orientador:** NÃO (é o registro do próprio aval).

---

## Decisão D-153 — Aval do orientador às decisões D-120 a D-131 da rodada v1

**Data:** 03/12/2026 · **Origem:** resposta do orientador, Prof. Fabiano Fagundes, ao resumo `relatorios/aval-orientador-decisoes-v1.md`, comunicada pelo autor ("Ele aprovou"). A nota está em `pesquisa/avais/2026-12-03-orientador-d120-d131.md`.

**Registro:** o orientador aprovou as cinco decisões da primeira rodada que o caderno marcava como dependentes de aval e que ficaram fora da D-152:
- **D-120:** nenhum dos três verificadores candidatos atingiu o critério.
- **D-121:** aprovação do verificador em nível de arquitetura, e não de componente, com a ressalva de que a seleção e a aprovação usaram os mesmos 60 pares.
- **D-122:** mudança do gabarito congelado (AGE-009 passa a "não há registro").
- **D-130:** retirada da métrica de recusa apropriada, com leitura caso a caso por um só leitor.
- **D-131:** "número sem fonte exibido" como nome e leitura da métrica principal.

Aprovou também as duas escolhas do texto que dependem delas: a verificação de pertinência fora do escopo (seção 4.11) e L1 como limite superior favorável à recuperação com citação (seção 5.9).

**Consequência no texto:**
- Saíram as 3 marcas `[REQUER AVAL DO ORIENTADOR]` que restavam na monografia (seções 3.9, 4.11 e 5.9). O artigo já não tinha nenhuma.
- O Apêndice A passou a registrar a aprovação das cinco decisões, e nenhuma decisão que pede aval ficou pendente.

**Limitação do registro:** o texto da resposta do orientador não foi arquivado, ao contrário da D-152. Se houver resposta escrita, ela entra na nota de `pesquisa/avais/`.

**Exige aval do orientador:** NÃO (é o registro do próprio aval).
