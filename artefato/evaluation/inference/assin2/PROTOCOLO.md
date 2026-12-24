# Protocolo: estágio de inferência na ASSIN 2 (declarado antes de medir)

**Declarado em:** 2026-12-06, antes de baixar a base e antes de pontuar qualquer par.
Nada abaixo da seção "Execução" existia quando este texto foi escrito; ela é acrescentada depois, sem alterar o que vem antes.

## 1. Por que este teste existe

O estágio de inferência (D-139) foi reprovado nos dois domínios do trabalho por um critério fixado antes de medir. Um revisor apontou que o critério era inatingível com a amostra usada: o limite superior do intervalo de Wilson (95 %) da proporção de promoções falsas tinha de ser <= 0,10, e as amostras reais só tinham 16 (SICONFI) e 13 (internações) frases sustentadas.

Conta que mostra isso: com zero promoções falsas em n promoções, o limite superior de Wilson é z² / (n + z²), com z = 1,96. Para ficar <= 0,10 é preciso n >= 9 z² = 34,57, ou seja, **pelo menos 35 promoções sem nenhuma falsa**. Com uma promoção falsa, o mínimo sobe (calculado na execução, pela mesma função `wilson_upper` do artefato). Com no máximo 16 sustentadas, o critério não podia ser cumprido por nenhum classificador, nem por um perfeito.

Este teste repete a medida numa base em que o critério é atingível.

## 2. Base

- **ASSIN 2** (referência bibliográfica [A VERIFICAR] em `pesquisa/referencias.md` antes de citar no texto): inferência textual em português do Brasil, rótulos humanos, duas classes de inferência: `Entailment` e `None`.
- **Partição de TESTE inteira.** Todos os pares da partição entram; nenhum é filtrado, removido ou reponderado.
- **Treino e validação não são usados**, nem baixados. Nada é recalibrado, ajustado ou escolhido nesta base: nem limiar, nem modelo, nem revisão, nem pré-processamento.
- Fonte: conjunto `nilc-nlp/assin2` no Hugging Face (espelho mantido pelo NILC), arquivo da partição de teste, na revisão (commit) que o Hub devolver no dia. URL, data, tamanho e sha256 ficam na seção "Execução".
- O arquivo é dado não confiável: é lido só por parser (Parquet ou XML), nada vindo dele é executado.

## 3. Mapeamento

| ASSIN 2 | artefato |
| --- | --- |
| premissa (primeira frase do par) | evidência (premissa do NLI) |
| hipótese (segunda frase do par) | afirmação (hipótese do NLI) |
| rótulo `Entailment` | sustentada |
| rótulo `None` | não sustentada |

A direção é uma só: premissa → hipótese, como na base. Cada par tem uma única premissa, então "máximo sobre as premissas" (regra da D-139) é o próprio escore do par. A nota de similaridade da ASSIN 2 não é usada.

## 4. Classificador e chamada (os mesmos do artefato)

- Modelo `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7`, revisão fixa `b5113eb38ab63efdd7f280f8c144ea8b13f978ce`.
- Chamada: `evidence_governance.inference_mdeberta.MdebertaClassifier().classify(premissa, hipótese)`, importada do pacote, sem cópia nem alteração (truncamento `only_first`, 512 tokens, softmax das três classes).
- A hipótese passa pela mesma remoção de marcadores de citação que `score_pairs` aplica (`CITATION_PATTERN`); espera-se que não mude nenhuma frase, e a contagem de frases alteradas é reportada.
- Regra de promoção, a de `evaluation/inference.py::_promoted`: **promove se implicação >= τ e contradição < κ**.

## 5. Pontos de operação congelados

Os dois pares (τ, κ) dos `approval.json` existentes, escolhidos em 28/11/2026 só nos pares sintéticos de cada domínio. Cada um é avaliado e reportado separadamente; não se escolhe o melhor dos dois.

| ponto | origem | τ | κ |
| --- | --- | --- | --- |
| A | `v1/siconfi/approval.json` | 0,9 | 0,05 |
| B | `v1/internacoes-v2/approval.json` | 0,5 | 0,05 |

## 6. Critérios (os mesmos da D-139, sem mudança)

Calculados pela função `approve` do artefato (`evidence_governance.evaluation.inference`), com `Entailment` → `sustentada` e `None` → `sem base`:

1. **macro-F1 >= 0,70** entre sustentada e não sustentada (predição "sustentada" = promovida);
2. **pelo menos uma promoção**;
3. **limite superior de Wilson a 95 % da proporção de promoções falsas <= 0,10** (promoção falsa = par promovido com rótulo `None`);
4. **detecção de contraditas >= 80 %: NÃO APLICÁVEL.** A ASSIN 2 não tem classe de contradição, então esse critério não pode ser medido aqui e não entra no veredito. Fica sem resposta nesta base.

Veredito de cada ponto: aprovado se 1, 2 e 3 valem; reprovado caso contrário. O resultado é reportado como sair, favorável ou não ao classificador.

## 7. Análise secundária (descritiva, não decide o veredito)

No artefato, só frase **sem número** chega ao classificador. A ASSIN 2 pode ter hipóteses com número. O veredito usa a partição inteira (item 2). Como leitura complementar, as mesmas contas são repetidas no subconjunto de pares cuja hipótese passa no guarda `numberless` do artefato. Essa leitura é informativa e não muda o veredito.

Também se reporta, como descrição: quantos pares foram truncados e a distribuição dos escores por classe.

## 8. Limite declarado

A ASSIN 2 são pares de frases gerais e curtas (descrições de cenas, derivadas do SICK-BR), não frases de resposta de um modelo sobre tabelas e notas metodológicas. **Aprovação aqui não aprova o estágio nos domínios do trabalho** (SICONFI e internações), onde ele segue reprovado e desligado. O que este teste responde é mais estreito: num conjunto em que o critério é atingível, com rótulos humanos de terceiros, o mesmo classificador nos mesmos limiares cumpre ou não o critério. Outros limites:

- sem classe de contradição, a parte da regra que depende de κ só é testada contra pares `None`;
- os rótulos são da base, não do autor; não há segunda rotulagem aqui;
- o modelo foi treinado em XNLI e outros conjuntos de NLI multilíngues; não se sabe se viu o SICK original em inglês, de que a ASSIN 2 deriva. Isso fica declarado como possível favorecimento do classificador.

## 9. Regras de execução

- Nenhum LLM rotula nada. Nenhum dado do projeto sai da máquina; só há download.
- Os escores por par ficam em `escores.jsonl`, para que tudo possa ser recalculado sem rodar o modelo.
- Qualquer desvio deste protocolo é registrado na seção "Execução", com o motivo.
- Se o download ou o modelo falhar, a execução para e o erro é relatado como veio. Nenhum número é preenchido sem ter sido medido (R-IA-06).

---

## Execução (acrescentada depois da medida, em 2026-12-06)

O texto acima desta linha tinha sha256 `54319d2863d0c4f277b01815085903630183e345be9577bd44b0f554aad2eb5e` antes do download (17:16, horário de Brasília). O arquivo não está em commit, então esse hash não tem carimbo externo: a ordem é atestada só pelos horários dos arquivos e por este registro.

### Download

Fonte: conjunto `nilc-nlp/assin2` no Hugging Face, revisão (commit) `0ff9c86779e06855536d8775ce5550550e1e5a2d` (última modificação informada pelo Hub: 2024-01-09). Baixado em 2026-12-06, 17:16 (-03), por `curl`, para o diretório novo e vazio `dados/`.

| arquivo | URL | tamanho | sha256 |
| --- | --- | --- | --- |
| `dados/test-00000-of-00001.parquet` | `https://huggingface.co/datasets/nilc-nlp/assin2/resolve/0ff9c86779e06855536d8775ce5550550e1e5a2d/data/test-00000-of-00001.parquet` | 157.085 bytes | `7300d08098a74175b75c5be7c04ec06a69a09857f2cf5c6dbaeff59b6fbc2557` |
| `dados/README.md` (cartão do conjunto) | `https://huggingface.co/datasets/nilc-nlp/assin2/resolve/0ff9c86779e06855536d8775ce5550550e1e5a2d/README.md` | 5.227 bytes | `397d80db02fb207f23b3640408c6f37bc2bc450651c01a9932ce352e2579d2d7` |

Treino e validação não foram baixados. O cartão do conjunto foi baixado só para confirmar a codificação do rótulo (`0` = NONE, `1` = ENTAILMENT) e o tamanho da partição (2.448 pares). O Parquet foi lido por `pyarrow`; nada vindo dos arquivos foi executado. Nenhum dado do projeto foi enviado.

### Pontuação

- Comando, a partir de `artefato/`, em primeiro plano: `HF_HUB_OFFLINE=1 uv run --group selection python -I evaluation/inference/assin2/pontuar.py pontuar` (2 min 58 s, CPU). Depois: `uv run --group selection python -I evaluation/inference/assin2/pontuar.py resultado`.
- Modelo lido do cache local, na revisão fixa `b5113eb38ab63efdd7f280f8c144ea8b13f978ce` (sem novo download). Classificador importado do pacote (`MdebertaClassifier`), sem alteração; os arquivos `inference.py`, `inference_mdeberta.py`, `evaluation/inference.py` e `verification.py` estavam sem diferença em relação ao último commit (`f5f1955`).
- Ambiente: Python 3.14.6, torch 2.13.0, transformers 4.57.6, pyarrow 25.0.1, macOS arm64.
- Saídas: `escores.jsonl` (2.448 linhas, sha256 `ae1548e3b91dc6cb3e5f298deb836b60d81be6e582a3f247b6b668649476919c`), `resultado.json`, `resultado.md`.
- τ e κ foram lidos dos dois `approval.json` pelo script, não digitados.
- As contas saem da função `approve` do artefato e de uma conta independente no script; as duas bateram.

### Resultado (resumo; detalhe em `resultado.md`)

2.448 pares: 1.224 Entailment, 1.224 None. Nenhum par truncado; nenhuma hipótese alterada pela remoção de citação.

| ponto | τ | κ | macro-F1 | promoções | falsas | proporção | Wilson sup. 95 % | veredito |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A (SICONFI) | 0,9 | 0,05 | 0,8100 | 865 | 48 | 0,0555 | 0,0728 | aprovado |
| B (internações) | 0,5 | 0,05 | 0,8771 | 1.086 | 81 | 0,0746 | 0,0918 | aprovado |

Critério de contraditas: não aplicável, como declarado. A aprovação vale para a ASSIN 2 e não para os domínios do trabalho (seção 8).

### Desvios e observações

1. **Grupo, não extra.** As dependências opcionais do artefato são um grupo de dependências do uv (`selection`), então o comando usa `--group selection`.
2. **Edição do protocolo antes do download.** A menção bibliográfica à ASSIN 2 na seção 2 foi trocada por um marcador `[A VERIFICAR]`, porque a referência ainda não está validada em `pesquisa/referencias.md` (R-IA-06). Foi feita antes de baixar a base; o hash acima já é o da versão corrigida.
3. **Cartão do conjunto baixado junto.** Não estava previsto na seção 2; serviu só para conferir a codificação dos rótulos.
4. **A análise secundária da seção 7 coincide com a principal.** Todas as 2.448 hipóteses passam no guarda `numberless`, então o subconjunto é a partição inteira e os números são os mesmos.
5. **Folga pequena no ponto B.** O limite de Wilson (0,0918) fica a menos de um ponto percentual do teto de 0,10; com 81 promoções falsas o critério pede pelo menos 996 promoções, e houve 1.086. É aprovação, mas apertada.
6. **Promoções falsas não são raras em valor absoluto.** 48 (ponto A) e 81 (ponto B) pares `None` foram promovidos; em 2 (A) e 46 (B) pares Entailment a implicação passou de τ e a promoção foi barrada só pelo κ.
7. Nenhum outro desvio: partição inteira, sem filtro, sem recalibração, sem LLM rotulando.
