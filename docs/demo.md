# Artifact demonstration

The demonstration shows a model answer going through governance. Each sentence is checked against the evidence. The one that matches is displayed, the one without support is marked, and the one that contradicts the source is blocked. Everything is recorded in a hash-chained audit trail. Nothing is recomputed for the screen: the interface reads only the trail.

## Command

```bash
./setup.sh demo                  # terminal + interface em http://127.0.0.1:5173/
./setup.sh demo --sem-interface  # só o terminal
```

The first command runs the terminal demonstration and the interface at http://127.0.0.1:5173/. The second runs the terminal only.

The terminal runs the `demo` subcommand (no model) and checks the trail it has just recorded (`AUDITORIA ÍNTEGRA`, audit intact). Then two servers start, both on 127.0.0.1 only: the interface (Vite, port 5173) and the artifact server (`serve`, port 8000), used by live mode. Ctrl+C stops both. The demonstration trails go to a temporary directory, whose path is printed at the end.

## What to look for

1. **In the terminal:** four sentences with a verdict. Two are `VERIFICADO` (verified), one is `NÃO VERIFICADO` (unverified, displayed with the `[não verificado]` mark) and one is `BLOQUEADO` (blocked). The blocked one disappears from the governed answer because it says 99% where the source says 87.2%.
2. **On screen, without a model:** the buttons "gravada: valor somado" and "gravada: frase bloqueada" (in the footer, "exemplo: soma" and "exemplo: bloqueio") open recorded runs. "começar" (start) and "próxima frase" (next sentence) step through the sentences of the answer one by one, with the evidence for each, up to the final verdict. "inspecionar (i)" (inspect) opens the trail behind the screen. The blocked sentence appears redacted and opens when activated, with its verdict and reason.
3. **"números medidos" (measured numbers):** the retrieval and verifier tables, including the one that failed. They are aggregates over 60 questions, not figures from the run on screen.

Live mode (the question box) calls the Ollama generator and works only with Ollama running and the model downloaded (Appendix B.2). Without it, use the recorded runs, which show the same flow.
