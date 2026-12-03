# Cardápio de TCCs-filhos

Este arquivo lista trabalhos de continuação que um aluno pode pegar sobre o artefato deste TCC. Ele substitui o rascunho provisório da Parte 2 de `pesquisa/avaliacao-critica-e-estrategia.md`, que era anterior ao escopo A (segundo domínio, cinco modelos, estágio de inferência).

Cada item parte de uma limitação ou de um trabalho futuro declarado na monografia (seções 4.11, 5.9, 6.2 e 6.3) ou de um componente que a disciplina de escopo deixou fora do caminho crítico (D-110). Os itens estão ordenados do mais fácil de pegar ao mais difícil. "Fácil de pegar" quer dizer: menos decisão de desenho em aberto, mais código e protocolo já prontos para reusar.

Regras que valem para todos os itens, herdadas do projeto:

- declarar métrica, critério e amostra **antes** de medir, como no protocolo v2 (`artefato/evaluation/protocol/v2.md`, D-135);
- nunca reescrever trilha gravada; quando a regra mudar, reaplicar a governança às respostas gravadas (`score-baselines --regovern-from`, D-137) e mostrar o número antigo ao lado do novo;
- registrar cada decisão no formato D-NNN e cada ciclo como passo a passo com o número antes e depois (R-DOC-01); achado negativo é resultado.

## Ponto de partida comum

Comandos conferidos em 02/12/2026, a partir de `artefato/`:

```bash
uv sync --group dev
uv run evidence-governance demo                    # VERIFICADO / NÃO VERIFICADO / BLOQUEADO
uv run evidence-governance verify-audit <trilha>   # AUDITORIA ÍNTEGRA
uv run evidence-governance verify-derivations      # DERIVAÇÕES ÍNTEGRAS: 518
uv run evidence-governance verify-derivations --corpus evaluation/corpus/siconfi-v1/manifest.json   # DERIVAÇÕES ÍNTEGRAS: 817
uv run evidence-governance verify-derivations --corpus evaluation/corpus/v2/manifest.json          # DERIVAÇÕES ÍNTEGRAS: 716
uv run evidence-governance verify-anchors --records evaluation/runs/v2-siconfi-opus/records.jsonl  # TRILHAS ANCORADAS: 540 de 540
uv run evidence-governance verify-freeze evaluation/freeze/v1/manifest.json                        # FREEZE ÍNTEGRO
uv run pytest -q
```

As respostas brutas das dez rodadas da matriz v2 (dois domínios, cinco modelos, três braços, três repetições) estão gravadas em `artefato/evaluation/runs/v2-*/`. Quase todos os itens abaixo podem ser avaliados sobre elas, sem gerar resposta nova.

## Resumo

| # | Trabalho | Área | Tamanho |
| --- | --- | --- | --- |
| 1 | Reprodutibilidade das rodadas locais | ES, dados | pequeno |
| 2 | Leitura de números: escala por extenso e citações | ES, IA | pequeno |
| 3 | Terceiro domínio pelo pacote de domínio | dados, ES | médio |
| 4 | Ligar o valor à coluna | IA, ES | médio |
| 5 | Negação e premissa falsa | IA | médio |
| 6 | Auditoria por terceiro | segurança, IHC | médio |
| 7 | Trilha com âncora externa (Merkle, carimbo de tempo) | segurança | médio a grande |
| 8 | Verificador de inferência que passe no critério | IA | grande |
| 9 | Avaliação com gestores | IHC | grande |
| 10 | Decodificação restrita (nível L3) | IA | grande |

Tamanho: **pequeno** cabe num TCC de um semestre com folga para escrita; **médio** ocupa o TCC inteiro; **grande** tem desenho em aberto e pode render mais de um trabalho. Não há prazo prometido.

---

## 1. Reprodutibilidade das rodadas locais

**Pergunta de pesquisa.** As rodadas com modelos locais (Qwen 7B, Qwen 14B, Granite 8B, com `temperature 0` e `seed 42`), regeneradas a partir da configuração declarada, produzem as mesmas respostas? Quando não produzem, quanto a diferença muda as métricas?

**Por que importa.** A monografia declara que as rodadas locais não foram regeneradas e que a trilha não grava a versão do Ollama (seções 3.7.7, 5.9 e 6.2). Sem isso, a reprodutibilidade é afirmada e não medida.

**O que já existe.**
- `evaluation/config/v2/experiment.json`: modelos, opções de geração, top-k 20, três repetições, domínios e instruções.
- `generators.OllamaGenerator`: o evento de resposta já grava `backend`, `model`, `eval_count` e `prompt_eval_count` (campo `last_call`), mas não a versão do servidor nem o *digest* da imagem do modelo.
- Rodadas originais: `evaluation/runs/v2-{internacoes,siconfi}-{qwen7b,qwen14b,granite8b}/`.
- Comando da medição: `uv run evidence-governance score-baselines --run <nova> --corpus-version siconfi-v1 --gold-version siconfi-v1 --model qwen2.5-7b`.
- Custo de máquina pelo piloto da D-136: cerca de 5 h por matriz do 7B, 11 h do Granite e 19 h do 14B, com um modelo local carregado por vez.

**O que precisa ser feito.**
1. Gravar no `last_call` a versão do Ollama e o identificador da imagem do modelo, com teste (o transporte já é injetável nos testes).
2. Escrever a comparação de duas rodadas: mesma pergunta, braço e repetição, resposta bruta igual ou diferente.
3. Regenerar ao menos uma rodada local por domínio e comparar com a original.
4. Opcional, com custo no limite da assinatura: medir o efeito da opção `--effort` dos modelos Claude, que a seção 5.9 declara não medido.

**Como avaliar.** Proporção de respostas idênticas byte a byte, por modelo e domínio. Para as diferentes, as métricas v2 e v2.1 recalculadas lado a lado com as originais. Critério a declarar antes: por exemplo, "reprodução integral" só com 100 % de respostas idênticas.

**Pré-requisitos.** Python, linha de comando, Ollama; máquina que rode o Qwen 14B (9,1 GB, D-136).

**Tamanho.** Pequeno (mais tempo de máquina que de desenho). **Área.** ES, dados.

---

## 2. Leitura de números: escala por extenso e citações

**Pergunta de pesquisa.** A regra única de leitura de números pode reconhecer valores com palavra de escala ("38,9 milhões"), faixas e referências de citação ("[14–19]", "evidência 18") e separadores fora do padrão brasileiro, sem aceitar valores ambíguos e sem afrouxar a garantia?

**Por que importa.** O verificador e a métrica compartilham essa regra (seção 5.9, instrumento compartilhado). Com o Qwen 7B no SICONFI, a recusa indevida de L2 chegou a 24,0 %, em parte por valores corretos escritos com separadores trocados (seção 5.6.2). Com o Opus e o Granite, faixas de citação e números de referência foram contados como valores sem fonte (seção 5.6.3).

**O que já existe.**
- `numbers.py` (`canonical_number`, `parse_number`): a regra única, importada pela recuperação e pela verificação.
- `verification.py` (`extract_numbers`, `CITATION_PATTERN`): o padrão de citação só reconhece "[2]", "[2, 3]" e "[2 e 3]".
- `evaluation/metrics_v2.py` (`SCALES`, `scaled_values`): a **métrica** já lê "mil", "milhões" e "bilhões" na escala escrita (D-135, item d); o **verificador** não lê.
- Testes: `tests/unit/test_numbers.py`, `tests/unit/test_metrics_v2.py`.
- Comportamento atual, conferido em 02/12/2026 com `extract_numbers`:

| Texto | Valores lidos hoje |
| --- | --- |
| `liquidou R$ 38,9 milhões em 2022 [3]` | `38.9`, `2022` |
| `faixas [14–19] e [12-14]` | `14`, `19`, `12`, `14` |
| `ponto 17 da evidência 18` | `17`, `18` |
| `R$ 38,913,145.56` | `38.913`, `14556` |

**O que precisa ser feito.**
1. Um caso de teste por classe (escala, faixa de citação, referência por extenso, separador trocado, caso ambíguo como "1,234").
2. Decidir a semântica do valor arredondado: quando "38,9 milhões" conta como comprovado por 38.913.145,56. A regra precisa ser escrita e declarada, porque arredondamento é afirmação aproximada.
3. Levar a escala para o verificador sem duplicar a regra (o comentário de `canonical_number` explica por que ela vive num lugar só).
4. Reaplicar a governança às rodadas gravadas com `score-baselines --regovern-from <rodada>`.

**Como avaliar.** Reaplicar nas dez rodadas e comparar com as originais: recusa indevida, frases corretas retidas e número sem fonte (v2 e v2.1). Critério: a leitura "sem marca" de L2 continua zero e a taxa de aceite de valor aleatório não passa de um limite declarado antes (a D-135 mediu 9,8 % para a escala na métrica; o mesmo teste serve aqui). Como a regra é compartilhada, a métrica precisa ser reportada também com a regra antiga, ou o trabalho se junta ao de uma aferição independente (seção 6.3).

**Pré-requisitos.** Python, expressões regulares, pytest.

**Tamanho.** Pequeno. **Área.** ES, IA (PLN).

---

## 3. Terceiro domínio pelo pacote de domínio

**Pergunta de pesquisa.** A diferença entre o braço que apenas cita (L1) e o governado (L2), e a ausência de número sem fonte sem marca em L2, se repetem num terceiro domínio, sem mudar o núcleo?

**Por que importa.** A generalização para outros municípios, outros domínios e dados não tabulares não está demonstrada (seção 5.9). O pacote de domínio foi desenhado para isso (seção 4.6, D-133), e o SICONFI foi o primeiro caso real.

**O que já existe.**
- `domains/base.py`: `DomainPack` com oito campos (`name`, `measure`, `derive`, `safety_rules`, `identifier_parameters`, `identifier_columns`, `needed_unit`, `questions`).
- `domains/siconfi.py` (53 linhas) como modelo e `domains/__init__.get_pack` como registro; nome desconhecido falha, sem cair em `internacoes`.
- Caminho completo do domínio 2 para copiar: `collect-siconfi`, `build-siconfi-corpus`, `build-siconfi-benchmark`, `verify-derivations --corpus ...` (README do artefato, seção "Domínio 2").
- Testes de referência: `tests/unit/test_domains.py`, `tests/acceptance/test_siconfi_end_to_end.py`.
- Variante mais curta: o mesmo SICONFI para outro município. O coletor (`evaluation/siconfi.py`) tem o ente de Palmas fixo na URL (`id_ente=1721000`); parametrizá-lo é a primeira tarefa.
- Candidatos já levantados fora da saúde e não testados: SINESP e INMET (D-134).

**O que precisa ser feito.**
1. Coletor e corpus com manifesto que declare `"domain": "<nome>"`.
2. Pacote com medida, derivações, regras de segurança das limitações da fonte e colunas identificadoras.
3. Perguntas e gabarito gerados por fórmula com semente fixa, na mesma composição do SICONFI (totais, comparações, outra coluna, adversariais).
4. Instruções do domínio em `evaluation/prompts/v2/<domínio>` e o domínio declarado em `evaluation/config/v2/experiment.json`.
5. Rodar a matriz com pelo menos um modelo local e um hospedado.

**Como avaliar.** O protocolo v2 sem mudança: número sem fonte exibido (v2 e v2.1, com decomposição por causa), coluna errada, entrega do gabarito, recusa apropriada e indevida, frases corretas retidas, intervalos de Wilson. Comparar com as Tabelas 6 e 18 da monografia. Um domínio não tabular exige rever a recuperação e as derivações e passa a ser item médio para grande.

**Pré-requisitos.** Python, coleta de API pública, estatística descritiva.

**Tamanho.** Médio. **Área.** Dados, ES.

---

## 4. Ligar o valor à coluna

**Pergunta de pesquisa.** Ligar cada valor à coluna, e não só à linha, detecta a troca de coluna sem aumentar a recusa indevida?

**Por que importa.** O verificador liga o valor à linha. No SICONFI, "liquidou X" com X igual ao valor empenhado da mesma linha sai verificado (seção 4.11, D-134). Com o Granite, 6,5 % de coluna errada foi uma dotação atualizada errada, marcada, ao lado da inicial correta (seção 5.6.3).

**O que já existe.**
- `verification.ControlledVerifier`, que localiza a linha por `_row_key`.
- O comportamento atual fixado como achado em `tests/acceptance/test_siconfi_end_to_end.py::test_finding_an_amount_from_the_wrong_column_of_the_same_row_is_also_verified`. A docstring diz que o teste deve mudar quando a correção vier.
- A métrica de coluna errada, dividida em "em lugar do valor pedido" e "mencionada junto" (`evaluation/metrics_v2.py`, testes `test_empenhado_stated_for_liquidado_is_a_wrong_column` e vizinhos).
- O corpus SICONFI tem quatro colunas medidas por linha, de propósito (D-134).

**O que precisa ser feito.**
1. Decidir como a frase aponta a coluna (verbo ou termo: "liquidou", "empenhou", "dotação atualizada") e onde esse mapa vive. O lugar natural é um campo novo no `DomainPack`, porque o vocabulário é do domínio.
2. Decidir a política: valor da coluna errada vira contradito (retido) ou não verificado (marcado).
3. Reaplicar às cinco rodadas do SICONFI com `--regovern-from`.

**Como avaliar.** Coluna errada exibida sem marca em L2 deve ir a zero; recusa indevida e frases corretas retidas não podem subir além de um limite declarado antes. A métrica de coluna errada já existe e não depende da regra nova.

**Pré-requisitos.** Python, PLN básico.

**Tamanho.** Médio. **Área.** IA, ES.

---

## 5. Negação e premissa falsa

**Pergunta de pesquisa.** O verificador consegue reconhecer que uma frase **nega** um valor, de modo que a negação correta de uma premissa falsa não seja retida, sem abrir caminho para exibir valor sem fonte?

**Por que importa.** O artefato não interpreta negação (seção 4.11). Frases como "não ocorreram 9.999 internações" são retidas por conterem o valor falso da pergunta adversarial (seção 5.6.3; na D-137, dois casos no SICONFI com o Sonnet). Modelos de inferência também tratam negação mal (GEIGER; RICHARDSON; POTTS, 2020).

**O que já existe.**
- A **métrica** já reconhece o eco negado da pergunta (`evaluation/metrics_v2.NEGATION`, D-135 item b) e o conta como correto. O verificador não tem regra equivalente.
- Perguntas adversariais: 10 por domínio, nos inventários `evaluation/questions/`.
- As respostas adversariais gravadas da v2, cuja leitura caso a caso está pendente (seção 5.9).

**O que precisa ser feito.**
1. Fazer a leitura caso a caso das respostas adversariais da v2 (entrega da pendência da monografia e banco de casos).
2. Escrever a regra de polaridade e a política: frase negativa com valor ausente da fonte passa a "não verificada" (marcada) em vez de retida, ou outra regra justificada.
3. Testes para negação simples, "não é verdade que", dupla negação e negação de outro valor.

**Como avaliar.** Reaplicar às dez rodadas. Frases corretas retidas devem cair; a leitura "sem marca" de L2 continua zero; nenhuma frase hoje retida com valor de fato errado passa a ser exibida sem marca. A pertinência (afirmação verdadeira e irrelevante) fica fora deste item.

**Pré-requisitos.** PLN, lógica básica, Python.

**Tamanho.** Médio. **Área.** IA.

---

## 6. Auditoria por terceiro

**Pergunta de pesquisa.** Uma pessoa que não construiu o artefato, só com a trilha e as ferramentas do repositório, consegue reconstituir por que cada afirmação foi exibida, marcada ou retida, e perceber uma trilha adulterada?

**Por que importa.** Rastreabilidade e auditabilidade foram exercidas só pelo autor (seções 5.9 e 6.2). É uma das três promessas da arquitetura (seção 2.8) e não foi testada no sentido próprio.

**O que já existe.**
- Trilhas JSONL encadeadas por *hash* (`audit.py`), `verify-audit` e `verify-anchors`.
- Eventos com proveniência de reaplicação (`recorded_from`, `recorded_hash`, D-137).
- `export-run` e a interface web em `interface/`, que mostra uma execução; `serve` para o modo ao vivo, só em 127.0.0.1.
- Milhares de trilhas reais nas rodadas v1 e v2.

**O que precisa ser feito.**
1. Protocolo: amostra sorteada com semente de trilhas e afirmações; tarefa de reconstituição; trilhas adulteradas plantadas em proporção conhecida.
2. Recrutamento (alunos de computação ou profissionais de controle interno), roteiro, piloto e consentimento. Verificar se o estudo precisa passar pelo Comitê de Ética em Pesquisa da instituição `[A VERIFICAR]`.

**Como avaliar.** Proporção de decisões reconstituídas corretamente, com intervalo de Wilson; proporção de adulterações detectadas; tempo por trilha; dificuldades relatadas, codificadas. Critério declarado antes da coleta.

**Pré-requisitos.** Métodos de avaliação com pessoas, noções de auditoria e de *hash*.

**Tamanho.** Médio. **Área.** Segurança, IHC.

---

## 7. Trilha com âncora externa (Merkle e carimbo de tempo)

**Pergunta de pesquisa.** Encadeamento com chave (SCHNEIER; KELSEY, 1999) ou árvore de Merkle com a raiz registrada fora do repositório torna a garantia da trilha independente do histórico do repositório? A que custo por evento?

**Por que importa.** Hoje a trilha detecta edição pontual, mas não reescrita inteira quando a impressão digital fica no próprio repositório (seção 4.11, D-132). Nas execuções avulsas não há registro externo. O núcleo de auditoria com Merkle e ancoragem foi tirado do caminho crítico pela D-110, e o núcleo em outra linguagem pela D-116.

**O que já existe.**
- `audit.JsonlHashChainAudit` (SHA-256 encadeado, sem chave), `audit_fingerprint`, `verify_audit`.
- O ponto de extensão `interfaces.AuditLog` (`append`, `verify`): uma implementação nova entra sem tocar o pipeline.
- `verify-anchors`, que confere a impressão de cada trilha contra o registro da rodada.
- Candidatos registrados em `pesquisa/referencias.md`: a biblioteca pymerkle (validada pelo título). O carimbo de tempo por RFC 3161 está no rascunho antigo e não tem referência validada `[A VERIFICAR]`.

**O que precisa ser feito.**
1. Modelo de ameaça escrito: edição pontual, truncamento, reordenação, reescrita total, reescrita do histórico do repositório.
2. Implementação atrás de `AuditLog`, com prova de inclusão e ancoragem externa periódica. Rust é opção, não requisito (D-101, D-116).
3. Compatibilidade: as trilhas atuais continuam verificáveis.

**Como avaliar.** Matriz ataque × detectado, para o encadeamento atual e para o novo, com ataques executados de fato. Custo medido sobre as 540 trilhas de uma rodada: tempo de gravação, tempo de verificação e bytes por evento.

**Pré-requisitos.** Criptografia aplicada, Python; Rust opcional.

**Tamanho.** Médio a grande. **Área.** Segurança.

---

## 8. Verificador de inferência que passe no critério

**Pergunta de pesquisa.** Um verificador para frases **sem número** consegue distinguir sustentação de proximidade de assunto e passar no critério de aprovação fixado antes de medir (D-139)?

**Por que importa.** O estágio atual, com o mDeBERTa, foi reprovado nos dois domínios por motivos opostos (seção 5.7.4). As frases sem número marcadas como não verificadas são o custo que o leitor vê da governança (880 nas três rodadas da Tabela 20).

**O que já existe.**
- `inference.py`: o protocolo `InferenceClassifier`, o `InferenceVerifier`, a guarda `numberless` e a escolha de premissas citadas. Um classificador novo entra atrás do protocolo.
- `inference_mdeberta.py`: o classificador reprovado, preso a uma revisão.
- `evaluation/inference.py`: pares sintéticos, seleção de τ e κ, congelamento de rótulos, kappa de Cohen, limite de Wilson.
- Comandos, com `uv run --group selection`: `select-inference`, `sample-inference-claims`, `freeze-inference-labels`, `sample-second-pass`, `inference-agreement`, `approve-inference`, e o braço L2+I com `score-baselines --regovern-from <rodada> --inference <domínio>`, que só roda com `approval.json` aprovado.
- Registros de aprovação atuais, para comparação:

| Domínio | τ | κ | Frases rotuladas | *Macro-F1* | Promoções / falsas | Wilson sup. das falsas |
| --- | --- | --- | --- | --- | --- | --- |
| SICONFI | 0,90 | 0,05 | 73 | 0,556 | 2 / 0 | 0,658 |
| Internações | 0,50 | 0,05 | 95 | 0,706 | 8 / 3 | 0,694 |

**O que precisa ser feito.**
1. Medir o candidato antes em pares de inferência em português, como a ASSIN 2 (REAL; FONSECA; GONÇALO OLIVEIRA, 2020).
2. Outro classificador, ou o atual recalibrado numa **terceira** amostra rotulada e congelada antes da escolha do limiar. Recalibrar sobre os rótulos atuais é proibido (seção 5.7.6).
3. Rótulos de mais de um avaliador humano, com kappa de Cohen interavaliador (a D-143 registra por que o TCC ficou sem isso).
4. Fechar a guarda de número por extenso ("doze meses", seção 5.9).

**Como avaliar.** O critério da D-139 sem mudança: *macro-F1* ≥ 0,70, *recall* de contradita ≥ 0,80 quando houver contradita, limite superior de Wilson das promoções falsas ≤ 0,10 e pelo menos uma promoção. Dimensionar a amostra para o critério: com zero promoções falsas, o limite só cai abaixo de 0,10 a partir de cerca de 35 promoções (seção 5.7.4). Aprovado, rodar o braço L2+I sobre as respostas gravadas.

**Pré-requisitos.** Aprendizado de máquina, PLN, estatística (Wilson, kappa).

**Tamanho.** Grande. **Área.** IA.

---

## 9. Avaliação com gestores

**Pergunta de pesquisa.** Para gestores de saúde e de finanças municipais, as respostas governadas, com marcas e retenções, são mais úteis e levam a confiança mais bem calibrada do que as respostas que apenas citam? A marca `[não verificado]` é entendida?

**Por que importa.** A utilidade percebida saiu do escopo (D-144, decisão D5; seção 3.7.5) e o efeito sobre decisões de gestão não foi medido (seção 6.4). A utilidade foi medida só por indicadores indiretos: entrega do gabarito, recusa indevida e frases corretas retidas.

**O que já existe.**
- Respostas gravadas dos três braços (L0, L1, L2) nas dez rodadas, que permitem montar o material sem gerar de novo.
- Gabarito por pergunta nos dois domínios, para saber se o número mostrado está certo.
- A interface em `interface/`, com `export-run`, para exibir uma execução.

**O que precisa ser feito.**
1. Desenho cego ao braço: escala de utilidade, tarefa de decisão ("este número pode ir para o relatório?"), amostra de perguntas, ordem balanceada.
2. Recrutamento de gestores, piloto, consentimento. Verificar exigência do Comitê de Ética em Pesquisa `[A VERIFICAR]`.
3. Medir a latência da governança em condição controlada, que a monografia também deixou sem medida (seção 5.9).

**Como avaliar.** Utilidade percebida por braço; acerto na decisão de usar ou não o número, comparado ao gabarito; compreensão da marca; tempo de tarefa. Hipóteses e testes declarados antes da coleta.

**Pré-requisitos.** IHC, métodos com usuários, estatística inferencial.

**Tamanho.** Grande. **Área.** IHC.

---

## 10. Decodificação restrita (nível L3)

**Pergunta de pesquisa.** Restringir a geração para que todo número escrito venha de uma evidência recuperada ou de uma derivação indexada impede o número sem fonte **antes** de ser escrito, em vez de marcá-lo depois? Com que custo em recusa e em entrega do gabarito?

**Por que importa.** Hoje L2 confere depois de gerar, e a meta zero da métrica principal não foi atingida em L2 (D-144, decisão D2). A decodificação restrita foi tirada do caminho crítico (D-110; seção 3.4) e ficou como hipótese a testar (seção 6.3).

**O que já existe.**
- A interface `interfaces.Generator` e os transportes concretos (`OllamaGenerator`, `ClaudeCodeGenerator`).
- As derivações indexadas, que dão a lista de números permitidos por pergunta (518 no índice v1 de internações, 716 no v2, 817 no SICONFI).
- O protocolo v2 e a matriz, que recebem um braço novo sem mudar as métricas.
- Candidatos de decodificação com gramática registrados em `pesquisa/referencias.md` (seção de ferramentas).

**O que precisa ser feito.**
1. Um gerador L3 que aceite só números da lista permitida, com modelo local servido por ferramenta que suporte decodificação com restrição.
2. Declarar o braço L3 no protocolo antes de medir e rodar a matriz com ao menos um modelo.

**Como avaliar.** Braço L3 contra L2 nas mesmas perguntas: número sem fonte exibido (agora com meta zero sem marca), entrega do gabarito, recusa indevida, frases retidas, tamanho das respostas.

**Pré-requisitos.** Servidores de LLM, gramáticas de decodificação, GPU provável.

**Tamanho.** Grande. **Área.** IA.

---

## Pontos de partida menores

Itens da seção 6.3 que cabem como parte de um dos trabalhos acima ou como trabalho de disciplina:

- **Intervalo para a diferença entre braços:** reamostragem por pergunta (*bootstrap*) declarada antes, sobre os registros já gravados (seção 5.6.4). Pode acompanhar qualquer item que reaplique a governança.
- **Aferição independente do artefato:** decompositor e regra de leitura de números próprios da métrica, para que um número que o verificador não lê não escape também da medição. Combina com o item 2.
- **Recuperação:** a recuperação lexical deixou fora uma linha existente do corpus atrás de trechos de documentação (D-137). `score-retrieval` mede o *recall* da recuperação.
- **Validade temporal e LGPD do Registro de Contexto:** implementadas e nunca exercidas (seção 4.11). Exigem um corpus com versões datadas e dados pessoais.
- **Agregações mensais derivadas:** somas corretas hoje marcadas ou retidas passariam a comprováveis (seção 6.3).
- **Tamanho das respostas:** mesmo teto de *tokens* entre modelos locais e hospedados (seção 5.6.5).
- **Interface para agentes externos (face MCP):** prevista no espinhaço da D-110 e retirada da entrega (seção 3.4).
- **Resolução de conflito entre fontes divergentes:** fora do caminho crítico pela D-110; precisa de um corpus com fontes que discordem.

## Origem

Rascunho anterior: `pesquisa/avaliacao-critica-e-estrategia.md`, Parte 2 (TCC-2 a TCC-9). O que mudou: o "decompositor de *claims* determinístico" saiu, porque o decompositor atual já é determinístico e o problema medido está na leitura de números (item 2); o "verificador em *ensemble*" virou o item 8, com o critério da D-139; "outro domínio" virou o item 3, com o pacote de domínio; a interface para auditores não técnicos foi absorvida pelos itens 6 e 9; entraram reprodutibilidade, coluna e negação, que só apareceram com a matriz v2.
