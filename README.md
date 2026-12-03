# Além da citação

**Desenvolvimento e avaliação de uma arquitetura de verificação programática de evidências para respostas auditáveis de modelos de linguagem.** TCC de graduação, ULBRA Palmas, sob *Design Science Research*: um artefato de software mais a monografia que o avalia.

Modelos de linguagem escrevem texto plausível sem fundamento na fonte, e citar a fonte não é comprovar. A arquitetura proposta faz cada afirmação da resposta passar por código determinístico antes de chegar ao leitor: o que a evidência sustenta sai verificado, o que ela contradiz é retido, e o que não dá para conferir sai marcado como não verificado. Ela tem três pilares: **Registro de Contexto** (origem e `sha256` de cada fonte), **Contrato de Evidência** (cada afirmação ligada ao trecho que a sustenta) e **Trilha de Auditoria** hash-encadeada. A avaliação compara a arquitetura (L2) com a recuperação com citação (L1) e com o modelo sem fonte (L0), em dois domínios de dados públicos de Palmas/TO e com cinco modelos.

## Resultados principais

Números da monografia:

- **Rodada v1** (Qwen2.5 7B): L1 exibiu número sem fonte em 12 de 180 execuções; L2, em nenhuma.
- **Rodada v2** (5 modelos × 2 domínios = 10 rodadas): L2 atingiu a meta zero em 1 das 10; nas outras 9 exibiu número sem fonte em 1,7 % a 15,0 % das execuções, contra 3,3 % a 38,9 % em L1. Em leitura secundária definida depois da medição, nenhum desses números chegou ao leitor sem a marca de não verificado.
- O resultado sustenta **verificabilidade, não exatidão**: um verificador neural de inferência, avaliado à parte, foi reprovado nos dois domínios, e as afirmações sem número saem marcadas como não verificadas.

## Comece aqui

```bash
./setup.sh          # prepara o ambiente (uv), roda os testes, confere os dados congelados e diz o que falta
./setup.sh demo     # demonstração no terminal e interface local em 127.0.0.1
```

Requisitos e as demais opções (`./setup.sh test`, `./setup.sh reproduzir [rodada]`) estão no cabeçalho de [`setup.sh`](setup.sh). Os comandos do artefato, um a um, estão em [`artefato/README.md`](artefato/README.md).

Quer continuar o trabalho? Leia [`CONTRIBUTING.md`](CONTRIBUTING.md), depois [`docs/como-estender.md`](docs/como-estender.md) (domínio novo, modelo novo, métrica nova, rodada pequena) e escolha um tema em [`docs/cardapio-tccs-filhos.md`](docs/cardapio-tccs-filhos.md).

## Sobre este repositório

Este é o **pacote de reprodução** do TCC: o artefato, os dados congelados, os registros de cada rodada e o caderno de decisões de método. O texto da monografia e do artigo, os relatórios de trabalho e o material pessoal do autor ficam fora. Referências a `monografia/`, `relatorios/` ou `artigo/` nos documentos apontam para esse material, que não está aqui.

Nenhuma rodada precisa chamar modelo para ser conferida: `./setup.sh reproduzir [rodada]` recalcula as métricas a partir das respostas gravadas e compara com o arquivo versionado. As trilhas de auditoria são encadeadas por *hash*; `uv run evidence-governance verify-anchors` (em `artefato/`) confere cada uma.

## Mapa do repositório

| diretório | o que tem |
| --- | --- |
| [`artefato/`](artefato/) | o artefato em Python 3.14 (`uv`, `pytest`, `ruff`): pipeline governado, pacotes de domínio, verificador, trilha de auditoria e a CLI `evidence-governance` |
| `artefato/evaluation/` | corpus, perguntas e gabaritos congelados, protocolos (`protocol/v2.md`, `protocol/v2.1-metricas.md`), configuração dos modelos, registros de cada rodada (`runs/`) e análises de revisão (`revisao-2026-12/`) |
| `artefato/audits/` | trilhas de auditoria de cada execução (hash-encadeadas) |
| [`interface/`](interface/) | interface web de demonstração, que só lê a trilha de auditoria |
| [`pesquisa/`](pesquisa/) | caderno de decisões de método (`decisoes.md`), referências com status de validação (`referencias.md`) e dados brutos do SICONFI (`dados/siconfi/`) |
| [`docs/`](docs/) | guia de extensão, demonstração e cardápio de TCCs-filhos |

## Documentos

- Decisões de método: [`pesquisa/decisoes.md`](pesquisa/decisoes.md).
- Artefato: [`artefato/README.md`](artefato/README.md).
- Extensão: [`docs/como-estender.md`](docs/como-estender.md) e [`docs/cardapio-tccs-filhos.md`](docs/cardapio-tccs-filhos.md).

## Como citar

DOMICIANO, Guilherme. **Além da citação**: desenvolvimento e avaliação de uma arquitetura de verificação programática de evidências para respostas auditáveis de modelos de linguagem. Trabalho de Conclusão de Curso (Graduação) – ULBRA Palmas, Palmas, 2026. `[A COMPLETAR: curso, orientador e endereço da versão final]`

## Licença

Código sob MIT ([`LICENSE`](LICENSE)); dados, registros e documentação sob CC BY 4.0 ([`LICENSE-DADOS.md`](LICENSE-DADOS.md)).
