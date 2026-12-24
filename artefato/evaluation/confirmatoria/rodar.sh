#!/bin/zsh
# Rodada confirmatória (protocolo v3, D-161). Uso: rodar.sh locais | claude
# Cada rodada é retomável: o mesmo comando continua de onde parou.
cd "$(dirname "$0")/../.." || exit 1
case "$1" in
  locais) pares=("qwen7b qwen2.5-7b" "granite8b granite3.3-8b" "qwen14b qwen2.5-14b") ;;
  claude) pares=("sonnet claude-sonnet-5-5" "opus claude-opus-5-5") ;;
  *) echo "uso: rodar.sh locais|claude"; exit 2 ;;
esac
for par in $pares; do
  nome=${par%% *}; modelo=${par##* }; rodada=v3-siconfi-$nome
  echo "== $rodada ($modelo) inicio $(date '+%d/%m %H:%M')"
  ok=0
  for tentativa in 1 2 3 4 5; do
    if uv run evidence-governance score-baselines --run $rodada --corpus-version siconfi-v1 --gold-version siconfi-conf --repetitions 3 --model $modelo; then ok=1; break; fi
    echo "-- $rodada interrompida (tentativa $tentativa); retomando em 30 s"; sleep 30
  done
  if [ $ok -ne 1 ]; then echo "== $rodada NAO CONCLUIDA $(date '+%d/%m %H:%M')"; continue; fi
  uv run evidence-governance score-metrics-v21 --run $rodada --corpus-version siconfi-v1 --gold-version siconfi-conf
  echo "== $rodada fim $(date '+%d/%m %H:%M')"
done
echo "== LOTE $1 TERMINADO $(date '+%d/%m %H:%M')"
