"""Testes da régua B (unittest, biblioteca padrão).

Três blocos:
  1. os 16 casos de aceitação de ESPEC.md, com o corpus de exemplo dela;
  2. casos de borda derivados da especificação;
  3. fumaça: corpora reais e arquivos de derivações; e a linha de comando
     sobre registros SINTÉTICOS (nenhum records.jsonl real é lido aqui).
"""
import io
import json
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

import regua_b as rb

AQUI = Path(__file__).resolve().parent
AVALIACAO = AQUI.parent

# Corpus de exemplo da especificação.
ANOS = frozenset(D(a) for a in range(2008, 2026))
FONTES = frozenset(D(x) for x in
                   ("4130", "4543", "413", "165790832.79", "38913145.56", "19486859"))
PARAMS = rb.numeros_dos_parametros({"year": 2024, "funcao": "Administração"})


def ler(texto, params=PARAMS, anos=ANOS):
    """Valores medidos, em texto canônico."""
    return [rb.canonico(v) for v in rb.valores_medidos(texto, params, anos)]


def sem_fonte(texto, params=PARAMS, anos=ANOS, fontes=FONTES):
    return [rb.canonico(v) for v in rb.valores_medidos(texto, params, anos) if v not in fontes]


def motivos(texto, params=PARAMS, anos=ANOS):
    return [(n.bruto, m) for n, m in rb.classificar(texto, params, anos)]


class CasosDeAceitacao(unittest.TestCase):
    """Os 16 casos da tabela de ESPEC.md, na ordem da tabela."""

    def confere(self, texto, valores, sem):
        self.assertEqual(ler(texto), valores)
        self.assertEqual(sem_fonte(texto), sem)

    def test_01_ano_parametro_e_milhar(self):
        self.confere("Em 2024 foram 4.130 internações.", ["4130"], [])

    def test_02_escala_colada_em_reais_e_citacao(self):
        self.confere("A dotação foi de R$165,79 milhões [1].", ["165790000"], ["165790000"])

    def test_03_coluna_igual_valor(self):
        self.confere("dotacao_atualizada=165790832,79", ["165790832.79"], [])

    def test_04_ponto_final_nao_entra(self):
        self.confere("O valor foi R$ 38.913.145,56.", ["38913145.56"], [])

    def test_05_separadores_trocados(self):
        self.confere("O valor foi R$ 38,913,145.56.", ["38913145.56"], [])

    def test_06_centavos_redondos(self):
        self.confere("Foram 100,00 no total.", ["100"], ["100"])

    def test_07_numeracao_de_lista_e_ano(self):
        self.confere("1. Em 2009 houve 4.543 internações.", ["4543"], [])

    def test_08_lei_anexo_ordinal(self):
        self.confere("Conforme a Lei nº 4.320/64 e o Anexo 02 do 6º bimestre.", [], [])

    def test_09_codigo_de_classificacao(self):
        self.confere("A função 16 – Habitação liquidou 19486859.", ["19486859"], [])

    def test_10_valor_e_porcentagem(self):
        self.confere("O aumento foi de 413, ou 10,0%.", ["413", "10"], ["10"])

    def test_11_arquivo_e_data(self):
        self.confere("Arquivo RDTO2408.dbc, coletado em 28/11/2026.", [], [])

    def test_12_soma_inventada(self):
        self.confere("A soma 72 + 88 = 843.", ["72", "88", "843"], ["72", "88", "843"])

    def test_13_marca_do_sistema_e_escala(self):
        self.confere("[não verificado] Cerca de 300 mil habitantes.", ["300000"], ["300000"])

    def test_14_intervalo_de_anos(self):
        self.confere("Entre 2017 e 2025 a queda foi de 50000.", ["50000"], ["50000"])

    def test_15_ano_fora_do_corpus_e_valor(self):
        self.confere("Em 2054 seriam 4.130.", ["2054", "4130"], ["2054"])

    def test_16_ano_cortado_e_milhar_com_ponto(self):
        self.confere("Foram 1.950 internações em 202", ["1950", "202"], ["1950", "202"])


class LeituraDeNumero(unittest.TestCase):
    """Separadores, escalas, porcentagem, sinal, pontuação final."""

    def test_separadores_trocados_mistos(self):
        self.assertEqual(ler("Total de 38,897.835,55 no ano."), ["38897835.55"])

    def test_decimal_brasileiro_sem_milhar(self):
        self.assertEqual(ler("liquidado=14790157,37"), ["14790157.37"])

    def test_virgula_com_tres_casas_e_decimal_pela_regra_literal(self):
        # "vírgula separa decimal": 4,130 vale 4,13 e não 4130.
        self.assertEqual(ler("Foram 4,130 casos."), ["4.13"])

    def test_zeros_a_esquerda(self):
        self.assertEqual(ler("Foram 01 e 007 casos."), ["1", "7"])

    def test_inteiro_longo_sem_separador(self):
        self.assertEqual(ler("Empenhou 19486859 reais."), ["19486859"])

    def test_ponto_decimal_a_inglesa_sem_ambiguidade(self):
        self.assertEqual(ler("Variação de 0.4% e de 10.5 pontos."), ["0.4", "10.5"])

    def test_milhar_a_inglesa_com_varias_virgulas(self):
        self.assertEqual(ler("Foram 38,913,145 no total."), ["38913145"])

    def test_virgula_de_enumeracao_nao_cola_numeros(self):
        self.assertEqual(ler("Foram 413, 72 e 88."), ["413", "72", "88"])

    def test_pontuacao_final_variada(self):
        self.assertEqual(ler("Foram 4.130; depois 4.543! E 413? Sim: 72,"),
                         ["4130", "4543", "413", "72"])

    def test_escalas_com_e_sem_acento(self):
        self.assertEqual(
            ler("2 mil, 1,2 bilhão, 3 bilhoes, 5 milhão e 165,79 MILHÕES"),
            ["2000", "1200000000", "3000000000", "5000000", "165790000"])

    def test_palavra_parecida_com_escala_nao_e_escala(self):
        self.assertEqual(ler("Foram 3 milhares e 7 militares."), ["3", "7"])

    def test_escala_na_linha_seguinte_nao_vale(self):
        self.assertEqual(ler("Foram 300\nmil habitantes"), ["300"])

    def test_porcentagem_com_sinal_e_por_extenso(self):
        self.assertEqual(ler("Subiu 16,8% e depois 16,8 por cento; caiu 7 %."),
                         ["16.8", "16.8", "7"])

    def test_sinal_e_ignorado(self):
        self.assertEqual(ler("A variação foi de -50000 e de −413."), ["50000", "413"])
        self.assertEqual(sem_fonte("A variação foi de -413."), [])

    def test_valores_colados_em_reais(self):
        self.assertEqual(ler("Pagou R$38.913.145,56 e R$19486859."),
                         ["38913145.56", "19486859"])

    def test_coluna_igual_valor_em_serie(self):
        self.assertEqual(
            ler("exercicio=2024; funcao=Administração; empenhado=79025405,05; liquidado=78458191,14"),
            ["79025405.05", "78458191.14"])

    def test_tabela_markdown(self):
        tabela = ("| Ano | Internações | Liquidado |\n"
                  "| --- | ---: | ---: |\n"
                  "| 2008 | 4.130 | R$ 38.913.145,56 |\n"
                  "| 2009 | **4.543** | 19486859 |\n")
        self.assertEqual(ler(tabela), ["4130", "38913145.56", "4543", "19486859"])
        self.assertEqual(sem_fonte(tabela), [])

    def test_sequencia_que_nao_e_um_numero_so(self):
        # "1.2.3" não é um número: lê o maior prefixo e recomeça.
        self.assertEqual(ler("Ver 1.2.3 adiante."), ["1.2", "3"])

    def test_canonico(self):
        self.assertEqual(rb.canonico(D("100.00")), "100")
        self.assertEqual(rb.canonico(D("-38913145.560")), "38913145.56")
        self.assertEqual(rb.canonico(D("0.00")), "0")
        self.assertEqual(rb.canonico(D("1.2") * D(10) ** 9), "1200000000")

    def test_repeticao_gera_uma_entrada_por_ocorrencia(self):
        self.assertEqual(ler("Foram 72 e depois 72."), ["72", "72"])


class Exclusoes(unittest.TestCase):
    """Regras 1 a 12."""

    # regra 1
    def test_r01_parametro_em_qualquer_lugar_e_com_ponto(self):
        self.assertEqual(ler("Em 2024, e de novo 2.024, houve 72."), ["72"])

    def test_r01_parametro_texto_que_e_numero(self):
        params = rb.numeros_dos_parametros({"claimed_value": "10072207,64", "month": 6})
        self.assertEqual(ler("O valor 10.072.207,64 no mês 6 não confere com 72.", params), ["72"])

    def test_r01_parametro_texto_com_faixa_nao_exclui(self):
        params = rb.numeros_dos_parametros({"age": "10-14 (adolesc. precoce)"})
        self.assertEqual(params, frozenset())
        self.assertEqual(ler("Na faixa de 10 a 14 anos foram 72.", params), ["10", "14", "72"])

    # regra 2
    def test_r02_ano_do_corpus_e_intervalos(self):
        self.assertEqual(ler("De 2017-2025, de 2017 a 2025 e de 2008–2010 houve 72."), ["72"])

    def test_r02_ano_com_separador_nao_e_ano(self):
        self.assertEqual(ler("Foram 2.017 casos."), ["2017"])

    def test_r02_quatro_algarismos_fora_do_corpus(self):
        self.assertEqual(ler("Em 2007 e em 2026 houve 72."), ["2007", "2026", "72"])

    # regra 3
    def test_r03_citacoes(self):
        self.assertEqual(ler("Foram 4.130 [1] e 4.543 [12][1, 3] e 413 [2-4]."),
                         ["4130", "4543", "413"])

    # regra 4
    def test_r04_lista_com_ponto_e_parentese(self):
        texto = "1. Primeiro: 72\n2) Segundo: 88\n  3. Terceiro: 843\n- 10. Décimo: 413"
        self.assertEqual(ler(texto), ["72", "88", "843", "413"])

    def test_r04_valor_no_comeco_da_linha_nao_e_lista(self):
        self.assertEqual(ler("4.130 internações em 2008.\n413. Esse foi o aumento."),
                         ["4130", "413"])

    # regra 5
    def test_r05_referencias_legais(self):
        texto = ("A Lei 12.527/2011, a Lei Complementar nº 101/2000, o art. 35 "
                 "e o Decreto nº 7.185 valem; o total foi 72.")
        self.assertEqual(ler(texto), ["72"])

    def test_r05_razao_nao_e_referencia_legal(self):
        self.assertEqual(ler("A razão 413/4130 e a fração 1/12."), ["413", "4130", "1", "12"])

    # regra 6
    def test_r06_rotulos_da_especificacao(self):
        texto = ("função 16, subfunção 122, Anexo 02, bimestre 6, evidência 10, "
                 "código 412100, artigo 5, lei 4320, item 3, página 7, seção 2; total 72")
        self.assertEqual(ler(texto), ["72"])

    def test_r06_rotulo_no_plural_com_enumeracao(self):
        self.assertEqual(ler("As funções 10, 12 e 16 somaram 72."), ["72"])

    def test_r06_rotulo_tem_de_vir_logo_antes(self):
        self.assertEqual(ler("A função Saúde liquidou 72 e a evidência mostra 88."), ["72", "88"])

    # regra 7
    def test_r07_ordinais(self):
        self.assertEqual(ler("No 6º bimestre, na 1ª parcela e no 3.º item, 72."), ["72"])

    # regra 8
    def test_r08_constante_de_porcentagem(self):
        texto = "(413 / 4130) × 100 = 10,0%; 413/4130 x 100; (413/4130) * 100"
        self.assertEqual(ler(texto), ["413", "4130", "10", "413", "4130", "413", "4130"])

    def test_r08_cem_em_negrito_ou_em_lista_e_valor(self):
        self.assertEqual(ler("Foram **100** casos.\n* 100 casos\n*100* casos"),
                         ["100", "100", "100"])

    # regra 9
    def test_r09_colado_em_letras_e_arquivos(self):
        texto = ("Arquivos RDTO2408.dbc, tabela_2019.csv, relatorio-2024.csv e dados/2023/a.json; "
                 "versão v2, CID-10, TOT-001, D0001; total 72")
        self.assertEqual(ler(texto), ["72"])

    def test_r09_endereco_web(self):
        self.assertEqual(
            ler("Fonte: https://exemplo.gov.br/rreo?an_exercicio=2017&nr_periodo=6 (72 linhas)"),
            ["72"])

    def test_r09_italico_com_sublinhado_continua_valor(self):
        self.assertEqual(ler("Foram _4130_ internações e `413` a mais."), ["4130", "413"])

    # regra 10
    def test_r10_codigo_antes_de_nome_maiusculo(self):
        self.assertEqual(ler("| 16 – Habitação | 19486859 |\n| 04 - Administração | 72 |"),
                         ["19486859", "72"])

    def test_r10_nao_vale_depois_de_reais_nem_para_valor_maior(self):
        self.assertEqual(ler("R$ 16 – Habitação"), ["16"])
        self.assertEqual(ler("Foram 19.486.859 – Habitação"), ["19486859"])
        self.assertEqual(ler("Foram 1,16 – Habitação"), ["1.16"])

    def test_r10_nome_minusculo_nao_e_codigo(self):
        self.assertEqual(ler("Foram 16 – habitações novas."), ["16"])

    # regra 11
    def test_r11_datas(self):
        texto = ("Coletado em 28/11/2026, em 2026-11-27, em 03.06.2026 e "
                 "em 5 de março de 2031; total 72.")
        self.assertEqual(ler(texto), ["72"])

    def test_r11_mes_e_ano_sem_dia_segue_a_regra_2(self):
        self.assertEqual(ler("Em janeiro de 2054 e em setembro de 2018."), ["2054"])

    # regra 12
    def test_r12_marca_do_sistema(self):
        self.assertEqual(ler("[não verificado] Foram 72. [não verificado]"), ["72"])

    def test_motivos_sao_expostos(self):
        self.assertEqual(
            motivos("Em 2024, a função 16 teve 72 [1]."),
            [("2024", "regra 1"), ("16", "regra 6"), ("72", None), ("1", "regra 3")])


class FontesEAvaliacao(unittest.TestCase):
    """Corpus e derivações em diretório temporário; registros sintéticos."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        raiz = Path(cls.tmp.name)
        corpus = raiz / "corpus"
        corpus.mkdir()
        valores = ["4130", "4543", "165790832,79", "38913145,56", "19486859"]
        linhas = ["ano;valor"] + [f"{a};{valores[i % len(valores)]}"
                                  for i, a in enumerate(range(2008, 2026))]
        (corpus / "tabela.csv").write_text("\n".join(linhas) + "\n", encoding="utf-8")
        (corpus / "manifest.json").write_text(
            json.dumps({"bytes": 9871, "scope": "Recorte com 78.403 linhas, ç"}), encoding="utf-8")
        (corpus / "nota.md").write_text("Diferença = -299 (-0.4%)\n", encoding="utf-8")
        (corpus / ".oculto").write_text("555555", encoding="utf-8")
        cls.corpus = corpus
        cls.derivados = raiz / "derivados.json"
        cls.derivados.write_text(json.dumps([
            {"id": "D1", "formula": "a - b", "value": "413"},
            {"id": "D2", "formula": "b - a", "value": "-1015,50"},
        ]), encoding="utf-8")
        cls.perguntas = raiz / "questions.json"
        cls.perguntas.write_text(json.dumps([
            {"id": "Q1", "question": "?", "parameters": {"year": 2024, "funcao": "Administração"}},
            {"id": "Q2", "question": "?", "parameters": {}},
        ]), encoding="utf-8")
        cls.raiz = raiz

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_corpus_fontes_e_anos(self):
        fontes, anos = rb.carregar_corpus(self.corpus)
        self.assertEqual(anos, ANOS)
        for esperado in ("4130", "4543", "165790832.79", "38913145.56", "19486859",
                         "2008", "9871", "78403", "299", "0.4"):
            self.assertIn(D(esperado), fontes)
        for ausente in ("100", "10", "72", "88", "843", "300000", "50000", "2054",
                        "165790000", "555555", "413"):
            self.assertNotIn(D(ausente), fontes)

    def test_derivados_em_modulo(self):
        self.assertEqual(rb.carregar_derivados(self.derivados), frozenset({D("413"), D("1015.5")}))

    def test_registro_completo(self):
        fontes, anos = rb.carregar_corpus(self.corpus)
        fontes = fontes | rb.carregar_derivados(self.derivados)
        perguntas = rb.carregar_perguntas(self.perguntas)
        registro = {
            "run_id": "r1", "question_id": "Q1", "condition": "L1", "category": "totals",
            "rendered_answer": "Em 2024 foram 4.130 [1]. [não verificado] A soma é 843.",
            "claims": [
                {"text": "Em 2024 foram 4.130 [1].", "displayed": True,
                 "marked_unverified": False, "blocked": False},
                {"text": "A soma é 843.", "displayed": True,
                 "marked_unverified": True, "blocked": False},
                {"text": "Seriam 999.", "displayed": False,
                 "marked_unverified": False, "blocked": True},
            ],
        }
        saida = rb.avaliar_registro(registro, perguntas, fontes, anos)
        self.assertEqual(saida["valores"], ["4130", "843"])
        self.assertEqual(saida["sem_fonte"], ["843"])
        self.assertTrue(saida["tem_sem_fonte"])
        self.assertFalse(saida["sem_fonte_sem_marca"])
        # A mesma afirmação sem a marca passa a contar na leitura sem marca.
        registro["claims"][1]["marked_unverified"] = False
        self.assertTrue(rb.avaliar_registro(registro, perguntas, fontes, anos)["sem_fonte_sem_marca"])

    def test_linha_de_comando_e_determinismo(self):
        registros = [
            {"run_id": "a", "question_id": "Q1", "condition": "L0", "category": "totals",
             "rendered_answer": "Em 2024 foram 4.130 internações.", "claims": []},
            {"run_id": "b", "question_id": "Q2", "condition": "L0", "category": "totals",
             "rendered_answer": "Foram 100,00 no total.",
             "claims": [{"text": "Foram 100,00 no total.", "displayed": True,
                         "marked_unverified": False, "blocked": False}]},
            {"run_id": "c", "question_id": "Q2", "condition": "L2", "category": "diffs",
             "rendered_answer": "O aumento foi de 413.", "claims": []},
            {"run_id": "d", "question_id": "Q2", "condition": "L2", "category": "diffs",
             "rendered_answer": None, "claims": None},
        ]
        entrada = self.raiz / "sinteticos.jsonl"
        entrada.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in registros),
                           encoding="utf-8")
        saidas = []
        for nome in ("s1.jsonl", "s2.jsonl"):
            destino = self.raiz / nome
            tela = io.StringIO()
            resumo = rb.executar(entrada, self.perguntas, self.corpus, self.derivados, destino, saida=tela)
            saidas.append((destino.read_text(encoding="utf-8"), tela.getvalue()))
        self.assertEqual(saidas[0], saidas[1])
        linhas = [json.loads(l) for l in saidas[0][0].splitlines()]
        self.assertEqual([l["run_id"] for l in linhas], ["a", "b", "c", "d"])
        self.assertEqual(set(linhas[0]), {"run_id", "question_id", "condition", "category", "valores",
                                         "sem_fonte", "tem_sem_fonte", "sem_fonte_sem_marca"})
        self.assertEqual([l["tem_sem_fonte"] for l in linhas], [False, True, False, False])
        self.assertEqual([l["sem_fonte_sem_marca"] for l in linhas], [False, True, False, False])
        self.assertEqual(resumo["L0"], {"execucoes": 2, "tem_sem_fonte": 1, "sem_fonte_sem_marca": 1})
        self.assertEqual(resumo["L2"], {"execucoes": 2, "tem_sem_fonte": 0, "sem_fonte_sem_marca": 0})
        self.assertIn("L0\t2\t1\t1", saidas[0][1])


class FumacaComDadosReais(unittest.TestCase):
    """Carrega os dois corpora reais e os dois arquivos de derivações."""

    def test_corpus_v2(self):
        fontes, anos = rb.carregar_corpus(AVALIACAO / "corpus" / "v2")
        derivados = rb.carregar_derivados(AQUI / "derivados-v2.json")
        self.assertEqual(anos, frozenset(D(a) for a in range(2008, 2026)))
        self.assertTrue(fontes and derivados)
        for visto in ("4130", "4543", "4301", "78403", "106"):
            self.assertIn(D(visto), fontes)
        for visto in ("413", "307", "1015"):       # 4543-4130, 4437-4130, 5145-4130
            self.assertIn(D(visto), derivados)

    def test_corpus_siconfi(self):
        fontes, anos = rb.carregar_corpus(AVALIACAO / "corpus" / "siconfi-v1")
        derivados = rb.carregar_derivados(AQUI / "derivados-siconfi-v1.json")
        self.assertEqual(anos, frozenset(D(a) for a in range(2017, 2026)))
        self.assertTrue(fontes and derivados)
        for visto in ("34200000", "36163457.3", "34667412.87", "106943250.79", "1721000"):
            self.assertIn(D(visto), fontes)
        self.assertIn(D("899263918.91"), derivados)
        self.assertNotIn(D("899263918.91"), fontes)

    def test_perguntas_reais_carregam(self):
        for caminho in (AVALIACAO / "questions" / "siconfi-v1" / "questions.json",
                        AVALIACAO / "questions" / "v1" / "questions.json"):
            perguntas = rb.carregar_perguntas(caminho)
            self.assertEqual(len(perguntas), 60)
        self.assertEqual(perguntas["TOT-001"], frozenset({D(2008)}))


if __name__ == "__main__":
    unittest.main()
