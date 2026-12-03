# Beyond citation

**Beyond citation: development and evaluation of a programmatic evidence-verification architecture for auditable language-model answers** (*Além da citação: desenvolvimento e avaliação de uma arquitetura de verificação programática de evidências para respostas auditáveis de modelos de linguagem*). Undergraduate thesis (TCC), ULBRA Palmas, under *Design Science Research*: a software artifact plus the monograph that evaluates it.

Language models write plausible text that has no basis in the source, and citing a source does not prove a claim. The proposed architecture sends every claim in an answer through deterministic code before it reaches the reader. What the evidence supports goes out as verified. What the evidence contradicts is withheld. What cannot be checked goes out marked as unverified. The architecture has three pillars: the **Context Record** (origin and `sha256` of each source), the **Evidence Contract** (each claim linked to the passage that supports it) and a hash-chained **Audit Trail**. The evaluation compares the architecture (L2) with retrieval plus citation (L1) and with the model without sources (L0), in two domains of public data from Palmas, Tocantins (TO), Brazil, with five models.

## Main results

Numbers from the monograph:

- **Round v1** (Qwen2.5 7B): L1 displayed an unsourced number in 12 of 180 runs; L2 in none.
- **Round v2** (5 models × 2 domains = 10 rounds): L2 reached the zero target in 1 of the 10. In the other 9 it displayed an unsourced number in 1.7% to 15.0% of runs, against 3.3% to 38.9% in L1. In a secondary reading defined after the measurement, none of these numbers reached the reader without the unverified mark.
- The result supports **verifiability, not accuracy**. A neural inference verifier, evaluated separately, failed in both domains, and claims without numbers go out marked as unverified.

## Start here

```bash
./setup.sh          # sets up the environment (uv), runs the tests, checks the frozen data and reports what is missing
./setup.sh demo     # terminal demo and local interface at 127.0.0.1
```

`./setup.sh` prepares the environment (`uv`), runs the tests, checks the frozen data and reports what is missing. `./setup.sh demo` runs a terminal demonstration and a local web interface on 127.0.0.1. Requirements and the other options (`./setup.sh test`, `./setup.sh reproduzir [rodada]`) are in the header of [`setup.sh`](setup.sh). The artifact commands, one by one, are in [`artefato/README.md`](artefato/README.md).

Want to continue the work? Read [`CONTRIBUTING.md`](CONTRIBUTING.md), then [`docs/extending.md`](docs/extending.md) (new domain, new model, new metric, small round), and pick a topic in [`docs/follow-up-theses.md`](docs/follow-up-theses.md).

## About this repository

This is the **reproduction package** of the thesis: the artifact, the frozen data, the records of each round and the method decision log. The text of the monograph and of the article, the working reports and the author's personal material are not included. Mentions of `monografia/`, `relatorios/` or `artigo/` in the documents point to that material, which is not here.

No round needs to call a model to be checked. `./setup.sh reproduzir [rodada]` recomputes the metrics from the recorded answers and compares them with the versioned file. The audit trails are hash-chained; `uv run evidence-governance verify-anchors` (in `artefato/`) checks each one.

### Language

The documentation is in English. Folder names, file names, code identifiers, CLI messages and some data files stay in Portuguese, because the code depends on them (for example `artefato/` is the artifact, `pesquisa/` is research, `dados/` is data and `rodada` is round). The method decision log (`pesquisa/decisoes.md`, D-001 to D-149) and the reference validation log are kept in Portuguese, as written during the research.

## Repository map

| directory | contents |
| --- | --- |
| [`artefato/`](artefato/) | the artifact in Python 3.14 (`uv`, `pytest`, `ruff`): governed pipeline, domain packs, verifier, audit trail and the `evidence-governance` CLI |
| `artefato/evaluation/` | frozen corpus, questions and gold answers, protocols (`protocol/v2.md`, `protocol/v2.1-metricas.md`), model configuration, records of each round (`runs/`) and review analyses (`revisao-2026-12/`) |
| `artefato/audits/` | audit trails of each run (hash-chained) |
| [`interface/`](interface/) | demonstration web interface, which only reads the audit trail |
| [`pesquisa/`](pesquisa/) | method decision log (`decisoes.md`), references with validation status (`referencias.md`) and raw SICONFI data (`dados/siconfi/`) |
| [`docs/`](docs/) | extension guide, demonstration and menu of follow-up thesis topics |

## Documents

- Method decisions: [`pesquisa/decisoes.md`](pesquisa/decisoes.md) (in Portuguese).
- Artifact: [`artefato/README.md`](artefato/README.md).
- Extension: [`docs/extending.md`](docs/extending.md) and [`docs/follow-up-theses.md`](docs/follow-up-theses.md).

## How to cite

DOMICIANO, Guilherme. **Além da citação**: desenvolvimento e avaliação de uma arquitetura de verificação programática de evidências para respostas auditáveis de modelos de linguagem. Trabalho de Conclusão de Curso (Graduação) – ULBRA Palmas, Palmas, 2026. `[A COMPLETAR: curso, orientador e endereço da versão final]`

## License

Code under MIT ([`LICENSE`](LICENSE)); data, records and documentation under CC BY 4.0 ([`LICENSE-DATA.md`](LICENSE-DATA.md)).
