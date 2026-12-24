#!/bin/zsh
# Rodada v4 (protocolo v4). Uso: rodar.sh locais | claude. Retomável.
cd "$(dirname "$0")/../.." || exit 1
if grep -q "Estado: RASCUNHO" evaluation/protocol/v4-configuracao-final.md; then
  echo "RECUSADO: o protocolo v4 ainda é rascunho; congele-o num commit antes de medir"; exit 1
fi
case "$1" in
  locais) pares=("qwen7b qwen2.5-7b" "granite8b granite3.3-8b" "qwen14b qwen2.5-14b") ;;
  claude) pares=("sonnet claude-sonnet-5-5" "opus claude-opus-5-5") ;;
  *) echo "uso: rodar.sh locais|claude"; exit 2 ;;
esac
for par in $pares; do
  nome=${par%% *}; modelo=${par##* }; rodada=v4-siconfi-$nome
  ok=0
  for tentativa in 1 2 3 4 5; do
    if uv run evidence-governance score-baselines --run $rodada --corpus-version siconfi-v1 --gold-version siconfi-final --repetitions 3 --model $modelo \
      && uv run python evaluation/calcula-antes/rodar_cf.py $modelo; then ok=1; break; fi
    echo "-- $rodada interrompida (tentativa $tentativa); retomando em 30 s"; sleep 30
  done
  [ $ok -ne 1 ] && { echo "== $rodada NAO CONCLUIDA"; continue; }
  uv run evidence-governance score-metrics-v21 --run $rodada --corpus-version siconfi-v1 --gold-version siconfi-final
  mkdir -p evaluation/calcula-antes/regua-b
  uv run python evaluation/regua-independente/regua_b.py --records evaluation/runs/$rodada/records.jsonl \
    --questions evaluation/questions/siconfi-final/questions.json --corpus-dir evaluation/corpus/siconfi-v1 \
    --derived evaluation/regua-independente/derivados-siconfi-v1.json --out evaluation/calcula-antes/regua-b/$rodada.jsonl
  echo "== $rodada fim $(date '+%d/%m %H:%M')"
done
