"""Pensamientos entre paréntesis, acotaciones *…* y "come" como orgasmo (frases inventadas)."""
from __future__ import annotations

import unittest

from traductor import acotaciones, ambiguas, modismos
from traductor.genero import narracion_en_primera
from traductor.texto import evaluar_traduccion, postprocesar_traduccion, reinsertar_saltos

B = chr(92)  # barra invertida: "\n" escrito, como en los .rpy


class TestParentesis(unittest.TestCase):
    def test_signos_dentro(self):
        casos = [
            ("(Lost again?)", "¿(Perdida otra vez?)", "(¿Perdida otra vez?)"),
            ("(Is this the place?)", "¿(Es este el sitio)?", "(¿Es este el sitio?)"),
            ("(Don't look.)", "(No mires).", "(No mires.)"),
            ("(Wow, that was odd...)", "(Vaya, qué raro...).", "(Vaya, qué raro...)"),
            ("(AGAIN?!)", "(¿¡Otra vez!?).", "(¿¡Otra vez!?)"),
            ("Huh?! (She's waving!)", "¿¡Eh!? ¡(Me saluda!)", "¿¡Eh!? (¡Me saluda!)"),
            ("Hm? (I'm the winner?! YAY!)", "¿Mm? ¡(¡Soy la ganadora! ¡BIEN!)", "¿Mm? (¡Soy la ganadora! ¡BIEN!)"),
        ]
        for en, mal, bien in casos:
            with self.subTest(en=en):
                self.assertEqual(acotaciones.recolocar(en, mal), bien)

    def test_paréntesis_perdido_en_frase_entera(self):
        self.assertEqual(acotaciones.recolocar("(Has she left already?)", "¿Ya se ha ido?"), "(¿Ya se ha ido?)")
        self.assertEqual(acotaciones.recolocar("(Clara still isn't back.)", "Clara aún no ha vuelto."),
                         "(Clara aún no ha vuelto.)")
        # Solo falta el de apertura
        self.assertEqual(acotaciones.recolocar("(Is it a toy? Soft?)", "¿Es un juguete? ¿Blando?)"),
                         "(¿Es un juguete? ¿Blando?)")
        # Con etiquetas de Ren'Py en los extremos
        self.assertEqual(acotaciones.recolocar("{i}(Not now.){/i}", "{i}Ahora no.{/i}"), "{i}(Ahora no.){/i}")

    def test_por_trozos(self):
        en = f"Sure, why not.{B}n(Was that too personal?)"
        es = f"Claro, ¿por qué no?{B}n¿Fue demasiado personal?"
        self.assertEqual(acotaciones.recolocar(en, es), f"Claro, ¿por qué no?{B}n(¿Fue demasiado personal?)")
        # Con salto real (RPG Maker)
        self.assertEqual(acotaciones.recolocar("Fine.\n(Liar.)", "Vale.\nMentirosa."), "Vale.\n(Mentirosa.)")

    def test_salto_movido(self):
        # El modelo partió la frase por otro sitio: envolver el segundo trozo metería "(" a mitad de frase
        for en, es in ((f"...{B}n(Nice car.)", f"¡Qué{B}ncoche más bonito!"),
                       (f"...{B}n(Who told him!?)", f"¡¿Quién{B}nse lo dijo?!"),
                       (f"...{B}n(Got it!)", f"¡...{B}nya lo tengo!")):
            with self.subTest(en=en):
                self.assertEqual(acotaciones.recolocar(en, es), es)
        # Si el original también acaba sin signo, sí se arregla
        self.assertEqual(acotaciones.recolocar(f"Hey, Ana{B}n(Is she mad?)", f"Oye, Ana{B}n¿Está enfadada?"),
                         f"Oye, Ana{B}n(¿Está enfadada?)")
        self.assertEqual(acotaciones.recolocar(f"Sure.{B}n(Right?)", f"Claro.{B}n¿Verdad?"), f"Claro.{B}n(¿Verdad?)")

    def test_no_se_toca(self):
        # Aclaración dentro de la frase: el punto va fuera
        self.assertEqual(acotaciones.recolocar("I went home (finally).", "Me fui a casa (por fin)."),
                         "Me fui a casa (por fin).")
        self.assertEqual(acotaciones.recolocar("I went home (finally)", "Me fui a casa (por fin)."),
                         "Me fui a casa (por fin).")
        # Trozos distintos: no se sabe dónde va
        self.assertEqual(acotaciones.recolocar(f"Hi.{B}n(Bye.)", "Hola. Adiós."), "Hola. Adiós.")
        # El salto movido dejaría un "(" de más
        en = f"Really? I'm in a hurry.{B}n(Everyone is so kind.)"
        es = f"¿En serio? Tengo prisa. (¡Vaya!{B}nTodos son tan amables.)"
        self.assertEqual(acotaciones.recolocar(en, es), es)
        # Sin paréntesis en el original
        self.assertEqual(acotaciones.recolocar("Is she gone?", "¿Se ha ido?"), "¿Se ha ido?")

    def test_aviso(self):
        self.assertIn("parentesis", acotaciones.perdidas("Fine. (Not really.) Let's go.", "Vale. No del todo. Vamos."))
        self.assertIn("parentesis", acotaciones.perdidas("(Maybe.)", "(Quizá.) (Seguro.)"))
        self.assertEqual(acotaciones.perdidas("(Maybe.)", "(Quizá.)"), [])
        self.assertIn("parentesis", evaluar_traduccion("Fine. (Not really.) Let's go.", "Vale. No del todo. Vamos."))


class TestAcotaciones(unittest.TestCase):
    def test_acotacion_inicial_perdida(self):
        self.assertEqual(acotaciones.recolocar("*pant* Oh, Bruno. You're here.", "Oh, Bruno. Estás aquí."),
                         "*jadea* Oh, Bruno. Estás aquí.")
        self.assertEqual(acotaciones.recolocar("*chuckle* Awesome.", "¡Genial!"), "*risita* ¡Genial!")
        # Asterisco suelto que dejó el modelo
        self.assertEqual(acotaciones.recolocar("*pant* He has so much stuff.", "*tiene tantas cosas."),
                         "*jadea* Tiene tantas cosas.")

    def test_acotacion_entera(self):
        self.assertEqual(acotaciones.recolocar("*click*", "clic"), "*clic*")
        self.assertEqual(acotaciones.recolocar("*snoooore*", "*¡Rrrrr!"), "*¡Rrrrr!*")
        self.assertEqual(acotaciones.recolocar("*Gasp!*", "¡*Jadeo!*"), "*¡Jadeo!*")
        self.assertEqual(acotaciones.recolocar(f"*gulp, gulp*{B}n(So good.)", f"(glupe, glupe){B}n(Qué rico.)"),
                         f"*glupe, glupe*{B}n(Qué rico.)")
        # Con el arreglo de modismos detrás, queda la acotación fija
        self.assertEqual(postprocesar_traduccion(f"(glupe, glupe){B}n(Qué rico.)", f"*gulp, gulp*{B}n(So good.)"),
                         f"*glup, glup*{B}n(Qué rico.)")

    def test_no_repite_ni_inventa(self):
        # Ya la dice sin asteriscos: no se repite, se cambia esa frase por la acotación
        self.assertEqual(acotaciones.recolocar("*silently* Be quiet.", "En silencio... Calla."), "*en silencio* Calla.")
        # ...y si va dentro de otra frase, no se toca
        self.assertEqual(acotaciones.recolocar("*silently* Go.", "Vete en silencio."), "Vete en silencio.")
        # Acotación sin traducción fija: no se inventa
        self.assertEqual(acotaciones.recolocar("*rustle* Help!", "¡Socorro!"), "¡Socorro!")
        self.assertIn("acotacion", acotaciones.perdidas("*rustle* Help!", "¡Socorro!"))

    def test_acotaciones_fijas_nuevas(self):
        casos = [
            ("*knock knock* Anyone home?", "¿Hay alguien en casa?", "*toc, toc* ¿Hay alguien en casa?"),
            ("*muffled* Help me!", "*¡Ahorro de voz!* ¡Ayúdame!", "*voz ahogada* ¡Ayúdame!"),
            ("*cough cough* Sorry.", "*tan-tan* Perdona.", "*cof, cof* Perdona."),
            ("*sniff sniff* It smells odd.", "*suspiro suspiro* Huele raro.", "*snif, snif* Huele raro."),
            ("*blushes* You think so?", "*ruborizarse* ¿Tú crees?", "*se sonroja* ¿Tú crees?"),
        ]
        for en, mal, bien in casos:
            with self.subTest(en=en):
                self.assertEqual(postprocesar_traduccion(mal, en), bien)
                self.assertEqual(acotaciones.perdidas(en, bien), [])
        # Bien puesta: nada que hacer
        self.assertEqual(acotaciones.recolocar("*sigh* Fine.", "*suspira* Vale."), "*suspira* Vale.")
        self.assertEqual(acotaciones.perdidas("*sigh* Fine.", "*suspira* Vale."), [])

    def test_extremos(self):
        """Acotaciones conocidas al principio y al final que el modelo quitó, juntó o dejó a medias."""
        casos = [
            ("*loud moan* Lovely!", "¡Precioso!", "*gime fuerte* ¡Precioso!"),
            ("So warm! *moan*", "¡Qué calentito!*gemido", "¡Qué calentito! *gime*"),
            ("Damn! *groan*", "¡Mierda!* *gemido*", "¡Mierda! *gruñe*"),
            ("I made it! *pant*", "¡Lo conseguí!*", "¡Lo conseguí! *jadea*"),
            ("*pant* *pant*", "*respiro*", "*jadea* *jadea*"),
            ("*slurp* *cough*", "*gárgara*", "*sorbe* *tose*"),
            ("*pant* *giggle* Again?", "*giggles* ¿Otra vez?", "*jadea* *risita* ¿Otra vez?"),
            ("*moan* W-Wait...", "*murmur* *E-espera...", "*gime* E-espera..."),
            ("*moan* Oh! *pant*", "*gimió* ¡Oh! *respiro", "*gime* ¡Oh! *jadea*"),
            ("*pant* So close... *pant*", "*jadea* Casi...", "*jadea* Casi... *jadea*"),
            ("*sigh* Fine.", "Suspiro. Vale.", "*suspira* Vale."),
            ("*giggle* Okay.", "< *risita* > Vale.", "*risita* Vale."),
            ("Fine. *giggle*", "Vale. < *risita* >", "Vale. *risita*"),
            ("*MOAN* YES!", "¡SÍ!", "*GIME* ¡SÍ!"),
            ("{i}*sigh* Fine.{/i}", "{i}Vale.{/i}", "{i}*suspira* Vale.{/i}"),
            (f"*sigh* {B}n(Guess I'll go home.)", f"*suspira*suspiro*{B}n(Supongo que me iré a casa.)",
             f"*suspira*{B}n(Supongo que me iré a casa.)"),
        ]
        for en, mal, bien in casos:
            with self.subTest(en=en):
                self.assertEqual(postprocesar_traduccion(mal, en), bien)
                self.assertNotIn("acotacion", evaluar_traduccion(en, bien))

    def test_extremos_no_inventa(self):
        # Una acotación sin traducción fija en el trozo: no se toca nada del final
        self.assertEqual(acotaciones.recolocar("Hey... *rustle*", "Oye..."), "Oye...")
        # A mitad de frase: no se sabe dónde va
        self.assertEqual(acotaciones.recolocar("Wait for *pant* me.", "Espérame."), "Espérame.")
        # El modelo metió otra cosa ("Protagonista:"): no se sabe qué parte es la frase
        self.assertEqual(acotaciones.recolocar("*pant* Go on.", "*Protagonista: *pant* Sigue."),
                         "*Protagonista: *pant* Sigue.")
        # La risa del inglés se queda ("Haha" -> "Jaja"): solo se añade la acotación
        self.assertEqual(acotaciones.recolocar("Haha, fine. *giggle*", "Jaja, vale."), "Jaja, vale. *risita*")
        # Bien puestas: nada que hacer
        self.assertEqual(acotaciones.recolocar("*pant* *pant* Wow.", "*jadea* *jadea* ¡Vaya!"),
                         "*jadea* *jadea* ¡Vaya!")
        # Asteriscos del modelo para resaltar una palabra (a mitad o en un extremo sin acotación): no se borra nada
        self.assertEqual(acotaciones.recolocar('*sigh* I\'m not "grumpy"...', "*suspiro* No estoy *gruñona*."),
                         "*suspiro* No estoy *gruñona*.")
        self.assertEqual(acotaciones.recolocar("*moan* M-More...", "*murmur* Más... *más*."), "*murmur* Más... *más*.")
        # Línea que es solo la acotación con más palabras: no se tiran (y el salto está movido: tampoco se envuelve)
        self.assertEqual(acotaciones.recolocar(f"*pant*{B}n(Much better!)", f"*jadea* gustaría{B}nverlo?"),
                         f"*jadea* gustaría{B}nverlo?")
        # ...pero la basura sí: "Protagonista:" delante
        self.assertEqual(acotaciones.recolocar(f"*pant*{B}n(So close...)", f"Protagonista: *jadea*{B}n(Casi...)"),
                         f"*jadea*{B}n(Casi...)")
        # Ángulos que también lleva el original: se respetan
        self.assertEqual(acotaciones.recolocar("< *giggle* > Okay.", "< *risita* > Vale."), "< *risita* > Vale.")

    def test_aviso(self):
        self.assertIn("acotacion", acotaciones.perdidas("Wait... *pant* Slow down.", "Espera... Más despacio."))
        self.assertIn("acotacion", acotaciones.perdidas("*sigh*", "*suspira"))
        self.assertIn("acotacion", evaluar_traduccion("Wait... *pant* Slow down.", "Espera... Más despacio."))


class TestSaltos(unittest.TestCase):
    def test_salto_antes_del_parentesis(self):
        segmentos = ["*pout*", "(Now I can't sleep...)"]
        self.assertEqual(reinsertar_saltos("*hace un puchero* (Ahora no puedo dormir...)", segmentos),
                         f"*hace un puchero*{B}n(Ahora no puedo dormir...)")

    def test_nunca_dentro_de_la_acotacion(self):
        segmentos = ["*sniff*", "Okay."]
        self.assertEqual(reinsertar_saltos("*sorbe la nariz* Vale.", segmentos), f"*sorbe la nariz*{B}nVale.")


class TestComeCorrerse(unittest.TestCase):
    def test_orgasmo(self):
        for en in ("Ahh, hold on! I'm going to come.", "Oh yes, I'm coming! Fuck me like that!", "You're making me come!",
                   "We'll make you come so hard.", "He came inside me.", "Please, come all over my chest.",
                   "Mmm, I'm gonna come...", "Damn, I came so hard just now..."):
            with self.subTest(en=en):
                self.assertTrue(ambiguas.come_de_correrse(en))
                self.assertIn("come", [d.palabra for d in ambiguas.decidir(en)])

    def test_venir(self):
        for en in ("Come here, Nora.", "I'm coming!", "Are you coming home tonight?", "Come, sit with us.",
                   "Make him come back tomorrow.", "Where did you come from?", "Come inside, the tea is ready.",
                   "I came here to ask about the room.", "Come in my office.", "Let me come with you."):
            with self.subTest(en=en):
                self.assertFalse(ambiguas.come_de_correrse(en))

    def test_comprobacion(self):
        mal = ambiguas.sentido_equivocado("I'm gonna come! Ahh!", "¡Voy a acabar! ¡Ahh!")
        self.assertIn("come", [d.palabra for d in mal])
        self.assertIn("come", [d.palabra for d in ambiguas.sentido_equivocado("You're making me come!",
                                                                              "¡Me estás haciendo venir!")])
        for bien in ("¡Me voy a correr! ¡Ahh!", "¡Voy a tener un orgasmo! ¡Ahh!"):
            self.assertEqual(ambiguas.sentido_equivocado("I'm gonna come! Ahh!", bien), [])
        # En el glosario de la frase va el sentido bueno
        self.assertIn(("come", "correrse"), ambiguas.terminos("You're making me come!"))

    def test_arreglo_en_codigo(self):
        # Tras los reintentos, forzar_sentido cambia "acabar"/"venirse" por "correrse" (af-10, af-11)
        casos = [
            ("Ahh, don't stop! I'm going to come!", "¡Ahh, no pares! ¡Voy a acabarme!",
             "¡Ahh, no pares! ¡Voy a correrme!"),
            ("You're making me come so hard!", "¡Me estás haciendo venirme tan duro!",
             "¡Me estás haciendo correrme tan fuerte!"),
            ("We'll make you come so hard.", "Te haré venir tan duro.", "Te haré correrte tan fuerte."),
            ("Ahh, I'm coming!", "¡Ahh, me estoy viniendo!", "¡Ahh, me estoy corriendo!"),
            ("Ahh, I'm coming!", "¡Ahh, estoy acabando!", "¡Ahh, me estoy corriendo!"),
            ("Mmm, I'm gonna cum!", "¡Mmm, voy a acabar!", "¡Mmm, me voy a correr!"),
            ("Ahh, I'm gonna come!", "¡Ahh, me voy a venir!", "¡Ahh, me voy a correr!"),
            ("He came inside me.", "Se vino dentro de mí.", "Se corrió dentro de mí."),
            ("Ahh, I just came!", "¡Ahh, acabé!", "¡Ahh, me corrí!"),
            ("Come for me, baby. Mmm.", "Vente para mí, nena.", "Córrete para mí, nena."),
            # "acabar" conjugado sin pronombre, con el lugar detrás (af-24)
            ("Oh god, he came inside me!", "¡Dios, acabó dentro de mí!", "¡Dios, se corrió dentro de mí!"),
            ("I want you to come inside me.", "Quiero que acabes dentro de mí.",
             "Quiero que te corras dentro de mí."),
            ("He came inside me.", "Acabó dentro de mí.", "Se corrió dentro de mí."),
        ]
        for en, es, esperado in casos:
            with self.subTest(es=es):
                self.assertEqual(ambiguas.forzar_sentido(en, es), esperado)
                self.assertEqual(ambiguas.sentido_equivocado(en, esperado), [])
        # Si "come" es venir, o ya dice "correrse", no se toca nada
        for en, es in (("Come here, Nora.", "Ven aquí, Nora."), ("I'm coming!", "¡Ya voy, me voy a venir!"),
                       ("Ahh, I'm going to come!", "¡Ahh, me voy a correr!")):
            with self.subTest(es=es):
                self.assertEqual(ambiguas.forzar_sentido(en, es), es)


class TestEveryLastDrop(unittest.TestCase):
    def test_partida_con_puntos(self):
        for mal in ("Lo quiero todo. Cada soltar de semen.", "Lo quiero todo. Cada. Última. Gota."):
            with self.subTest(mal=mal):
                self.assertEqual(postprocesar_traduccion(mal, "I want it all. Every. Last. Drop."),
                                 "Lo quiero todo. Hasta. La. Última. Gota.")
        # El calco se detecta también con los puntos (para reintentar)
        self.assertIn("calco", evaluar_traduccion("Every. Last. Drop.", "Cada. Soltar. Semen."))

    def test_seguida(self):
        self.assertEqual(postprocesar_traduccion("Quiero cada soltar de eso.", "I want every last drop of it."),
                         "Quiero hasta la última gota de eso.")
        # Bien traducida: no se toca
        self.assertEqual(postprocesar_traduccion("Hasta. La. Última. Gota.", "Every. Last. Drop."),
                         "Hasta. La. Última. Gota.")


class TestDamnGood(unittest.TestCase):
    def test_de_mierda_es_calco(self):
        from traductor import modismos
        self.assertIn("damn good", [m.clave for m in modismos.calcos("She's a damn good mechanic.",
                                                                     "Es una mecánica de mierda.")])

    def test_arreglo(self):
        from traductor import modismos
        self.assertEqual(modismos.arreglar("She's a damn good mechanic.", "Es una mecánica de mierda."),
                         "Es una mecánica de puta madre.")
        # Si el original ya dice algo malo, "de mierda" puede ser de ahí: no se toca
        es = "Es un buen mecánico, pero tiene un coche de mierda."
        self.assertEqual(modismos.arreglar("He's a damn good mechanic, but his car is shit.", es), es)

    def test_de_mierda_se_reintenta(self):
        # Hueco de mo-02: "mecánica de mierda" pasaba el banco; ahora es un calco que provoca reintento
        from traductor.texto import PROBLEMAS_LEVES_REINTENTO, evaluar_traduccion
        problemas = evaluar_traduccion("Your sister is a damn good mechanic.", "Tu hermana es una mecánica de mierda.")
        self.assertIn("calco", problemas)
        self.assertTrue(PROBLEMAS_LEVES_REINTENTO.intersection(problemas))
        # Bien dicho: no se avisa
        self.assertNotIn("calco", evaluar_traduccion("Your sister is a damn good mechanic.",
                                                     "Tu hermana es una mecánica de puta madre."))

    def test_banco_vigila_de_mierda(self):
        import json
        from pathlib import Path
        banco = json.loads((Path(__file__).parent / "datos" / "banco_traduccion.json").read_text(encoding="utf-8"))
        caso = next(c for c in banco["casos"] if c["id"] == "af-34")
        self.assertIn("damn good", caso["en"])
        self.assertIn("de mierda", caso["no_debe"])


class TestAcotacionesFijas(unittest.TestCase):
    def test_siempre_igual(self):
        for en, es, bien in (
                ("*ahem* May I come in?", "*suspiro* ¿Puedo pasar?", "*ejem* ¿Puedo pasar?"),
                ("*ahem* May I come in?", "¿Puedo pasar?", "*ejem* ¿Puedo pasar?"),
                ("*gasp* A spider!", "*jadeo* ¡Una araña!", "*ahoga un grito* ¡Una araña!"),
                ("Sure. *rolls eyes*", "Claro. *cruza los ojos*", "Claro. *pone los ojos en blanco*"),
                ("Sure. *rolls eyes*", "Claro.", "Claro. *pone los ojos en blanco*"),
                ("*phone rings* Just a moment.", "Un momento.", "*suena el teléfono* Un momento.")):
            with self.subTest(en=en, es=es):
                self.assertEqual(modismos.arreglar(en, acotaciones.recolocar(en, es)), bien)


    def test_dicha_como_frase_o_perdida_en_medio(self):
        for en, es, bien in (
                ("*phone rings* Just a moment.", "El teléfono suena. Un momento.", "*suena el teléfono* Un momento."),
                ("Stop... *gasp* who is there?", "Para... ¿quién anda ahí?",
                 "Para... *ahoga un grito* ¿quién anda ahí?")):
            with self.subTest(en=en):
                self.assertEqual(acotaciones.recolocar(en, es), bien)

    def test_partida_por_el_salto(self):
        for en, es, bien in (
                (f"*pout*{B}n(I was hoping for more.)", f"*hace un{B}npuchero* (Esperaba más.)",
                 f"*hace un puchero*{B}n(Esperaba más.)"),
                (f"*stare*{B}n(She knows.)", f"*mirando{B}nfijamente* (Lo sabe.)",
                 f"*mirando fijamente*{B}n(Lo sabe.)"),
                # la acotación ya está en el otro trozo: no se pone dos veces
                (f"Wow... *burp*{B}n(Tasty.)", f"¡Vaya!...{B}n*tusillo* (Rico.)", f"¡Vaya!...{B}n*tusillo* (Rico.)"),
                # paréntesis cortado por el salto: no se envuelve
                (f"*lightens up*{B}n(That is it!)", f"se anima (¡Eso{B}nes!)", f"se anima (¡Eso{B}nes!)")):
            with self.subTest(en=en):
                self.assertEqual(acotaciones.recolocar(en, es), bien)

    def test_ante_la_duda_no_se_toca(self):
        for en, es in (
                # la primera frase dice algo más que la acotación
                ("*phone rings* Just a moment.", "El teléfono suena mucho. Un momento."),
                # a mitad de frase, o sin traducción fija
                ("I will *gasp* tell you.", "Te lo contaré."),
                ("Stop... *zorp* who is there?", "Para... ¿quién anda ahí?")):
            with self.subTest(en=en, es=es):
                self.assertEqual(acotaciones.recolocar(en, es), es)


class TestAcotacionIntercalada(unittest.TestCase):
    def test_se_repone(self):
        for en, es, bien in (
                ("I *hic* love you guys!", "¡Os quiero a todos!", "¡Os quiero *hip* a todos!"),
                ("You can *hic* trust me.", "Puedes confiar en mí.", "Puedes confiar *hip* en mí."),
                ("Why did you... *cough* call me?", "¿Por qué... me has llamado?", "¿Por qué... *tose* me has llamado?"),
                ("Stop... *gasp* who is there?", "Para, ¿quién anda ahí?", "Para, *ahoga un grito* ¿quién anda ahí?"),
                ("Run! Now! *pant* They are here!", "¡Corre ya! ¡Están aquí!", "¡Corre ya! *jadea* ¡Están aquí!")):
            with self.subTest(en=en):
                self.assertEqual(acotaciones.recolocar(en, es), bien)

    def test_no_se_toca(self):
        for en, es in (
                ("I *really* love you.", "Te quiero mucho, de verdad."),        # énfasis, no un ruido
                ("I *yawn* need a bed.", "Bostezo, necesito una cama."),          # ya lo dice con palabras
                ("Wait. *pant* Go on.", "Espera y sigue"),                        # entre frases, y no hay dos frases
                ("I *hic* love *hic* you.", "Te quiero."),                        # dos
                ("I *hic* know.", "Lo sé.")):                                     # sin sitio
            with self.subTest(en=en):
                self.assertEqual(acotaciones.recolocar(en, es), es)


class TestParentesisEnExtremo(unittest.TestCase):
    def test_se_repone(self):
        for en, es, bien in (
                ("(Crap, crap, crap!) Hi there!", "¡Mierda! ¡Mierda! ¡Mierda! ¡Hola!",
                 "(¡Mierda! ¡Mierda! ¡Mierda!) ¡Hola!"),
                ("(He knows.) Good evening, Paula.", "Lo sabe. Buenas noches, Paula.",
                 "(Lo sabe.) Buenas noches, Paula."),
                ("Good evening. Come in. (I love that hat.)", "Buenas noches. Pasa. ¡Me encanta ese sombrero!",
                 "Buenas noches. Pasa. (¡Me encanta ese sombrero!)")):
            with self.subTest(en=en):
                self.assertEqual(acotaciones.recolocar(en, es), bien)

    def test_no_se_toca(self):
        for en, es in (
                ("(He knows.) Good evening, Paula.", "Lo sabe, buenas noches, Paula."),        # no cuadran las frases
                ("(Oh no, he saw me!) Oh, good morning!", "¡Joder! ¡Me vio!"),                  # falta el saludo
                ("(Optional) Choose a color.", "Elige un color. Opcional."),                    # una aclaración
                ("I left (finally) that town.", "Me fui por fin de ese pueblo.")):              # en medio
            with self.subTest(en=en):
                self.assertEqual(acotaciones.recolocar(en, es), es)


class TestNarracionEnPrimera(unittest.TestCase):
    def test_avisa(self):
        for en, es in (("He grabbed her hand and pulled her closer.", "Le cogí la mano y la acerqué a mí."),
                       ("He leaned on the wall with one arm.", "Me apoyé en la pared con un brazo."),
                       ("She hugged him back. Pressing against his chest.", "Yo le abracé también."),
                       # Verbo en 1.ª persona sin "me/mi/yo"
                       ("He grabbed her butt and smiled.", "Le cogí el culo y sonreí."),
                       ("He pushed her against the wall and kissed her.", "La empujé contra la pared y le besé."),
                       ("She clenched her fists and did what she had to.", "Apretó los puños e hice lo que debía."),
                       ("He kept working on her back.", "Seguí trabajando en su espalda."),
                       # Presente en 1.ª persona
                       ("He watched her sleep for a while.", "La observo dormir un rato."),
                       ("She opened the door and froze.", "Abro la puerta y se queda helada."),
                       ("He kissed her on the cheek.", "La beso en la mejilla."),
                       ("He is standing by the door.", "Estoy de pie junto a la puerta.")):
            with self.subTest(en=en):
                self.assertTrue(narracion_en_primera(en, es))
                self.assertIn("narracion_1p", evaluar_traduccion(en, es))

    def test_se_reintenta(self):
        from traductor.texto import PROBLEMAS_LEVES_REINTENTO
        self.assertIn("narracion_1p", PROBLEMAS_LEVES_REINTENTO)
        self.assertIn("parentesis", PROBLEMAS_LEVES_REINTENTO)
        # El reintento de acotaciones inventa palabras ("*pacota pacota*"): solo se avisa
        self.assertNotIn("acotacion", PROBLEMAS_LEVES_REINTENTO)

    def test_no_avisa(self):
        for en, es in (("He grabbed her hand and pulled her closer.", "Le cogió la mano y la acercó."),
                       ("He grabbed my hand and pulled me closer.", "Me cogió la mano y me acercó."),
                       ('She said "I love you" and left.', "Dijo «te quiero» y se fue."),
                       ("He proposed.", "Me propuso matrimonio."),            # corta: puede ser diálogo
                       ("You walk into the room. She smiles.", "Entras en la habitación. Me sonríe."),
                       ("Nora sat on the bed.", "Me senté en la cama."),      # sin "He/She": no se sabe
                       # Palabras en "-é/-í" que no son verbos, y nombres con mayúscula
                       ("He took her there and ordered a coffee.", "La llevó allí y pidió un café."),
                       ("She held the baby close.", "Sostuvo al bebé así, cerca."),
                       ("He waited for the others.", "Esperó a Noé y a los demás."),
                       # Nombres en "-o" y lo que un diálogo puede añadir bien
                       ("He gave her a kiss and a hug.", "Le dio un beso y un abrazo."),
                       ("She sat on the seat with a sigh.", "Se sentó en el asiento con un suspiro."),
                       ("He took her hand and left.", "La mano le cogió y pasó de largo."),
                       ("The house was far. She hated the way down.", "Odiaba el camino hacia abajo."),
                       ("She looks so tired today.", "La veo muy cansada hoy."),
                       ("She will surely come back.", "Estoy seguro de que volverá."),
                       # "Mio" sin tilde es un nombre, no "mío"
                       ("He waves at Mio from the porch.", "Saluda a Mio desde el porche."),
                       ("She walked home with Mio after class.", "Volvió a casa con Mio después de clase.")):
            with self.subTest(en=en):
                self.assertFalse(narracion_en_primera(en, es))


if __name__ == "__main__":
    unittest.main()
