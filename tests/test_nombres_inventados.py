"""Nombres de la ficha que la traducción añade y el inglés no tiene. Nombres y frases inventados."""
from __future__ import annotations

import unittest

from traductor.personajes import FichaPersonajes, Personaje, nombres_inventados
from traductor.texto import PROBLEMAS_LEVES_REINTENTO, nota_reintento


def _ficha() -> FichaPersonajes:
    return FichaPersonajes(personajes=[
        Personaje(nombre="Hero", rol="protagonista", genero="hombre"),
        Personaje(nombre="Marta", rol="principal", genero="mujer"),
        Personaje(nombre="Lena", rol="principal", genero="mujer"),
        Personaje(nombre="Isla", rol="secundario", genero="mujer"),
        Personaje(nombre="Valeria", rol="principal", genero="mujer"),
    ])


class TestNombresInventados(unittest.TestCase):
    def setUp(self):
        self.f = _ficha()

    def test_nombre_que_el_ingles_no_tiene(self):
        self.assertEqual(nombres_inventados(self.f, "You grab her and lift her up.",
                                            "Agarras a Marta y la levantas."), ["Marta"])

    def test_nombre_cambiado_por_otro(self):
        self.assertEqual(nombres_inventados(self.f, "Marta texted me.", "Lena me escribió."), ["Lena"])

    def test_nombre_que_si_esta(self):
        self.assertEqual(nombres_inventados(self.f, "Marta texted me.", "Marta me escribió."), [])

    def test_forma_corta_o_mal_escrita(self):
        self.assertEqual(nombres_inventados(self.f, "Vale, what's the job?", "Valeria, ¿qué trabajo?"), [])
        self.assertEqual(nombres_inventados(self.f, "Valerya, wait...", "Valeria, espera..."), [])

    def test_palabras_corrientes(self):
        self.assertEqual(nombres_inventados(self.f, "The island is quiet.", "Isla está tranquila."), [])

    def test_protagonista_y_sin_ficha(self):
        self.assertEqual(nombres_inventados(self.f, "You smile.", "Hero sonríe."), [])
        self.assertEqual(nombres_inventados(None, "You smile.", "Marta sonríe."), [])

    def test_es_un_problema_leve_con_nota(self):
        self.assertIn("nombre_inventado", PROBLEMAS_LEVES_REINTENTO)
        self.assertIn("nombres", nota_reintento(["nombre_inventado"]))


if __name__ == "__main__":
    unittest.main()
