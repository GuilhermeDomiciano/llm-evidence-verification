#!/usr/bin/env python3
"""Régua B: leitura independente de valores medidos e de valores sem fonte.

Implementada só a partir de ESPEC.md (deste diretório) e dos arquivos de dados
permitidos. Só biblioteca padrão; determinística; sem modelo de linguagem.

Uso:
    python3 regua_b.py --records CAMINHO --questions CAMINHO \
        --corpus-dir DIR --derived CAMINHO --out SAIDA.jsonl

Organização do arquivo:
    1. leitor de números (varredura caractere a caractere, sem exclusões);
    2. exclusões 1 a 12 (uma função pequena por regra);
    3. fontes: corpus, anos do corpus, derivações, parâmetros da pergunta;
    4. avaliação de um registro e linha de comando.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, localcontext
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Leitor de números
# ---------------------------------------------------------------------------

# Espaços aceitos entre o número e a escala ou o sinal de porcentagem.
# Quebra de linha não entra: escala em outra linha não pertence ao número.
_ESPACOS = " \t   "

# Palavras de escala (comparadas sem acento e em minúsculas). A especificação
# lista só estas cinco; "trilhão", "mi", "bi" e "k" ficam de fora de propósito.
_ESCALAS = {
    "mil": Decimal(10) ** 3,
    "milhao": Decimal(10) ** 6,
    "milhoes": Decimal(10) ** 6,
    "bilhao": Decimal(10) ** 9,
    "bilhoes": Decimal(10) ** 9,
}


@dataclass(frozen=True)
class Numero:
    """Um número lido do texto, antes de qualquer exclusão."""

    inicio: int        # posição do primeiro algarismo
    fim: int           # posição logo depois do último algarismo
    fim_total: int     # idem, contando escala e porcentagem
    bruto: str         # o trecho numérico como foi escrito
    valor: Decimal     # módulo do valor, já com a escala aplicada
    simples: bool      # só algarismos, sem separador (ex.: "2024")
    escala: bool       # veio seguido de mil/milhão/bilhão
    porcentagem: bool  # veio seguido de % ou "por cento"
    pedaco: bool       # sobrou de uma sequência que não se lê como um número só


def _eh_algarismo(c: str) -> bool:
    # Só algarismos ASCII. Sobrescritos e algarismos de outros alfabetos não
    # são lidos como número.
    return "0" <= c <= "9"


def sem_acento(texto: str) -> str:
    decomposto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn").lower()


def _interpretar(grupos: list[str], seps: list[str]) -> Decimal | None:
    """Lê uma sequência `grupo sep grupo sep ... grupo` como UM número.

    Devolve None quando a sequência não se lê como um número só. A ordem dos
    casos é a ordem de preferência: primeiro a notação brasileira, depois as
    leituras "sem ambiguidade" de separadores trocados.
    """
    n = len(seps)
    juntos = "".join(grupos)
    if n == 0:
        return Decimal(juntos)

    cabeca, meio, ultimo = grupos[0], grupos[1:-1], grupos[-1]
    cabeca_ok = 1 <= len(cabeca) <= 3
    meio_ok = all(len(g) == 3 for g in meio)
    inteiro = "".join(grupos[:-1])

    # (a) Brasileira com decimal: pontos de milhar e UMA vírgula no fim.
    #     Com uma vírgula só (sem ponto), a cabeça pode ter qualquer tamanho:
    #     "14790157,37", "16,8". Pela regra literal, "4,130" vale 4,13.
    if seps[-1] == "," and all(s == "." for s in seps[:-1]):
        if n == 1 or (cabeca_ok and meio_ok):
            return Decimal(inteiro + "." + ultimo)

    # (b) Brasileira inteira: só pontos, grupos de três ("4.130", "12.527").
    #     Exceção decidida: cabeça só de zeros com um ponto ("0.400") é decimal,
    #     porque ninguém escreve milhar começando por zero.
    if all(s == "." for s in seps) and cabeca_ok and meio_ok and len(ultimo) == 3:
        if n == 1 and set(cabeca) == {"0"}:
            return Decimal(cabeca + "." + ultimo)
        return Decimal(juntos)

    # (c) Separadores trocados sem ambiguidade (texto da especificação):
    #     grupos de três e exatamente dois algarismos finais, com quaisquer
    #     separadores: "38,913,145.56", "38,897.835,55".
    if n >= 2 and cabeca_ok and meio_ok and len(ultimo) == 2:
        return Decimal(inteiro + "." + ultimo)

    # (d) Um ponto só que não pode ser milhar (não há três algarismos depois,
    #     ou a cabeça tem mais de três): decimal à inglesa. "0.4", "10.5".
    if n == 1 and seps[0] == "." and (len(ultimo) != 3 or not cabeca_ok):
        return Decimal(cabeca + "." + ultimo)

    # (e) Duas ou mais vírgulas com grupos de três: milhar à inglesa
    #     ("38,913,145"). Vírgula decimal não se repete, então não há dúvida.
    if n >= 2 and all(s == "," for s in seps) and cabeca_ok and meio_ok and len(ultimo) == 3:
        return Decimal(juntos)

    # (f) Vírgulas de milhar e um ponto decimal no fim, com qualquer número de
    #     casas ("1,234,567.5"). Com duas casas já caiu em (c).
    if n >= 2 and seps[-1] == "." and all(s == "," for s in seps[:-1]) and cabeca_ok and meio_ok:
        return Decimal(inteiro + "." + ultimo)

    return None


def _escala_e_porcentagem(texto: str, fim: int) -> tuple[Decimal | None, bool, int]:
    """Olha o que vem logo depois do número: escala e/ou porcentagem."""
    n = len(texto)
    fator = None
    pos = fim

    def pula_espacos(i: int) -> int:
        while i < n and texto[i] in _ESPACOS:
            i += 1
        return i

    # Escala: a palavra inteira tem de ser uma das cinco ("mil" sim,
    # "milhares" e "militar" não). Aceita colada ao número ("2mil").
    i = pula_espacos(pos)
    j = i
    while j < n and texto[j].isalpha():
        j += 1
    if j > i and sem_acento(texto[i:j]) in _ESCALAS:
        fator = _ESCALAS[sem_acento(texto[i:j])]
        pos = j

    # Porcentagem: "%" ou "por cento". Não muda o valor; só é registrada.
    i = pula_espacos(pos)
    if i < n and texto[i] == "%":
        return fator, True, i + 1
    if re.match(r"por[ \t ]+cento(?![^\W\d_])", texto[i:], re.IGNORECASE):
        return fator, True, i + re.match(r"por[ \t ]+cento", texto[i:], re.IGNORECASE).end()
    return fator, False, pos


def ler_numeros(texto: str) -> list[Numero]:
    """Lê todos os números do texto, sem nenhuma exclusão.

    Varredura explícita: junta sequências de algarismos ligadas por UM ponto ou
    UMA vírgula que estejam entre dois algarismos. Pontuação de fim de frase
    nunca entra, porque depois dela não vem algarismo. O sinal não é lido: a
    comparação é sempre pelo módulo.
    """
    numeros: list[Numero] = []
    n = len(texto)
    i = 0
    while i < n:
        if not _eh_algarismo(texto[i]):
            i += 1
            continue
        # Junta os grupos de algarismos e os separadores entre eles.
        trechos: list[tuple[int, int]] = []
        seps: list[str] = []
        j = i
        while True:
            k = j
            while k < n and _eh_algarismo(texto[k]):
                k += 1
            trechos.append((j, k))
            if k + 1 < n and texto[k] in ".," and _eh_algarismo(texto[k + 1]):
                seps.append(texto[k])
                j = k + 1
            else:
                j = k
                break
        # Se a sequência inteira não é um número só ("1.2.3", "28.11.2026"),
        # lê o maior prefixo que seja um número e recomeça no grupo seguinte.
        a = 0
        while a < len(trechos):
            for b in range(len(trechos) - 1, a - 1, -1):
                grupos = [texto[s:e] for s, e in trechos[a:b + 1]]
                valor = _interpretar(grupos, seps[a:b])
                if valor is not None:
                    break
            inicio, fim = trechos[a][0], trechos[b][1]
            fator, pct, fim_total = _escala_e_porcentagem(texto, fim)
            if fator is not None:
                valor = valor * fator
            numeros.append(Numero(
                inicio=inicio, fim=fim, fim_total=fim_total,
                bruto=texto[inicio:fim], valor=valor.copy_abs(),
                simples=(a == b), escala=fator is not None, porcentagem=pct,
                pedaco=not (a == 0 and b == len(trechos) - 1),
            ))
            a = b + 1
        i = j
    return numeros


def canonico(valor: Decimal) -> str:
    """Texto decimal canônico: ponto decimal, sem zeros à direita, sem sinal."""
    valor = valor.copy_abs()
    if valor == 0:
        return "0"
    texto = format(valor, "f")
    if "." in texto:
        texto = texto.rstrip("0").rstrip(".")
    return texto


# ---------------------------------------------------------------------------
# 2. Exclusões 1 a 12
# ---------------------------------------------------------------------------

# Regra 3: marcador de citação. Até três algarismos por item, para que um
# valor entre colchetes ("[4130]") não seja tomado por citação.
_RE_CITACAO = re.compile(r"\[\^?\s*\d{1,3}(?:\s*[,;–-]\s*\d{1,3})*\s*\]")

# Regra 4: numeração de lista no começo da linha ("1.", "2)", "1.1."), depois
# de recuo ou de marcação markdown, e seguida de espaço e de algum texto.
# Só um ou dois algarismos: "413. Esse valor..." no começo da linha é valor.
_RE_LISTA = re.compile(
    r"^[ \t>#*_-]*(\d{1,2}(?:\.\d{1,2})*)[.)][*_]*(?=[ \t]+\S)", re.MULTILINE)

# Regra 5: número/ano de norma ("12.527/2011", "4.320/64").
_RE_LEGAL = re.compile(
    r"(?<![\d/.,])(\d{1,3}(?:\.\d{3})+|\d+)/(\d{4}|\d{2})(?!\d)(?![/.,]\d)")

# Regra 11: datas de calendário.
_MESES = (r"janeiro|fevereiro|mar[cç]o|abril|maio|junho|julho|agosto|"
          r"setembro|outubro|novembro|dezembro")
_RE_DATAS = [
    (re.compile(r"(?<![\d/.,-])(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})(?![\d/])"), "dma"),
    (re.compile(r"(?<![\d/.,-])(\d{1,2})\.(\d{1,2})\.(\d{4})(?!\d)(?![.,]\d)"), "dma"),
    (re.compile(r"(?<![\d/.,-])(\d{1,2})-(\d{1,2})-(\d{4})(?!\d)(?![.,-]\d)"), "dma"),
    (re.compile(r"(?<![\d/.,-])(\d{4})-(\d{2})-(\d{2})(?!\d)(?![.,-]\d)"), "amd"),
]
# Data por extenso só quando tem o dia: "28 de novembro de 2026", "5 de março".
# "novembro de 2054" sem dia NÃO é tratado aqui: o ano segue a regra 2.
_RE_DATA_EXTENSO = re.compile(
    r"(?<![\d.,/])(\d{1,2})[º°]?[ \t]+de[ \t]+(?:" + _MESES + r")(?![^\W\d_])"
    r"(?:[ \t]+de[ \t]+\d{4}(?!\d)(?![.,]\d))?", re.IGNORECASE)

# Regras 5 e 6: rótulos que dão nome a uma coisa. Comparados sem acento e em
# minúsculas. Os onze da especificação, mais "art." e os rótulos de norma.
_ROTULOS = (
    r"funcao|funcoes|subfuncao|subfuncoes|anexos?|bimestres?|evidencias?|"
    r"codigos?|artigos?|arts?\.?|leis?|item|itens|paginas?|secao|secoes|"
    r"decretos?|portarias?|resolucao|resolucoes|emendas?|incisos?|paragrafos?|§{1,2}"
)
_QUALIFICADORES = (r"complementar|federal|municipal|estadual|organica|"
                   r"ordinaria|constitucional|normativa")
_MARCA_NUMERO = r"(?:(?:n[ºo°]|n\.[ºo°]?|numero|#)\.?[ \t ]*)?"
_RE_ROTULO = re.compile(
    r"(?<![a-z0-9_])(?P<rot>" + _ROTULOS + r")"
    r"(?:[ \t]+(?:" + _QUALIFICADORES + r"))*"
    r"[ \t ]*" + _MARCA_NUMERO + r"$")
# "nº 123" sem rótulo antes também dá nome a uma coisa.
_RE_SO_NUMERO = re.compile(r"(?<![a-z0-9_])n\.?[º°][ \t ]*$")
# Depois de rótulo no plural, a enumeração continua: "Anexos 01, 02 e 03".
_RE_CONTINUA = re.compile(r"^[ \t]*(?:,[ \t]*e|,|e|ou|a)[ \t]*$")

# Regra 9: extensões que marcam nome de arquivo.
_RE_ARQUIVO = re.compile(
    r"\.(?:csv|json|jsonl|md|txt|dbc|dbf|pdf|xls|xlsx|ods|py|zip|parquet|html?|xml|ya?ml)$",
    re.IGNORECASE)
_BORDA_PEDACO = "`\"'()[]<>{},;:.!?*"

# Regra 10: código de classificação antes de nome com inicial maiúscula.
_RE_NOME_MAIUSCULO = re.compile(r"[ \t]*[–—-][ \t]*[A-ZÀ-Þ][a-zà-ÿ]")


def _letra_ou_digito(c: str) -> bool:
    return c.isalnum()


def _datas(texto: str) -> list[tuple[int, int]]:
    trechos = []
    for padrao, ordem in _RE_DATAS:
        for m in padrao.finditer(texto):
            if ordem == "dma":
                dia, mes = int(m.group(1)), int(m.group(2))
            else:
                dia, mes = int(m.group(3)), int(m.group(2))
            if 1 <= dia <= 31 and 1 <= mes <= 12:
                trechos.append(m.span())
    for m in _RE_DATA_EXTENSO.finditer(texto):
        if 1 <= int(m.group(1)) <= 31:
            trechos.append(m.span())
    return trechos


def _rotulo_antes(texto: str, inicio: int):
    """Devolve o rótulo que vem logo antes da posição, ou None."""
    antes = sem_acento(texto[max(0, inicio - 60):inicio])
    m = _RE_ROTULO.search(antes)
    if m:
        return m.group("rot")
    if _RE_SO_NUMERO.search(antes):
        return "n"
    return None


def _referencias_legais(texto: str) -> list[tuple[int, int]]:
    trechos = []
    for m in _RE_LEGAL.finditer(texto):
        numero, ano = m.group(1), m.group(2)
        if len(ano) == 4:
            # Ano de norma plausível. "4130/4543" (razão) não entra.
            if 1800 <= int(ano) <= 2100:
                trechos.append(m.span())
        else:
            # Ano de dois algarismos: só com número de três algarismos ou
            # mais ("4.320/64") ou depois de rótulo; "1/12" e "50/50" não.
            algarismos = numero.replace(".", "")
            if len(algarismos) >= 3 or _rotulo_antes(texto, m.start()) is not None:
                trechos.append(m.span())
    return trechos


def _dentro(num: Numero, trechos: list[tuple[int, int]]) -> bool:
    return any(a <= num.inicio and num.fim <= b for a, b in trechos)


def _ordinal(texto: str, num: Numero) -> bool:
    resto = texto[num.fim:num.fim + 2]
    return resto[:1] in ("º", "ª", "°") or resto in (".º", ".ª", ".°")


def _colado_em_letras(texto: str, num: Numero) -> bool:
    """Regra 9: número colado em letras, ou dentro de nome de arquivo/endereço."""
    i, f = num.inicio, num.fim
    antes = texto[i - 1] if i > 0 else ""
    antes2 = texto[i - 2] if i > 1 else ""
    depois = texto[f] if f < len(texto) else ""
    depois2 = texto[f + 1] if f + 1 < len(texto) else ""

    if antes.isalpha():                       # "v2", "RDTO2408"
        return True
    # Sublinhado só cola quando liga a letra ou algarismo ("ano_2024");
    # "_4130_" é itálico de markdown e continua valor.
    if antes == "_" and _letra_ou_digito(antes2):
        return True
    # Letra-hífen-número é identificador: "CID-10", "TOT-001", "covid-19".
    if antes == "-" and antes2.isalpha():
        return True
    if not num.escala:                        # "2mil" é escala, não cola
        if depois.isalpha():                  # "5km", "6o"
            return True
        if depois == "_" and _letra_ou_digito(depois2):
            return True

    # Nome de arquivo, caminho ou endereço: olha o pedaço entre espaços.
    a = i
    while a > 0 and not texto[a - 1].isspace():
        a -= 1
    b = f
    while b < len(texto) and not texto[b].isspace():
        b += 1
    pedaco = texto[a:b].strip(_BORDA_PEDACO)
    if "://" in pedaco or pedaco.lower().startswith("www."):
        return True
    if _RE_ARQUIVO.search(pedaco):
        return True
    if pedaco.startswith(("/", "./", "../", "~/")) and any(c.isalpha() for c in pedaco):
        return True
    return False


def _constante_de_porcentagem(texto: str, num: Numero) -> bool:
    """Regra 8: o 100 de "× 100", "x 100", "* 100"."""
    if num.escala or num.valor != 100:
        return False
    k = num.inicio - 1
    while k >= 0 and texto[k] in _ESPACOS:
        k -= 1
    if k < 0:
        return False
    c = texto[k]
    if c == "×" or texto[:k + 1].endswith("\\times"):
        return True

    def anterior_significativo(pos: int) -> str:
        while pos >= 0 and texto[pos] in _ESPACOS:
            pos -= 1
        return texto[pos] if pos >= 0 else ""

    if c in "xX":
        # O "x" tem de estar sozinho, como operador: "(a/b) x 100", "4543x100".
        ant = texto[k - 1] if k > 0 else ""
        return ant == "" or ant in _ESPACOS or ant in ")]" or _eh_algarismo(ant)
    if c == "*":
        # "**100**" e "*100*" são ênfase de markdown, não multiplicação.
        if k > 0 and texto[k - 1] == "*":
            return False
        if k == num.inicio - 1 and texto[num.fim:num.fim + 1] == "*":
            return False
        # Marcador de lista ("* 100 casos") não tem operando à esquerda.
        ant = anterior_significativo(k - 1)
        return ant != "" and (ant.isalnum() or ant in ")]%")
    return False


def _codigo_de_classificacao(texto: str, num: Numero) -> bool:
    """Regra 10: "16 – Habitação"."""
    if not num.simples or num.pedaco or num.escala or num.porcentagem:
        return False
    if not _RE_NOME_MAIUSCULO.match(texto, num.fim):
        return False
    # Não pode ser o fim de um valor maior, nem vir depois de R$.
    k = num.inicio - 1
    if k >= 0 and texto[k] in ".," and k > 0 and _eh_algarismo(texto[k - 1]):
        return False
    while k >= 0 and texto[k] in _ESPACOS:
        k -= 1
    if k >= 0 and _eh_algarismo(texto[k]):    # "19 486 859 – Total"
        return False
    if k >= 1 and texto[k - 1:k + 1].upper() == "R$":
        return False
    return True


def classificar(texto: str, numeros_parametros=frozenset(), anos=frozenset()):
    """Lê o texto e devolve [(Numero, motivo)]; motivo None = valor medido.

    O motivo, quando há, é o nome da regra de exclusão ("regra 1" ... "regra 11").
    A regra 12 (a marca "[não verificado]") não tem algarismo: nada a excluir;
    ela só não pode ser confundida com citação, e não é.
    """
    texto = unicodedata.normalize("NFC", texto or "")
    citacoes = [m.span() for m in _RE_CITACAO.finditer(texto)]
    listas = [m.span(1) for m in _RE_LISTA.finditer(texto)]
    datas = _datas(texto)
    legais = _referencias_legais(texto)

    resultado = []
    fim_plural = None   # fim do último número excluído por rótulo no plural
    for num in ler_numeros(texto):
        motivo = None
        puro = not num.escala and not num.porcentagem
        rotulo = _rotulo_antes(texto, num.inicio) if puro else None
        if num.valor in numeros_parametros:
            motivo = "regra 1"
        elif (num.simples and puro and not num.pedaco and len(num.bruto) == 4
              and num.valor in anos):
            motivo = "regra 2"
        elif _dentro(num, citacoes):
            motivo = "regra 3"
        elif _dentro(num, listas):
            motivo = "regra 4"
        elif _dentro(num, datas):
            motivo = "regra 11"
        elif _dentro(num, legais):
            motivo = "regra 5"
        elif _ordinal(texto, num):
            motivo = "regra 7"
        elif _colado_em_letras(texto, num):
            motivo = "regra 9"
        elif _constante_de_porcentagem(texto, num):
            motivo = "regra 8"
        elif rotulo is not None:
            motivo = "regra 6"
            if rotulo.rstrip(".").endswith("s"):
                fim_plural = num.fim
        elif (puro and fim_plural is not None
              and _RE_CONTINUA.match(texto[fim_plural:num.inicio])):
            motivo = "regra 6"
            fim_plural = num.fim
        elif _codigo_de_classificacao(texto, num):
            motivo = "regra 10"
        if motivo != "regra 6":
            fim_plural = None
        resultado.append((num, motivo))
    return resultado


def valores_medidos(texto: str, numeros_parametros=frozenset(), anos=frozenset()) -> list[Decimal]:
    """Valores medidos afirmados, na ordem do texto, uma entrada por ocorrência."""
    return [num.valor for num, motivo in classificar(texto, numeros_parametros, anos)
            if motivo is None]


# ---------------------------------------------------------------------------
# 3. Fontes: corpus, anos, derivações, parâmetros
# ---------------------------------------------------------------------------

def _numero_unico(texto: str) -> Decimal | None:
    """Se o texto inteiro é um número só (com sinal, R$ ou %), devolve o valor."""
    texto = unicodedata.normalize("NFC", texto).strip()
    lidos = ler_numeros(texto)
    if len(lidos) != 1:
        return None
    num = lidos[0]
    sobra = texto[:num.inicio] + texto[num.fim_total:]
    if sobra.strip(" \t +-−–R$%") != "":
        return None
    return num.valor


def numeros_dos_parametros(parametros) -> frozenset:
    """Regra 1: os números que são valores dos `parameters` da pergunta.

    Conta valor numérico (2024) e texto que é inteiro um número ("10072207,64").
    Texto com mais coisa ("10-14 (adolesc. precoce)", "Administração") não é
    número e não exclui nada.
    """
    achados = set()

    def visita(v):
        if isinstance(v, bool) or v is None:
            return
        if isinstance(v, (int, Decimal)):
            achados.add(Decimal(v).copy_abs())
        elif isinstance(v, float):
            achados.add(Decimal(repr(v)).copy_abs())
        elif isinstance(v, str):
            unico = _numero_unico(v)
            if unico is not None:
                achados.add(unico)
        elif isinstance(v, (list, tuple)):
            for item in v:
                visita(item)
        elif isinstance(v, dict):
            for item in v.values():
                visita(item)

    visita(parametros)
    return frozenset(achados)


def _numeros_de_json(dado, achados: set) -> None:
    """Todo número de um JSON: valores numéricos e números dentro de textos e chaves."""
    if isinstance(dado, bool) or dado is None:
        return
    if isinstance(dado, (int, Decimal)):
        achados.add(Decimal(dado).copy_abs())
    elif isinstance(dado, str):
        achados.update(n.valor for n in ler_numeros(unicodedata.normalize("NFC", dado)))
    elif isinstance(dado, list):
        for item in dado:
            _numeros_de_json(item, achados)
    elif isinstance(dado, dict):
        for chave, item in dado.items():
            _numeros_de_json(chave, achados)
            _numeros_de_json(item, achados)


def carregar_corpus(diretorio) -> tuple[frozenset, frozenset]:
    """Lê o diretório do corpus: (números com fonte, anos do corpus).

    No corpus todo número conta, sem as exclusões 1 a 12. Isso inclui
    sequências de algarismos dentro de hashes e de nomes de arquivo.
    Anos do corpus: valores das colunas `ano` e `exercicio` dos .csv.
    """
    fontes: set = set()
    anos: set = set()
    raiz = Path(diretorio)
    if not raiz.is_dir():
        raise SystemExit(f"diretório do corpus não existe: {diretorio}")
    arquivos = sorted(p for p in raiz.rglob("*")
                      if p.is_file() and not any(parte.startswith(".") for parte in p.relative_to(raiz).parts))
    for caminho in arquivos:
        try:
            texto = caminho.read_bytes().decode("utf-8-sig")
        except UnicodeDecodeError:
            print(f"aviso: arquivo do corpus ignorado (não é UTF-8): {caminho}", file=sys.stderr)
            continue
        texto = unicodedata.normalize("NFC", texto)
        sufixo = caminho.suffix.lower()
        if sufixo == ".json":
            # Lido pela estrutura, para que escapes como ç não virem número.
            try:
                _numeros_de_json(json.loads(texto, parse_float=Decimal), fontes)
                continue
            except ValueError:
                pass   # JSON inválido: lê como texto comum
        fontes.update(n.valor for n in ler_numeros(texto))
        if sufixo == ".csv":
            linhas = list(csv.reader(texto.splitlines(), delimiter=";"))
            if linhas:
                cabecalho = [sem_acento(c.strip()) for c in linhas[0]]
                colunas = [i for i, c in enumerate(cabecalho) if c in ("ano", "exercicio")]
                for linha in linhas[1:]:
                    for i in colunas:
                        if i < len(linha) and linha[i].strip().isdigit():
                            anos.add(Decimal(int(linha[i].strip())))
    return frozenset(fontes), frozenset(anos)


def carregar_derivados(caminho) -> frozenset:
    """Campo `value` de cada entrada do arquivo de derivações (em módulo)."""
    with open(caminho, encoding="utf-8-sig") as f:
        entradas = json.load(f, parse_float=Decimal)
    valores = set()
    for entrada in entradas:
        bruto = entrada.get("value")
        if isinstance(bruto, bool) or bruto is None:
            continue
        if isinstance(bruto, (int, Decimal)):
            valores.add(Decimal(bruto).copy_abs())
            continue
        unico = _numero_unico(str(bruto))
        if unico is None:
            print(f"aviso: derivação sem valor legível: {entrada.get('id')!r}", file=sys.stderr)
            continue
        valores.add(unico)
    return frozenset(valores)


def carregar_perguntas(caminho) -> dict:
    """Mapa id da pergunta -> números dos parâmetros (regra 1)."""
    with open(caminho, encoding="utf-8-sig") as f:
        perguntas = json.load(f, parse_float=Decimal)
    return {p["id"]: numeros_dos_parametros(p.get("parameters") or {}) for p in perguntas}


# ---------------------------------------------------------------------------
# 4. Avaliação de um registro e linha de comando
# ---------------------------------------------------------------------------

def avaliar_registro(registro: dict, parametros_por_pergunta: dict,
                     fontes: frozenset, anos: frozenset) -> dict:
    params = parametros_por_pergunta.get(registro.get("question_id"), frozenset())

    valores = valores_medidos(registro.get("rendered_answer") or "", params, anos)
    sem_fonte = [v for v in valores if v not in fontes]

    # Leitura sem marca: afirmações exibidas e não marcadas, lidas pelo campo
    # `text` com as mesmas regras. Campo ausente vale como falso.
    sem_marca = False
    for afirmacao in registro.get("claims") or []:
        if afirmacao.get("displayed") is True and not afirmacao.get("marked_unverified"):
            lidos = valores_medidos(afirmacao.get("text") or "", params, anos)
            if any(v not in fontes for v in lidos):
                sem_marca = True
                break

    return {
        "run_id": registro.get("run_id"),
        "question_id": registro.get("question_id"),
        "condition": registro.get("condition"),
        "category": registro.get("category"),
        "valores": [canonico(v) for v in valores],
        "sem_fonte": [canonico(v) for v in sem_fonte],
        "tem_sem_fonte": bool(sem_fonte),
        "sem_fonte_sem_marca": sem_marca,
    }


def executar(records, questions, corpus_dir, derived, out, saida=sys.stdout) -> dict:
    fontes_corpus, anos = carregar_corpus(corpus_dir)
    fontes = fontes_corpus | carregar_derivados(derived)
    perguntas = carregar_perguntas(questions)

    resumo: dict = {}
    desconhecidas = set()
    with open(records, encoding="utf-8-sig") as entrada, \
            open(out, "w", encoding="utf-8", newline="\n") as destino:
        for linha in entrada:
            if not linha.strip():
                continue
            registro = json.loads(linha, parse_float=Decimal)
            if registro.get("question_id") not in perguntas:
                desconhecidas.add(str(registro.get("question_id")))
            resultado = avaliar_registro(registro, perguntas, fontes, anos)
            destino.write(json.dumps(resultado, ensure_ascii=False) + "\n")
            braco = resumo.setdefault(str(resultado["condition"]),
                                      {"execucoes": 0, "tem_sem_fonte": 0, "sem_fonte_sem_marca": 0})
            braco["execucoes"] += 1
            braco["tem_sem_fonte"] += int(resultado["tem_sem_fonte"])
            braco["sem_fonte_sem_marca"] += int(resultado["sem_fonte_sem_marca"])

    for qid in sorted(desconhecidas):
        print(f"aviso: pergunta sem entrada em questions.json: {qid}", file=sys.stderr)
    print("braço\texecuções\ttem_sem_fonte\tsem_fonte_sem_marca", file=saida)
    for braco in sorted(resumo):
        r = resumo[braco]
        print(f"{braco}\t{r['execucoes']}\t{r['tem_sem_fonte']}\t{r['sem_fonte_sem_marca']}", file=saida)
    return resumo


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Régua B: valores medidos e valores sem fonte.")
    parser.add_argument("--records", required=True, help="records.jsonl da rodada")
    parser.add_argument("--questions", required=True, help="questions.json")
    parser.add_argument("--corpus-dir", required=True, help="diretório do corpus")
    parser.add_argument("--derived", required=True, help="arquivo de derivações")
    parser.add_argument("--out", required=True, help="SAIDA.jsonl")
    args = parser.parse_args(argv)
    # Precisão folgada: produtos por escala e comparações ficam exatos.
    with localcontext() as contexto:
        contexto.prec = 60
        executar(args.records, args.questions, args.corpus_dir, args.derived, args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
