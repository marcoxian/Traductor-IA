"""Reglas del bloque AE (revisión de dos juegos terminados): gemidos que se quedan igual, "a safe, warm den",
notas en inglés pegadas detrás, "every last drop" y tratamientos del glosario ("Sra. Panadera").

Ningún test llama a Ollama. Nombres y frases inventados."""
from __future__ import annotations

import unittest

from traductor import ambiguas, modismos, texto
from traductor.config import Perfil


class TestGemidos(unittest.TestCase):
    def test_gemidos_iguales_no_son_sin_traducir(self):
        for gemido in ("Mngh, ungh, purrmngh~", "Gnnggh... uhgh...", "*Slurrrp*~ Mmmf, hnngh~",
                       "*toot*~ *toot*~ *toot*~", "*Fwaa fwaa~*", "Hnngh~ *Slurrrp*~ Mmgh~", "*Bzz* *Bzz*",
                       "Hmmngh, unghh~!? Ghaannggh—♡"):
            self.assertTrue(texto.son_solo_sonidos(gemido), gemido)
            self.assertNotIn("sin_traducir", texto.evaluar_traduccion(gemido, gemido), gemido)

    def test_palabras_inglesas_no_son_gemidos(self):
        for frase in ("Whaaaaat?!", "Helloooo~☆", "*Cough cough*", "*laughs*", "Gyaaamngh, Lenaaa, I'm gonnaaa~",
                      "Oh, that was so good", "XP SFX", "是否要支援Q?", "*sigh* Mmngh, fine.",
                      "Hmm, laugh it off"):
            self.assertFalse(texto.son_solo_sonidos(frase), frase)
        self.assertIn("sin_traducir", texto.evaluar_traduccion("*Cough cough* Mngh, you there?",
                                                               "*Cough cough* Mngh, you there?"))


class TestSafeAdjetivos(unittest.TestCase):
    def test_safe_secure_no_es_caja_fuerte(self):
        frase = "After the storm, the little fox curls up in a safe, warm den."
        self.assertEqual(ambiguas.sentido_equivocado(frase, "Tras la tormenta, el zorrito se acurruca en una "
                                                            "madriguera segura y calentita."), [])

    def test_la_caja_sigue_siendo_caja(self):
        frase = "She hid the money in the safe, then left."
        self.assertTrue(ambiguas.sentido_equivocado(frase, "Escondió el dinero en lo seguro y se fue."))


class TestNotaPegada(unittest.TestCase):
    def test_quita_la_nota_en_ingles(self):
        self.assertEqual(texto.limpiar_respuesta("Vale, pues~\n\nThe speaker is a boy.", "Alright then~"),
                         "Vale, pues~")
        self.assertEqual(texto.limpiar_respuesta("Vale~♪\n\n### Context\nLena is hungry and wants food.",
                                                 "Okay~♪"), "Vale~♪")

    def test_respeta_las_lineas_en_espanol_y_los_originales_con_saltos(self):
        self.assertIn("\n", texto.limpiar_respuesta("Hola.\nAdiós.", "Hi.\nBye."))
        # sin nota inglesa no se corta (el aviso lineas_extra sigue haciendo su trabajo)
        self.assertIn("\n", texto.limpiar_respuesta("Hola.\n\nEstoy aquí.", "Hi, I'm here."))


class TestUltimaGota(unittest.TestCase):
    def test_detecta_y_arregla(self):
        original = "She swallows every last drop of it."
        mala = "Se traga cada soltar de eso."
        self.assertIn("calco", texto.evaluar_traduccion(original, mala))
        self.assertEqual(modismos.arreglar(original, mala), "Se traga hasta la última gota de eso.")
        self.assertEqual(modismos.arreglar("Every drop counts.", "Cada soltar cuenta."), "Hasta la última gota cuenta.")


class TestTratamientos(unittest.TestCase):
    def setUp(self):
        self.perfil = Perfil(glosario={"Mrs. Baker": "señora Panadera", "Mr. Cook": "señor Cook"})

    def test_unifica_variantes(self):
        p = self.perfil
        self.assertEqual(p.unificar_tratamientos("I visited Mrs. Baker today.", "Hoy visité a la Sra. Panadera."),
                         "Hoy visité a la señora Panadera.")
        self.assertEqual(p.unificar_tratamientos("Mrs. Baker was kind.", "La señora panadera era amable."),
                         "La señora Panadera era amable.")
        self.assertEqual(p.unificar_tratamientos("Mrs. Baker was kind.", "Sra. Panadera era amable."),
                         "Señora Panadera era amable.")
        self.assertEqual(p.unificar_tratamientos("Thanks, Mr. Cook! Mr. Cook is great.",
                                                 "¡Gracias, Sr. Cook! ¡Sr. Cook es genial."),
                         "¡Gracias, señor Cook! ¡Señor Cook es genial.")

    def test_sin_el_termino_no_toca(self):
        self.assertEqual(self.perfil.unificar_tratamientos("The baker smiled.", "La Sra. Panadera sonrió."),
                         "La Sra. Panadera sonrió.")


if __name__ == "__main__":
    unittest.main()
