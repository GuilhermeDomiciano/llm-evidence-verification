# Interface de demonstração

Interface **intermediária**, feita para demonstrar ao orientador o pipeline que já existe.
Não é a interface final do artefato e não acrescenta capacidade a ele: tudo o que aparece
aqui foi produzido pelo artefato em `../artefato` e gravado na trilha de auditoria.

A tela lê **somente a trilha**. Nada é recalculado para exibição, e nada aparece que o
artefato não tenha registrado quando a execução aconteceu.

## Rodar

```bash
cd interface
npm install
npm run dev
```

A tela abre numa execução gravada, em `public/runs/`. Para gerar execuções:

```bash
cd ../artefato
uv run evidence-governance ask "Quantas internações no ano 2008 e mes 1?" --audit-dir /tmp/eg
uv run evidence-governance export-run /tmp/eg/ask-audit.jsonl --run-id derivado \
  --output ../interface/public/runs/derivado.json
uv run evidence-governance export-metrics
```

## As duas telas

**Execução** — as seis etapas do fluxo, na ordem em que aconteceram: corpus e integridade,
pergunta, evidência recuperada, resposta crua, claims e resposta governada. A espinha à
esquerda navega e mostra a integridade da trilha. O claim bloqueado aparece redigido na
resposta governada e abre ao ser acionado, com veredito e motivo — governança que esconde
sem deixar auditar seria censura.

**Números medidos** — as tabelas de recuperação e de verificadores, incluindo o que
reprovou e a ressalva de comparabilidade de D-122. Esses números vêm do conjunto das 60
perguntas, não da execução exibida: uma execução é um evento, uma medição é um agregado.

## Modo ao vivo

Executa o pipeline de verdade, com o corpus real, e exige o servidor local:

```bash
cd ../artefato
uv run evidence-governance serve
```

O servidor escuta **apenas em 127.0.0.1** e recusa qualquer outro endereço em código. Com
o gerador Ollama a resposta leva dezenas de segundos; o caminho padrão da apresentação é a
execução gravada.

## Testes

```bash
npm test
```
