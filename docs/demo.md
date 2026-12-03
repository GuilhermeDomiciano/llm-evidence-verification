# Demonstração do artefato

A demonstração mostra uma resposta de modelo passando pela governança: cada frase é conferida contra a evidência, a que confere é exibida, a que não tem apoio é marcada e a que contradiz a fonte é bloqueada, e tudo fica gravado numa trilha de auditoria encadeada por hash. Nada é recalculado para a tela: a interface lê só a trilha.

## Comando

```bash
./setup.sh demo                  # terminal + interface em http://127.0.0.1:5173/
./setup.sh demo --sem-interface  # só o terminal
```

O terminal roda o subcomando `demo` (sem modelo) e confere a trilha que acabou de gravar (`AUDITORIA ÍNTEGRA`). Depois sobem dois servidores, os dois só em 127.0.0.1: a interface (Vite, porta 5173) e o servidor do artefato (`serve`, porta 8000), usado pelo modo ao vivo. Ctrl+C encerra os dois. As trilhas da demonstração vão para um diretório temporário, cujo caminho é impresso no fim.

## O que observar

1. **No terminal:** quatro frases com veredito. Duas `VERIFICADO`, uma `NÃO VERIFICADO` (sai com a marca `[não verificado]`) e uma `BLOQUEADO`, que some da resposta governada porque diz 99 % onde a fonte diz 87,2 %.
2. **Na tela, sem depender de modelo:** os botões "gravada: valor somado" e "gravada: frase bloqueada" (no rodapé, "exemplo: soma" e "exemplo: bloqueio") abrem execuções gravadas. "começar" e "próxima frase" passam pelas frases da resposta uma a uma, com a evidência de cada uma, até o veredito final; "inspecionar (i)" abre a trilha por trás da tela. A frase bloqueada aparece redigida e abre ao ser acionada, com veredito e motivo.
3. **"números medidos":** as tabelas de recuperação e de verificadores, incluindo o que reprovou. São agregados de 60 perguntas, não da execução exibida.

O modo ao vivo (caixa de pergunta) chama o gerador Ollama e só funciona com o Ollama rodando e o modelo baixado (Apêndice B.2); sem ele, use as execuções gravadas, que mostram o mesmo fluxo.
