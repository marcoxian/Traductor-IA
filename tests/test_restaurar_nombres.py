"""Nombres protegidos: restaurar un nombre perdido sin pisar a otro personaje que está en el original.

Caso real: la regla de un nombre ("Lucinda") incluía otro personaje parecido ("Lucía") y "Lucía lo salvó" se
convertía en "Lucinda lo salvó" en decenas de frases."""
import unittest

from traductor.config import Perfil
from traductor.personajes import FichaPersonajes, Personaje

REGLA = r"\b(?:Lucina|Luci|Lucy|Lucía)\b"


class TestRestaurarNombres(unittest.TestCase):
    def setUp(self):
        self.p = Perfil(nombres_protegidos={"Lucinda": REGLA})

    def test_no_pisa_a_otro_personaje(self):
        self.assertEqual(self.p.restaurar_nombres("Lucía saved him.", "Lucía lo salvó."), "Lucía lo salvó.")
        self.assertEqual(self.p.restaurar_nombres("Lucinda and Lucía.", "Lucy y Lucía."), "Lucinda y Lucía.")

    def test_sigue_restaurando(self):
        self.assertEqual(self.p.restaurar_nombres("Lucinda is here.", "Lucy está aquí."), "Lucinda está aquí.")
        self.assertEqual(self.p.restaurar_nombres("Lucinda is here.", "Lucinda está aquí."), "Lucinda está aquí.")


class TestNombresDeLaFicha(unittest.TestCase):
    """Nombres de la ficha con tilde o pasados al español: se arreglan sin regla en nombres_protegidos.json."""

    def setUp(self):
        self.ficha = FichaPersonajes([Personaje(nombre=n, genero=g) for n, g in
                                      (("Lia", "mujer"), ("Paul", "hombre"), ("Helen", "mujer"), ("Elena", "mujer"))])
        self.p = Perfil(personajes=self.ficha)

    def igual(self, en, es, esperado):
        self.assertEqual(self.p.restaurar_nombres(en, es), esperado)

    def test_mayuscula_tras_el_tartamudeo(self):
        self.igual("P-Paul, wait!", "¡P-paul, espera!", "¡P-Paul, espera!")
        self.igual("L-Lia?", "¿L-lía?", "¿L-Lia?")
        self.igual("H-h-helen...", "H-h-helen...", "H-h-Helen...")
        self.igual("N-No, Paul.", "N-no, Paul.", "N-no, Paul.")  # palabra corriente: se queda

    def test_quita_la_tilde(self):
        self.igual("Lia?", "¿Lía?", "¿Lia?")
        self.igual("L-Lia, wait!", "¡L-Lía, espera!", "¡L-Lia, espera!")
        self.igual("LIA!", "¡LÍA!", "¡LIA!")

    def test_nombre_en_espanol(self):
        self.igual("I'm Paul.", "Soy Pablo.", "Soy Paul.")

    def test_no_toca_lo_dudoso(self):
        self.igual("She ties it.", "Ella lo Lía.", "Ella lo Lía.")  # el inglés no nombra a nadie
        self.igual("Lia ties it.", "Ella lo lía.", "Ella lo lía.")  # minúscula: es un verbo
        self.igual("Lia, tie it!", "¡Lía eso, Lia!", "¡Lía eso, Lia!")  # el nombre no se ha perdido
        self.igual("Tie it. Lia!", "Lía eso. ¡Lía!", "Lía eso. ¡Lía!")  # más veces que en el inglés
        self.igual("Helen smiles.", "Elena sonríe.", "Elena sonríe.")  # es otro personaje de la ficha
        self.igual("Tom and Peter.", "Tom y Pedro.", "Tom y Pedro.")  # no está en la ficha

    def test_manda_el_glosario(self):
        p = Perfil(glosario={"Paul": "Pablo"}, personajes=self.ficha)
        self.assertEqual(p.restaurar_nombres("I'm Paul.", "Soy Pablo."), "Soy Pablo.")


if __name__ == "__main__":
    unittest.main()
