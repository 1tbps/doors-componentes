"""Testes da lógica (sem interface). Rodar: python3 -m pytest testes  (ou python3 -m unittest)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from doors_digitacao import jogo, licoes, motor, teclado, textos  # noqa: E402
from doors_digitacao.progresso import Progresso, Resultado, Teste  # noqa: E402
from doors_digitacao.teclado import ABNT2, US, US_INTL  # noqa: E402


class Relogio:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class TesteMotor(unittest.TestCase):
    def test_avanca_so_com_acerto(self):
        s = motor.Sessao("ab")
        self.assertEqual(s.digitar("x"), motor.ERRADO)
        self.assertEqual(s.pos, 0)
        self.assertTrue(s.errou[0])
        self.assertEqual(s.digitar("a"), motor.CERTO)
        self.assertEqual(s.digitar("b"), motor.FIM)
        self.assertTrue(s.terminou())
        self.assertEqual((s.erros, s.teclas), (1, 3))
        self.assertAlmostEqual(s.precisao(), 66.66, delta=0.1)
        self.assertEqual(s.digitar("c"), motor.FIM)

    def test_seguir_no_erro(self):
        s = motor.Sessao("abc")
        s.seguir_no_erro = True
        self.assertEqual(s.digitar("x"), motor.ERRADO)
        self.assertEqual(s.pos, 1)
        self.assertEqual(s.digitar("b"), motor.CERTO)
        self.assertFalse(s.errou_agora)
        self.assertEqual(s.digitar("z"), motor.FIM)
        self.assertEqual(s.erros, 2)

    def test_tempo_limite(self):
        r = Relogio()
        s = motor.Sessao("abcdef", limite=30, relogio=r)
        s.digitar("a")
        r.t = 31
        self.assertTrue(s.verificar_tempo())
        self.assertEqual(s.segundos(), 30)
        self.assertEqual(s.restante(), 0)

    def test_linhas_sem_cortar_palavras(self):
        l = motor.quebrar(list("abc def ghi jkl"), 8)
        self.assertEqual(l, [(0, 8), (8, 15)])
        self.assertEqual(motor.linha_de(l, 9), 1)
        self.assertEqual(motor.linha_de(l, 15), 1)
        self.assertEqual(motor.quebrar(list("abcdefghij"), 4), [(0, 4), (4, 8), (8, 10)])

    def test_contas(self):
        self.assertEqual(motor.calcular_ppm(100, 60.0), 20.0)
        self.assertEqual(motor.calcular_ppm(10, 0.5), 0.0)
        self.assertEqual(motor.calcular_precisao(0, 0), 100.0)
        self.assertEqual(motor.estrelas(30, 99, 20), 3)
        self.assertEqual(motor.estrelas(15, 95, 20), 2)
        self.assertEqual(motor.estrelas(5, 92, 20), 1)
        self.assertEqual(motor.estrelas(50, 80, 20), 0)


class TesteTeclado(unittest.TestCase):
    def test_cedilha(self):
        self.assertEqual(len(teclado.passos(ABNT2, "ç")), 1)
        self.assertEqual(len(teclado.passos(US_INTL, "ç")), 2)
        self.assertEqual(teclado.dica(US_INTL, "ç"), "' e depois c")
        self.assertFalse(teclado.passos(US, "ç"))

    def test_acentos(self):
        self.assertEqual(teclado.dica(ABNT2, "á"), "´ e depois a")
        self.assertEqual(teclado.dica(ABNT2, "ã"), "~ e depois a")
        self.assertEqual(teclado.dica(ABNT2, "ê"), "Shift + tecla ~ e depois e")
        self.assertEqual(teclado.dica(US_INTL, "é"), "' e depois e")
        self.assertEqual(teclado.dica(US_INTL, "õ"), "Shift + tecla ` e depois o")
        self.assertTrue(teclado.dica(ABNT2, "F").startswith("Shift + f"))
        self.assertIn("indicador direito", teclado.dica(ABNT2, "j"))

    def test_adaptar(self):
        self.assertEqual(teclado.adaptar(US, "Ação já"), "Acao ja")
        self.assertEqual(teclado.adaptar(US_INTL, "Ação já"), "Ação já")

    def test_deteccao(self):
        self.assertEqual(teclado.de_setxkbmap("layout:     us\nvariant:    intl\n"), US_INTL)
        self.assertEqual(teclado.de_setxkbmap("layout:     br\n"), ABNT2)
        self.assertEqual(teclado.de_config("[Layout]\nLayoutList=us\nVariantList=intl\n", "LayoutList", "VariantList"), US_INTL)
        self.assertEqual(teclado.de_config("[Layout]\nLayoutList=br,us\nVariantList=,intl\n", "LayoutList", "VariantList"), ABNT2)
        self.assertEqual(teclado.de_config('XKBLAYOUT="br"\nXKBVARIANT=""\n', "XKBLAYOUT", "XKBVARIANT"), ABNT2)
        self.assertIsNone(teclado.de_xkb("de", ""))

    def test_todas_as_letras_digitaveis(self):
        for l in teclado.TODOS:
            for c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ,.;:?!-":
                self.assertTrue(teclado.digitavel(l, c), (c, l))
        for c in "áéíóúàãõâêôçÁÉÇ":
            self.assertTrue(teclado.digitavel(ABNT2, c))
            self.assertTrue(teclado.digitavel(US_INTL, c))


class TesteLicoes(unittest.TestCase):
    def test_conteudo(self):
        self.assertGreater(len(textos.PALAVRAS), 200)
        self.assertGreaterEqual(len(textos.FRASES), 20)

    def test_primeiras_licoes(self):
        for l in teclado.TODOS:
            self.assertTrue(set(licoes.texto(0, l, 1, 80)) <= set("fj "))
            t = licoes.texto(3, l, 2, 80)
            ok = "fjdkslaç " if l == ABNT2 else "fjdksla; "
            self.assertTrue(set(t) <= set(ok), (l, t))
            self.assertGreaterEqual(len(t), 60)

    def test_todos_digitaveis(self):
        for l in teclado.TODOS:
            for i in range(len(licoes.LICOES)):
                t = licoes.texto(i, l, 42, 120)
                self.assertTrue(t)
                self.assertTrue(all(teclado.digitavel(l, c) for c in t), (i, l, t))

    def test_acentos(self):
        i = next(k for k, x in enumerate(licoes.LICOES) if x.titulo == "Acentos")
        self.assertTrue(any(c in "áéíóúãõâêô" for c in licoes.texto(i, ABNT2, 3, 120)))
        self.assertFalse(any(c in "áéíóúãõâêôç" for c in licoes.texto(i, US, 3, 120)))

    def test_frases_variam(self):
        self.assertNotEqual(licoes.frases(ABNT2, 1, 200), licoes.frases(ABNT2, 2, 200))


class TesteProgresso(unittest.TestCase):
    def test_ida_e_volta(self):
        p = Progresso()
        p.registrar_licao(2, Resultado(2, 18, 96), 100)
        p.registrar_teste(Teste("21/11/2026", 30, 97), 150)
        p.recorde_jogo = 420
        p.layout, p.texto_modo, p.erro_modo = "us-intl", "rolagem", "seguir"
        p.musica_desligada = True
        p.registrar_fase(3, 2)
        p.registrar_fase(1, 3, "fatiar")
        p.registrar_recorde("fatiar", 900)
        q = Progresso.de_texto(p.para_texto())
        self.assertEqual(q.resultado(2), Resultado(2, 18, 96))
        self.assertEqual(len(q.testes), 1)
        self.assertEqual(q.recorde_jogo, 420)
        self.assertEqual((q.layout, q.texto_modo, q.erro_modo), ("us-intl", "rolagem", "seguir"))
        self.assertEqual(q.pontos, 600)
        self.assertTrue(not q.sons_desligados and q.musica_desligada)
        self.assertEqual((q.fase(3), q.fase(2)), (2, 0))
        self.assertTrue(q.fase_liberada(4) and not q.fase_liberada(3))
        self.assertEqual(q.fase(1, "fatiar"), 3)
        self.assertEqual(q.recorde("fatiar"), 900)

    def test_le_arquivo_da_versao_gtk(self):
        antigo = "# Doors Digitação\npontos=350\njogo=120\nlayout=\ntexto=\nerro=\nsons=sim\nmusica=nao\nfase.0=3\nlicao.0=3,22,98\nteste=01/12/2026,31,96\n"
        p = Progresso.de_texto(antigo)
        self.assertEqual((p.pontos, p.recorde_jogo, p.fase(0)), (350, 120, 3))
        self.assertEqual(p.resultado(0).ppm, 22)
        self.assertTrue(p.musica_desligada)

    def test_libera_e_niveis(self):
        p = Progresso()
        self.assertTrue(p.liberada(0))
        self.assertFalse(p.liberada(1))
        p.registrar_licao(0, Resultado(3, 20, 99), 10)
        p.registrar_licao(0, Resultado(1, 40, 91), 10)
        self.assertEqual(p.resultado(0).estrelas, 3)
        self.assertTrue(p.liberada(1))
        p.pontos = 0
        self.assertEqual(p.nivel(), (1, 0, 100))
        p.pontos = 150
        self.assertEqual(p.nivel(), (2, 50, 200))


def _jogar(p):
    p.passo(jogo.ABERTURA + 0.01)
    assert p.estado == jogo.JOGANDO


def _digitar_palavra(p, k):
    ev = []
    for c in p.palavras[k].texto:
        ev = p.digitar(c)
    return ev


class TesteTeclasDificeis(unittest.TestCase):
    def test_sessao_conta_por_tecla(self):
        r = Relogio()
        s = motor.Sessao("Aba b", relogio=r)
        for ch in "Axba b":  # erra o b uma vez
            r.t += 0.3
            s.digitar(ch)
        self.assertEqual(s.por_tecla["a"][:2], [2, 0])  # maiúscula conta como minúscula
        self.assertEqual(s.por_tecla["b"][:2], [2, 1])
        self.assertNotIn(" ", s.por_tecla)
        self.assertEqual(s.por_tecla["b"][3], 1)  # o b errado não entra na média de tempo
        self.assertEqual(s.piores(minimo=1), ["b"])

    def test_pausa_nao_conta_como_demora(self):
        r = Relogio()
        s = motor.Sessao("ab", relogio=r)
        s.digitar("a")
        r.t += 30
        s.digitar("b")
        self.assertEqual(s.por_tecla["b"][3], 0)

    def test_acento_divide_a_demora(self):
        r = Relogio()
        s = motor.Sessao("aé", relogio=r)
        s.digitar("a")
        r.t += 0.3
        s.passo_extra()  # tecla morta (´)
        r.t += 0.3
        s.digitar("é")
        self.assertAlmostEqual(s.por_tecla["é"][2], 0.3)

    def test_seguir_no_erro_conta_erro(self):
        s = motor.Sessao("ab")
        s.seguir_no_erro = True
        s.digitar("x")
        s.digitar("b")
        self.assertEqual(s.por_tecla["a"][:2], [1, 1])

    def test_progresso_guarda_e_ordena(self):
        p = Progresso()
        p.registrar_teclas({"p": [40, 10, 8.0, 30], "a": [40, 0, 8.0, 40], "ç": [5, 5, 0.0, 0], ",": [30, 3, 6.0, 27]})
        q = Progresso.de_texto(p.para_texto())
        self.assertEqual(q.teclas, p.teclas)
        dif = q.teclas_dificeis()
        self.assertEqual([d.tecla for d in dif], ["p", ","])  # o ç ainda tem poucas tentativas
        self.assertAlmostEqual(dif[0].erro, 0.25)

    def test_janela_recente(self):
        p = Progresso()
        p.registrar_teclas({"p": [290, 100, 0.0, 0]})
        p.registrar_teclas({"p": [20, 0, 0.0, 0]})
        self.assertEqual(p.teclas["p"][:2], [155, 50])

    def test_tecla_lenta(self):
        p = Progresso()
        normais = {c: [50, 0, 10.0, 50] for c in "asdfjkl"}  # 200 ms
        normais["q"] = [50, 0, 25.0, 50]  # 500 ms
        p.registrar_teclas(normais)
        dif = p.teclas_dificeis()
        self.assertEqual([d.tecla for d in dif], ["q"])
        self.assertTrue(dif[0].lenta)

    def test_reforco_usa_as_teclas(self):
        for l in (ABNT2, US_INTL, US):
            for teclas in (("ç", "p"), ("á",), ("7", ","), ("-",), ("z", "x", "q", "w", "y", "b")):
                t = licoes.reforco(teclas, l, 42)
                self.assertGreater(len(t), 100)
                self.assertTrue(all(teclado.digitavel(l, c) for c in t), (l, teclas))
                alvo = teclado.adaptar(l, "".join(teclas))
                self.assertTrue(any(c in t for c in alvo))
        t = licoes.reforco(("p",), ABNT2, 1)
        self.assertGreater(t.count("p"), 8)


class TesteMusicas(unittest.TestCase):
    def test_sorteio_toca_todas_sem_repetir_seguida(self):
        import tempfile
        from doors_digitacao.som import Sons
        with tempfile.TemporaryDirectory() as d:
            nomes = ["musica-calma.ogg"] + [f"musica-calma-{k}.ogg" for k in range(4)] + ["musica-jogo.ogg"]
            for n in nomes:
                open(os.path.join(d, n), "w").close()
            s = Sons(False, False)
            s.pasta = d
            self.assertEqual(len(s.calmas()), 5)  # a do jogo fica de fora
            tocadas = [s.proxima_calma() for _ in range(50)]
            for k in range(0, 50, 5):
                self.assertEqual(len(set(tocadas[k:k + 5])), 5)  # cada rodada toca todas
            self.assertTrue(all(a != b for a, b in zip(tocadas, tocadas[1:])))


class TesteJogos(unittest.TestCase):
    def test_bancos(self):
        for l in teclado.TODOS:
            for modo, fases in jogo.FASES.items():
                for f in fases:
                    self.assertGreaterEqual(len(jogo.banco(f.tipo, l)), 5, (modo, f.nome, l))

    def test_chuva_acerta(self):
        p = jogo.Chuva(2, ABNT2, 42)
        _jogar(p)
        self.assertEqual(_digitar_palavra(p, 0), [jogo.PALAVRA])
        self.assertEqual(p.feitas, 1)
        self.assertGreater(p.pontos, 0)

    def test_chuva_erro_nao_perde_progresso(self):
        p = jogo.Chuva(3, ABNT2, 42)
        _jogar(p)
        t = p.palavras[0].texto
        self.assertEqual(p.digitar(t[0]), [jogo.TECLA])
        self.assertEqual(p.digitar("#"), [jogo.ERRO])
        self.assertEqual(p.digitados, 1)

    def test_chuva_so_a_mais_baixa(self):
        p = jogo.Chuva(3, ABNT2, 42)
        _jogar(p)
        while len(p.palavras) < 3:
            p.passo(0.05)
        baixa, cima = sorted(p.palavras, key=lambda w: -w.y)[:2]
        self.assertEqual(p.alvo, baixa.id)  # já destacada antes da primeira letra
        self.assertNotEqual(baixa.texto[0], cima.texto[0])
        self.assertEqual(p.digitar(cima.texto[0]), [jogo.ERRO])
        self.assertEqual((p.alvo, p.digitados), (baixa.id, 0))
        p.digitar(baixa.texto[0])
        p.digitar(" ")  # espaço não troca de palavra nem perde o progresso
        self.assertEqual((p.alvo, p.digitados), (baixa.id, 1))
        for c in baixa.texto[1:]:
            ev = p.digitar(c)
        self.assertEqual(ev, [jogo.PALAVRA])
        self.assertEqual((p.alvo, p.digitados), (cima.id, 0))
        p.digitar(cima.texto[0])
        while cima in p.palavras:  # caiu no chão: a vez passa para a seguinte
            p.passo(0.05)
        self.assertEqual(p.digitados, 0)
        self.assertEqual(p.alvo, max(p.palavras, key=lambda w: w.y).id)

    def _chuva_com_bonus(self):
        """Joga até a palavra da vez ser um bônus, com outra na tela."""
        p = jogo.Chuva(None, ABNT2, 42)
        _jogar(p)
        for _ in range(5000):
            p.passo(0.05)
            alvo = p.palavra_alvo()
            if alvo.bonus and len(p.palavras) > 1:
                return p, alvo
            if not alvo.bonus and (len(p.palavras) > 2 or alvo.y > 0.5):
                _digitar_palavra(p, p.palavras.index(alvo))
        self.fail("nenhum bônus apareceu")

    def test_chuva_bonus_para_a_queda(self):
        p, alvo = self._chuva_com_bonus()
        segundos = alvo.bonus
        self.assertEqual(segundos, 3 + len(alvo.texto) // 3)
        self.assertEqual(_digitar_palavra(p, p.palavras.index(alvo)), [jogo.BRINDE])
        antes = [(w.id, w.y) for w in p.palavras]
        for _ in range(segundos * 20 - 2):
            p.passo(0.05)
        self.assertEqual([(w.id, w.y) for w in p.palavras], antes)  # nada cai nem aparece
        for _ in range(4):
            p.passo(0.05)
        self.assertEqual(p.parado, 0)
        self.assertGreater(p.palavras[0].y, antes[0][1])

    def test_chuva_bonus_com_erro_vira_palavra_comum(self):
        p, alvo = self._chuva_com_bonus()
        vidas = p.vidas
        p.digitar("#")
        self.assertEqual(alvo.bonus, 0)
        self.assertEqual(_digitar_palavra(p, p.palavras.index(alvo)), [jogo.PALAVRA])
        self.assertEqual((p.parado, p.vidas), (0, vidas))

    def test_chuva_bonus_so_nas_fases_de_palavras(self):
        for i, f in enumerate(jogo.FASES[jogo.CHUVA]):
            n = []
            for semente in range(40):
                p = jogo.Chuva(i, ABNT2, semente)
                _jogar(p)
                n.append(0)
                while p.estado == jogo.JOGANDO:
                    p.passo(0.05)
                    if p.palavras and len(p.palavras) > 1:
                        n[-1] += _digitar_palavra(p, 0) == [jogo.BRINDE]
            if f.tipo.letras:
                self.assertEqual(sum(n), 0, f.nome)
            else:
                self.assertGreaterEqual(sum(n) / len(n), 0.9, (f.nome, n))

    def test_chuva_bonus_e_mais_dificil(self):
        for l in teclado.TODOS:
            for f in jogo.FASES[jogo.CHUVA]:
                b = jogo.banco_bonus(f.tipo, l)
                if f.tipo.letras:
                    self.assertEqual(b, [])
                    continue
                self.assertGreaterEqual(len(b), 7, (f.nome, l))
                comuns = sorted(jogo.esforco(p, l) for p in jogo.banco(f.tipo, l))
                mediana = comuns[len(comuns) // 2]
                self.assertGreater(min(jogo.esforco(p, l) for p in b), mediana, (f.nome, l))

    def test_fatiar_continua_em_qualquer_ordem(self):
        p = jogo.Fatiar(2, ABNT2, 42)
        _jogar(p)
        while len(p.palavras) < 2:
            p.passo(0.05)
        self.assertIsNone(p.alvo)
        for w in p.palavras[:2]:
            self.assertEqual(p.digitar(w.texto[0]), [jogo.TECLA])
            self.assertEqual(p.alvo, w.id)
            p.digitar(" ")
            self.assertIsNone(p.alvo)

    def test_chuva_perde_e_vence(self):
        p = jogo.Chuva(0, ABNT2, 42)
        _jogar(p)
        for _ in range(20000):
            p.passo(0.05)
            if p.estado == jogo.PERDEU_E:
                break
        self.assertEqual((p.estado, p.vidas, p.estrelas()), (jogo.PERDEU_E, 0, 0))
        p = jogo.Chuva(0, ABNT2, 42)
        _jogar(p)
        for _ in range(10000):
            p.passo(0.05)
            if p.palavras and jogo.VENCEU in _digitar_palavra(p, 0):
                break
        self.assertEqual((p.estado, p.estrelas()), (jogo.VENCEU_E, 3))

    def test_dificuldade(self):
        vel = {d: jogo.Chuva(3, ABNT2, 1, d).parametros()[0] for d in jogo.DIFICULDADES}
        for a, b in zip(jogo.DIFICULDADES, jogo.DIFICULDADES[1:]):
            self.assertLess(vel[a], vel[b])
        no_ar = {d: jogo.Fatiar(2, ABNT2, 1, d).parametros()[0] for d in jogo.DIFICULDADES}
        self.assertGreater(no_ar[jogo.FACIL], no_ar[jogo.DIFICIL])  # fácil fica mais tempo no ar
        c = {d: jogo.Corrida(1, ABNT2, 1, d) for d in jogo.DIFICULDADES}
        self.assertEqual(c[jogo.MUITO_FACIL].meta_ppm, 14)  # o ritmo original da fase
        self.assertEqual(jogo.meta_corrida(0, jogo.MUITO_FACIL), 10)
        for a, b in zip(jogo.DIFICULDADES, jogo.DIFICULDADES[1:]):
            self.assertLess(c[a].meta_ppm, c[b].meta_ppm)
        self.assertGreater(c[jogo.FACIL].limite, c[jogo.NORMAL].limite)
        self.assertGreater(c[jogo.NORMAL].limite, c[jogo.DIFICIL].limite)
        self.assertEqual(jogo.Chuva(0, ABNT2, 1, "xyz").dificuldade, jogo.NORMAL)
        pr = Progresso.de_texto(Progresso(dificuldade=jogo.DIFICIL).para_texto())
        self.assertEqual(pr.dificuldade, jogo.DIFICIL)

    def test_frases_com_sentido(self):
        from doors_digitacao import textos
        c = jogo.Corrida(0, ABNT2, 5)
        curtas = {jogo._maiuscula(f) + "." for f in textos.FRASES_CURTAS}
        resto = c.texto
        while resto:  # o texto é só uma sequência de frases do banco
            f = next((f for f in curtas if resto.startswith(f)), None)
            self.assertIsNotNone(f, resto)
            resto = resto[len(f):].lstrip()
        for a, b, _, _ in c.brindes:  # brindes são palavras inteiras do texto
            self.assertTrue(c.texto[a:b].isalpha())
            self.assertIn(c.texto[a - 1], " ")
        t = licoes.texto(13, ABNT2, 4, 120)  # maiúsculas: frases
        self.assertTrue(t[0].isupper() and t.split(" ")[0] != t)
        self.assertIn(".", t)

    def test_fatiar_sobe_e_desce(self):
        p = jogo.Fatiar(1, ABNT2, 7)
        _jogar(p)
        w = p.palavras[0]
        menor = w.y
        for _ in range(40):
            p.passo(0.05)
            menor = min(menor, w.y)
        self.assertLess(menor, 0.4)  # subiu bem alto
        self.assertEqual(_digitar_palavra(p, 0), [jogo.PALAVRA])
        self.assertTrue(p.cortes)
        for _ in range(400):
            p.passo(0.05)
            if p.vidas < 3:
                break
        self.assertLess(p.vidas, 3)  # a que caiu de volta custa uma vida

    def test_fatiar_vence(self):
        p = jogo.Fatiar(0, US, 3)
        _jogar(p)
        for _ in range(10000):
            p.passo(0.05)
            if p.palavras and jogo.VENCEU in _digitar_palavra(p, 0):
                break
        self.assertEqual(p.estado, jogo.VENCEU_E)

    def test_corrida_com_brindes(self):
        for l in teclado.TODOS:
            for i in range(len(jogo.FASES[jogo.CORRIDA])):
                p = jogo.Corrida(i, l, 11)
                self.assertGreaterEqual(len(p.brindes), 1)
                self.assertTrue(all(teclado.digitavel(l, c) for c in p.texto))
        p = jogo.Corrida(0, ABNT2, 5)
        _jogar(p)
        limite = p.limite
        b = p.brindes[0]
        for c in p.texto[: b[1]]:
            p.digitar(c)
            p.passo(0.05)
        self.assertTrue(b[3])
        self.assertEqual(p.bonus, b[2])
        for c in p.texto[p.pos:]:
            p.digitar(c)
        self.assertEqual(p.estado, jogo.VENCEU_E)
        self.assertEqual(p.estrelas(), 3)
        self.assertEqual(p.limite, limite)

    def test_corrida_brinde_perdido_e_tempo(self):
        p = jogo.Corrida(1, ABNT2, 9)
        _jogar(p)
        b = p.brindes[0]
        for c in p.texto[: b[0]]:
            p.digitar(c)
        p.digitar("#")
        for c in p.texto[p.pos: b[1]]:
            p.digitar(c)
        self.assertIs(b[3], False)
        self.assertEqual(p.bonus, 0)
        for _ in range(10000):
            if jogo.PERDEU in p.passo(0.1):
                break
        self.assertEqual(p.estado, jogo.PERDEU_E)

    def test_corrida_erro_custa_tempo(self):
        for d in jogo.DIFICULDADES:
            p = jogo.Corrida(0, ABNT2, 4, d)
            _jogar(p)
            antes = p.restante()
            self.assertEqual(p.digitar("#"), [jogo.ERRO])
            self.assertAlmostEqual(antes - p.restante(), 5)
            self.assertEqual(p.flutuantes[-1].texto, "−5 s")
        # errar até zerar o relógio perde na hora, sem esperar o relógio andar
        p = jogo.Corrida(0, ABNT2, 4)
        _jogar(p)
        ev = []
        while jogo.PERDEU not in ev:
            ev = p.digitar("#")
        self.assertEqual(ev, [jogo.ERRO, jogo.PERDEU])
        self.assertEqual(p.estado, jogo.PERDEU_E)
        self.assertEqual(p.restante(), 0)
        self.assertEqual(p.digitar(p.texto[0]), [])


if __name__ == "__main__":
    unittest.main()
