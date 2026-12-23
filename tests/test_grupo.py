"""Plural de grupo y trato: «you girls» -> femenino, «si estuviéramos solas» a un hombre, «you ladies» entre amigos y
personajes que tratan de usted."""
import importlib.util
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from traductor.genero import HOMBRE, MUJER, grupo_dicho_en, plural_segun_ingles
from traductor.personajes import FichaPersonajes, InfoLinea, Personaje, aplicar_concordancia, resolver_linea
from traductor.texto import evaluar_traduccion, limpiar_respuesta, postprocesar_traduccion
from traductor.vosotros import a_vosotros, habla_a_varios, trato_formal

_spec = importlib.util.spec_from_file_location("auditoria_grupo", RAIZ / "8_auditar_genero.py")
auditoria = importlib.util.module_from_spec(_spec)
sys.modules["auditoria_grupo"] = auditoria
_spec.loader.exec_module(auditoria)


def _ficha() -> FichaPersonajes:
    return FichaPersonajes([
        Personaje("Bruno", HOMBRE, "protagonista", codigos=["b"]),
        Personaje("Marta", MUJER, codigos=["m"]),
        Personaje("Clara", MUJER, codigos=["c"]),
        Personaje("Doctor Ruiz", HOMBRE, codigos=["d"], trato="usted"),
    ])


class TestGrupoDichoEnIngles(unittest.TestCase):
    def test_grupo(self):
        for en, persona, esperado in (
            ("Are you girls ready?", "2", MUJER), ("I bet you two boys are tired.", "2", HOMBRE),
            ("Just between us girls.", "1", MUJER), ("Are you guys ready?", "2", None),
            ("I'll show you girls who can dance.", "2", None),            # se enseñan chicas
            ("Are you boys and girls ready?", "2", None),
            ("Look at you girls, and you boys too.", "2", None),
            ("Are you ready?", "2", None),
        ):
            with self.subTest(en):
                self.assertEqual(grupo_dicho_en(en, persona), esperado)

    def test_correccion(self):
        for en, es, esperado in (
            ("I bet you boys are tired.", "Seguro que estáis cansadas, muchachos.", "Seguro que estáis cansados, muchachos."),
            ("Are you girls ready?", "¿Estáis listos?", "¿Estáis listas?"),
            ("Us girls are tired.", "Nosotros estamos cansados.", "Nosotras estamos cansadas."),
            ("Are you guys ready?", "¿Estáis listas?", "¿Estáis listas?"),
        ):
            with self.subTest(en):
                self.assertEqual(plural_segun_ingles(es, en), esperado)

    def test_en_el_postproceso(self):
        self.assertEqual(postprocesar_traduccion("¿Ya se van ustedes?", "Are you ladies going home already?"),
                         "¿Ya os vais vosotras?")

    def test_manda_el_ingles_aunque_se_nombre_a_un_hombre(self):
        en = "Bruno, are you girls ready?"
        ctx = resolver_linea(_ficha(), en, InfoLinea(codigo="m"))
        self.assertEqual(aplicar_concordancia("Bruno, ¿estáis listas?", en, ctx), "Bruno, ¿estáis listas?")


class TestNosotrosPorTurnos(unittest.TestCase):
    def concordar(self, en, es, habla, escucha):
        return aplicar_concordancia(es, en, resolver_linea(_ficha(), en, InfoLinea(codigo=habla, oyente=escucha)))

    def test_se_corrige(self):
        self.assertEqual(self.concordar("If we were alone, I'd kiss you.", "Si estuviéramos solas, te besaría.", "m", "b"),
                         "Si estuviéramos solos, te besaría.")
        self.assertEqual(self.concordar("We're finally alone.", "Por fin estamos solos.", "m", "c"),
                         "Por fin estamos solas.")
        self.assertEqual(self.concordar("You and I are alone here.", "Tú y yo estamos solas aquí.", "m", "b"),
                         "Tú y yo estamos solos aquí.")

    def test_no_se_toca(self):
        for en, es, habla, escucha in (
            ("Clara and I were alone at the beach, just the two of us.", "Clara y yo estábamos solas en la playa.", "m", "b"),  # otra pareja
            ("We both believed you.", "Las dos creímos en ti.", "m", "b"),                        # deja fuera a quien escucha
            ("She came in when we were alone.", "Entró cuando estábamos solas.", "m", "b"),
            ("Come sit with us.", "Siéntate con nosotras.", "m", "b"),
            ("If we were alone, I'd kiss you.", "Si estuviéramos solas, te besaría.", "m", None),   # no se sabe a quién
        ):
            with self.subTest(en):
                self.assertEqual(self.concordar(en, es, habla, escucha), es)

    def auditar(self, en, es, habla, escucha):
        ficha = _ficha()
        ctx = resolver_linea(ficha, en, InfoLinea(codigo=habla))
        return auditoria.revisar_par(ficha, en, es, None, "x", ctx=ctx, oyente=ficha.buscar(escucha))

    def test_auditoria(self):
        h = self.auditar("If we were alone, I'd kiss you.", "Si estuviéramos solas, te besaría.", "m", "Bruno")
        self.assertEqual((h.tipo, h.propuesta), (auditoria.PROBABLE, "Si estuviéramos solos, te besaría."))
        h = self.auditar("It stays between us.", "Quedará entre nosotros.", "m", "Clara")
        self.assertEqual((h.tipo, h.propuesta), (auditoria.REVISAR, "Quedará entre nosotras."))
        self.assertIsNone(self.auditar("We both hope you win.", "Ambas esperamos que ganes.", "m", "Bruno"))


class TestTrato(unittest.TestCase):
    def test_damas_de_confianza_o_de_respeto(self):
        for en, formal in (("What are you ladies cooking?", False), ("Look at you two ladies!", False),
                           ("What can I get you ladies?", True), ("Welcome! Are you ladies ready to order?", True),
                           ("Ladies and gentlemen, are you ready?", True), ("Yes, sir.", True),
                           ("I took you for a customer.", False), ("Dear customers, we are closing.", True)):
            with self.subTest(en):
                self.assertEqual(trato_formal(en), formal)

    def test_grupos_nuevos(self):
        for en, es, esperado in (
            ("One of you lied to me.", "Uno de ustedes me mintió.", "Uno de vosotros me mintió."),
            ("One of you has to stay here.", "Uno de ustedes tiene que quedarse aquí.",
             "Uno de vosotros tiene que quedarse aquí."),
            ("The rest of you, come with me.", "El resto de ustedes, vengan conmigo.", "El resto de vosotros, venid conmigo."),
            ("Oh, it's you two. I took you for a customer.", "¡Ah, son ustedes dos!", "¡Ah, sois vosotros dos!"),
            # «hat and dance» no son dos personas
            ("I'll grab my hat and dance with you two.", "Cogeré el sombrero y bailaré con ustedes dos.",
             "Cogeré el sombrero y bailaré con vosotros dos."),
        ):
            with self.subTest(en):
                self.assertTrue(habla_a_varios(en))
                self.assertEqual(a_vosotros(es, en), esperado)
        en = "Tell you two what: Marta and Clara are leaving."
        self.assertEqual(a_vosotros("Marta y Clara se van.", en), "Marta y Clara se van.")

    def test_el_plural_es_de_otros(self):
        for en, es in (
            ("You guys were asleep when Hugo was killed.", "Ustedes dormían cuando mataron a Hugo."),
            ("As both of you laugh and sing, you hear the noises coming from the street.",
             "Mientras ambos ríen, oyes los ruidos que vienen de la calle."),
            ("Bad news, but you people died and came back.", "Malas noticias: os mataron a todos y volvisteis."),
            ("I can't answer for either one of you, and I can't force you.",
             "No puedo responder por ninguno de ustedes, y no puedo obligarlos."),
            ("The trip brought you both closer to each other.", "El viaje hizo que creciera su cariño hacia ti."),
        ):
            with self.subTest(en):
                self.assertEqual(a_vosotros(es, en), es)

    def test_aviso(self):
        self.assertIn("ustedes", evaluar_traduccion("What are you ladies cooking?", "¿Qué cocinan ustedes?"))
        self.assertNotIn("ustedes", evaluar_traduccion("What can I get you ladies?", "¿Qué les pongo a ustedes?"))

    def test_personaje_que_trata_de_usted(self):
        en, es = "Are you two ready?", "¿Están listos ustedes dos?"
        self.assertEqual(limpiar_respuesta(es, en), "¿Estáis listos vosotros dos?")
        self.assertEqual(limpiar_respuesta(es, en, de_usted=True), es)
        ficha = _ficha()
        doctor = resolver_linea(ficha, en, InfoLinea(codigo="d"))
        marta = resolver_linea(ficha, en, InfoLinea(codigo="m"))
        self.assertTrue(doctor.de_usted)
        self.assertFalse(marta.de_usted)
        # Solo cambia la clave de la caché de quien lleva «trato»
        self.assertIn("t:usted", doctor.firma())
        self.assertNotIn("t:", marta.firma())

    def test_el_trato_se_guarda_en_la_ficha(self):
        d = Personaje("Doctor Ruiz", HOMBRE, trato="Usted").to_dict()
        self.assertEqual(d["trato"], "usted")
        self.assertEqual(Personaje.from_dict(d).trato, "usted")
        self.assertNotIn("trato", Personaje("Marta", MUJER).to_dict())


if __name__ == "__main__":
    unittest.main()
