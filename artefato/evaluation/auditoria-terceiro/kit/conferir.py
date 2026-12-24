"""Conferência OPCIONAL da corrente de hash. Uso: python3 conferir.py trilhas/T01.jsonl"""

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
