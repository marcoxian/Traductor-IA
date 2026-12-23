"""«La observé dormir» -> «La observó dormir»: narración en 3.ª persona que el modelo cuenta en 1.ª.

``genero.narracion_en_primera`` detecta el fallo, pero al reintentar el modelo suele repetirlo ("He watched her
sleep" -> "La observé dormir" tres veces). Aquí se arregla en código, a TODO O NADA: verbos, reflexivos («me senté» ->
«se sentó»), posesivos («mi mano» -> «su mano») y «conmigo» («con él»), o nada. Solo se toca si:

- el inglés no dice «I», «me», «we», «you»… y todas sus frases hablan de él o de ella: "He left. Told him so." puede
  ser alguien que cuenta lo que dijo él mismo, y con "They" harían falta los plurales;
- se conocen todos los verbos en 1.ª persona de la frase (listas cerradas para «-í» y para el presente);
- cada «me» va con uno de esos verbos («me miró» es otro fallo: ahí no se sabe a quién miró).

Ante cualquier duda la frase se queda como estaba y sigue el camino normal (aviso ``narracion_1p`` y reintento).
"""
from __future__ import annotations

import re

from .genero import (_COMILLAS, _NO_VERBO_YO, HOMBRE, MUJER, NOMBRE_DETRAS, corregir_primera_persona,
                     narracion_en_primera)

__all__ = ["a_tercera"]

_L = r"[^\W\d_]"

# --------------------------------------------------------------------------- El inglés
_CODIGOS = re.compile(r"\{[^{}]*\}|<[^<>]*>|\\[A-Za-z]+(?:\[[^\]]*\]|<[^>]*>)|\\[.!|^$><n]")
_SUJETO = re.compile(r"(?:^|[.!?…]\s+)\W*(He|She)\s+(?!and\b|or\b)[a-z]")
# Con futuro o condicional, «-é» puede ser «observaré»: no se sabe si es pasado
_FUTURO = re.compile(r"\b(?:will|shall|would|won['’]t|gonna|going\s+to)\b|['’](?:ll|d)\b", re.IGNORECASE)
_PLURAL = re.compile(r"(?:^|[.!?…]\s+)\W*They\b|\b(?:he|she)\s+and\s+(?:he|she|his|her)\b", re.IGNORECASE)
# Cómo puede empezar una frase sin que falte un «I» delante ("Can't believe it.", "Told him so.")
_INICIO_SEGURO = re.compile(
    r"^(?:he|she|his|her|him|it|its|the|a|an|this|that|these|those|there|then|and|but|so|as|while|when|after|before|"
    r"until|with|without|which|who|in|on|at|from|to|for|now|just|still|again|finally|suddenly|slowly|"
    r"\w+ing|\w+ly|he['’]s|she['’]s|it['’]s)\b", re.IGNORECASE)


def _sujeto(original: str) -> str | None:
    """'he' o 'she' si todo el inglés habla de él o de ella; '' si de los dos; None si no se puede asegurar."""
    if _FUTURO.search(original) or _PLURAL.search(original):
        return None
    sujetos = {s.lower() for s in _SUJETO.findall(original)}
    if not sujetos:
        return None
    for frase in re.split(r"[.!?…]+", original):
        palabras = re.findall(r"[A-Za-z][\w'’]*", frase)
        # Una sola palabra es una interjección ("Yeah.", "No.")
        if len(palabras) > 1 and not _INICIO_SEGURO.match(" ".join(palabras)):
            return None
    return sujetos.pop() if len(sujetos) == 1 else ""


# --------------------------------------------------------------------------- Los verbos
# Pretérito irregular: por el final, para que valgan los compuestos (sostuve, propuse, atraje, deshice)
_IRREGULARES = (("hice", "hizo"), ("tuve", "tuvo"), ("puse", "puso"), ("dije", "dijo"), ("duje", "dujo"),
                ("traje", "trajo"), ("quise", "quiso"), ("supe", "supo"), ("pude", "pudo"), ("anduve", "anduvo"),
                ("vine", "vino"))
_SUELTOS = {"estuve": "estuvo", "fui": "fue", "vi": "vio", "di": "dio", "reí": "rio", "sonreí": "sonrió",
            "leí": "leyó", "creí": "creyó", "caí": "cayó", "oí": "oyó", "huí": "huyó", "gruñí": "gruñó",
            "zambullí": "zambulló", "escabullí": "escabulló", "engullí": "engulló", "construí": "construyó",
            "destruí": "destruyó", "incluí": "incluyó", "concluí": "concluyó", "sustituí": "sustituyó"}
# Verbos en «-í» que cambian la raíz: seguí -> siguió, dormí -> durmió
_CON_CAMBIO = {v[0]: v[1] for v in (p.split(">") for p in """
    seguí>siguió conseguí>consiguió perseguí>persiguió proseguí>prosiguió pedí>pidió despedí>despidió impedí>impidió
    sentí>sintió consentí>consintió asentí>asintió serví>sirvió vestí>vistió desvestí>desvistió repetí>repitió
    elegí>eligió corregí>corrigió medí>midió mentí>mintió preferí>prefirió sugerí>sugirió herí>hirió gemí>gimió
    rendí>rindió advertí>advirtió convertí>convirtió divertí>divirtió derretí>derritió embestí>embistió
    arrepentí>arrepintió dormí>durmió morí>murió""".split())}
_REGULARES_I = set("""
    abrí cogí recogí escogí acogí encogí metí prometí sometí cometí salí subí volví devolví envolví revolví resolví corrí
    recorrí comí bebí mordí lamí moví removí respondí perdí encendí entendí extendí tendí atendí defendí ofrecí aparecí
    desaparecí conocí reconocí agradecí permanecí obedecí rompí interrumpí vendí aprendí comprendí sorprendí desprendí
    escondí cubrí descubrí sufrí decidí recibí percibí escribí describí partí compartí repartí hundí sacudí acudí
    aplaudí añadí evadí cumplí permití admití omití asistí insistí resistí desistí uní reuní fingí dirigí exigí sumergí
    vencí convencí retorcí torcí tosí estremecí palidecí enrojecí endurecí fruncí discutí batí rugí escupí aturdí viví
    sobreviví prohibí asumí presumí consumí transmití ascendí descendí pretendí suspendí prendí emprendí debí
    nací crecí temí barrí cosí lucí exhibí
""".split())

# Presente, lista cerrada (la misma idea que genero._ES_PRESENTE_YO): casi todo lo que acaba en «-o» es un nombre
_PRESENTE_IRREGULAR = {
    "sonrío": "sonríe", "abro": "abre", "cierro": "cierra", "salgo": "sale", "sigo": "sigue",
    "sostengo": "sostiene", "pongo": "pone", "tengo": "tiene", "hago": "hace", "voy": "va", "doy": "da",
    "vuelvo": "vuelve", "sirvo": "sirve", "meto": "mete", "muevo": "mueve", "lamo": "lame", "muerdo": "muerde",
    "aprieto": "aprieta", "acuesto": "acuesta", "duermo": "duerme", "despierto": "despierta", "corro": "corre",
    "respondo": "responde", "quiero": "quiere", "empiezo": "empieza", "comienzo": "comienza", "estoy": "está"}
_PRESENTE_AR = set("""observo miro contemplo agarro acaricio empujo levanto alzo entro acerco aparto coloco quito saco toco
    chupo deslizo agacho arrodillo inclino tumbo escucho contesto necesito""".split())
# También son nombres o adjetivos («un beso», «cojo»): solo con un pronombre delante
_CON_PRONOMBRE = {
    "cojo": "coge", "subo": "sube", "visto": "viste", "digo": "dice", "ofrezco": "ofrece", "traigo": "trae",
    "froto": "frota", "detengo": "detiene", "retuerzo": "retuerce", "encojo": "encoge"}
_CON_PRONOMBRE_AR = set("""beso abrazo tomo susurro grito paso bajo llevo dejo echo lleno pregunto ayudo cuento monto pellizco
    azoto follo penetro desnudo abrocho guiño apoyo despierto ignoro alejo giro quedo marcho levanto""".split())
# Con infinitivo detrás: «intento abrirla», «termino de vestirme»
_CON_INFINITIVO = {"intento": "intenta", "termino": "termina", "dejo": "deja"}

# En 1.ª persona, pero sin cambio seguro (lo que alguien opina, o verbos con dos lecturas): no se toca nada
_DUDOSOS = re.compile(
    rf"(?<!{_L})(?:creo|supongo|veo|sé|puedo|debo|pienso|siento|espero|soy|conozco|recuerdo|prefiero|odio|imagino|"
    rf"nosotr[oa]s|nos|nuestr[oa]s?|vamos|te|tú|ti|tu|tus|contigo)(?!{_L})", re.IGNORECASE)

# El modelo contestó en francés o italiano: eso lo arregla el reintento
_OTRO_IDIOMA = re.compile(r"[àèìòùâêîôûçœ]|(?<![^\W\d_])(?:il|elle|perché|finché)(?![^\W\d_])", re.IGNORECASE)

_PRON = rf"(?<!{_L})(?:me|se|la|las|lo|los|le|les)\s+$"
_PALABRA = re.compile(rf"{_L}+")


def _pasado(p: str) -> str | None:
    if p in _SUELTOS:
        return _SUELTOS[p]
    if p in _CON_CAMBIO:
        return _CON_CAMBIO[p]
    if p in _REGULARES_I:
        return p[:-1] + "ió"
    for yo, el in _IRREGULARES:
        if p.endswith(yo):
            return p[:-len(yo)] + el
    if len(p) >= 4 and p.endswith("é") and p not in _NO_VERBO_YO:
        if p.endswith(("qué", "gué")):
            return p[:-3] + ("có" if p[-3] == "q" else "gó")
        if p.endswith("cé"):
            return p[:-2] + "zó"
        return p[:-1] + "ó"
    return None


def _verbo(p: str, antes: str, despues: str) -> str | None:
    """La 3.ª persona de ``p`` si es un verbo en 1.ª, o None."""
    con_pronombre = re.search(_PRON, antes, re.IGNORECASE) is not None
    if p in ("traje", "vine", "di", "vi") and not con_pronombre:
        return None  # «un traje», «di la verdad»
    pasado = _pasado(p)
    if pasado is not None:
        return pasado
    if p == "he" and re.match(rf"\s+(?:{_L}+[aiíd]do|hecho|dicho|visto|puesto|abierto|vuelto|roto|escrito)(?!{_L})",
                              despues, re.IGNORECASE):
        return "ha"
    if re.match(r"\s+(?:de\s+)?\w+r(?:me|se|l[aeo]s?)?\b", despues) and p in _CON_INFINITIVO:
        return _CON_INFINITIVO[p]
    if p in _PRESENTE_IRREGULAR:
        return _PRESENTE_IRREGULAR[p]
    if p in _PRESENTE_AR:
        return p[:-1] + "a"
    if con_pronombre:
        if p in _CON_PRONOMBRE:
            return _CON_PRONOMBRE[p]
        if p in _CON_PRONOMBRE_AR:
            return p[:-1] + "a"
    return None


def _como(modelo: str, nuevo: str) -> str:
    return nuevo[:1].upper() + nuevo[1:] if modelo[:1].isupper() else nuevo


def _cambiar_verbos(texto: str) -> tuple[str, list[tuple[int, int]]]:
    """El texto con los verbos en 3.ª persona, y dónde han quedado."""
    trozos: list[str] = []
    sitios: list[tuple[int, int]] = []
    fin = largo = 0
    for m in _PALABRA.finditer(texto):
        palabra = m.group(0)
        antes = texto[:m.start()]
        previo = antes.rstrip()
        # Con mayúscula a mitad de frase es un nombre («José»)
        if palabra[0].isupper() and previo and previo[-1] not in ".!?…¡¿«\"—-*(":
            continue
        nuevo = None if NOMBRE_DETRAS.search(antes) else _verbo(palabra.lower(), antes, texto[m.end():])
        if nuevo is None:
            continue
        nuevo = _como(palabra, nuevo)
        trozos += [texto[fin:m.start()], nuevo]
        largo += m.start() - fin
        sitios.append((largo, largo + len(nuevo)))
        largo += len(nuevo)
        fin = m.end()
    return "".join(trozos) + texto[fin:], sitios


def a_tercera(traduccion: str, original: str) -> str:
    """Pasa a 3.ª persona una narración que el modelo contó en 1.ª. Si no es seguro, la devuelve igual."""
    if not traduccion or not original:
        return traduccion
    ingles = _CODIGOS.sub(" ", original).strip()
    if _COMILLAS.search(traduccion) or not narracion_en_primera(ingles, _CODIGOS.sub(" ", traduccion)):
        return traduccion
    sujeto = _sujeto(ingles)
    if sujeto is None or _DUDOSOS.search(traduccion) or _OTRO_IDIOMA.search(traduccion):
        return traduccion

    texto = traduccion
    if sujeto:  # «Me quedé quieto» de ella: primero el género y luego la persona
        texto = corregir_primera_persona(texto, HOMBRE if sujeto == "he" else MUJER)
    texto, verbos = _cambiar_verbos(texto)
    if not verbos:
        return traduccion

    # «me» solo si va con uno de los verbos cambiados: «me senté», «me la llevé»
    empiezan = {ini for ini, _ in verbos}

    def _me(m: re.Match) -> str:
        return _como(m.group(1), "se") + m.group(2) if m.end() in empiezan else m.group(0)

    texto = re.sub(rf"(?<!{_L})(me)(\s+(?:(?:la|las|lo|los|le|les)\s+)?)(?={_L})", _me, texto, flags=re.IGNORECASE)
    # «sentándome», «para acercarme»
    texto = re.sub(rf"({_L}{{2,}}(?:ándo|éndo|[aei]r))me(?!{_L})", r"\1se", texto)
    texto = re.sub(rf"(?<!{_L})(mis?)(?!{_L})", lambda m: _como(m.group(1), "su" + m.group(1)[2:]), texto,
                   flags=re.IGNORECASE)
    if sujeto:
        el = "él" if sujeto == "he" else "ella"
        texto = re.sub(rf"(?<!{_L})conmigo(?!{_L})", f"con {el}", texto, flags=re.IGNORECASE)
        texto = re.sub(rf"(?<!{_L})(yo|mí)(?!{_L})", lambda m: _como(m.group(1), el), texto, flags=re.IGNORECASE)
    texto = re.sub(r"\by(\s+hizo)\b", r"e\1", texto)
    # Todo o nada: si queda algo en 1.ª persona, la frase se deja como estaba
    return traduccion if narracion_en_primera(ingles, _CODIGOS.sub(" ", texto)) else texto
