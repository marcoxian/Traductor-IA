"""Prohibiciones en "tú", tartamudeos partidos, la "última gota" y las palabras de menú del glosario."""
from __future__ import annotations

import unittest

from traductor import modismos
from traductor.config import Perfil
from traductor.gramatica import arreglar_tartamudeo
from traductor.prohibiciones import a_tu
from traductor.texto import evaluar_traduccion, postprocesar_traduccion


class TestATu(unittest.TestCase):
    def test_corrige(self):
        for en, es, bien in (
                ("Don't pretend you missed it.", "No finge que no lo viste.", "No finjas que no lo viste."),
                ("Don't pretend you missed it.", "¡No finges que no lo viste!", "¡No finjas que no lo viste!"),
                ("Don’t send that photo.", "No envía esa foto.", "No envíes esa foto."),
                ("Don't send a photo.", "No envía una foto.", "No envíes una foto."),
                ("Yes! Don't stop!", "¡Sí! ¡No pare!", "¡Sí! ¡No pares!"),
                ("Don't worry.", "No se preocupe.", "No te preocupes."),
                ("DON'T MOVE!", "¡NO SE MUEVA!", "¡NO TE MUEVAS!"),
                ("Don't bother calling.", "No te moleste en llamar.", "No te molestes en llamar."),
                ("(Don't tell me he knows.)", "(No me diga que lo sabe.)", "(No me digas que lo sabe.)")):
            with self.subTest(en=en, es=es):
                self.assertEqual(a_tu(es, en), bien)

    def test_no_se_toca(self):
        for en, es in (
                ("Don't pretend you missed it.", "No finjas que no lo viste."),
                ("Don't lie to me, sir.", "No me mienta."),                      # usted en el inglés
                ("Don't open your bag.", "No abra su bolso."),                   # quedaría medio usted
                ("Don't touch it. Leave.", "No lo toque. Salga."),                # y aquí
                ("Don't laugh, you guys.", "No se ría."),                          # habla a varios
                ("Don't bother.", "No hace falta."),
                ("Don't work like that.", "No funciona así."),
                ("Don't stop talking to them.", "No para de hablar."),
                ("Don't let it bother you.", "No te importe."),
                ("Don't forget it.", "No se te olvide."),
                ("He left. Don't cry.", "No llora. Se fue."),                     # el inglés no empieza por ahí
                ("He doesn't pretend.", "No finge.")):
            with self.subTest(en=en, es=es):
                self.assertEqual(a_tu(es, en), es)

    def test_va_en_el_posproceso(self):
        en = "Don't pretend you missed it."
        bien = postprocesar_traduccion("No finge que no lo viste.", en)
        self.assertEqual(bien, "No finjas que no lo viste.")
        self.assertNotIn("imperativo_negativo", evaluar_traduccion(en, bien))


class TestTartamudeo(unittest.TestCase):
    def test_corrige(self):
        for en, es, bien in (
                ("H-hi there!", "¡H-ola!", "¡H-hola!"),
                ("W-What is it?", "¿C-Qué es?", "¿Q-Qué es?"),
                ("I-I'm leaving.", "V-me voy.", "M-me voy."),
                ("Y-Y-YES!", "¡E-E-SÍ!", "¡S-S-SÍ!"),
                ("T-Thanks.", "G-racias.", "G-gracias."),
                ("N-NO!", "¡N-O!", "¡N-NO!"),
                ("Y-You'll stay?", "¿T-u estarás?", "¿T-tú estarás?")):
            with self.subTest(en=en):
                self.assertEqual(arreglar_tartamudeo(en, es), bien)

    def test_no_se_toca(self):
        for en, es in (("W-What?", "¿Q-Qué?"), ("Take the X-ray.", "Haz la X-de rayos."), ("G-Grace!", "¡C-Grace!"),
                       ("T-the end.", "D-el final."), ("O-Okay.", "O-Okay.")):
            with self.subTest(en=en):
                self.assertEqual(arreglar_tartamudeo(en, es), es)


class TestUltimaGota(unittest.TestCase):
    def test_sin_la_gota_se_reintenta(self):
        self.assertTrue(modismos.calcos("He drank every last drop.", "Se lo bebió todo."))
        self.assertTrue(modismos.calcos("He drank every single drop.", "Se lo bebió todo."))
        self.assertFalse(modismos.calcos("He drank every last drop.", "Se bebió hasta la última gota."))

    def test_no_repite_la_gota(self):
        self.assertEqual(modismos.arreglar("He drank every single drop of soup.", "Se bebió cada soltar gota de sopa."),
                         "Se bebió hasta la última gota de sopa.")

    def test_por_las_malas_sin_preposicion(self):
        self.assertEqual(modismos.arreglar("I learned that the hard way.", "Lo aprendí de la dura manera."),
                         "Lo aprendí por las malas.")
        self.assertEqual(modismos.arreglar("I learned that the hard way.", "Aprendí la dura manera."),
                         "Aprendí por las malas.")

    def test_quita_lo_inventado(self):
        self.assertEqual(modismos.arreglar("He drank every last drop.", "Se bebe cada soltar de leche."),
                         "Se bebe hasta la última gota.")
        self.assertEqual(modismos.arreglar("He drank every last drop of milk.", "Se bebe cada soltar de leche."),
                         "Se bebe hasta la última gota de leche.")


class TestPalabrasDeMenu(unittest.TestCase):
    GLOSARIO = {"About": "Acerca de", "ON": "SÍ", "Miss": "Señorita", "Kitchen": "Cocina"}

    def test_dentro_de_una_frase_no_se_piden(self):
        p = Perfil(glosario=self.GLOSARIO)
        self.assertEqual(p.terminos_para("Are you worried about the exam?"), [])
        self.assertEqual(p.terminos_para("I miss you."), [])
        self.assertEqual(p.terminos_para("Put it on the kitchen table."), [("Kitchen", "Cocina")])

    def test_en_un_menu_si(self):
        p = Perfil(glosario=self.GLOSARIO)
        self.assertEqual(p.terminos_para("About"), [("About", "Acerca de")])
        self.assertEqual(p.terminos_para("Music: ON"), [("ON", "SÍ")])
        self.assertEqual(p.terminos_para("{b}ON{/b}"), [("ON", "SÍ")])

    def test_el_glosario_del_juego_manda(self):
        p = Perfil(glosario=self.GLOSARIO, terminos_del_juego=frozenset({"miss"}))
        self.assertEqual(p.terminos_para("I met Miss Lara at the party."), [("Miss", "Señorita")])


if __name__ == "__main__":
    unittest.main()
