"""«No finge» -> «No finjas»: la prohibición de «Don't + verbo», con «tú» (funciones puras).

El modelo pone el indicativo («No finge que no me has oído») o el usted («No pare», «No se preocupe») y a veces lo
repite en todos los reintentos. Aquí se conjuga con las tablas de ``vosotros``. Conservador:

- Usted -> tú («No diga eso» -> «No digas eso»): en una frase que empieza por «No», ese verbo solo puede ser una
  prohibición. No se toca si el inglés trata de usted, si habla a varios o si queda algo de usted en la frase.
- Indicativo -> subjuntivo («No finge»/«No finges» -> «No finjas»): solo si los dos textos EMPIEZAN por la
  prohibición y con una lista cerrada de verbos («Don't work like that» puede ser «No funciona así», y «Don't bother»,
  «No hace falta»).

Lo que no se sabe arreglar lo sigue avisando ``gramatica.imperativo_negativo_mal``.
"""
from __future__ import annotations

import re

from .gramatica import _EN_NO_IMPERATIVO, _FORMAL_EN
from .vosotros import _DE_GUSTAR, _PRESENTE, _SUBJUNTIVO, _como, habla_a_varios

__all__ = ["a_tu"]

_L = r"[^\W\d_]"
_INDICATIVO_SEGURO = frozenset("""fingir enviar mandar decir hablar tocar mirar olvidar preocupar mentir dejar abrir
cerrar mover gritar llorar reír burlar enfadar molestar perder romper actuar comportar jugar matar disparar beber comer
llamar contar salir entrar volver venir traer poner quitar usar tirar empujar arruinar estropear interrumpir ignorar
culpar subestimar""".split())

_USTED: dict[str, tuple[str, str]] = {}    # «finja» -> («finjas», «fingir»)
_INDICATIVO: dict[str, str] = {}           # «finge», «finges» -> «finjas»


def _construir() -> None:
    for tercera, (_, inf) in _SUBJUNTIVO.items():
        if tercera != "den":               # «de» es la preposición
            _USTED.setdefault(tercera[:-1], (tercera[:-1] + "s", inf))
    for usted, (tu, inf) in _USTED.items():
        if inf in _INDICATIVO_SEGURO and inf in _PRESENTE:
            for forma in (_PRESENTE[inf][:-1], _PRESENTE[inf][:-1] + "s"):
                _INDICATIVO.setdefault(forma, tu)
    tus = {tu for tu, _ in _USTED.values()}
    for forma in list(_INDICATIVO):        # «sientas» es de «sentar» y de «sentir»: no se sabe cuál es
        if forma in _USTED or forma in tus:
            del _INDICATIVO[forma]


_construir()

_NO_VERBO = re.compile(
    rf"(?P<antes>(?:^|[.!?…:;]\s*|[\"“«(¡¿*}}]\s*)No\s+)(?P<cl>(?:(?:me|te|se|lo|la|le|los|las|les|nos)\s+)*)(?P<v>{_L}+)",
    re.IGNORECASE)
_EMPIEZA_EN = re.compile(r"^(?:\{[^{}]*\}|[\W_])*(?:just\s+|please,?\s+)?(?:don['’]t|do\s+not)\s", re.IGNORECASE)
_EMPIEZA_ES = re.compile(r"^(?:\{[^{}]*\}|[\W_])*$")
_QUEDA_USTED = re.compile(r"\b(?:usted(?:es)?|ud\.?|sus?|consigo|señor(?:a|es|as|ita|itas)?|sr|sra|srta)\b", re.IGNORECASE)
# «No se diga más», «No se sepa»: ahí «se» no es «usted»
_SE_IMPERSONAL = frozenset("decir saber hablar ver admitir permitir aceptar".split())


# «No lo toque y salga»: otro verbo de usted que se quedaría suelto (detrás de «que», «cuando»… es otra cosa)
_NO_ES_USTED = frozenset("""una entre sobre corte baile viaje toque pase cruce tarde coma vista barra calle tema
cobre porte monte roce suela bata firme""".split())
_PIDE_SUBJUNTIVO = frozenset("""que cuando si como aunque donde mientras quien no me te se lo la le nos los las les un una el
tu mi su al del de""".split())


def _otro_usted(texto: str) -> bool:
    palabras = re.findall(rf"{_L}+", texto.lower())
    return any(p in _USTED and p not in _NO_ES_USTED and (i == 0 or palabras[i - 1] not in _PIDE_SUBJUNTIVO)
               for i, p in enumerate(palabras))


def a_tu(traduccion: str, original: str) -> str:
    """Pone en «tú» las prohibiciones de la traducción, o la devuelve igual si hay cualquier duda."""
    if not original or not traduccion or not _EN_NO_IMPERATIVO.search(original) or _FORMAL_EN.search(original) \
            or habla_a_varios(original) or _QUEDA_USTED.search(traduccion):
        return traduccion

    def _cambio(m: re.Match) -> str:
        verbo, clave = m.group("v"), m.group("v").lower()
        cliticos = m.group("cl")
        lista = cliticos.lower().split()
        if clave in _USTED:
            nueva, inf = _USTED[clave]
            if lista and inf != "molestar" and _DE_GUSTAR.search(inf):   # «No te importe»
                return m.group(0)
            if "se" in lista:
                if lista != ["se"] or inf in _SE_IMPERSONAL:             # «No se te olvide», «No se lo pierda»
                    return m.group(0)
                cliticos = _como(cliticos.strip(), "te") + cliticos[len(cliticos.rstrip()):]
        elif (clave in _INDICATIVO and "se" not in lista and _EMPIEZA_EN.search(original)
              and _EMPIEZA_ES.search(traduccion[:m.start("antes")] + re.sub(r"(?i)no\s+$", "", m.group("antes")))):
            nueva = _INDICATIVO[clave]
        else:
            return m.group(0)
        return m.group("antes") + cliticos + _como(verbo, nueva)

    nueva = _NO_VERBO.sub(_cambio, traduccion)
    return traduccion if nueva != traduccion and _otro_usted(nueva) else nueva
