#!/usr/bin/env bash
# Setup de 1 comando do artefato "IA governada por evidência".
#
#   ./setup.sh              prepara o ambiente, roda os testes, confere os insumos
#                           congelados e as trilhas, e imprime "pronto / o que falta"
#   ./setup.sh test         só a suíte de testes (pytest) e o ruff
#   ./setup.sh demo         demonstração no terminal e interface local (127.0.0.1)
#   ./setup.sh demo --sem-interface
#                           só a demonstração no terminal
#   ./setup.sh reproduzir [rodada]
#                           refaz as métricas v2/v2.1 de uma rodada a partir dos
#                           registros gravados, sem chamar modelo, e compara com o
#                           arquivo versionado (padrão: v1)
#
# Idempotente: pode rodar quantas vezes quiser. Não instala nada global; o que
# falta é apontado com a instrução de instalação. Funciona em macOS e Linux.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ART="$ROOT/artefato"
UI="$ROOT/interface"
EG=(uv run --frozen evidence-governance)
# Rodada v2 cujas trilhas o setup confere (540 trilhas, ver Apêndice B.3).
ANCHOR_RUN="v2-siconfi-qwen7b"
TMPBASE="${TMPDIR:-/tmp}"
TMPBASE="${TMPBASE%/}"

OK=()
FALTA=()
AVISO=()

cor() { if [[ -t 1 ]]; then printf '\033[%sm%s\033[0m' "$1" "$2"; else printf '%s' "$2"; fi; }
titulo() { printf '\n%s\n' "$(cor '1' "== $1")"; }
ok() { OK+=("$1"); printf '  %s %s\n' "$(cor '32' 'ok')" "$1"; }
falta() { FALTA+=("$1"); printf '  %s %s\n' "$(cor '31' 'FALTA')" "$1"; }
aviso() { AVISO+=("$1"); printf '  %s %s\n' "$(cor '33' 'aviso')" "$1"; }

# Roda um passo, mede o tempo, guarda a última linha da saída e registra ok/falta.
passo() {
  local nome="$1"; shift
  local inicio=$SECONDS saida status
  set +e
  saida="$("$@" 2>&1)"
  status=$?
  set -e
  local ultima
  ultima="$(printf '%s\n' "$saida" | grep -v '^[[:space:]]*$' | tail -n 1)"
  if [[ $status -eq 0 ]]; then
    ok "$nome: $ultima ($((SECONDS - inicio)) s)"
  else
    printf '%s\n' "$saida" | tail -n 20 | sed 's/^/      /'
    falta "$nome: falhou com código $status ($((SECONDS - inicio)) s)"
  fi
  return 0
}

checar_ferramentas() {
  titulo "Ferramentas"
  if ! command -v uv >/dev/null 2>&1; then
    cat <<'EOF'
  FALTA o gerenciador uv (https://docs.astral.sh/uv/).
  Instalação oficial (não é feita por este script):
    curl -LsSf https://astral.sh/uv/install.sh | sh
  ou, no macOS com Homebrew:
    brew install uv
  Depois abra um terminal novo e rode ./setup.sh de novo.
EOF
    exit 1
  fi
  ok "uv $(uv --version | awk '{print $2}')"
  if uv python find 3.14 >/dev/null 2>&1; then
    ok "Python 3.14 ($(uv python find 3.14))"
  else
    aviso "Python 3.14 não encontrado; o uv baixa um Python gerenciado por ele (em ~/.local/share/uv) no uv sync"
  fi
}

sincronizar() {
  titulo "Dependências (uv sync em artefato/)"
  local inicio=$SECONDS
  # --inexact: não desinstala grupos que já estejam no ambiente (ex.: selection).
  if (cd "$ART" && uv sync --frozen --group dev --inexact --quiet); then
    ok "uv sync --group dev ($((SECONDS - inicio)) s)"
  else
    falta "uv sync falhou; veja a mensagem acima"
    resumo
    exit 1
  fi
}

testes() {
  titulo "Testes"
  cd "$ART"
  passo "pytest" uv run --frozen pytest -q
  # Estilo não bloqueia o setup: falha do ruff vira aviso, com os arquivos apontados.
  local saida
  if saida="$(uv run --frozen ruff check . 2>&1)"; then
    ok "ruff: $(printf '%s\n' "$saida" | tail -n 1)"
  else
    aviso "ruff apontou problemas de estilo em: $(printf '%s\n' "$saida" | grep -- '-->' | awk '{print $2}' | cut -d: -f1 | sort -u | tr '\n' ' ')"
  fi
}

conferir_congelados() {
  titulo "Insumos congelados (Apêndice B.3; nenhum chama modelo)"
  cd "$ART"
  passo "corpus v1" "${EG[@]}" verify-corpus evaluation/corpus/v1/manifest.json
  passo "corpus v2" "${EG[@]}" verify-corpus evaluation/corpus/v2/manifest.json
  passo "corpus siconfi-v1" "${EG[@]}" verify-corpus evaluation/corpus/siconfi-v1/manifest.json
  passo "congelamento v1" "${EG[@]}" verify-freeze evaluation/freeze/v1/manifest.json
  passo "validação do gabarito" "${EG[@]}" check-validation evaluation/review/v1/author-validation.csv
  passo "derivações v1" "${EG[@]}" verify-derivations
  passo "derivações v2" "${EG[@]}" verify-derivations --corpus evaluation/corpus/v2/manifest.json
  passo "derivações siconfi-v1" "${EG[@]}" verify-derivations --corpus evaluation/corpus/siconfi-v1/manifest.json
  passo "trilhas v1" "${EG[@]}" verify-anchors
  passo "trilhas $ANCHOR_RUN" "${EG[@]}" verify-anchors --records "evaluation/runs/$ANCHOR_RUN/records.jsonl"
}

checar_opcionais() {
  titulo "Opcionais"
  if command -v ollama >/dev/null 2>&1; then
    if curl -fsS --max-time 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
      ok "Ollama instalado e respondendo em 127.0.0.1:11434"
    else
      aviso "Ollama instalado, mas não está rodando (ollama serve). Só é preciso para gerar respostas novas com modelos locais"
    fi
  else
    aviso "Ollama ausente. Só é preciso para gerar respostas novas com modelos locais (Apêndice B.2); conferir, reproduzir e a demo funcionam sem ele"
  fi
  if command -v npm >/dev/null 2>&1; then
    ok "Node $(node --version) / npm $(npm --version) para a interface de demonstração"
  else
    aviso "npm ausente: ./setup.sh demo roda só no terminal; a interface exige Node.js (https://nodejs.org)"
  fi
}

resumo() {
  titulo "Resumo"
  printf '  %d ok, %d aviso(s), %d falta(m)\n' "${#OK[@]}" "${#AVISO[@]}" "${#FALTA[@]}"
  if [[ ${#FALTA[@]} -eq 0 ]]; then
    printf '  %s\n' "$(cor '32' 'PRONTO.') Próximos passos: ./setup.sh demo | ./setup.sh reproduzir"
  else
    printf '  %s\n' "$(cor '31' 'O QUE FALTA:')"
    local item
    for item in "${FALTA[@]}"; do printf '    - %s\n' "$item"; done
  fi
  if [[ ${#AVISO[@]} -gt 0 ]]; then
    printf '  Avisos:\n'
    local item
    for item in "${AVISO[@]}"; do printf '    - %s\n' "$item"; done
  fi
}

cmd_setup() {
  local inicio=$SECONDS
  checar_ferramentas
  sincronizar
  testes
  conferir_congelados
  checar_opcionais
  resumo
  printf '  Tempo total: %d s\n' "$((SECONDS - inicio))"
  [[ ${#FALTA[@]} -eq 0 ]]
}

cmd_test() {
  checar_ferramentas
  sincronizar
  testes
  resumo
  [[ ${#FALTA[@]} -eq 0 ]]
}

cmd_demo() {
  local sem_interface=0
  [[ "${1:-}" == "--sem-interface" ]] && sem_interface=1
  checar_ferramentas
  sincronizar
  titulo "Demonstração no terminal (subcomando demo, sem modelo)"
  local trilhas
  trilhas="$(mktemp -d "$TMPBASE/eg-demo.XXXXXX")"
  (cd "$ART" && "${EG[@]}" demo --audit-dir "$trilhas")
  printf '\n  Conferindo a trilha que a demo acabou de gravar:\n  '
  (cd "$ART" && "${EG[@]}" verify-audit "$trilhas/demo-audit.jsonl")

  if [[ $sem_interface -eq 1 ]]; then return 0; fi
  if ! command -v npm >/dev/null 2>&1; then
    aviso "npm ausente: a interface (D-125) não sobe. Instale Node.js (https://nodejs.org) e rode de novo"
    return 0
  fi
  titulo "Interface de demonstração (D-125), só em 127.0.0.1"
  if [[ ! -d "$UI/node_modules" ]]; then
    printf '  Instalando as dependências da interface em interface/node_modules (local, não global)\n'
    (cd "$UI" && npm ci --no-audit --no-fund)
  fi
  # Globais (não locais): o trap pode rodar depois que a função retornou.
  PID_API="" PID_UI="" TRILHAS="$trilhas"
  encerrar() {
    trap - EXIT INT TERM
    [[ -n "$PID_UI" ]] && kill "$PID_UI" 2>/dev/null || true
    [[ -n "$PID_API" ]] && kill "$PID_API" 2>/dev/null || true
    wait 2>/dev/null || true
    printf '\n  Demonstração encerrada. Trilhas gravadas nesta demonstração: %s\n' "$TRILHAS"
  }
  trap encerrar EXIT INT TERM
  # Trilhas do modo ao vivo vão para o diretório temporário, não para audits/live.
  (cd "$ART" && exec "${EG[@]}" serve --host 127.0.0.1 --port 8000 --audit-dir "$trilhas/live") &
  PID_API=$!
  (cd "$UI" && exec npm run dev -- --host 127.0.0.1 --port 5173 --strictPort) &
  PID_UI=$!
  local tentativa
  for tentativa in $(seq 1 30); do
    curl -fsS --max-time 1 http://127.0.0.1:5173/ >/dev/null 2>&1 && break
    sleep 1
  done
  cat <<'EOF'

  Abra no navegador:  http://127.0.0.1:5173/
  Modo ao vivo usa:   http://127.0.0.1:8000/ask (servidor do artefato, só loopback)
  O que olhar: docs/demo.md. Ctrl+C encerra os dois servidores.
EOF
  wait "$PID_UI" "$PID_API"
}

cmd_reproduzir() {
  local rodada="${1:-v1}"
  checar_ferramentas
  sincronizar
  titulo "Reprodução da rodada $rodada a partir dos registros gravados (sem modelo)"
  cd "$ART"
  local versionado="evaluation/metrics-v21/$rodada.json"
  if [[ ! -f "$versionado" ]]; then
    printf '  Rodada sem arquivo versionado: %s\n  Rodadas disponíveis:\n' "$versionado"
    ls evaluation/metrics-v21 | sed 's/\.json$//; s/^/    /'
    exit 1
  fi
  local corpus gabarito
  corpus="$(uv run --frozen python -c 'import json,sys; print(json.load(open(sys.argv[1]))["corpus_version"])' "$versionado")"
  gabarito="$(uv run --frozen python -c 'import json,sys; print(json.load(open(sys.argv[1]))["gold_version"])' "$versionado")"
  printf '  corpus %s, gabarito %s, registros evaluation/runs/%s/records.jsonl\n' "$corpus" "$gabarito" "$rodada"
  # Copia de trabalho: o comando grava o resultado em <raiz>/metrics-v21/, e o
  # arquivo versionado não pode ser sobrescrito pela própria conferência.
  # Global (não local): o trap de saída roda depois que a função já retornou.
  COPIA="$(mktemp -d "$TMPBASE/eg-reproduzir.XXXXXX")"
  trap 'rm -rf "$COPIA"' EXIT
  local copia="$COPIA"
  cp -R evaluation "$copia/evaluation"
  rm -f "$copia/evaluation/metrics-v21/$rodada.json"
  local inicio=$SECONDS
  "${EG[@]}" score-metrics-v21 --evaluation-root "$copia/evaluation" \
    --run "$rodada" --corpus-version "$corpus" --gold-version "$gabarito"
  printf '  recomputado em %d s\n\n' "$((SECONDS - inicio))"
  uv run --frozen python - "$versionado" "$copia/evaluation/metrics-v21/$rodada.json" <<'PY'
import json
import sys

versionado, refeito = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])


def folhas(valor, caminho=""):
    if isinstance(valor, dict):
        for chave, item in valor.items():
            yield from folhas(item, f"{caminho}.{chave}" if caminho else chave)
    elif isinstance(valor, list):
        for indice, item in enumerate(valor):
            yield from folhas(item, f"{caminho}[{indice}]")
    else:
        yield caminho, valor


a, b = dict(folhas(versionado)), dict(folhas(refeito))
campos = ("runs", "unsupported_value_rate", "gold_value_delivery_rate", "appropriate_refusal_rate")
for leitura in ("metrics_v2", "metrics_v21"):
    print(f"  {leitura} (recomputado):")
    for braco, valores in refeito[leitura].get("per_arm", {}).items():
        partes = []
        for campo in campos:
            valor = valores.get(campo)
            partes.append(f"{campo}={valor:.4f}" if isinstance(valor, float) else f"{campo}={valor}")
        print(f"    {braco}: " + ", ".join(partes))
comuns = a.keys() & b.keys()
diferentes = sorted(k for k in comuns if a[k] != b[k])
sumidos = sorted(a.keys() - b.keys())
novos = sorted(b.keys() - a.keys())
print(f"\n  {len(a)} valores no arquivo versionado; {len(comuns)} conferidos um a um")
if novos:
    print(f"  {len(novos)} campos novos no recomputado, que o código atual emite e o arquivo")
    print("  versionado (gravado por versão anterior do código) não tem; não entram na conferência:")
    for k in novos[:12]:
        print(f"    {k} = {b[k]!r}")
if diferentes or sumidos:
    print(f"  NÃO BATEU: {len(diferentes)} valores diferentes, {len(sumidos)} ausentes no recomputado")
    for k in diferentes[:20]:
        print(f"    {k}: versionado={a[k]!r} recomputado={b[k]!r}")
    for k in sumidos[:20]:
        print(f"    {k}: só no versionado ({a[k]!r})")
    sys.exit(1)
print(f"  BATEU: os {len(comuns)} valores do arquivo versionado foram reproduzidos exatamente")
PY
}

uso() {
  sed -n '2,16p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

case "${1:-}" in
  "") cmd_setup ;;
  test) cmd_test ;;
  demo) shift; cmd_demo "$@" ;;
  reproduzir) shift; cmd_reproduzir "$@" ;;
  -h | --help | help) uso ;;
  *) printf 'Subcomando desconhecido: %s\n\n' "$1"; uso; exit 2 ;;
esac
