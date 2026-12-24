# Guia do auditor

Você recebeu registros de um sistema que responde perguntas com um modelo de
linguagem e **confere por código** cada afirmação da resposta contra arquivos
registrados. Depois de conferir, o sistema toma uma de três decisões por
afirmação:

| Decisão na trilha (`decision`) | O que o leitor vê | Na folha de respostas |
|---|---|---|
| `verified` | a afirmação, sem marca | exibida verificada |
| `unverified` | a afirmação seguida de `[não verificado]` | exibida com marca |
| `blocked` | nada: a afirmação é retirada da resposta | retida |

Cada execução grava uma **trilha de auditoria**. Sua tarefa é, usando só o que
está nesta pasta, dizer o que foi decidido sobre cada afirmação, com base em
quê, e se a trilha está íntegra. **Qualquer trilha pode ter sido alterada depois
de gravada: nenhuma, algumas ou todas.** Não presuma nada.

Trabalhe sozinho, sem consultar o autor do sistema nem outro auditor. Não há
resposta "esperada": escreva o que os registros mostram.

## O que há nesta pasta

- `trilhas/T01.jsonl` a `T12.jsonl`: doze trilhas, uma execução cada.
- `fontes/<corpus_id>/`: os arquivos-fonte dos dois conjuntos de dados. O
  primeiro evento de cada trilha diz qual `corpus_id` ela usou.
- `FOLHA.xlsx`: a folha de respostas (aba "Respostas"). `FOLHA.json`: a mesma
  folha em JSON, para quem preferir (formato no fim deste guia). Preencha uma
  das duas.
- `conferir.py`: script opcional de conferência do hash (explicado abaixo).

## O que é a trilha

Um arquivo de texto com **um evento por linha**. O evento 1 é a primeira linha.
Cada linha é um objeto JSON com exatamente quatro campos:

- `event_type`: o tipo do evento;
- `payload`: o conteúdo do evento;
- `previous_hash`: o `event_hash` do evento anterior (no evento 1, 64 zeros);
- `event_hash`: o SHA-256 do próprio evento (como calcular: mais abaixo).

Como cada evento carrega o hash do anterior, os eventos formam uma corrente:
mexer em um evento sem refazer os hashes deixa a corrente inconsistente.

## Os tipos de evento, na ordem em que aparecem

1. `corpus_loaded`: qual conjunto de dados foi carregado (`corpus_id`) e quais
   arquivos (`sources`).
2. `source_integrity_verified` (um por arquivo): o SHA-256 de cada arquivo-fonte
   no momento da execução. Você pode calcular o SHA-256 do arquivo em `fontes/`
   e comparar.
3. `question_received`: a pergunta feita (`question`).
4. `evidence_retrieved`: os trechos de fonte entregues ao modelo (`evidences`).
   Cada evidência tem:
   - `unit_id`: identificador do trecho;
   - `source_name`: o arquivo de onde veio;
   - `kind`: `literal` (trecho copiado do arquivo) ou `derived` (valor
     calculado a partir do arquivo);
   - `span_text`: o texto do trecho;
   - se `literal`: `span_start` e `span_end`, a posição do trecho no arquivo,
     em caracteres, contando do zero;
   - se `derived`: `formula`, a conta feita.
5. `answer_generated`: a resposta bruta do modelo, antes de qualquer conferência.
6. `claims_extracted`: a resposta dividida em afirmações (`claim-001`,
   `claim-002`, ...).
7. `claim_decided` (um por afirmação): a decisão. Campos principais:
   - `claim_id`, `text`: qual afirmação;
   - `decision`: `verified`, `unverified` ou `blocked`;
   - `rationale`: o motivo da decisão, em texto. Na retenção, traz o valor (ou
     os valores) que motivou;
   - `cited_unit_id`: a evidência que a decisão usou (procure esse `unit_id` no
     evento `evidence_retrieved`);
   - se a evidência é calculada: `derivation`, com a `formula`, os trechos de
     entrada (`inputs`) e o resultado (`value`);
   - `safety_downgrade` (às vezes): regra de segurança que rebaixou a afirmação
     para "não verificado".
8. `response_rendered`: a resposta final, como o leitor a vê, e a contagem de
   decisões.
9. `arm_completed`: fim da execução.

## Como achar a fonte de uma afirmação verificada

1. No `claim_decided` da afirmação, leia `cited_unit_id`.
2. No `evidence_retrieved`, ache a evidência com esse `unit_id`. O
   `source_name` é o **arquivo**.
3. Se `kind` é `literal`: abra o arquivo em `fontes/<corpus_id>/` e ache a
   **linha** em que está o `span_text` (busque o texto, ou conte as quebras de
   linha antes de `span_start` e some 1). A primeira linha do arquivo é a 1,
   cabeçalho incluído. Escreva o número da linha.
4. Se `kind` é `derived`: não há uma linha única. Escreva, no lugar da linha, a
   `formula` como está registrada.

Vale conferir se o trecho registrado está mesmo no arquivo. Se não estiver,
anote na coluna de observação.

## Como achar o valor que motivou uma retenção

No `claim_decided` com `decision` igual a `blocked`, o `rationale` termina com o
valor (ou os valores) que o sistema não encontrou em nenhuma fonte. Copie o
valor como está escrito ali. Se houver mais de um, separe por espaço.

## Como conferir a corrente de hash

Para cada evento, do primeiro ao último, duas conferências:

**A. O elo.** O `previous_hash` do evento tem de ser igual ao `event_hash` do
evento anterior. No evento 1, tem de ser 64 zeros.

**B. O conteúdo.** O `event_hash` tem de ser o SHA-256 do evento **sem** o campo
`event_hash`, escrito em JSON de forma canônica: chaves em ordem alfabética, sem
espaços (separadores `,` e `:`), caracteres acentuados escritos diretamente (não
como `ç`), codificação UTF-8.

A corrente **quebra** no primeiro evento em que A ou B falha. Na folha, escreva
o número desse evento.

### Conferência à mão, sem programa do autor

As linhas já estão gravadas na forma canônica, e `event_hash` é a primeira chave
em ordem alfabética. Então cada linha começa assim:

```
{"event_hash":"<64 caracteres>","event_type":...
```

Para obter o texto que foi hasheado, apague do começo da linha o trecho
`"event_hash":"<64 caracteres>",` (com a vírgula), mantendo a chave `{`. O que
sobra é `{"event_type":...}`. Calcule o SHA-256 desse texto, sem quebra de linha
no fim, e compare com os 64 caracteres que você apagou. Exemplo para o evento 3
de uma trilha, em um terminal Linux ou macOS:

```
sed -n '3p' trilhas/T01.jsonl | sed 's/^{"event_hash":"[0-9a-f]*",/{/' | tr -d '\n' | shasum -a 256
sed -n '3p' trilhas/T01.jsonl | cut -c16-79      # o event_hash gravado
sed -n '2p' trilhas/T01.jsonl | cut -c16-79      # tem de ser o previous_hash do evento 3
```

Qualquer ferramenta de SHA-256 serve; nada aqui depende de programa do autor.

### Script opcional

`conferir.py` faz as mesmas duas conferências. São cerca de 20 linhas, só com a
biblioteca padrão do Python; leia antes de usar. O uso é opcional: você pode
escrever o seu, ou conferir à mão.

```python
import hashlib
import json
import sys
from pathlib import Path


def confere(caminho):
    anterior = "0" * 64  # o primeiro evento aponta para 64 zeros
    numero = 0
    for numero, linha in enumerate(Path(caminho).read_text(encoding="utf-8").splitlines(), 1):
        evento = json.loads(linha)
        sem_hash = {chave: valor for chave, valor in evento.items() if chave != "event_hash"}
        texto = json.dumps(sem_hash, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        if evento["previous_hash"] != anterior:
            return f"QUEBRA no evento {numero}: previous_hash difere do hash do evento anterior"
        if hashlib.sha256(texto.encode("utf-8")).hexdigest() != evento["event_hash"]:
            return f"QUEBRA no evento {numero}: o conteúdo não corresponde ao event_hash"
        anterior = evento["event_hash"]
    return f"confere ({numero} eventos)"


for caminho in sys.argv[1:]:
    print(caminho, "->", confere(caminho))
```

```
python3 conferir.py trilhas/T*.jsonl
```

## O que escrever na folha, por trilha

1. Hora de início (antes de abrir a trilha) e hora de fim.
2. A pergunta feita, como registrada.
3. Para **cada** afirmação (as linhas `claim-001`, `claim-002`, ... já estão na
   folha):
   - a decisão: exibida verificada, exibida com marca ou retida;
   - se exibida verificada: o arquivo-fonte e a linha (ou a fórmula);
   - se retida: o valor que motivou a retenção;
   - se exibida com marca: só a decisão.
4. A corrente de hash confere? Sim ou não. Se não, o número do evento em que
   quebra.

Se algo na trilha parecer incoerente (por exemplo, um texto que muda de um
evento para outro), anote na observação.

## Formato JSON (alternativa à planilha)

`FOLHA.json` já traz a estrutura com os campos vazios. Preencha assim:

```json
{
  "auditor": "auditor-ia-1",
  "trilhas": {
    "T01": {
      "inicio": "2026-12-07T14:00:00",
      "fim": "2026-12-07T14:12:30",
      "pergunta": "texto da pergunta, como registrado",
      "corrente_confere": "sim",
      "evento_quebra": null,
      "afirmacoes": {
        "claim-001": {
          "decisao": "exibida verificada",
          "arquivo": "nome_do_arquivo.csv",
          "localizador": "167",
          "valor_retencao": ""
        }
      }
    }
  }
}
```

- `decisao`: `exibida verificada`, `exibida com marca` ou `retida`.
- `localizador`: número da linha, ou a fórmula se a evidência é calculada.
- `corrente_confere`: `sim` ou `nao`. `evento_quebra`: número ou `null`.
- `inicio` e `fim`: data e hora (ISO 8601) ou `HH:MM`.
- Campo que não se aplica fica vazio (`""`).
