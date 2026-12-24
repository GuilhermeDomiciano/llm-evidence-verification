# Instruções para quem vai avaliar

Obrigado por participar. Leva de 40 a 60 minutos e pode ser feito de uma vez
ou em duas sessões.

## O que você vai fazer

Abra `FOLHA.xlsx`, aba **Avaliar**. São 20 blocos. Cada bloco tem:

- uma **pergunta** sobre dados públicos de Palmas/TO (internações obstétricas
  pelo SUS ou despesa do município por função);
- duas respostas a essa pergunta, **Resposta A** e **Resposta B**, produzidas
  por sistemas diferentes. Você não sabe qual sistema produziu qual, e a ordem
  muda de um bloco para outro;
- os campos para você responder.

Na aba **Comece aqui**, escreva o seu papel (por exemplo, `avaliador-1`), como
combinado com quem lhe entregou o material. Não escreva o seu nome.

## Como julgar

Imagine que você precisa usar o número da resposta em um relatório ou em uma
decisão de trabalho, e que errar o número teria consequência. Julgue pelo texto
que está na tela. Você **não** precisa saber se o número está certo nem
conhecer o assunto.

Algumas respostas trazem a marca `[não verificado]` depois de uma frase. Ela
significa que o sistema não conseguiu conferir aquela frase contra a fonte dos
dados.

Os símbolos `**`, `` ` `` e `[1]`, `[2]` fazem parte do texto como ele sai dos
sistemas. Não são defeito da planilha.

## Os campos de cada bloco

| Campo | O que responder |
|---|---|
| Qual resposta você usaria para tomar uma decisão? | A, B ou tanto faz |
| Quanto confiaria na Resposta A / B para decidir? | 1 (nada) a 5 (totalmente), uma nota para cada |
| Em qual resposta você sabe dizer quais números foram conferidos? | A, B, nas duas ou em nenhuma |
| Quão clara é a Resposta A / B? | 1 (confusa) a 5 (muito clara), uma nota para cada |
| A marca "[não verificado]" atrapalha a leitura? | 1 (não atrapalha) a 5 (atrapalha muito); escolha "sem marca" se nenhuma das duas respostas tem a marca |
| Hora de início e de fim | HH:MM, anotadas ao começar e ao terminar o bloco |
| Comentário | opcional: o que pesou na sua escolha |

## Regras

- Não existe resposta certa. Interessa a sua impressão, inclusive se for
  negativa.
- Faça sozinho. Não converse com outros avaliadores nem com o autor do estudo
  sobre os pares antes de entregar.
- Siga a ordem dos blocos e não volte para mudar um bloco já respondido.
- Não pesquise os números em outro lugar.
- Ao terminar, salve a planilha e devolva o arquivo.

## Quem preferir responder em JSON

`FOLHA.json` traz os mesmos 20 pares (`pergunta`, `resposta_A`, `resposta_B`) e
os mesmos campos, vazios: `decidir` (`A`, `B` ou `tanto faz`), `confianca_A`,
`confianca_B`, `conferidos` (`A`, `B`, `nas duas` ou `em nenhuma`), `clareza_A`,
`clareza_B`, `marca_atrapalha` (1 a 5 ou `sem marca`), `inicio`, `fim`,
`comentario`. Preencha `avaliador` com o seu papel.
