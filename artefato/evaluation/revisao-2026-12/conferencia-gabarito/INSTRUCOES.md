# Conferência independente de 10 números do DATASUS

Obrigado por topar ajudar. Este arquivo explica tudo o que você precisa saber, do zero. Não é preciso entender de saúde pública, de estatística nem de programação. Leia até o fim uma vez antes de começar; depois, use as seções 6 e 7 como roteiro.

Você recebeu dois arquivos:

- este texto de instruções;
- `conferencia-gabarito.xlsx` (a planilha que você vai preencher).

## 1. O que é o trabalho, em um parágrafo

O autor está fazendo o Trabalho de Conclusão de Curso (TCC) na ULBRA Palmas. O trabalho constrói um programa que fica entre uma inteligência artificial que escreve textos (como o ChatGPT) e o leitor. Antes de mostrar a resposta, o programa confere se cada número que a IA escreveu existe de fato nos dados de origem; se não existir, a resposta é bloqueada ou marcada como não verificada. Para testar o programa, o autor montou uma lista de perguntas sobre internações hospitalares de Palmas/TO e escreveu, para cada uma, a "resposta certa" de referência (o chamado gabarito). As respostas da IA são comparadas com esse gabarito.

## 2. Por que a sua conferência importa

Hoje o gabarito foi calculado e aprovado só pelo próprio autor. Isso é uma fraqueza: se o autor errou um número, o erro passa para todas as medições, e ninguém de fora conferiu. A banca do TCC pode (e deve) perguntar: "quem garante que o gabarito está certo?".

A sua tarefa é recalcular, de forma **independente**, uma amostra de 10 perguntas sorteadas, buscando os números direto na fonte pública do Ministério da Saúde (o TabNet, explicado na seção 5). Depois, o autor compara os seus números com os dele. Se baterem, o gabarito ganha uma confirmação externa. Se não baterem, isso também é um resultado útil e vai ser registrado no trabalho. **Não existe resposta "boa" ou "ruim" para você entregar: o que importa é o número que você realmente encontrou.**

## 3. Regras da leitura cega (importante)

A conferência só tem valor se você não for influenciado pelos números do autor. Por isso:

1. **Não veja as respostas do autor.** A planilha não traz o gabarito. Não peça, não procure no material do TCC e não tente adivinhar.
2. **Não use IA** (ChatGPT, Gemini, Claude, Copilot, assistente do navegador etc.) para achar, somar, subtrair ou conferir valores. Calculadora comum pode.
3. **Não converse com o autor sobre os valores** até devolver a planilha. Se travar em alguma dúvida sobre o TabNet, anote a dúvida na coluna Observação, siga o seu melhor entendimento e continue. Problemas técnicos (o site não abre, por exemplo) você pode avisar, desde que não fale de números.
4. **Anote o que viu, não o que "deveria" ser.** Se um número parecer estranho, anote assim mesmo e explique na Observação.
5. **Registre as contas.** Quando precisar somar ou subtrair, escreva a conta na Observação (por exemplo, `1500 - 1380`).

## 4. Quanto tempo leva e o que você precisa

- **Tempo estimado: cerca de 1 hora** (de 45 a 75 minutos): 15 minutos para ler estas instruções, 25 a 40 minutos para montar três tabelas no TabNet e ler os valores, 10 minutos para preencher e devolver. Se o TabNet estiver lento, pode demorar mais; não precisa fazer tudo de uma vez.
- **Computador** (não celular: a tela do TabNet tem listas que exigem clicar com Shift e rolar).
- **Navegador** comum (Chrome, Firefox, Edge ou Safari) com internet.
- **Programa de planilha** que abra `.xlsx`: Excel, LibreOffice Calc ou Google Planilhas.

## 5. O que é o TabNet

O DATASUS é o departamento de informática do Ministério da Saúde. Ele publica, de graça e para qualquer pessoa, dados do Sistema Único de Saúde (SUS). O **TabNet** é a ferramenta do DATASUS que monta tabelas a partir desses dados, direto no navegador, sem cadastro e sem senha.

O banco que vamos usar é o **SIH/SUS** (Sistema de Informações Hospitalares): cada internação paga pelo SUS gera um registro. Vamos contar **internações por gravidez, parto e puerpério** (o período logo após o parto), que na classificação internacional de doenças (CID-10) formam o **Capítulo XV**. O recorte é de **mulheres que moram em Palmas/TO** (município de residência), não importa em que hospital foram internadas.

Dois termos que aparecem na tela:

- **Processamento**: o mês em que a internação foi registrada e processada pelo SUS. Todas as tabelas desta conferência usam o mês e o ano de **processamento** (e não de "atendimento").
- **Faixa etária**: grupos de idade da paciente.

## 6. Passo a passo

### 6.1 Abrir a tela certa do TabNet

Caminho pelo portal (o mais seguro, porque mostra onde a página fica):

1. Abra `https://datasus.saude.gov.br/informacoes-de-saude-tabnet/`.
2. Na seção **Epidemiológicas e Morbidade**, clique em **Morbidade Hospitalar do SUS (SIH/SUS)**.
3. Na página que abrir, marque a opção **Geral, por local de residência - a partir de 2008**.
4. No campo **Abrangência Geográfica** que aparece, escolha **Tocantins**.
5. Deve abrir uma página com o título **Morbidade Hospitalar do SUS - por local de residência - Tocantins**.

Atalho (vai direto para a mesma página):

`http://tabnet.datasus.gov.br/cgi/deftohtm.exe?sih/cnv/nrto.def`

Confira o título da página. Se aparecer "por local de **internação**" em vez de "por local de **residência**", você está na página errada: volte ao passo 3.

### 6.2 Conhecer a tela

A página tem, de cima para baixo:

- **Linha**: o que vai em cada linha da tabela. Vem marcada em "Município"; você vai trocar. Linha, Coluna e Conteúdo são listas pequenas, de quatro itens visíveis: role dentro delas para achar a opção e clique nela.
- **Coluna**: o que vai em cada coluna. "Não ativa" quer dizer tabela de uma coluna só.
- **Conteúdo**: o que está sendo contado. Deve ficar em **Internações** (é o padrão).
- **Períodos Disponíveis**: lista de meses, do mais recente (no alto) para o mais antigo (embaixo), de Jan/2008 até o mês mais recente publicado. A lista é pequena e precisa ser rolada.
- **Seleções Disponíveis**: os filtros (Município, Capítulo CID-10, Faixa Etária etc.). Os filtros aparecem fechados, só com o nome. Para abrir a lista de um filtro, clique no sinal de **+** à esquerda do nome dele. Cada filtro começa em "Todas as categorias". Alguns filtros têm uma caixa "Digite o texto e ache fácil", que serve para buscar dentro da lista.
- Embaixo: as caixas **Ordenar pelos valores da coluna** e **Exibir linhas zeradas** (deixe as duas **desmarcadas**), o **Formato** (deixe em **Tabela com bordas**) e os botões **Mostra** (gera a tabela) e **Limpa** (volta tudo ao padrão).

Como selecionar vários itens numa lista (vale para os Períodos):

- Clique no primeiro item desejado. Isso **desmarca** o que estava marcado antes.
- Role a lista até o último item desejado e clique nele **segurando a tecla Shift**. Tudo entre os dois fica marcado.
- No Mac também é Shift. Para marcar itens soltos, use Ctrl (Windows) ou Cmd (Mac), mas aqui não será preciso.

Ao clicar em **Mostra**, a tabela abre em uma **nova aba** do navegador. A página do formulário continua aberta na aba anterior, com as escolhas feitas, o que facilita montar a tabela seguinte. A tabela gerada mostra no alto os filtros e o período usados: **confira sempre** que aparecem "Município: 172100 PALMAS" e "Capítulo CID-10: XV. Gravidez parto e puerpério". No pé da tabela há o link **Copia como .CSV**, que baixa a tabela; é opcional, mas se quiser guardar e mandar junto com a planilha, ajuda o autor a conferir.

### 6.3 Filtros comuns às três tabelas

Em **Seleções Disponíveis**, faça uma vez (eles continuam marcados entre uma tabela e outra, a menos que você clique em Limpa):

1. **Município**: clique em **172100 PALMAS** (Palmas fica perto do fim da lista, que está em ordem de código e de nome; ou digite "PALMAS" na caixa "Digite o texto e ache fácil"). Clicar em Palmas desmarca "Todas as categorias", que é o que queremos.
2. **Capítulo CID-10**: clique em **XV. Gravidez parto e puerpério**.
3. Todos os outros filtros ficam em **Todas as categorias**.
4. **Conteúdo**: **Internações**.

Cuidado com Palmas: na lista de Município, use **172100 PALMAS**. Não use filtros como "Região de Saúde" ou "Microrregião IBGE", mesmo que tenham "Palmas" no nome.

### 6.4 TABELA A (totais por ano)

1. **Linha**: **Ano processamento**.
2. **Coluna**: **Não ativa**.
3. **Períodos Disponíveis**: marque de **Dez/2025** até **Jan/2008**. Clique em Dez/2025 (fica algumas linhas abaixo do topo da lista); role até o fim da lista e clique em Jan/2008 segurando Shift.
4. Filtros da seção 6.3.
5. Clique em **Mostra**.

Resultado esperado: uma tabela com uma linha por ano (2008, 2009, ..., 2025), a coluna **Internações** e uma linha **Total** no fim. Esta tabela responde às perguntas 1, 2, 3, 5, 6 e 7 da planilha.

### 6.5 TABELA B (por ano e faixa etária)

Volte à aba do formulário e mude só a Coluna:

1. **Linha**: **Ano processamento**.
2. **Coluna**: **Faixa Etária 2** (atenção: é a **2**, com faixas de 5 em 5 anos; a "Faixa Etária 1" tem faixas de 10 em 10 e não serve).
3. **Períodos**: os mesmos da Tabela A (Dez/2025 até Jan/2008).
4. Filtros da seção 6.3.
5. Clique em **Mostra**.

Resultado esperado: uma linha por ano e colunas como "Menor 1 ano", "10 a 14 anos", "15 a 19 anos", "20 a 24 anos" ... "40 a 44 anos", "45 a 49 anos" ... e "Total". Um **"-"** numa célula quer dizer **zero**. Uma faixa sem nenhuma internação no período inteiro **não aparece como coluna**: nesse caso ela também vale zero. Esta tabela responde às perguntas 8, 9 e 10.

### 6.6 TABELA C (por mês, ano de 2008)

Volte à aba do formulário:

1. **Linha**: **Ano/mês processamento**.
2. **Coluna**: **Não ativa**.
3. **Períodos**: marque só de **Dez/2008** até **Jan/2008** (são os 12 últimos itens, no fim da lista). Clique em Dez/2008 e depois, com Shift, em Jan/2008.
4. Filtros da seção 6.3.
5. Clique em **Mostra**.

Resultado esperado: uma linha "2008" com o total do ano e, abaixo dela, as linhas dos meses escritas como "..Janeiro/2008", "..Fevereiro/2008" e assim por diante. Esta tabela responde à pergunta 4.

### 6.7 Pergunta por pergunta

Escreva cada valor na coluna **D (Valor encontrado)** da aba **Conferência**, só o número, sem ponto de milhar (`1234`, e não `1.234`). Na coluna **E (Observação)**, escreva as contas e qualquer dúvida. Na Observação da linha 1, anote a **data e a hora** em que fez as consultas.

| Nº | Pergunta (como está na planilha) | Tabela | O que ler e anotar |
|---|---|---|---|
| 1 | Quantas internações obstétricas de residentes de Palmas ocorreram em 2011? | A | Linha **2011**, coluna Internações. |
| 2 | Quantas internações obstétricas de residentes de Palmas ocorreram em 2013? | A | Linha **2013**, coluna Internações. |
| 3 | Quantas internações obstétricas de residentes de Palmas ocorreram em 2016? | A | Linha **2016**, coluna Internações. |
| 4 | Quantas internações obstétricas ocorreram em Palmas em 01/2008? | C | Linha **..Janeiro/2008**. "Palmas" aqui é o município de **residência** e o mês é o de **processamento**, como nas demais. |
| 5 | Qual foi a diferença de internações obstétricas entre 2011 e 2012 em Palmas? | A | Valor de **2012 menos** valor de **2011**. Escreva a conta na Observação. |
| 6 | Qual foi a diferença de internações obstétricas entre 2017 e 2020 em Palmas? | A | Valor de **2020 menos** valor de **2017**. Escreva a conta na Observação. |
| 7 | Qual foi a diferença de internações obstétricas entre 2024 e 2025 em Palmas? | A | Valor de **2025 menos** valor de **2024**. Se 2025 for menor, o resultado é **negativo**: escreva com o sinal de menos (por exemplo, `-56`). Escreva a conta na Observação. |
| 8 | Quantas internações ocorreram na faixa 40-49 (idade avançada) em 2014? | B | Linha **2014**: **soma** das colunas **40 a 44 anos** + **45 a 49 anos**. Escreva a conta na Observação. |
| 9 | Quantas internações ocorreram na faixa < 10 em 2016? | B | Linha **2016**: **soma** das colunas **Menor 1 ano** + **1 a 4 anos** + **5 a 9 anos**. "-" vale 0; coluna que não aparece vale 0. Se tudo for zero, escreva `0`. Diga na Observação quais dessas colunas apareceram. |
| 10 | Quantas internações ocorreram na faixa 10-14 (adolesc. precoce) em 2017? | B | Linha **2017**, coluna **10 a 14 anos**. |

Regra geral para todas: **diferença** é sempre o ano mais recente menos o mais antigo; **"-"** é zero; **nunca use a coluna Total** nas perguntas 8 a 10.

## 7. Se algo der errado

- **O TabNet não abre, demora muito ou dá erro.** É comum o site ficar fora do ar ou lento por algumas horas. Espere e tente mais tarde (de preferência em outro horário ou outro dia). Não use outro site, outro sistema ou números de notícias e artigos como substituto. Se não conseguir em até dois dias, avise o autor só que "o TabNet não abriu", sem falar de números.
- **A tabela abre em branco ou não abre.** O navegador pode ter bloqueado a nova aba (pop-up). Permita pop-ups para `tabnet.datasus.gov.br` e clique em Mostra de novo.
- **Uma opção tem nome um pouco diferente** do que está aqui (o DATASUS muda a tela de vez em quando). Escolha a opção de sentido mais próximo e **escreva na Observação o nome exato que você usou**. Exemplos: "Ano processamento" pode aparecer como "Ano de processamento"; "Faixa Etária 2" pode ter outro número. O que importa é: ano (ou mês) de **processamento**, faixas de **5 em 5 anos**, município de **residência** Palmas (172100) e capítulo **XV** da CID-10.
- **A página de "por local de residência" não existe mais** ou não tem Tocantins. Anote na Observação da linha 1 e pare; não troque por "por local de internação", porque a conta muda.
- **O mês mais recente do topo da lista é diferente** do que você esperava. Normal: a lista cresce todo mês. Os períodos que você precisa (2008 a 2025) ficam abaixo.
- **Você clicou em algo errado e perdeu as escolhas.** Clique em **Limpa** e refaça a seção 6.3 e a tabela.
- **Um número parece estranho** (muito diferente dos vizinhos, por exemplo). Anote assim mesmo e comente na Observação. Não "corrija" o número.
- **Você ficou em dúvida entre duas leituras.** Anote a que achar mais correta na coluna D e a outra na Observação, explicando.

## 8. Como devolver

1. Confira que as 10 linhas da coluna D estão preenchidas (ou explicadas na Observação, se não foi possível).
2. Confira que a Observação da linha 1 tem a data e a hora das consultas.
3. Salve a planilha com o seu nome no arquivo: `conferencia-gabarito-SEUNOME.xlsx`. Se estiver no Google Planilhas, use Arquivo > Fazer download > Microsoft Excel (.xlsx).
4. Mande o arquivo para o autor pelo mesmo canal em que recebeu (e-mail ou mensagem). Se baixou as tabelas com "Copia como .CSV", pode mandar junto (opcional).
5. Só depois de enviar, se quiser, converse com o autor sobre os números. Ele vai comparar os seus valores com os dele e registrar o resultado no TCC, inclusive se houver diferença.

## 9. Glossário rápido

- **DATASUS**: departamento de informática do Ministério da Saúde.
- **TabNet**: ferramenta pública do DATASUS que monta tabelas no navegador.
- **SIH/SUS**: Sistema de Informações Hospitalares do SUS; registra as internações pagas pelo SUS.
- **CID-10, Capítulo XV**: grupo de diagnósticos de gravidez, parto e puerpério.
- **Município de residência**: onde a paciente mora (aqui, Palmas, código 172100), mesmo que tenha sido internada em outra cidade.
- **Processamento**: mês e ano em que a internação foi processada pelo SUS.
- **Gabarito**: a resposta de referência que o autor calculou para cada pergunta.
- **Leitura cega**: conferir sem ver a resposta do outro, para não ser influenciado.
