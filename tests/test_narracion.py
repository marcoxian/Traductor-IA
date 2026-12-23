"""«La observé dormir» -> «La observó dormir» (traductor/narracion.py). Frases inventadas."""
import unittest
from unittest import mock

from traductor.genero import narracion_en_primera
from traductor.narracion import a_tercera
from traductor.texto import evaluar_traduccion, postprocesar_traduccion


class TestATercera(unittest.TestCase):
    def _comprobar(self, casos):
        for en, es, bien in casos:
            with self.subTest(es=es):
                self.assertEqual(a_tercera(es, en), bien)

    def test_pasado(self):
        self._comprobar((
            ("He watched her sleep for a while.", "La observé dormir por un rato.", "La observó dormir por un rato."),
            ("He sat on the bed and sighed.", "Me senté en la cama y suspiré.", "Se sentó en la cama y suspiró."),
            ("He hugged her and followed her inside.", "La abracé y la seguí adentro.", "La abrazó y la siguió adentro."),
            ("She took out the key and arrived first.", "Saqué la llave y llegué la primera.",
             "Sacó la llave y llegó la primera."),
            ("He took it with him to the barn.", "Me lo llevé conmigo al granero.", "Se lo llevó con él al granero."),
            ("He fell asleep on the old sofa.", "Me dormí en el sofá viejo.", "Se durmió en el sofá viejo."),
            ("He held her hand and pulled her close.", "Sostuve su mano y la atraje hacia mí.",
             "Sostuvo su mano y la atrajo hacia él."),
            ("She closed her eyes and did it.", "Cerré mis ojos y hice eso.", "Cerró sus ojos e hizo eso."),
            ("He has opened the old door.", "Me he quedado aquí y abrí la puerta.", "Se ha quedado aquí y abrió la puerta."),
            ("He stood up to get closer to her.", "Me levanté para acercarme a ella.", "Se levantó para acercarse a ella."),
            ("She hugged him back, quietly.", "Yo también le abracé en silencio.", "Ella también le abrazó en silencio.")))

    def test_presente(self):
        self._comprobar((
            ("He watched her sleep for a while.", "La observo dormir un rato.", "La observa dormir un rato."),
            ("He ignores the nurse and walks off.", "La ignoro y me alejo.", "La ignora y se aleja."),
            ("He is standing by the door.", "Estoy de pie junto a la puerta.", "Está de pie junto a la puerta.")))

    def test_conserva_los_codigos(self):
        self.assertEqual(a_tercera("{i}La miré.{/i}{w} Me fui.", "{i}He looked at her.{/i}{w} He left."),
                         "{i}La miró.{/i}{w} Se fue.")

    def test_ante_la_duda_no_se_toca(self):
        for en, es in (
                ("He watched me sleep for a while.", "Me observó y lo miré."),            # hay un "me" en inglés
                ("He sat down. Told him so, too.", "Se sentó. Se lo dije también."),       # falta el "I"
                ("He was gone. Can't believe it.", "Se fue. No lo entendí."),
                ("He will watch her sleep tonight.", "La observaré dormir esta noche."),   # futuro
                ("They sat on the long bench.", "Me senté en el banco largo."),            # plural
                ("He and his brother took the cart.", "Cogí el carro con su hermano."),
                ("He pushed her and she looked back.", "La empujé y me miró."),            # "me" de otro verbo
                ("She looks tired today, poor thing.", "La veo cansada y me voy."),        # una opinión
                ('He said "I took it" and left.', "Dijo «lo cogí» y me fui."),             # hay una cita
                ("Nora sat on the bed.", "Me senté en la cama.")):                         # sin "He/She"
            with self.subTest(en=en):
                self.assertEqual(a_tercera(es, en), es)

    def test_los_nombres_no_son_verbos(self):
        for en, es in (("She gave him a kick in the leg.", "Le dio un puntapié en la pierna."),
                       ("He ordered a coffee with some pate.", "Pidió un café con paté."),
                       ("He bought a suit and a kiss.", "Compró un traje y un beso.")):
            with self.subTest(es=es):
                self.assertFalse(narracion_en_primera(en, es))
                self.assertEqual(a_tercera(es, en), es)
        # el francés no se conjuga en español
        self.assertEqual(a_tercera("Il a même réparé la voiture.", "He even fixed the car."),
                         "Il a même réparé la voiture.")

    def test_va_en_el_posproceso(self):
        en = "He watched her sleep for a while."
        bien = postprocesar_traduccion("La observé dormir por un rato.", en)
        self.assertEqual(bien, "La observó dormir por un rato.")
        self.assertNotIn("narracion_1p", evaluar_traduccion(en, bien))

    def test_no_gasta_reintentos(self):
        from tests.test_numeros import OllamaTranslator
        t = OllamaTranslator.__new__(OllamaTranslator)
        t.perfil = mock.Mock(unificar_tratamientos=None)
        t.perfil.restaurar_nombres.side_effect = lambda _en, es: es
        self.assertEqual(t._afinar_salida("He sat by the fire.", "Me senté junto al fuego."),
                         "Se sentó junto al fuego.")


if __name__ == "__main__":
    unittest.main()
