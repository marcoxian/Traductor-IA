"""Líneas de estadísticas: "★Q Exp + 550  ★Oil + 660", "★Charm+81 ★Mood+13", "Power+20".

Los juegos montan estas líneas con trozos fijos (la etiqueta) y cifras que cambian cada vez. XUnity ve la línea
entera, así que cada combinación de cifras llega como una frase nueva. Si se manda entera al modelo, se inventa
cifras ("+ 550" -> "+ 630"), cambia la línea entera por otra cosa y traduce la misma etiqueta de diez formas
("Oil" -> Aceite, Grasa, Lubricante, Líquido...).

Aquí se parte la línea en etiquetas y cifras: solo las etiquetas se traducen (una a una, con su caché, así que
salen siempre igual) y las cifras, los signos y las estrellas se copian tal cual.

Solo se aplica si la línea es claramente de cifras: cada etiqueta (1 a 4 palabras, sin comas) va seguida de una
cifra, y hay al menos dos parejas o la pareja lleva signo (+, -, :, =, ×). "Day47", "Chapter 3" o "Top 10 reasons"
no cambian de camino. Si detrás de las cifras viene una frase ("★ Strength+4★ Speed+9 While resting, recover..."),
la frase se traduce aparte, entera.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

# Palabra de una etiqueta: letras (con guion o apóstrofo dentro) y, como mucho, un punto final ("Lv.", "Exp.").
_PALABRA = r"[^\W\d_](?:[^\W\d_]|['’\-](?=[^\W\d_]))*\.?"
_ETIQUETA = re.compile(rf"{_PALABRA}(?: {_PALABRA})*")
_CIFRA = re.compile(r"\d[\d.,]*%?")
# Lo que puede ir entre etiqueta y cifra, o entre parejas: espacios, signos, estrellas, viñetas, paréntesis...
_HUECO_VALIDO = re.compile(r"[\s★☆✦✧●•◆◇■□▶►▷◀◁♦♥♡♪*\-+:=×/|()\[\],;]*")
_SIGNO = re.compile(r"[-+:=×]")
MAX_PALABRAS_ETIQUETA = 4
# Una letra mayúscula suelta al principio de la etiqueta es un código ("Q Exp", "R Exp"): se copia tal cual.
_CODIGO_DELANTE = re.compile(r"^([A-Z]) (?=\S)")


@dataclass
class _Trozo:
    tipo: str      # "etiqueta", "cifra" o "hueco"
    texto: str


def _trocear(texto: str) -> list[_Trozo] | None:
    """Etiquetas, cifras y huecos en orden; None si sobra algo que no es ninguna de las tres."""
    trozos: list[_Trozo] = []
    pos = 0
    patron = re.compile(rf"(?P<etiqueta>{_ETIQUETA.pattern})|(?P<cifra>{_CIFRA.pattern})")
    for m in patron.finditer(texto):
        if m.start() > pos:
            trozos.append(_Trozo("hueco", texto[pos:m.start()]))
        trozos.append(_Trozo(m.lastgroup or "", m.group(0)))
        pos = m.end()
    if pos < len(texto):
        trozos.append(_Trozo("hueco", texto[pos:]))
    if any(t.tipo == "hueco" and not _HUECO_VALIDO.fullmatch(t.texto) for t in trozos):
        return None
    return trozos


def _es_lista(trozos: list[_Trozo], min_parejas: int = 1) -> bool:
    """Cada etiqueta va seguida de una cifra (solo con espacios o signos en medio), y cada cifra va detrás de una
    etiqueta. Con una sola pareja, entre etiqueta y cifra tiene que haber un signo ("Power+20")."""
    utiles = [i for i, t in enumerate(trozos) if t.tipo != "hueco"]
    if not utiles or len(utiles) % 2:
        return False
    parejas = 0
    con_signo = False
    for a, b in zip(utiles[0::2], utiles[1::2]):
        et, ci = trozos[a], trozos[b]
        if et.tipo != "etiqueta" or ci.tipo != "cifra":
            return False
        palabras = et.texto.split()
        if len(palabras) > MAX_PALABRAS_ETIQUETA:
            return False
        medio = "".join(t.texto for t in trozos[a + 1:b])
        if medio.strip(" +-:=×") or "\n" in medio:
            return False  # entre la etiqueta y su cifra solo pueden ir espacios y signos
        # "Lv.3", "No.5": abreviatura pegada a la cifra, tan clara como un signo
        con_signo = con_signo or bool(_SIGNO.search(medio)) or (not medio and et.texto.endswith("."))
        parejas += 1
    if parejas < min_parejas:
        return False
    return parejas >= 2 or con_signo


def partir(texto: str) -> tuple[list[_Trozo], str, str] | None:
    """(trozos de la lista de cifras, separador, frase que va detrás) o None si no es una línea de cifras.

    La frase de detrás está vacía si toda la línea es de cifras."""
    if not texto or not any(c.isdigit() for c in texto) or "\n" in texto.strip():
        return None
    trozos = _trocear(texto)
    if trozos is not None and _es_lista(trozos):
        return trozos, "", ""
    # Lista de cifras + frase normal detrás ("★ Strength+4★ Speed+9 While resting, recover 2% more...")
    for m in reversed(list(re.finditer(rf"({_CIFRA.pattern})(\s+)(?=[A-Z])", texto))):
        delante, sep, detras = texto[:m.end(1)], m.group(2), texto[m.end():]
        trozos = _trocear(delante)
        if trozos is not None and _es_lista(trozos, min_parejas=2) and len(detras.split()) >= 3:
            return trozos, sep, detras
    return None


def es_linea_de_cifras(texto: str) -> bool:
    return partir(texto) is not None


def _ajustar_etiqueta(original: str, traducida: str) -> str | None:
    """Limpia la traducción de una etiqueta suelta; None si no sirve (vacía, con cifras o con saltos)."""
    t = (traducida or "").strip().strip("\"'«»“”")
    if not t or "\n" in t or any(c.isdigit() for c in t):
        return None
    while t and t[-1] in ".:;,!" and not original.endswith(t[-1]):  # "Tienes:" + ":5" daría "Tienes::5"
        t = t[:-1].rstrip()
    # "Initial Q Charm Lv." va pegada a la cifra: si la traducción cambia el orden ("Nv. inicial de encanto Q"),
    # la cifra quedaría pegada a otra palabra ("...encanto Q3")
    if original.endswith(".") and not t.endswith("."):
        return None
    if original[:1].isupper() and t[:1].islower():
        t = t[:1].upper() + t[1:]
    return t or None


def traducir_por_piezas(texto: str, traducir: Callable[[str], str | None]) -> str | None:
    """Traduce una línea de cifras pidiendo a ``traducir`` solo las etiquetas (y la frase de detrás, si la hay).

    Devuelve None si no es una línea de cifras o si alguna pieza no se pudo traducir (entonces quien llama sigue
    por el camino de siempre)."""
    partes = partir(texto)
    if partes is None:
        return None
    trozos, sep, detras = partes
    hechas: dict[str, str] = {}
    salida: list[str] = []
    for t in trozos:
        if t.tipo != "etiqueta":
            salida.append(t.texto)
            continue
        codigo = ""
        etiqueta = t.texto
        m = _CODIGO_DELANTE.match(etiqueta)
        if m:
            codigo, etiqueta = m.group(0), etiqueta[m.end():]
        if etiqueta not in hechas:
            traducida = _ajustar_etiqueta(etiqueta, traducir(etiqueta) or "")
            if traducida is None:
                return None
            hechas[etiqueta] = traducida
        salida.append(codigo + hechas[etiqueta])
    resultado = "".join(salida)
    if detras:
        frase = traducir(detras)
        if not frase or not frase.strip():
            return None
        resultado += sep + frase.strip()
    return resultado
