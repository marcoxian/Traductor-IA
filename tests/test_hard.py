""""hard": difícil, duro (físico) o fuerte (intensidad). Frases inventadas."""
import unittest

from traductor import ambiguas, modismos
from traductor.texto import evaluar_traduccion


def sentido(texto: str) -> str | None:
    d = [x for x in ambiguas.decidir(texto) if x.palabra == "hard"]
    return d[0].sentido if d else None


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
