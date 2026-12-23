"""«ustedes están» -> «vosotros estáis» cuando el inglés habla a varios con confianza (``traductor.vosotros``)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from traductor.texto import postprocesar_traduccion
from traductor.vosotros import a_vosotros, habla_a_varios


class TestHablaAVarios(unittest.TestCase):
    def test_si(self):
        for en in ("Are you guys ready?", "You two look tired.", "Guys, don't laugh at me.", "Hey, guys!",
                   "Both of you, sit down.", "What do y'all want?", "Relax, everyone."):
            with self.subTest(en):
                self.assertTrue(habla_a_varios(en))

    def test_no(self):
        for en in ("Are you ready?", "I didn't know you two weeks ago.", "I owe you all the money.",
                   "I told you all about it.", "Most of my friends are guys who fish.",
                   "Can I help you two, ladies?", "Everyone is asleep."):
            with self.subTest(en):
                self.assertFalse(habla_a_varios(en))


class TestAVosotros(unittest.TestCase):
    def comprobar(self, casos):
        for en, es, esperado in casos:
            with self.subTest(es):
                self.assertEqual(a_vosotros(es, en), esperado)
                self.assertEqual(a_vosotros(esperado, en), esperado)     # repetirla no cambia nada

    def test_verbos_y_pronombres(self):
        self.comprobar([
            ("Are you guys ready?", "¿Están listos?", "¿Estáis listos?"),
            ("Guys, don't laugh at me.", "Amigos, no se rían de mí.", "Amigos, no os riáis de mí."),
            ("You two think alike.", "Ustedes dos piensan igual.", "Vosotros dos pensáis igual."),
            ("Did you guys sleep well?", "¿Durmieron bien?", "¿Dormisteis bien?"),
            ("What were you two doing?", "¿Qué estaban haciendo ustedes dos?", "¿Qué estabais haciendo vosotros dos?"),
            ("You guys can leave now.", "Ya pueden irse.", "Ya podéis iros."),
            ("I'll see you guys later.", "Los veré luego.", "Os veré luego."),
            ("I want to thank all of you.", "Les doy las gracias a todos.", "Os doy las gracias a todos."),
            ("I brought cake for you guys.", "He traído tarta para ustedes.", "He traído tarta para vosotros."),
            ("What happened to you two?", "¿Qué le pasó a ustedes dos?", "¿Qué os pasó a vosotros dos?"),
        ])

    def test_ordenes_y_subjuntivo(self):
        self.comprobar([
            ("Calm down, guys.", "Cálmense, chicos.", "Calmaos, chicos."),
            ("Have fun, you two!", "¡Diviértanse, ustedes dos!", "¡Divertíos, vosotros dos!"),
            ("Come here, both of you.", "Vengan aquí los dos.", "Venid aquí los dos."),
            ("Listen to me, guys.", "Escúchenme, chicos.", "Escuchadme, chicos."),
            ("I hope you guys come back.", "Espero que vuelvan.", "Espero que volváis."),
            ("Don't go yet, you two.", "No se vayan todavía.", "No os vayáis todavía."),
        ])

    def test_posesivos(self):
        self.comprobar([
            ("Did you guys bring your keys?", "¿Trajeron sus llaves?", "¿Trajisteis vuestras llaves?"),
            ("You two love your house.", "Ustedes dos adoran su casa.", "Vosotros dos adoráis vuestra casa."),
        ])

    def test_codigos_del_juego(self):
        self.comprobar([
            ("{i}Wait{/i}, you two.\\nAre you ready?", "{i}Esperen{/i}, ustedes dos.\\n¿Están listos?",
             "{i}Esperad{/i}, vosotros dos.\\n¿Estáis listos?"),
            ("\\C[2]Guys\\C[0], are you ready?", "\\C[2]Chicos\\C[0], ¿están listos?",
             "\\C[2]Chicos\\C[0], ¿estáis listos?"),
        ])

    def test_calcos_de_the_two_of_you(self):
        self.comprobar([
            ("I need the two of you.", "Necesito a los dos de ustedes.", "Necesito a vosotros dos."),
            ("Both of you. Really.", "Ambos ustedes. De verdad.", "Los dos. De verdad."),
        ])

    def test_femenino(self):
        self.comprobar([
            ("You two are ready.", "Las dos están listas, ustedes dos.", "Las dos estáis listas, vosotras dos."),
        ])

    def test_no_se_toca(self):
        for en, es in (
            ("Are you ready?", "¿Están listos?"),                                          # no se sabe si son varios
            ("What can I do for you two, ladies?", "¿Qué puedo hacer por ustedes?"),         # respeto
            ("Do you two know if they are here?", "¿Saben ustedes si están aquí?"),          # otro plural
            ("Do you guys know where my keys are?", "¿Saben dónde están mis llaves?"),
            ("No dogs allowed, guys.", "Chicos, no se admiten perros."),                    # impersonal
            ("Guys, I got a call at night.", "Chicos, hizo que te llamen de noche."),       # «te»: son otros
            ("You guys always blorp.", "Ustedes siempre blorpen."),                         # verbo desconocido
            ("Do you guys like flowers?", "¿Te gustan las flores?"),
        ):
            with self.subTest(es):
                self.assertEqual(a_vosotros(es, en), es)

    def test_dentro_del_postproceso(self):
        self.assertEqual(postprocesar_traduccion("¿Están listos?", "Are you guys ready?"), "¿Estáis listos?")


class TestNoTocar(unittest.TestCase):
    def test_frases_que_la_regla_estropeaba(self):
        for en, es in (
            ("You two wait here. It'll take a moment.", "Solo serán unos minutos."),
            ("You guys are such a great team!", "¡Sois un equipo de los que ganan siempre!"),
            ("Quiet, you two! I don't want to get caught.", "¡Silencio! No quiero que nos descubran."),
            ("You both know it.", "Mientras los ecos de la guerra llegan hasta ustedes."),
            ("You guys are embarrassing him.", "Os están avergonzando."),
            ("Look at you two.", "Miren a ustedes dos."),
            ("Did she film you two?", "¿La filmó a ustedes dos?"),
            ("Sometimes I wish I could have you all to myself.", "A veces desearía tenerlos para mí."),
        ):
            with self.subTest(es):
                self.assertEqual(a_vosotros(es, en), es)


if __name__ == "__main__":
    unittest.main()
