"""Fallos de gramática del español que se ven sin entender la frase (funciones puras).

- ``arreglar_determinantes``: determinante masculino delante de un sustantivo que siempre es femenino
  ("muchos actualizaciones", "un Navidad", "al recepción") -> femenino. Solo con las terminaciones que no
  fallan (-ción, -sión, -dad, -tad, -tud, -umbre): se corrige sin preguntar.
- ``arreglar_tratamiento_vocativo``: "Mr. Smith, ..." traducido "El Sr. Smith, ..." (al llamar a alguien, en
  español no lleva artículo: "Sr. Smith, ..."). Solo si el original empieza así.
- ``imperativo_negativo_mal``: "Don't pretend" traducido "No finge" (indicativo) o "No finja" (usted). Con
  "tú" el verbo acaba en -s ("No finjas") y con "vosotros" en -éis/-áis/-ís. Solo se detecta: el arreglo
  necesita conjugar, así que se reintenta con una nota.
- ``tartamudeo_como_yo``: "I-It threw her" es un tartamudeo de "It", no "yo"; el modelo pone "Yo... La
  lanzó". Solo se detecta.
- ``arreglar_tartamudeo``: "H-hi" traducido "H-ola", "W-What?" traducido "¿C-qué?" -> "H-hola", "¿Q-qué?": lo que
  se repite es el principio de la palabra española. Se corrige con una lista cerrada de palabras.
- ``tiempo_verbal_imposible``: "as you fuck me" traducido "mientras me follaré" o "mientras te follar", y
  "Quiero que me follarás". Tras "mientras" y "quiero que" no va futuro. Solo se detecta.

No dependen del resto del paquete (las usa ``texto.evaluar_traduccion`` y se pueden probar solas).
"""
from __future__ import annotations

import re

__all__ = ["arreglar_determinantes", "arreglar_tartamudeo", "arreglar_tratamiento_vocativo", "imperativo_negativo_mal", "poner_saludo_tartamudo",
           "sin_saludo_tartamudo", "tartamudeo_como_yo",
           "tiempo_verbal_imposible"]

_I = re.IGNORECASE
_L = r"[^\W\d_]"

# --------------------------------------------------------------------------- Determinante + sustantivo
# Terminaciones de sustantivos que son SIEMPRE femeninos (las palabras cortas "dad", "tad" son inglés).
_FEM_SING = r"(?:" + _L + r"{2,}(?:ción|sión|dad|tad|tud)|" + _L + r"+umbre)"
_FEM_PLUR = r"(?:" + _L + r"{2,}(?:ciones|siones|dades|tades|tudes)|" + _L + r"+umbres)"

_A_FEMENINO = {
    # singular
    "el": "la", "un": "una", "este": "esta", "ese": "esa", "aquel": "aquella", "ningún": "ninguna",
    "algún": "alguna", "otro": "otra", "mucho": "mucha", "poco": "poca", "nuestro": "nuestra",
    "vuestro": "vuestra", "demasiado": "demasiada", "primer": "primera",
    "tercer": "tercera", "buen": "buena", "del": "de la", "al": "a la", "todo el": "toda la",
    "cualquier otro": "cualquier otra", "tanto": "tanta", "cuánto": "cuánta",
    "el primer": "la primera", "el tercer": "la tercera", "un primer": "una primera", "un buen": "una buena",
    "un gran": "una gran", "el gran": "la gran", "este gran": "esta gran", "su primer": "su primera",
    "mi primer": "mi primera", "tu primer": "tu primera", "nuestro primer": "nuestra primera",
    "el otro": "la otra", "el mismo": "la misma", "el último": "la última", "el nuevo": "la nueva",
    "un nuevo": "una nueva", "el propio": "la propia", "su propio": "su propia",
    "los otros": "las otras", "los mismos": "las mismas", "los últimos": "las últimas", "los nuevos": "las nuevas",
    "unos nuevos": "unas nuevas", "sus propios": "sus propias",
    # plural
    "los": "las", "unos": "unas", "muchos": "muchas", "pocos": "pocas", "estos": "estas", "esos": "esas",
    "aquellos": "aquellas", "todos los": "todas las", "varios": "varias", "algunos": "algunas",
    "otros": "otras", "nuestros": "nuestras", "vuestros": "vuestras", "tantos": "tantas",
    "demasiados": "demasiadas", "cuántos": "cuántas",
}
_DET_SING = "|".join(sorted((d for d in _A_FEMENINO if d not in ("los", "todos los") and not d.endswith("os")),
                            key=len, reverse=True))
_DET_PLUR = "|".join(sorted((d for d in _A_FEMENINO if d.endswith("os")), key=len, reverse=True))
_ESPACIOS = r"\s+"
_RE_DET_SING = re.compile(rf"(?<!{_L})({_DET_SING.replace(' ', _ESPACIOS)})(\s+)({_FEM_SING})(?!{_L})", _I)
_RE_DET_PLUR = re.compile(rf"(?<!{_L})({_DET_PLUR.replace(' ', _ESPACIOS)})(\s+)({_FEM_PLUR})(?!{_L})", _I)


def _igual_mayusculas(modelo: str, nueva: str) -> str:
    if modelo.isupper() and len(modelo) > 1:
        return nueva.upper()
    if modelo[:1].isupper():
        return nueva[:1].upper() + nueva[1:]
    return nueva


def _a_femenino(m: re.Match) -> str:
    det = m.group(1)
    nueva = _A_FEMENINO.get(re.sub(r"\s+", " ", det.lower()))
    if nueva is None:
        return m.group(0)
    return f"{_igual_mayusculas(det, nueva)}{m.group(2)}{m.group(3)}"


def arreglar_determinantes(traduccion: str) -> str:
    """"muchos actualizaciones" -> "muchas actualizaciones", "un Navidad" -> "una Navidad",
    "al recepción" -> "a la recepción". Solo determinantes pegados al sustantivo."""
    if not traduccion:
        return traduccion
    res = _RE_DET_PLUR.sub(_a_femenino, traduccion)
    return _RE_DET_SING.sub(_a_femenino, res)


# --------------------------------------------------------------------------- Imperativo negativo
# "Don't + verbo" al empezar una frase (no "Don't you...?", que es pregunta). Algunos verbos suelen ser
# "I don't know" sin el "I" ("Don't know any Bruno, mate"): no se miran.
_EN_NO_IMPERATIVO = re.compile(
    r"(?:^|[.!?…]\s+|[\"“(¡¿*]\s*|,\s+(?:just|and|but|so|please)\s+)(?:just\s+|please\s+)?(?:don['’]t|do\s+not)\s+"
    r"(?!(?:you|we|they|I|he|she|it|know|think|care|mind|remember|need|want|have|like|see|get\s+it|"
    r"wanna|feel|believe|recall|understand|blame\s+me)\b)[a-z]+", _I)
_CLITICOS = r"(?:(?:me|te|se|lo|la|le|los|las|les|nos|os)\s+)*"
# "No" al empezar una frase de la traducción, con sus pronombres, y el verbo
_ES_NO_VERBO = re.compile(rf"(?:^|[.!?…:;]\s*|[\"“«(¡¿*]\s*)No\s+{_CLITICOS}({_L}+)", _I)
# Verbos con los que la traducción dice otra cosa válida ("No pasa nada" por "Don't worry about it")
_NO_VERBO_ES = {"hay", "pasa", "importa", "es", "está", "era", "más", "tan", "tanto", "mucho", "todo", "todos",
                "ahora", "aquí", "así", "nunca", "solo", "sólo", "otra", "otro", "vale", "sirve", "hace", "puede",
                "a", "al", "de", "del", "en", "con", "por", "para", "sin", "el", "la",
                "un", "una", "mal", "problema", "gracias", "pienso", "creo", "sé"}
# "Mr. X", "sir", "ma'am": el usted puede estar bien ("No intente engañarme, señor")
_FORMAL_EN = re.compile(r"\b(?:sir|sirs|ma['’]?am|madam|mr|mrs|ms|mister|your\s+(?:majesty|highness|honou?r|grace|"
                        r"excellency)|ladies|gentlemen|officer|customers?|guests?|clients?|passengers?)\b", _I)


def imperativo_negativo_mal(original: str, traduccion: str) -> str | None:
    """Verbo mal puesto en una prohibición ("Don't pretend" -> "No finge"/"No finja"/"No finjan"), o None.

    Con "tú" el verbo de un "No ..." acaba en -s ("No finjas", "No te preocupes"); con "vosotros", en -éis,
    -áis o -ís, que también acaban en -s. Se mira solo el primer "No" de la traducción. Si el inglés trata
    de usted ("sir", "Mr. Smith") no se avisa."""
    if not original or not traduccion or not _EN_NO_IMPERATIVO.search(original) or _FORMAL_EN.search(original):
        return None
    m = _ES_NO_VERBO.search(traduccion)
    if m is None:
        return None
    verbo = m.group(1)
    v = verbo.lower()
    # -s: tú o vosotros; -ar/-er/-ir: infinitivo de una opción de menú ("No mirar")
    if v in _NO_VERBO_ES or v.endswith(("s", "ar", "er", "ir")) or len(v) < 3:
        return None
    return verbo


# --------------------------------------------------------------------------- Tartamudeo "I-It"
# "I-It", "I-If", "I-Is": se repite la primera letra de una palabra que empieza por "I". No vale "I-I'm"
# (ahí sí es "yo").
_EN_TARTAMUDEO_I = re.compile(r"(?<![\w'’-])I-(?!I(?:['’]|\b))(I[a-z]+)\b")
_EN_YO = re.compile(r"(?<![\w-])I(?:['’](?:m|ll|ve|d)\b|\b)(?!-)")
_ES_YO = re.compile(r"(?<!\w)[Yy]o(?!\w)")


def tartamudeo_como_yo(original: str, traduccion: str) -> str | None:
    """"I-It threw her" traducido con "Yo..." (el tartamudeo de "It" leído como "I"). Devuelve la palabra
    tartamudeada ("It") o None. Si el inglés tiene además un "I" de verdad, no se avisa."""
    if not original or not traduccion:
        return None
    m = _EN_TARTAMUDEO_I.search(original)
    if m is None or not _ES_YO.search(traduccion):
        return None
    sin_tartamudeo = _EN_TARTAMUDEO_I.sub(r"\1", original)
    if _EN_YO.search(sin_tartamudeo):
        return None
    return m.group(1)


# "H-hi" -> "H-ola" (partió "Hola") o "W-what" -> "C-qué" (otra letra). Solo con palabras muy corrientes.
_EN_TARTAMUDEO = re.compile(rf"(?<![\w'’-])({_L})-(?:\1-)*\1", _I)
_ES_TARTAMUDEO = re.compile(rf"(?<![\w'’-])(?P<rep>(?P<x>{_L})-(?:(?P=x)-)*)(?P<resto>{_L}+)(?![\w'’-])", _I)
_PALABRAS_TARTAMUDEO = frozenset("""hola adiós sí no yo tú tu él el ella esto esta este está están estoy estás eso esa ese es
eres soy era qué que quién cómo como cuándo dónde pero porque para por gracias perdón perdona siento lo la los las un una
mi me te se de del con sin ya ahora aquí ahí así algo nada todo nunca también solo sólo muy más antes bueno buenas vale
claro espera para pare vamos oye mira deja déjame joder mierda dios mamá papá señor señora puedo puedes tengo tienes
quiero sé creo voy vas hay ha has he cuidado detente ayuda socorro basta""".split())


_EN_TU_SUJETO = re.compile(r"\by-you(?![\w])", _I)


# "H-hello!" el modelo lo traduce "¡E-espera!": el saludo se traduce sin tartamudeo y se le vuelve a poner
_SALUDO_TARTAMUDO = re.compile(r"(?<![\w'’-])h-(?:h-)*(?=(?:hello|hi)(?![\w'’-]))", _I)
_HOLA = re.compile(r"(?<![\w-])hola(?![\w-])", _I)


def sin_saludo_tartamudo(original: str) -> str | None:
    """"H-hello there!" -> "Hello there!" (con la mayúscula). None si no hay un solo saludo tartamudeado."""
    halladas = list(_SALUDO_TARTAMUDO.finditer(original))
    if len(halladas) != 1:
        return None
    i, j = halladas[0].span()
    letra = original[j].upper() if original[i].isupper() else original[j]
    return original[:i] + letra + original[j + 1:]


def poner_saludo_tartamudo(traduccion: str) -> str | None:
    """"¡Hola!" -> "¡H-hola!". None si la traducción no dice "hola"."""
    m = _HOLA.search(traduccion)
    if m is None:
        return None
    hola = m.group(0)
    con = f"{hola[0]}-{hola if hola.isupper() else hola.lower()}"
    return traduccion[:m.start()] + con + traduccion[m.end():]


def _inicial(palabra: str) -> str:
    return palabra[0].lower().translate(str.maketrans("áéíóú", "aeiou"))


def arreglar_tartamudeo(original: str, traduccion: str) -> str:
    """"¡H-ola!" -> "¡H-hola!", "¿C-qué?" -> "¿Q-qué?", "V-me voy" -> "M-me voy". Solo si el inglés tartamudea y la
    palabra (o la palabra partida) está en la lista; si valen las dos lecturas ("D-el"), no se toca."""
    if not original or not traduccion or "-" not in traduccion or not _EN_TARTAMUDEO.search(original):
        return traduccion

    def _cambio(m: re.Match) -> str:
        x, resto = m.group("x"), m.group("resto")
        if _inicial(x) == _inicial(resto) or m.group(0).lower() in original.lower():
            return m.group(0)
        partida = (x + resto).lower() in _PALABRAS_TARTAMUDEO
        otra_letra = len(resto) > 1 and resto.lower() in _PALABRAS_TARTAMUDEO
        if partida == otra_letra:
            return m.group(0)
        if partida and (x + resto).lower() == "tu" and _EN_TU_SUJETO.search(original):  # "Y-You'll" -> "T-tú"
            return m.group("rep") + x.lower() + ("Ú" if resto.isupper() else "ú")
        if partida:
            return m.group("rep") + (x if resto.isupper() else x.lower()) + resto
        inicial = _inicial(resto)
        return m.group("rep").replace(x, inicial.upper() if x.isupper() else inicial) + resto

    return _ES_TARTAMUDEO.sub(_cambio, traduccion)


# --------------------------------------------------------------------------- Verbo imposible tras "mientras"
# "as you fuck me" -> "mientras me follaré" / "mientras te follar"; "I want you to fuck me" -> "Quiero que me
# follarás". Detrás de "mientras" y de "quiero que" nunca va futuro, y detrás de "mientras" + pronombre no va
# infinitivo. No se miran "la/lo/le" (pueden ser artículos: "mientras la mujer...").
_PRONOMBRES = r"(?:(?:me|te|se|nos|os|lo|la|le|los|las|les)\s+)*"
_FUTURO = r"[a-záéíóúñ]+(?:ar|er|ir)(?:é|ás|á|emos|éis|án)"
_RE_MIENTRAS_FUTURO = re.compile(rf"\bmientras\s+{_PRONOMBRES}{_FUTURO}(?!{_L})", _I)
_RE_MIENTRAS_INFINITIVO = re.compile(rf"\bmientras\s+(?:me|te|se|nos|os)\s+[a-záéíóúñ]{{2,}}(?:ar|er|ir)(?!{_L})", _I)
_RE_QUIERO_QUE_FUTURO = re.compile(rf"\bquier(?:o|es|e|en)\s+que\s+{_PRONOMBRES}{_FUTURO}(?!{_L})", _I)


def tiempo_verbal_imposible(traduccion: str) -> str | None:
    """"mientras me follaré", "mientras te follar", "quiero que me follarás": devuelve el trozo o None.
    Solo se detecta (hay que conjugar de nuevo: "mientras me follas", "quiero que me folles")."""
    if not traduccion:
        return None
    for patron in (_RE_MIENTRAS_FUTURO, _RE_MIENTRAS_INFINITIVO, _RE_QUIERO_QUE_FUTURO):
        m = patron.search(traduccion)
        if m:
            return m.group(0)
    return None


# --------------------------------------------------------------------------- "Mr. Smith," al llamar a alguien
_TITULO_EN = r"(?:Mr|Mrs|Ms|Miss|Dr|Mister|Doctor|Professor|Prof)"
_ORIG_VOCATIVO = re.compile(r"^[\W_]*" + _TITULO_EN + r"\.?\s+[A-Z]\w*\s*[,!]")
_ART_TITULO_ES = re.compile(
    r"(?:(?<=^)|(?<=[¡¿\"“«'‘*}\]>\s]))(?:El|La)\s+((?:Sr|Sra|Srta|Dr|Dra)\.|Profesora?|Doctora?|Se[ñn]ora?|Se[ñn]orita)"
    r"(\s+[A-ZÁÉÍÓÚÑ]\w*\s*[,!])")


def arreglar_tratamiento_vocativo(original: str, traduccion: str) -> str:
    """"Mr. Lopez, we have a problem" -> "El Sr. Lopez, tenemos…": quita el "El/La" del primer tratamiento.

    Solo si el original EMPIEZA con tratamiento + apellido + coma (o !), que es llamar a alguien. Si no aplica,
    devuelve la traducción igual.
    """
    if not original or not traduccion or not _ORIG_VOCATIVO.search(original.lstrip()):
        return traduccion
    m = _ART_TITULO_ES.search(traduccion)
    if not m:
        return traduccion
    titulo = m.group(1)
    titulo = titulo[0].upper() + titulo[1:]
    return traduccion[:m.start()] + titulo + m.group(2) + traduccion[m.end():]
