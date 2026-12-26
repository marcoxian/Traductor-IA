""""hard": difícil, duro (físico) o fuerte (intensidad). Frases inventadas."""
import unittest

from traductor import ambiguas, modismos
from traductor.texto import evaluar_traduccion


def sentido(texto: str) -> str | None:
    d = [x for x in ambiguas.decidir(texto) if x.palabra == "hard"]
    return d[0].sentido if d else None


class TestRough(unittest.TestCase):
    """«rough» en el sexo no es «difícil» ni «grosero»."""

    def test_pista_y_aviso(self):
        en = "So you want it rough, Dario?"
        self.assertTrue(modismos.terminos(en))
        self.assertTrue(modismos.calcos(en, "¿Así que quieres que sea difícil, Darío?"))
        self.assertTrue(modismos.calcos("Be rough with me.", "") == [])
        self.assertFalse(modismos.calcos(en, "¿Así que lo quieres duro, Darío?"))

    def test_dificil_de_verdad(self):
        self.assertFalse(modismos.terminos("It's going to be rough without you."))


class TestAsMuchAs(unittest.TestCase):
    def test_aviso(self):
        en = "As much as it has to happen, I don't want it for you."
        self.assertTrue(modismos.calcos(en, "Cuanto más necesario sea, no lo quiero para ti."))
        self.assertFalse(modismos.calcos(en, "Aunque tenga que pasar, no lo quiero para ti."))
        self.assertFalse(modismos.calcos("Take as much as you want.", "Cuanto más quieras, mejor."))


class TestDecidirHard(unittest.TestCase):
    def test_duro(self):
        for frase in ("You're already this hard?", "Wow, you're so hard.", "I'm rock hard right now.",
                      "Look how hard you are.", "Mmm, you got me so hard.", "How are you still this hard?",
                      "Already hard? We only just got here.", "That thing of yours wouldn't be so hard if I left.",
                      "It's hard... and hot... I can feel your cock.", "Mmm... you're sooo hard.",
                      "Is it hard enough for you? *moan*", "He's hard again!"):
            self.assertEqual(sentido(frase), "duro", frase)

    def test_fuerte(self):
        for frase in ("I like it even harder, Dario!", 'You said you wanted it "harder", right?',
                      'You said you wanted it \\"harder\\", right?', "Squeeze it harder, I like it.",
                      "Fuck me, harder!", "Push harder, the door is stuck.", "He hit the wall so hard.",
                      "Nothing but the hardest, wildest of sex.", "Faster! Harder!", "The coach will push you harder.",
                      "Oh, I will come so hard tonight...", "Her hand is squeezing my arm so hard!"):
            self.assertEqual(sentido(frase), "fuerte", frase)

    def test_dificil_o_dudoso_no_se_decide(self):
        for frase in ("It's hard to explain.", "You're so hard to read.", "This puzzle is really hard.",
                      "That was a hard question.", "It's getting harder every day.", "Harder...",
                      "So is the new job easier or harder?", "Please don't make this any harder for me.",
                      "It's so hard... to say goodbye.", "Fuck, this is so hard.", "You're being hard on him.",
                      "I want it hard-boiled.", "It's really hard.", "He works so hard.", "No hard feelings.",
                      "*sigh* Stop making things so hard for everyone.", "It can't be that fucking hard!"):
            self.assertIsNone(sentido(frase), frase)

    def test_glosario_solo_para_la_dureza(self):
        self.assertIn(("hard", "duro"), ambiguas.terminos("Wow, you're so hard."))
        self.assertEqual(ambiguas.terminos("I like it even harder, Dario!"), [])


class TestComprobarHard(unittest.TestCase):
    def test_dificil_es_fallo(self):
        for original, mala, buena in (
                ("I like it even harder, Dario!", "¡Quiero que sea aún más difícil!", "¡Lo quiero aún más fuerte!"),
                ("Wow, you're so hard.", "Vaya, estás tan difícil.", "Vaya, estás empalmado.")):
            self.assertTrue(ambiguas.sentido_equivocado(original, mala), mala)
            self.assertEqual(ambiguas.sentido_equivocado(original, buena), [], buena)

    def test_dificultad_de_verdad_no_se_toca(self):
        self.assertEqual(ambiguas.sentido_equivocado("It's hard to explain.", "Es difícil de explicar."), [])

    def test_forzar(self):
        for original, mala, esperada in (
                ("I like it even harder, Dario!", "¡Quiero que sea aún más difícil!", "¡Quiero que sea aún más fuerte!"),
                ("You're already this hard?", "¿Ya lo tienes así de difícil?", "¿Ya lo tienes así de duro?"),
                ("Mmm, you got me so hard.", "Mmm, me la has puesto tan difícil.",
                 "Mmm, me la has puesto tan dura.")):
            self.assertEqual(ambiguas.forzar_sentido(original, mala), esperada)

    def test_nota_no_nombra_la_forma_mala(self):
        for original, mala in (("I like it even harder, Dario!", "Más difícil."),
                               ("Wow, you're so hard.", "Estás difícil.")):
            nota = ambiguas.nota_reintento(ambiguas.sentido_equivocado(original, mala))
            self.assertIn("hard", nota)
            self.assertNotIn("difícil", nota)


class TestHardPorEscena(unittest.TestCase):
    """"It wasn't meant to be that hard!" justo después de un golpe: "fuerte", no "difícil"."""
    GOLPE = ("Ow! Why'd you smack me, Lorna?", "*giggle* You had it coming.")

    def test_tras_un_golpe_es_fuerte(self):
        for frase in ("It wasn't supposed to be that damn hard!", "It wasn't meant to be that fucking hard!",
                      "Relax, that wasn't hard.", "It's not that hard, Teo."):
            with self.subTest(frase=frase):
                d = ambiguas.hard_por_escena(frase, self.GOLPE)
                self.assertIsNotNone(d)
                self.assertEqual(d.sentido, "fuerte")

    def test_sin_golpe_o_sin_escena_no_se_decide(self):
        frase = "It wasn't meant to be that hard!"
        self.assertIsNone(ambiguas.hard_por_escena(frase, ()))
        self.assertIsNone(ambiguas.hard_por_escena(frase, ("The exam starts now.", "I studied all night.")))
        self.assertIsNone(sentido(frase))  # sin escena puede ser "difícil"
        self.assertEqual(ambiguas.sentido_equivocado(frase, "¡No tenía que ser tan difícil!"), [])

    def test_otras_frases_tras_un_golpe_no_se_deciden(self):
        for frase in ("Ugh, this is so hard!",                # algo que cuesta hacer, no el golpe
                      "It's hard to stay mad at you.",       # dificultad
                      "That must be hard.",                  # sin negar: compasión
                      "It was hard.",
                      "You hit me so hard!"):                # ya lo decide la frase sola
            with self.subTest(frase=frase):
                self.assertIsNone(ambiguas.hard_por_escena(frase, self.GOLPE))

    def test_comprobar_y_forzar_con_la_escena(self):
        frase, mala = "It wasn't supposed to be that damn hard!", "¡No tenía que ser tan difícil, joder!"
        self.assertTrue(ambiguas.sentido_equivocado(frase, mala, self.GOLPE))
        self.assertEqual(ambiguas.forzar_sentido(frase, mala, self.GOLPE), "¡No tenía que ser tan fuerte, joder!")
        self.assertEqual(ambiguas.forzar_sentido(frase, mala), mala)  # sin la escena no se toca

    def test_renpy_corrige_con_las_lineas_de_antes(self):
        from traductor.motores.renpy import corregir_por_escena, escenas_del_archivo
        tl = ("translate spanish a_1:\n\n    # l \"Ow! Why'd you smack me, Lorna?\"\n    l \"¡Ay!\"\n\n"
              "translate spanish a_2:\n\n    # n \"*giggle* You had it coming.\"\n    n \"*risita* Te lo merecías.\"\n\n"
              "translate spanish a_3:\n\n    # l \"It wasn't supposed to be that damn hard!\"\n"
              "    l \"It wasn't supposed to be that damn hard!\"\n")
        lineas = tl.splitlines(keepends=True)
        escenas = escenas_del_archivo(lineas, "spanish")
        escena = escenas[len(lineas) - 1]
        self.assertEqual(escena, ("Ow! Why'd you smack me, Lorna?", "*giggle* You had it coming."))
        self.assertEqual(corregir_por_escena("It wasn't supposed to be that damn hard!",
                                             "¡No tenía que ser tan difícil!", escena),
                         "¡No tenía que ser tan fuerte!")
        self.assertEqual(corregir_por_escena("It's hard to explain.", "Es difícil de explicar.", escena),
                         "Es difícil de explicar.")


class TestFuckingDeRefuerzo(unittest.TestCase):
    """"that/so fucking hard": "fucking" solo refuerza; "follar" en la traducción es un calco."""

    def test_follar_es_calco(self):
        for original, mala in (("This lid shouldn't be that fucking hard to open!",
                                "¡Esta tapa no debería ser tan difícil de follar al abrir!"),
                               ("Why is this so fucking hard?", "¿Por qué es tan difícil follar esto?")):
            with self.subTest(original=original):
                self.assertIn("calco", evaluar_traduccion(original, mala))

    def test_sexo_de_verdad_no_se_avisa(self):
        for original, buena in (("Fuck me harder!", "¡Fóllame más fuerte!"),
                                ("He fucks so hard.", "Folla tan fuerte."),
                                ("Fucking hard, like animals.", "Follando duro, como animales.")):
            with self.subTest(original=original):
                self.assertNotIn("calco", evaluar_traduccion(original, buena))

    def test_moan_no_es_murmur(self):
        self.assertEqual(modismos.arreglar("*moan* You're driving me crazy, Teo...",
                                           "*murmur* Me estás volviendo loca, Teo..."),
                         "*gime* Me estás volviendo loca, Teo...")


class TestCalcosTryHarderHardWay(unittest.TestCase):
    """"try harder" -> "intentar más duro" y "the hard way" -> "de la dura manera" (modismos.py)."""

    def test_se_detecta_el_calco(self):
        for original, mala in (
                ("Try harder to wake him up, Lorna.", "Intenta despertarlo más duro, Lorna."),
                ("I've tried so hard to forget that town.", "He intentado tan duro olvidar ese pueblo."),
                ("Teo learned it the hard way.", "Teo lo aprendió de la dura manera."),
                ("We can do this the easy way or the hard way.", "Podemos hacerlo por las buenas o de la forma difícil.")):
            with self.subTest(original=original):
                self.assertIn("calco", evaluar_traduccion(original, mala))

    def test_bien_traducido_no_se_avisa(self):
        for original, buena in (
                ("Try harder to wake him up, Lorna.", "Esfuérzate más por despertarlo, Lorna."),
                ("Teo learned it the hard way.", "Teo lo aprendió por las malas."),
                ("We took the hard way up the hill.", "Tomamos el camino difícil colina arriba."),
                ("Squeeze it harder!", "¡Apriétalo más fuerte!")):
            with self.subTest(original=original):
                self.assertNotIn("calco", evaluar_traduccion(original, buena))

    def test_arreglo_en_codigo(self):
        for original, mala, esperada in (
                ("Try harder to wake him up, Lorna.", "Intenta despertarlo más duro, Lorna.",
                 "Intenta despertarlo con más ganas, Lorna."),
                ("I've tried so hard to forget that town.", "He intentado tan duro olvidar ese pueblo.",
                 "He intentado con tantas ganas olvidar ese pueblo."),
                ("I'll try extra hard not to yawn.", "Intentaré con mucha más fuerza no bostezar.",
                 "Intentaré con muchas más ganas no bostezar."),
                ("Teo learned it the hard way.", "Teo lo aprendió de la dura manera.", "Teo lo aprendió por las malas."),
                ("The hard way, then.", "De la manera difícil, entonces.", "Por las malas, entonces.")):
            with self.subTest(original=original):
                self.assertEqual(modismos.arreglar(original, mala), esperada)

    def test_lo_fisico_no_se_toca(self):
        for original, traduccion in (
                # "con más fuerza" es correcto si se empuja de verdad
                ("Try harder to push the door open!", "¡Intenta abrir la puerta empujando con más fuerza!"),
                # el "duro" es de otro "hard" de la frase
                ("Try harder, it's not hard yet.", "Inténtalo más, todavía no está duro."),
                ("Try harder!", "¡Inténtalo con más fuerza!"),
                ("We took the hard way up the hill.", "Tomamos el camino difícil colina arriba.")):
            with self.subTest(original=original):
                self.assertEqual(modismos.arreglar(original, traduccion), traduccion)

    def test_duro_que_describe_a_alguien_no_se_toca(self):
        for original, buena in (
                ("Try harder not to be so strict.", "Intenta no ser tan duro."),
                ("Try hard not to look so tough.", "Intenta no parecer tan duro."),
                ("Try harder not to be too strict with Lorna.", "Intenta no ser demasiado duro con Lorna.")):
            with self.subTest(original=original):
                self.assertEqual(modismos.arreglar(original, buena), buena)
                self.assertNotIn("calco", evaluar_traduccion(original, buena))

    def test_pista_no_nombra_la_forma_mala(self):
        for m in modismos.MODISMOS:
            if m.clave in ("try harder", "the hard way"):
                self.assertNotRegex(m.sentido, r"dur[oa]|dif[ií]cil|fuerza")


if __name__ == "__main__":
    unittest.main()
