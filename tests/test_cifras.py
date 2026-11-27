"""Líneas de estadísticas traducidas por piezas (traductor.cifras): las cifras se copian, las etiquetas se
traducen una a una y siempre igual.

Ningún test llama a Ollama (``_generar`` está simulado). Etiquetas y frases inventadas."""
from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ollama_proxy import DiccionarioJuego
from traductor import cifras, xunity
from traductor.config import Perfil
from traductor.ollama import OllamaTranslator

ETIQUETAS = {
    "Exp": "Exp",
    "Oil": "Aceite",
    "Charm": "Encanto",
    "Mood": "Ánimo",
    "Strength": "Fuerza",
    "Speed": "Velocidad",
    "Fish Energy": "Energía de pescado",
    "Bond": "Vínculo",
    "Lv.": "Nv.",
    "While resting, recover 2% more energy after each turn.":
        "Al descansar, recuperas un 2 % más de energía en cada turno.",
}


def _entrada(prompt: str) -> str:
    m = re.search(r"### Input:\n(.*?)\n\n### Response:", prompt, re.DOTALL)
    return m.group(1).strip() if m else ""


def _modelo_falso(prompt: str, *args, **kwargs) -> str:
    entrada = _entrada(prompt)
    # Si le llega la línea entera, el modelo "se inventa" las cifras, como hacía
    return ETIQUETAS.get(entrada, "★Relieve + 999")


class TestPartir(unittest.TestCase):
    def test_reconoce_listas_de_cifras(self):
        for texto in ("★Q Exp + 550  ★Oil + 660", " ★R Exp + 600  ★Oil + 100 ", "★Charm+81 ★Mood+13",
                      "★ Strength+12★ Speed+8★ Fish Energy+5000", "Bond + 59040", "Strength+20",
                      "Initial Q Charm Lv.3"):
            self.assertTrue(cifras.es_linea_de_cifras(texto), texto)

    def test_no_toca_frases_normales(self):
        for texto in ("Day47", "Chapter 3", "Top 10 reasons to stay", "I have 3 apples and 2 pears.",
                      "Wait 5 minutes", "HP 100/100", "Cost: 50 gold", "Power Up / Speed Up",
                      "Strength+20\n\nSpeed+20", "{b}Strength{/b}+20", "Lv3", "A orgasm 10x",
                      "We need 20 more, then 30 more after that, okay?"):
            self.assertFalse(cifras.es_linea_de_cifras(texto), texto)

    def test_lista_con_frase_detras(self):
        partes = cifras.partir("★ Strength+4★ Speed+9 While resting, recover 2% more energy after each turn.")
        self.assertIsNotNone(partes)
        _, sep, detras = partes
        self.assertEqual(sep, " ")
        self.assertEqual(detras, "While resting, recover 2% more energy after each turn.")


class TestTraducirPorPiezas(unittest.TestCase):
    def test_copia_cifras_y_traduce_etiquetas(self):
        pedidas = []

        def traducir(t):
            pedidas.append(t)
            return ETIQUETAS.get(t)

        self.assertEqual(cifras.traducir_por_piezas("★Q Exp + 550  ★S Exp + 690  ★Oil + 1155", traducir),
                         "★Q Exp + 550  ★S Exp + 690  ★Aceite + 1155")
        self.assertEqual(pedidas, ["Exp", "Oil"])  # el código "Q"/"S" no se manda; "Exp" una sola vez

    def test_frase_detras_aparte(self):
        self.assertEqual(
            cifras.traducir_por_piezas("★ Strength+4★ Speed+9 While resting, recover 2% more energy after each "
                                       "turn.", ETIQUETAS.get),
            "★ Fuerza+4★ Velocidad+9 Al descansar, recuperas un 2 % más de energía en cada turno.")

    def test_limpia_la_etiqueta(self):
        self.assertEqual(cifras.traducir_por_piezas("Bond + 20", lambda t: "vínculo."), "Vínculo + 20")
        self.assertEqual(cifras.traducir_por_piezas("Initial Q Charm Lv.3",
                                                    lambda t: "Encanto Q inicial Nv."), "Encanto Q inicial Nv.3")

    def test_abreviatura_pegada_a_la_cifra_tiene_que_quedar_al_final(self):
        self.assertIsNone(cifras.traducir_por_piezas("Initial Q Charm Lv.3", lambda t: "Nv. inicial de encanto Q"))

    def test_si_falta_una_pieza_no_inventa(self):
        self.assertIsNone(cifras.traducir_por_piezas("★Charm+81 ★Mood+13", {"Charm": "Encanto"}.get))
        self.assertIsNone(cifras.traducir_por_piezas("★Charm+81", lambda t: "Encanto 3"))  # cifra dentro


class TestEnElTraductor(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def _traductor(self, **kw) -> OllamaTranslator:
        t = OllamaTranslator(model_name="modelo_prueba", perfil=Perfil(), ruta_cache=self.tmp / "cache.json", **kw)
        self.addCleanup(t.cerrar)
        t._generar = mock.MagicMock(side_effect=_modelo_falso)
        return t

    def test_cifras_intactas_y_etiquetas_iguales(self):
        for tam_lote in (1, 20):
            t = self._traductor(tam_lote=tam_lote)
            textos = ["★Q Exp + 550  ★Oil + 660", "★R Exp + 420  ★Oil + 126", "★Charm+81 ★Mood+13"]
            self.assertEqual(t.traducir_textos(textos),
                             ["★Q Exp + 550  ★Aceite + 660", "★R Exp + 420  ★Aceite + 126",
                              "★Encanto+81 ★Ánimo+13"])
            # cada etiqueta se pide una vez: la segunda línea sale de la caché de las etiquetas
            self.assertEqual(sorted(_entrada(c.args[0]) for c in t._generar.call_args_list),
                             ["Charm", "Exp", "Mood", "Oil"])

    def test_bloque_de_varias_lineas(self):
        # cada línea del bloque va por piezas
        t = self._traductor()
        self.assertEqual(t.translate("Strength+20\n\nSpeed+20\n\nBond + 5"),
                         "Fuerza+20\n\nVelocidad+20\n\nVínculo + 5")


class TestEnElProxy(unittest.TestCase):
    def test_piezas_del_archivo_de_xunity(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "_AutoGeneratedTranslations.txt"
            xunity.escribir_traducciones(ruta, {"Exp": "Exp", "Oil": "Aceite"})
            dicc = DiccionarioJuego(ruta)
            self.assertEqual(dicc.buscar_con_via("★Q Exp + 777  ★Oil + 12"), ("★Q Exp + 777  ★Aceite + 12", "piezas"))
            self.assertEqual(dicc.buscar_con_via("★Charm+81 ★Mood+13"), (None, "plantilla"))  # faltan piezas


if __name__ == "__main__":
    unittest.main()
