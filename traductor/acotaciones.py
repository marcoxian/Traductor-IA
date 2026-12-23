"""Pensamientos entre paréntesis y acotaciones entre asteriscos.

En las novelas visuales "(Is he checking me out?)" es un pensamiento y "*pant*" una acotación. El modelo los
pierde o los descoloca a menudo (en un juego real de 21 000 frases: 330 paréntesis perdidos, 128 mal puestos y
280 acotaciones perdidas):

- "(Is he hitting on me?)" -> "¿Está ligando conmigo?": el paréntesis se convierte en "¿…?".
- "(Fail at life?)" -> "¿(Fallo en la vida?)"; "(Don't answer.)" -> "(No respondas).".
- "*pant* Oh, Bruno." -> "Oh, Bruno."; "*gulp, gulp*" -> "(glupe, glupe)"; "*click*" -> "clic".

``recolocar`` arregla en código lo que se puede saber con seguridad, trozo a trozo (los trozos son lo que va
entre saltos ``\\n``, y solo si el original y la traducción tienen los mismos): un trozo que en el original va
entero entre paréntesis o asteriscos se vuelve a envolver, con los signos dentro; y una acotación conocida al
principio ("*pant*") se vuelve a poner si se perdió. ``perdidas`` dice lo que sigue mal después, para reintentar.
"""
from __future__ import annotations

import logging
import re
import unicodedata

from . import modismos

log = logging.getLogger(__name__)

_SALTO = re.compile(r"(\\n|\r?\n)")
_BORDE_INICIO = re.compile(r"^(?:\s|\{[^{}]*\})*")
_BORDE_FIN = re.compile(r"(?:\s|\{[^{}]*\})*$")
_ACOTACION_INICIAL = re.compile(r"^\*([^*\n]{1,30})\*\s*(?=\S)")
_ASTERISCOS = re.compile(r"\*[^*\n]+\*")
_ACOT_PARTIDA = re.compile(r"^(\*(?:(?!\\n)[^*\n])+?)\s*(\\n|\r?\n)\s*((?:(?!\\n)[^*\n])+\*)\s+(?=\S)")


def _trozos(texto: str) -> tuple[list[str], list[str]]:
    piezas = _SALTO.split(texto)
    return piezas[0::2], piezas[1::2]


def _unir(trozos: list[str], saltos: list[str]) -> str:
    salida = [trozos[0]]
    for salto, trozo in zip(saltos, trozos[1:]):
        salida += [salto, trozo]
    return "".join(salida)


def _bordes(trozo: str) -> tuple[str, str, str]:
    """('{i}', 'texto', '{/i} '): etiquetas de Ren'Py y espacios de los extremos aparte."""
    a = _BORDE_INICIO.match(trozo).end()
    b = _BORDE_FIN.search(trozo, a).start()
    return trozo[:a], trozo[a:b], trozo[b:]


def _envuelto(nucleo: str, abre: str, cierra: str) -> bool:
    """True si el texto va entero entre ``abre`` y ``cierra`` y no lleva otros dentro: "(Hola.)", "*sigh*"."""
    if len(nucleo) < 3 or not (nucleo.startswith(abre) and nucleo.endswith(cierra)):
        return False
    dentro = nucleo[1:-1]
    return abre not in dentro and cierra not in dentro


def _reenvolver(nucleo: str, abre: str, cierra: str) -> str | None:
    """Vuelve a envolver un trozo traducido con los signos dentro, o None si no se puede saber cómo.

    "¿(Fallo?)" -> "(¿Fallo?)"; "(No respondas)." -> "(No respondas.)"; "(Vaya...)." -> "(Vaya...)";
    "¿Ya se ha ido?" -> "(¿Ya se ha ido?)"; "¡(¡Me besa!)" -> "(¡Me besa!)"; "*¡Suuuop!" -> "*¡Suuuop!*"."""
    t = nucleo
    m = re.match(r"^([¿¡]*)" + re.escape(abre), t)
    if m:
        t = m.group(1) + t[m.end():]
    m = re.search(re.escape(cierra) + r"([.!?…]*)$", t)
    cuerpo, fuera = (t[:m.start()], m.group(1)) if m else (t, "")
    cuerpo = cuerpo.strip()
    if cuerpo.count("(") != cuerpo.count(")"):  # "se anima (¡Eso": el salto está movido
        return None
    if not cuerpo or abre in cuerpo or cierra in cuerpo or not re.search(r"[^\W\d_]", cuerpo):
        return None
    if fuera and not re.search(r"[.!?…]$", cuerpo):
        cuerpo += fuera
    cuerpo = re.sub(r"^([¿¡])\1", r"\1", cuerpo)
    return abre + cuerpo + cierra


def _plano(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn").casefold()


def _ya_traducida(acotacion: str, inicio: str) -> bool:
    """True si la traducción ya empieza diciendo la acotación sin asteriscos ("*silently* Go." -> "En silencio..."):
    ponerla otra vez la repetiría."""
    primeras = re.findall(r"[^\W\d_]{4,}", _plano(inicio))[:3]
    return any(p[:4] == w[:4] for w in re.findall(r"[^\W\d_]{4,}", _plano(acotacion)) for p in primeras)


def _raices(texto: str) -> set[str]:
    return {w[:4] for w in re.findall(r"[^\W\d_]{4,}", _plano(texto))}


def _dicha_como_frase(conocida: str, texto: str) -> str | None:
    """"El teléfono suena. Espera." con "suena el teléfono" -> "Espera." (lo que queda tras la primera frase, si esa
    frase solo dice la acotación), o None."""
    m = re.match(r"^([^.!?…]+)[.!…]+\s+(?=\S)", texto)
    if m and _raices(conocida) and _raices(m.group(1)) == _raices(conocida):
        return texto[m.end():]
    return None


_FIN_FRASE = re.compile(r"[.!?…]+\s+")


def _acotacion_media(trozo_o: str, trozo_t: str) -> str:
    """"Wait... *gasp* what is that?" -> "Espera... ¿qué es eso?" pasa a "Espera... *ahoga un grito* ¿qué es eso?".
    Solo una acotación conocida, entre dos frases, perdida del todo, y si la traducción tiene las mismas frases."""
    halladas = list(_ASTERISCOS.finditer(trozo_o))
    if len(halladas) != 1 or trozo_o.count("*") != 2 or "*" in trozo_t or "(" in trozo_o + trozo_t:
        return trozo_t
    m = halladas[0]
    antes, despues = trozo_o[:m.start()], trozo_o[m.end():].lstrip()
    conocida = modismos.acotacion_conocida(m.group(0)[1:-1])
    if conocida is None or not re.search(r"[^\W\d_][^.!?…]*[.!?…]+\s+$", antes) or not re.search(r"[^\W\d_]", despues):
        return trozo_t
    cortes_t = list(_FIN_FRASE.finditer(trozo_t.rstrip()))
    n = len(_FIN_FRASE.findall(antes))
    if len(cortes_t) != len(_FIN_FRASE.findall((antes + despues).rstrip())):
        return trozo_t
    i = cortes_t[n - 1].end()
    if _raices(conocida) & _raices(trozo_t):  # ya la dice con palabras
        return trozo_t
    if m.group(0).isupper():
        conocida = conocida.upper()
    return f"{trozo_t[:i]}*{conocida}* {trozo_t[i:]}"


# Ruidos que cortan la frase: su sitio exacto da igual ("I *hic* love you" = "Os quiero *hip* a todos")
_INTERRUPCIONES = frozenset("""hic hiccup pant pants huff huffs cough coughs sniff sniffs gulp gulps moan moans groan
groans grunt grunts sigh sighs yawn yawns gasp gasps inhale inhales giggle giggles chuckle chuckles whimper whimpers
burp burps glug""".split())
# Detrás de estas palabras no se corta: van con la siguiente ("a *hip* todos", "no *hip* sé")
_SIN_CORTE = frozenset("""me te se lo la los las le les nos os el un una unos unas mi mis tu tus su sus a al de del en
con sin por para y e o u ni que si no muy tan más es he has ha hemos habéis han este esta ese esa""".split())
_CORTADO_EN = re.compile(r"(?:\.\.\.|…|-)\s*$")


def _acotacion_intercalada(trozo_o: str, trozo_t: str) -> str:
    """"I *hic* love you guys!" -> "¡Os quiero a todos!" pasa a "¡Os quiero *hip* a todos!". Solo ruidos conocidos, una
    sola acotación, perdida del todo. Si en el inglés va entre dos frases, tiene que ir entre dos frases; si no, tras
    unos puntos suspensivos o una coma o, a falta de ellos, a la misma altura de la frase."""
    halladas = list(_ASTERISCOS.finditer(trozo_o))
    if len(halladas) != 1 or trozo_o.count("*") != 2 or re.search(r"[*(<$\"]", trozo_t) or re.search(r"[(<$\"]", trozo_o):
        return trozo_t
    m = halladas[0]
    clave = m.group(0)[1:-1].strip().lower().rstrip(".!…")
    conocida = modismos.acotacion_conocida(clave) if clave in _INTERRUPCIONES else None
    antes, despues = trozo_o[:m.start()].rstrip(), trozo_o[m.end():]
    n_antes, n_despues = len(re.findall(r"[\w'’]+", antes)), len(re.findall(r"[\w'’]+", despues))
    if conocida is None or not n_antes or not n_despues or _raices(conocida) & _raices(trozo_t):
        return trozo_t
    palabras = list(re.finditer(r"\S+", trozo_t))
    altura = n_antes / (n_antes + n_despues)
    # Cortes posibles: antes de la palabra i (nunca dentro de un código con espacios ni de unos corchetes)
    cortes = [i for i in range(1, len(palabras))
              if all(trozo_t[:palabras[i].start()].count(a) == trozo_t[:palabras[i].start()].count(c)
                     for a, c in ("[]", "{}")) and re.search(r"[^\W\d_]", trozo_t[palabras[i].start():])]
    entre_frases = [i for i in cortes if re.search(r"[.!?…]$", palabras[i - 1].group(0))]
    if re.search(r"(?<!\.)[.!?]$", antes):
        cortes = entre_frases
    else:
        suspensivos = [i for i in cortes if re.search(r"(?:\.\.\.|…)$", palabras[i - 1].group(0))]
        if _CORTADO_EN.search(antes) and suspensivos:
            cortes = suspensivos
        elif _CORTADO_EN.search(antes) and any(re.search(r"[,;:]$", palabras[i - 1].group(0)) for i in cortes):
            cortes = [i for i in cortes if re.search(r"[,;:]$", palabras[i - 1].group(0))]
        else:
            cortes = [i for i in cortes if re.sub(r"[\W\d_]", "", palabras[i - 1].group(0)).lower() not in _SIN_CORTE]
    if not cortes:
        return trozo_t
    i = min(cortes, key=lambda c: (abs(c / len(palabras) - altura), c))
    if m.group(0).isupper():
        conocida = conocida.upper()
    return f"{trozo_t[:palabras[i].start()]}*{conocida}* {trozo_t[palabras[i].start():]}"


_ORACION = re.compile(r"[¿¡]*[^.!?…]*[^\W\d_][^.!?…]*(?:[.!?…]+|$)\s*")


def _parentesis_en_extremo(trozo_o: str, trozo_t: str) -> str:
    """"(Crap, crap!) Hi there!" -> "¡Mierda! ¡Mierda! ¡Hola!" pasa a "(¡Mierda! ¡Mierda!) ¡Hola!". Solo si el inglés
    empieza o acaba con un pensamiento entre paréntesis, la traducción los perdió del todo y las frases cuadran: tantas
    fuera como en inglés, y dentro tantas como frases (o trozos entre comas) tenga el pensamiento."""
    if trozo_o.count("(") != 1 or trozo_o.count(")") != 1 or re.search(r"[()*]", trozo_t):
        return trozo_t
    _, nucleo_o, _ = _bordes(trozo_o)
    antes, nucleo_t, despues = _bordes(trozo_t)
    al_principio = nucleo_o.startswith("(")
    m = re.match(r"^\(([^()]+)\)\s*(.+)$" if al_principio else r"^(.*[.!?…~])\s*\(([^()]+)\)$", nucleo_o, re.DOTALL)
    if m is None:
        return trozo_t
    dentro, fuera = (m.group(1), m.group(2)) if al_principio else (m.group(2), m.group(1))
    if not re.search(r"[.!?…~]\s*$", dentro):  # una aclaración ("(Optional) Choose…"): puede haber cambiado de sitio
        return trozo_t
    if len(re.findall(r"\w+", nucleo_t)) < 0.6 * len(re.findall(r"\w+", nucleo_o)):  # se comió una frase: que se reintente
        return trozo_t
    frases = _ORACION.findall(nucleo_t)
    n_fuera = len(_ORACION.findall(fuera))
    n_dentro = len(frases) - n_fuera
    if "".join(frases) != nucleo_t or not n_fuera or n_dentro < 1 or n_dentro not in (
            len(_ORACION.findall(dentro)), len([p for p in dentro.split(",") if re.search(r"[^\W\d_]", p)])):
        return trozo_t
    # Lo de dentro sale mucho más corto que en inglés: se comió lo de fuera y el corte caería a mitad del pensamiento
    trozo = frases[:n_dentro] if al_principio else frases[n_fuera:]
    if len(re.findall(r"\w+", "".join(trozo))) < 0.6 * len(re.findall(r"\w+", dentro)):
        return trozo_t
    if al_principio:
        nuevo = f"({''.join(frases[:n_dentro]).rstrip()}) {''.join(frases[n_dentro:])}"
    else:
        nuevo = f"{''.join(frases[:n_fuera]).rstrip()} ({''.join(frases[n_fuera:]).rstrip()})"
    return antes + nuevo + despues


def _acotacion_inicial(trozo_o: str, trozo_t: str) -> str:
    """"*pant* Oh, Bruno." -> "Oh, Bruno." pasa a "*jadea* Oh, Bruno." (solo acotaciones de traducción fija);
    "*gulp* Eso." -> "(glup) Eso." pasa a "*glup* Eso." (cualquiera)."""
    _, nucleo_o, _ = _bordes(trozo_o)
    m = _ACOTACION_INICIAL.match(nucleo_o)
    if m is None or nucleo_o[m.end():].startswith("("):
        return trozo_t
    antes, nucleo_t, despues = _bordes(trozo_t)
    p = re.match(r"^\(([^()\n]{1,40})\)(?=\s*\S)", nucleo_t)
    if p and "*" not in nucleo_t:
        return f"{antes}*{p.group(1)}*{nucleo_t[p.end():]}{despues}"
    if nucleo_t.count("*") > (1 if nucleo_t.startswith("*") else 0):
        return trozo_t
    conocida = modismos.acotacion_conocida(m.group(1))
    resto = nucleo_t.lstrip("*").lstrip()
    if conocida is None or not resto:
        return trozo_t
    if _ya_traducida(conocida, resto):
        resto = _dicha_como_frase(conocida, resto)
        if resto is None:
            return trozo_t
    if nucleo_o[m.end()].isupper() and resto[0].islower():
        resto = resto[0].upper() + resto[1:]
    if m.group(1).isupper():
        conocida = conocida.upper()
    return f"{antes}*{conocida}* {resto}{despues}"


# Trozo con acotaciones al principio y/o al final: ("*pant* *moan* ", "Oh, Bruno.", " *sigh*")
_PARTES = re.compile(r"^((?:\*[^*\n]{1,30}\*\s*)*)(.*?)((?:\s*\*[^*\n]{1,30}\*)*)$", re.DOTALL)
# Acotación bien formada en la traducción: con letra o signo pegado a los dos asteriscos ("* *" no lo es)
_ACOT_BIEN = re.compile(r"\*(?=[^\s*])[^*\n]{0,40}(?<=[^\s*])\*")
_ANGULOS = re.compile(r"<\s*(\*[^*<>\n]+\*)\s*>")
# Resto pegado al final que el modelo dejó sin cerrar: "¡Qué calentito!*gemido"
_COLA_SUELTA = re.compile(r"(?<=[!?.…~])\s*\*[^\W\d_]*\s*$")
# La acotación traducida como palabra suelta ("Suspiro. Vale.", "¡Jaja!" por *giggle*): sobra si se pone entre *
_SUELTA = r"¡?(?i:ja(?:\s?ja)+|je(?:\s?je)+|suspiro|grita|risa|jadeo|bostezo|gemido)[!.]?"
_RISA_EN = re.compile(r"(?i)\b(?:ha){2,}|\bhe(?:he)+|\bsigh|\blaugh|\bgroan|\bpant")
_META = re.compile(r"(?i:protagonista|personaje|narrador)")


def _salto_movido(trozo_anterior: str) -> bool:
    """True si el modelo partió la frase por otro sitio: el trozo anterior acaba en mitad de una oración ("¡Qué",
    "¿Qué") o deja un "¡"/"¿" sin cerrar ("¡...")."""
    _, t, _ = _bordes(trozo_anterior)
    return bool(t) and (t.count("¿") > t.count("?") or t.count("¡") > t.count("!")
                        or bool(re.search(r"[^\W\d_]$", t)))


def _contar_acot(texto: str) -> int:
    return len(_ACOT_BIEN.findall(texto))


def _sitio_en(texto: str, m: re.Match) -> str:
    """"inicio" si antes solo hay otras acotaciones, signos o espacios; "fin" si después; si no, "medio"."""
    if not re.search(r"[^\W\d_]", _ACOT_BIEN.sub("", texto[:m.start()])):
        return "inicio"
    if not re.search(r"[^\W\d_]", _ACOT_BIEN.sub("", texto[m.end():])):
        return "fin"
    return "medio"


def _solo_restos(texto: str) -> bool:
    """True si, quitando las acotaciones bien formadas, solo queda basura: "*suspira*suspiro*", "Protagonista:
    *jadea*". Con otras palabras ("*jadea* gustarías") no: se perderían."""
    resto = _ACOT_BIEN.sub(" ", texto).replace("*", " ").strip(" \t.!?¡¿…:,")
    return not resto or bool(re.fullmatch(rf"(?:{_SUELTA}|{_META.pattern}\W*)", resto))


def _extremos(trozo_o: str, trozo_t: str) -> str:
    """Repone las acotaciones conocidas del principio y del final cuando el modelo las quitó, las juntó o las
    dejó a medias: "*loud moan* Lovely!" -> "¡Precioso!" pasa a "*gime fuerte* ¡Precioso!"; "So warm! *moan*"
    -> "¡Qué calentito!*gemido" a "¡Qué calentito! *gime*"; "*pant* *pant*" -> "*respiro*" a "*jadea* *jadea*".
    Solo si TODAS las del trozo tienen traducción fija y no hay ninguna a mitad de frase."""
    _, nucleo_o, _ = _bordes(trozo_o)
    ini, medio, fin = _PARTES.match(nucleo_o).groups()
    a_ini, a_fin = _ASTERISCOS.findall(ini), _ASTERISCOS.findall(fin)
    if not (a_ini or a_fin) or "*" in medio or medio.lstrip().startswith("("):
        return trozo_t
    antes, nucleo_t, despues = _bordes(trozo_t)
    if (_contar_acot(nucleo_t) == len(a_ini) + len(a_fin) and nucleo_t.count("*") % 2 == 0
            and not _ANGULOS.search(nucleo_t)):
        return trozo_t  # están todas: si alguna está mal dicha, la arregla modismos.arreglar
    trad = []
    for a in a_ini + a_fin:
        conocida = modismos.acotacion_conocida(a[1:-1])
        if conocida is None:
            return trozo_t
        trad.append("*" + (conocida.upper() if a[1:-1].isupper() else conocida) + "*")
    t_ini, t_fin = trad[:len(a_ini)], trad[len(a_ini):]
    if not medio.strip():
        return antes + " ".join(trad) + despues
    cuerpo = nucleo_t if "<" in nucleo_o else _ANGULOS.sub(r"\1", nucleo_t)
    # Solo se quitan las acotaciones de la traducción que están donde el inglés las tiene; una a mitad de frase
    # o en un extremo sin acotación en el inglés es otra cosa ("No me pongo *irritada*."): no se toca nada.
    spans = list(_ACOT_BIEN.finditer(cuerpo))
    for s in spans:
        sitio = _sitio_en(cuerpo, s)
        if sitio == "medio" or (sitio == "inicio" and not t_ini) or (sitio == "fin" and not t_fin):
            return trozo_t
    cuerpo = _ACOT_BIEN.sub(" ", cuerpo)
    cuerpo = _COLA_SUELTA.sub("", cuerpo).replace("*", "")
    if _META.search(cuerpo):  # "*Protagonista: *pant*…": el modelo mezcló otra cosa, no se sabe qué es frase
        return trozo_t
    cuerpo = re.sub(r"\s{2,}", " ", cuerpo).strip()
    if not _RISA_EN.search(medio):
        if t_ini:
            cuerpo = re.sub(rf"^{_SUELTA}(?=\s|$)\s*", "", cuerpo)
        if t_fin:
            cuerpo = re.sub(rf"(?<=[\s!?.…]){_SUELTA}$", "", cuerpo).strip()
    if not re.search(r"[^\W\d_]", cuerpo):
        return trozo_t
    if (t_ini and _ya_traducida(t_ini[0], cuerpo)) or (t_fin and _ya_traducida(t_fin[-1], cuerpo[-40:])):
        return trozo_t  # ya la dice con palabras: ponerla otra vez la repetiría
    m = re.search(r"[^\W\d_]", medio)
    i = re.search(r"[^\W\d_]", cuerpo).start()
    if m and m.group(0).isupper() and cuerpo[i].islower():
        cuerpo = cuerpo[:i] + cuerpo[i].upper() + cuerpo[i + 1:]
    return antes + " ".join(t_ini + [cuerpo] + t_fin) + despues


_SIGNOS_FUERA = re.compile(r"([¿¡]+)\(([¿¡]?)(?=[^()]*\))")
# Paréntesis que es una oración entera (al principio o tras un final de frase) con el punto o los signos fuera
_ORACION_CERRADA_FUERA = re.compile(r"(^|[.!?…~]\s+|\\n\s*|\n\s*)\(([^()]*)\)([.!?…]+)(?=\s|$|\\n)")


def _signos_dentro(original: str, t: str) -> str:
    """"¿(Fallo en la vida?)" -> "(¿Fallo en la vida?)"; "(No respondas)." -> "(No respondas.)"; "¿(Es él)?" ->
    "(¿Es él?)". En una aclaración dentro de la frase ("Me fui (por fin).") el punto va fuera: no se toca."""
    if not re.search(r"[¿¡]\(", original):
        t = _SIGNOS_FUERA.sub(lambda m: "(" + m.group(1) + (m.group(2) if m.group(2) not in m.group(1) else ""), t)
    if not re.search(r"\)[.!?…]", original):
        def _cierre(m: re.Match) -> str:
            dentro = m.group(2)
            if not re.search(r"[.!?…]$", dentro):
                dentro += m.group(3)
            return f"{m.group(1)}({dentro})"
        t = _ORACION_CERRADA_FUERA.sub(_cierre, t)
    return t


def recolocar(original: str, traduccion: str) -> str:
    """Vuelve a poner los paréntesis y los asteriscos que el original lleva y la traducción perdió o descolocó.
    Si los trozos no coinciden o no se sabe dónde van, la traducción no se toca."""
    if not original or not traduccion or ("(" not in original and "*" not in original):
        return traduccion
    if "(" in original and "(" in traduccion:
        traduccion = _signos_dentro(original, traduccion)
    if "*" in original and "<" not in original:
        traduccion = _ANGULOS.sub(r"\1", traduccion)  # "< *risita* > Vale." -> "*risita* Vale."
    trozos_o, _ = _trozos(original)
    if len(trozos_o) == 2 and _envuelto(_bordes(trozos_o[0])[1], "*", "*"):
        # El salto partió la acotación: "*hace un\\npuchero* (Jo.)" -> "*hace un puchero*\\n(Jo.)"
        traduccion = _ACOT_PARTIDA.sub(r"\1 \3\2", traduccion)
    trozos_t, saltos_t = _trozos(traduccion)
    if len(trozos_o) != len(trozos_t):
        return traduccion
    nuevos = []
    for i, (o, t) in enumerate(zip(trozos_o, trozos_t)):
        _, nucleo_o, _ = _bordes(o)
        antes, nucleo_t, despues = _bordes(t)
        for abre, cierra in (("(", ")"), ("*", "*")):
            if i and _salto_movido(trozos_t[i - 1]) and not _salto_movido(trozos_o[i - 1]):
                break  # "...\n(Nice car.)" -> "¡Qué\ncoche más bonito!": envolverlo daría "¡Qué\n(coche…"
            if _envuelto(nucleo_o, abre, cierra) and not _envuelto(nucleo_t, abre, cierra):
                base = nucleo_t
                if abre == "*" and _envuelto(base, "(", ")"):  # "*gulp*" -> "(glupe)"
                    base = base[1:-1]
                arreglado = _reenvolver(base, abre, cierra)
                if arreglado is None and abre == "*":  # "*sigh*" -> "*suspira*suspiro*"
                    conocida = modismos.acotacion_conocida(nucleo_o[1:-1])
                    if conocida is not None and _solo_restos(base):
                        arreglado = f"*{conocida.upper() if nucleo_o[1:-1].isupper() else conocida}*"
                if arreglado is not None:
                    t = f"{antes}{arreglado}{despues}"
                break
        else:
            t = _acotacion_media(o, _extremos(o, _acotacion_inicial(o, t)))
            if "*" in o and "*" not in t:
                t = _acotacion_intercalada(o, t)
            t = _parentesis_en_extremo(o, t)
        nuevos.append(t)
    resultado = _unir(nuevos, saltos_t)
    # El modelo movió el salto ("… apurada. (¡Vaya!\nTodos son…)"): envolver el trozo dejaría un "(" de más
    for signo in "()*":
        if resultado.count(signo) > max(original.count(signo), traduccion.count(signo)):
            return traduccion
    return resultado


# "(Damn, he saw me!) Oh, good morning!" -> "¡Mierda! ¡Me vio!": el modelo se come lo que va fuera
_PENSAMIENTO_DELANTE = re.compile(r"(\([^()]*[.!?…~]\))[ \t]+([^()]*[^\W\d_][^()]*)")
_PENSAMIENTO_DETRAS = re.compile(r"([^()]*[^\W\d_][^()]*?[.!?…~])[ \t]+(\([^()]*[.!?…~]\))")


def partir_pensamiento(texto: str) -> tuple[str, str] | None:
    """Los dos trozos de una línea con un pensamiento entre paréntesis delante o detrás, para traducirlos
    por separado. None si la línea no es así."""
    m = _PENSAMIENTO_DELANTE.fullmatch(texto.strip()) or _PENSAMIENTO_DETRAS.fullmatch(texto.strip())
    return (m.group(1), m.group(2)) if m else None


def perdidas(original: str, traduccion: str) -> list[str]:
    """"parentesis" si sobran, faltan o están mal puestos ("¿(…"); "acotacion" si faltan acotaciones ``*…*``."""
    if not original or not traduccion:
        return []
    problemas = []
    if "(" in original or "(" in traduccion:
        if (original.count("(") != traduccion.count("(") or original.count(")") != traduccion.count(")")
                or re.search(r"[¿¡]\(", traduccion)):
            problemas.append("parentesis")
    if "*" in original:
        par_o = original.count("*") % 2 == 0
        if len(_ASTERISCOS.findall(traduccion)) < len(_ASTERISCOS.findall(original)) \
                or (par_o and traduccion.count("*") % 2):
            problemas.append("acotacion")
    return problemas
