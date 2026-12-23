"""«ustedes están» -> «vosotros estáis» (funciones puras, sin dependencias del paquete).

En España «ustedes» es solo de respeto. El modelo lo usa con confianza, y pedirle «vosotros» sale peor (no sabe
conjugarlo), así que se cambia en código, a TODO O NADA: pronombres, posesivos y verbos, o nada. Solo se toca si:

- el inglés habla claramente a varios («you guys», «you two», «both of you», «Guys, …») y sin trato de respeto;
- no hay otro plural que pueda ser quien hace la acción («they», «the girls are…», «mis padres vienen»);
- se conocen todos los verbos en plural de la frase (lista cerrada, con sus irregulares).

Ante cualquier duda la frase se queda como estaba (y ``texto.evaluar_traduccion`` avisa de «ustedes»).
"""
from __future__ import annotations

import re
import unicodedata

__all__ = ["a_vosotros", "habla_a_varios", "trato_formal"]

_L = r"[^\W\d_]"

# --------------------------------------------------------------------------- El inglés
_TRATO_FORMAL_EN = re.compile(
    r"\b(?:ladies|gentlem[ae]n|sirs?|madam|ma['’]?am|mesdames|"
    # «I took you for a customer» habla de un cliente, no le trata de usted
    r"(?<!\ba )(?<!\ban )(?<!\bany )(?<!\bthe )(?<!\bno )(?:customers?|guests?|clients?|passengers?|officers?)|"
    r"majesty|majesties|highness(?:es)?|excellency|lordships?|ladyships?|esteemed|honou?red|distinguished|"
    r"señores|señoras)\b",
    re.IGNORECASE)
# «What are you ladies cooking?» es de confianza, salvo que lo diga quien atiende («What can I get you ladies?»)
_USTEDES_DAMAS_EN = re.compile(r"\byou\s+((?:two|three|four|five|all|both)\s+)?ladies\b", re.IGNORECASE)
_SERVICIO_EN = re.compile(
    r"\b(?:welcome|gentlem[ae]n|may\s+i|(?:can|could|shall|should)\s+(?:i|we)\s+(?:help|get|offer|bring|take|show|do)|"
    r"(?:help|get|bring|offer|serve|assist)\s+you|follow\s+me|this\s+way|your\s+(?:table|order|room|reservation|stay)|"
    r"please|right\s+with\s+you)\b", re.IGNORECASE)
_TRATO_FORMAL_ES = re.compile(r"\b(?:usted|señor(?:es|as)|caballeros|damas|majestad(?:es)?)\b", re.IGNORECASE)

_GRUPO = (
    r"(?:you\s+guys|you\s+both|(?:both|all|two|each|any|either|neither|one|none|some|most|many|half|rest)\s+of\s+you(?!\s+(?:guys['’]|two['’]))|"
    r"y['’]all|you\s+(?:(?:two|three|four|five|all|both)\s+)?(?:girls|boys|ladies|lot|people|lovebirds|idiots|kids)|"
    # «I didn't know you two weeks ago» no habla a dos
    r"you\s+two(?!\s+(?:\w+\s+)?(?:weeks?|days?|hours?|minutes?|months?|years?|times?|seconds?|things?|more|dollars?|"
    r"options?|choices?|hundred|thousand|million)\b)|"
    # «I owe you all the money», «I told you all about it» tampoco
    r"you\s+all(?!\s+(?:to\s+(?:my|him|her)self|the|about|you|of|my|your|his|her|its|this|that|these|those|night|day|week|year|along|alone|"
    r"over|by|kinds?|sorts?|i|we|he|she|it|they|suddenly|a)\b))")
_GRUPO_EN = re.compile(rf"\b{_GRUPO}\b", re.IGNORECASE)
_VOCATIVO_EN = re.compile(
    r"(?:^|[.!?…\"“(*}\]]\s*|\b(?:hey|hi|hello|okay|ok|well|oh|sorry|thanks|alright|listen|look|so|wait|come\s+on)"
    r",?\s+)(?:guys|everyone|everybody)\s*[,.!?…]|,\s*(?:guys|everyone|everybody)\s*(?:[,.!?…]|$)", re.IGNORECASE)
# El grupo recibe la acción: solo entonces «los/las» pueden ser «os» («I'll see you guys» -> «Os veré»)
_OBJETO_EN = re.compile(
    r"\b(?:see|seen|saw|love|leave|left|meet|met|meeting|let|get|got|help|join|give|tell|show|take|took|bring|"
    r"brought|want|need|hate|like|kill|miss|call|thank|introduce|catch|keep|kept|make|separate|ask|watch|hear|invite|"
    r"follow|find|found|teach|drive|drop|seeing|leaving|having|have|had|fuck|joining|interrupt|bother|disturb|"
    rf"interrupting|bothering|trust|of|to|for)\s+(?:the\s+)?{_GRUPO}\b", re.IGNORECASE)
_AUX = (r"(?:are|were|have|had|do|did|don['’]t|didn['’]t|aren['’]t|weren['’]t|can|can['’]t|could|will|won['’]t|would|"
        r"should|must|might|may|always|never|still|just|say|think|want|need|know|look|seem|get|got|go|went|came|come)")
_OTRO_PLURAL_EN = re.compile(
    r"\b(?:they|them|their|theirs|they['’]\w+|themselves|(?<!you )people|'em|’em)\b|"
    rf"\b(?:the|my|your|our|his|her|these|those|other|some|most|many|all|few|two|three|both|whatever)\s+"
    rf"(?:[\w-]+,?\s+){{0,3}}?(?!us\b|this\b|is\b|was\b|has\b|guys\b)(?:\w+s|men|women|children)(?:['’]re|\s+{_AUX})\b|"
    r"\b(?:are|were)\s+(?:the|my|your|our|his|her|these|those|there)\s+(?:\w+\s+)?\w+s\b|"
    r"\bthere\s+(?:are|were)\b|\bhow\s+(?:are|were)\s+(?:things|classes)\b|\bthings\s+(?:are|were)\b|"
    r"\b(?:was|were|been|be|got|get|being)\s+(?:told|blamed|robbed|fired|invited|asked|given|sent|caught|arrested|spotted|"
    r"killed|murdered|shot|stabbed|kidnapped|attacked|stolen)\b|"
    r"\b(?-i:[A-Z])\w+\s+and\s+(?:(?-i:[A-Z])\w+|her|his|the|my)\b",
    re.IGNORECASE)
_TODOS_EN = re.compile(r"\b(?:everyone|everybody)\b", re.IGNORECASE)
_NOMBRE_Y_NOMBRE_EN = re.compile(r"\b[A-Z][a-z]+\s+and\s+(?:[A-Z][a-z]+|I)\b")
_YOUR_EN = re.compile(r"\b(?:your|yours|yourselves)\b", re.IGNORECASE)
_DE_OTRO_EN = re.compile(r"\b(?:his|her|hers|their|theirs|its|whose|one['’]s)\b|\w['’]s\s+\w", re.IGNORECASE)

_MUTUO_EN = re.compile(r"\beach\s+others?(?:['’]s?)?|\b(?:it|that|what|here|there|he|she|who|let|where|how)['’]s\b", re.IGNORECASE)


_CODIGOS = re.compile(r"\{[^{}]*\}|<[^<>]*>|\\[A-Za-z]+(?:\[[^\]]*\]|<[^>]*>)|\\[.!|^$><]")


def trato_formal(original: str) -> bool:
    """True si el inglés trata con respeto a quien escucha («sir», «ladies and gentlemen»)."""
    original = original or ""
    if not _SERVICIO_EN.search(original):
        original = _USTEDES_DAMAS_EN.sub("you girls", original)
    return bool(_TRATO_FORMAL_EN.search(original))


def habla_a_varios(original: str) -> bool:
    """True si el inglés habla claramente a más de una persona, con confianza."""
    original = _CODIGOS.sub("", original or "")
    if not original or trato_formal(original):
        return False
    return bool(_GRUPO_EN.search(original) or _VOCATIVO_EN.search(original))


# --------------------------------------------------------------------------- Los verbos
# Regulares (la raíz no cambia, salvo la ortografía: tocar -> toquéis, llegar -> lleguéis, cruzar -> crucéis).
_AR = """abandonar abrazar aburrir- acabar aceptar acompañar aclarar acostumbrar actuar- acosar admirar adorar afectar
agarrar aguantar alejar amar anotar apagar apartar apoyar apostar- apreciar aprovechar apurar arreglar arrastrar
arruinar asegurar asustar atacar atrapar avanzar averiguar- avisar ayudar bailar bajar bañar besar bromear buscar callar
calmar cambiar caminar cancelar cansar cantar casar causar celebrar cenar charlar chupar cocinar coquetear compartir-
completar comprar comportar comunicar concentrar conectar confirmar conservar considerar construir- contestar
continuar- controlar cooperar cortar crear cruzar cuidar culpar dañar decepcionar dedicar dejar demostrar- desayunar
descansar desear desnudar desperdiciar disculpar disfrutar disparar duchar dudar echar encargar enamorar encantar
enfadar enfocar engañar enojar enseñar entrar enviar- escapar escuchar esforzar- esperar estudiar evitar examinar
explicar explorar faltar felicitar fijar firmar follar formar fumar funcionar ganar gastar golpear grabar gritar
guardar gustar hablar ignorar imaginar importar inspirar intentar interesar invitar juntar jurar largar lavar levantar
llamar llegar llevar llorar lograr luchar mandar manejar marchar matar mejorar mencionar mirar molestar montar
necesitar notar ocultar ocupar odiar olvidar ordenar organizar pagar parar pasar pasear pelear perdonar permanecer-
planear practicar preguntar preocupar preparar presentar prestar provocar quedar quejar quitar regresar relajar
reaccionar respetar respirar retirar robar sacar salvar saltar separar significar solucionar soportar sospechar
susurrar superar suspirar terminar tirar tocar tomar trabajar tratar usar utilizar viajar visitar votar follar
bloquear cargar castigar chocar colocar complicar entregar investigar jugar- juzgar lanzar llenar masturbar nadar
negociar obligar pegar pesar platicar publicar rechazar realizar reparar rescatar rezar sujetar tragar traicionar
trasladar vigilar agotar acercar animar arriesgar bastar burlar conformar convocar creer- desmayar despejar divagar
empujar encajar enganchar enrollar entrenar escoger- espiar- exagerar extrañar fastidiar festejar fingir- halagar
husmear inventar liar- merecer- mezclar mudar navegar parlotear participar perforar portar rellenar reservar resultar
revisar rogar- romper- rodear salir- secar señalar sudar sumar tardar tumbar vaciar- abusar aportar besuquear
bromear cabalgar chillar demorar desaparecer- destrozar escalar gemir- golpetear lamentar limpiar llamear opinar
pillar pisar presionar probar- recuperar recorrer- regalar regañar reclamar repasar rozar sobrar soltar- tolerar
armar arrancar aplastar aplicar bajar beneficiar causar citar comentar dominar estropear explotar fascinar frotar
grabar indicar logar meditar merendar- montar observar penetrar picar proyectar quemar rodar- sofocar susurrar
registrar saludar vomitar cobrar desplomar consumir- inundar rendir- molar pintar perjudicar
actualizar alcanzar alimentar amenazar aterrizar babear bostezar cooperar disimular""".split()
_ER = """beber comer comprender correr coser- creer deber depender- detener- esconder leer meter ofrecer- prometer
responder romper sorprender temer vender barrer aprender proceder ceder toser- lamer recorrer ver- interrumpir-
conceder emprender""".split()
_IR = """abrir aburrir admitir añadir asistir compartir cubrir cumplir decidir descubrir describir discutir dividir
escribir existir imprimir insistir interrumpir ocurrir permitir prohibir- recibir resistir subir sufrir unir vivir
confundir definir hundir batir aplaudir combatir repartir consumir""".split()
_CON_IE = """acertar atravesar calentar cerrar comenzar confesar despertar empezar encerrar enterrar gobernar helar
negar pensar recomendar regar sentar tropezar manifestar apretar merendar atender defender encender entender extender
perder tender""".split()
_CON_UE = """acordar acostar almorzar apostar aprobar colgar comprobar contar costar demostrar encontrar esforzar
forzar mostrar probar recordar renovar rodar rogar soltar sonar soñar volar mover morder resolver volver devolver
envolver doler llover soler avergonzar""".split()
_IR_IE = "sentir mentir preferir divertir advertir arrepentir convertir herir hervir sugerir consentir referir".split()
_IR_I = "pedir servir repetir vestir despedir impedir medir gemir rendir competir derretir".split()
_IR_G = "seguir conseguir perseguir".split()                # sigo, sigan
_ZC = """conocer parecer merecer ofrecer agradecer aparecer desaparecer crecer obedecer pertenecer reconocer nacer
permanecer establecer favorecer complacer""".split()
_G_J = {"coger": "coj", "escoger": "escoj", "recoger": "recoj", "proteger": "protej", "fingir": "finj",
        "exigir": "exij", "dirigir": "dirij", "elegir": "elij", "corregir": "corrij"}
_UIR = "construir destruir huir incluir contribuir disminuir concluir".split()
_ACENTO = {"enviar": "enví", "confiar": "confí", "continuar": "continú", "actuar": "actú", "espiar": "espí",
           "liar": "lí", "vaciar": "vací", "situar": "sitú", "enfriar": "enfrí", "desviar": "desví", "fiar": "fí"}

# infinitivo -> (presente 3pl/2pl, subjuntivo 3pl/2pl, raíz del pretérito, raíz del futuro)
_IRREGULARES = {
    "ser": ("son", "sois", "sean", "seáis", None, "ser"),
    "estar": ("están", "estáis", "estén", "estéis", "estuv", "estar"),
    "haber": ("han", "habéis", "hayan", "hayáis", "hub", "habr"),
    "ir": ("van", "vais", "vayan", "vayáis", None, "ir"),
    "dar": ("dan", "dais", "den", "deis", "d", "dar"),
    "ver": ("ven", "veis", "vean", "veáis", "v", "ver"),
    "tener": ("tienen", "tenéis", "tengan", "tengáis", "tuv", "tendr"),
    "mantener": ("mantienen", "mantenéis", "mantengan", "mantengáis", "mantuv", "mantendr"),
    "detener": ("detienen", "detenéis", "detengan", "detengáis", "detuv", "detendr"),
    "obtener": ("obtienen", "obtenéis", "obtengan", "obtengáis", "obtuv", "obtendr"),
    "venir": ("vienen", "venís", "vengan", "vengáis", "vin", "vendr"),
    "poder": ("pueden", "podéis", "puedan", "podáis", "pud", "podr"),
    "querer": ("quieren", "queréis", "quieran", "queráis", "quis", "querr"),
    "hacer": ("hacen", "hacéis", "hagan", "hagáis", "hic", "har"),
    "deshacer": ("deshacen", "deshacéis", "deshagan", "deshagáis", "deshic", "deshar"),
    "decir": ("dicen", "decís", "digan", "digáis", "dij", "dir"),
    "poner": ("ponen", "ponéis", "pongan", "pongáis", "pus", "pondr"),
    "suponer": ("suponen", "suponéis", "supongan", "supongáis", "supus", "supondr"),
    "saber": ("saben", "sabéis", "sepan", "sepáis", "sup", "sabr"),
    "salir": ("salen", "salís", "salgan", "salgáis", "sal", "saldr"),
    "traer": ("traen", "traéis", "traigan", "traigáis", "traj", "traer"),
    "caer": ("caen", "caéis", "caigan", "caigáis", None, "caer"),
    "oír": ("oyen", "oís", "oigan", "oigáis", None, "oir"),
    "reír": ("ríen", "reís", "rían", "riáis", None, "reir"),
    "sonreír": ("sonríen", "sonreís", "sonrían", "sonriáis", None, "sonreir"),
    "jugar": ("juegan", "jugáis", "jueguen", "juguéis", "jug", "jugar"),
    "dormir": ("duermen", "dormís", "duerman", "durmáis", None, "dormir"),
    "morir": ("mueren", "morís", "mueran", "muráis", None, "morir"),
    "oler": ("huelen", "oléis", "huelan", "oláis", "ol", "oler"),
    "caber": ("caben", "cabéis", "quepan", "quepáis", "cup", "cabr"),
}
# Pretéritos (y sus subjuntivos) que no salen de una raíz: (pretérito 3pl/2pl, raíz del subjuntivo pasado)
_PRETERITOS = {
    "ser": ("fueron", "fuisteis", "fue"), "caer": ("cayeron", "caísteis", "caye"), "oír": ("oyeron", "oísteis", "oye"),
    "reír": ("rieron", "reísteis", "rie"), "sonreír": ("sonrieron", "sonreísteis", "sonrie"),
    "dormir": ("durmieron", "dormisteis", "durmie"), "morir": ("murieron", "moristeis", "murie"),
    "decir": ("dijeron", "dijisteis", "dije"), "traer": ("trajeron", "trajisteis", "traje"),
    "creer": ("creyeron", "creísteis", "creye"), "leer": ("leyeron", "leísteis", "leye"),
}
_IMPERFECTOS = {"ser": ("eran", "erais"), "ir": ("iban", "ibais"), "ver": ("veían", "veíais")}

_FORMAS: dict[str, str] = {}                      # «están» -> «estáis» (todo menos el subjuntivo presente)
_SUBJUNTIVO: dict[str, tuple[str, str]] = {}      # «vengan» -> («vengáis», «venir»)
_INFINITIVOS: set[str] = set()
_PRESENTE: dict[str, str] = {}                    # «fingir» -> «fingen» (lo usa ``prohibiciones``)


def _sin_tildes(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if c not in "\u0301\u0300")


def _orto_e(raiz: str) -> str:
    """La raíz de un verbo en -ar delante de «e»: toc -> toqu, lleg -> llegu, cruz -> cruc."""
    if raiz.endswith("c"):
        return raiz[:-1] + "qu"
    if raiz.endswith("g"):
        return raiz + "u"
    return raiz[:-1] + "c" if raiz.endswith("z") else raiz


def _cambiar_vocal(raiz: str, vocal: str, por: str) -> str:
    pos = raiz.rfind(vocal)
    return raiz[:pos] + por + raiz[pos + 1:]


def _anotar(inf: str, pres: tuple[str, str], subj: tuple[str, str], pret: tuple[str, str], pasado: str,
            futuro: str, imperfecto: tuple[str, str]) -> None:
    _INFINITIVOS.add(inf)
    _PRESENTE.setdefault(inf, pres[0])
    _SUBJUNTIVO.setdefault(subj[0], (subj[1], inf))
    for tercera, segunda in (pres, pret, imperfecto,
                             (pasado + "ran", pasado + "rais"), (pasado + "sen", pasado + "seis"),
                             (futuro + "án", futuro + "éis"), (futuro + "ían", futuro + "íais")):
        _FORMAS.setdefault(tercera, segunda)


def _regular(inf: str, fuerte: str | None = None, subj: tuple[str, str] | None = None,
             debil: str | None = None) -> None:
    """``fuerte``: raíz con acento (piens-); ``subj``: raíces del subjuntivo; ``debil``: la del pretérito de -ir
    (sint-ieron)."""
    raiz, clase = inf[:-2], inf[-2:]
    fuerte = fuerte or raiz
    if clase == "ar":
        s3, s2 = subj or (_orto_e(fuerte), _orto_e(raiz))
        _anotar(inf, (fuerte + "an", raiz + "áis"), (s3 + "en", s2 + "éis"), (raiz + "aron", raiz + "asteis"),
                raiz + "a", inf, (raiz + "aban", raiz + "abais"))
        return
    s3, s2 = subj or (fuerte, raiz)
    if inf in _PRETERITOS:
        p3, p2, pasado = _PRETERITOS[inf]
    else:
        base = debil or raiz
        p3, p2, pasado = base + "ieron", raiz + "isteis", base + "ie"
    _anotar(inf, (fuerte + "en", raiz + ("éis" if clase == "er" else "ís")), (s3 + "an", s2 + "áis"), (p3, p2),
            pasado, inf, (raiz + "ían", raiz + "íais"))


def _construir() -> None:
    for inf, (p3, p2, s3, s2, raiz_pret, futuro) in _IRREGULARES.items():
        if inf in _PRETERITOS:
            t3, t2, pasado = _PRETERITOS[inf]
        elif inf == "ir":
            t3, t2, pasado = _PRETERITOS["ser"]
        elif inf == "jugar":
            t3, t2, pasado = "jugaron", "jugasteis", "juga"
        else:
            t3, t2, pasado = raiz_pret + "ieron", raiz_pret + "isteis", raiz_pret + "ie"
        if inf in _IMPERFECTOS:
            imperfecto = _IMPERFECTOS[inf]
        else:
            plana = _sin_tildes(inf)[:-2]
            imperfecto = (plana + "aban", plana + "abais") if inf.endswith("ar") else (plana + "ían", plana + "íais")
        _anotar(inf, (p3, p2), (s3, s2), (t3, t2), pasado, futuro, imperfecto)
    # Un guion detrás («jugar-») marca un verbo que va en otra lista
    for lista in (_AR, _ER, _IR):
        for inf in lista:
            if not inf.endswith("-"):
                _regular(inf)
    for inf in _CON_IE:
        fuerte = _cambiar_vocal(inf[:-2], "e", "ie")
        _regular(inf, fuerte)
    for inf in _CON_UE:
        _regular(inf, "avergüenz" if inf == "avergonzar" else _cambiar_vocal(inf[:-2], "o", "ue"))
    for inf in _IR_IE:
        raiz = inf[:-2]
        fuerte, debil = _cambiar_vocal(raiz, "e", "ie"), _cambiar_vocal(raiz, "e", "i")
        _regular(inf, fuerte, (fuerte, debil), debil)
    for inf in _IR_I:
        debil = _cambiar_vocal(inf[:-2], "e", "i")
        _regular(inf, debil, (debil, debil), debil)
    for inf in _IR_G:
        debil = _cambiar_vocal(inf[:-2], "e", "i")           # sigu-
        _regular(inf, debil, (debil[:-1], debil[:-1]), debil)
    for inf in _ZC:
        _regular(inf, None, (inf[:-3] + "zc",) * 2)
    for inf, subj in _G_J.items():
        if inf in ("elegir", "corregir"):
            debil = _cambiar_vocal(inf[:-2], "e", "i")
            _regular(inf, debil, (subj, subj), debil)
        else:
            _regular(inf, None, (subj, subj))
    for inf in _UIR:
        raiz = inf[:-2]
        _anotar(inf, (raiz + "yen", raiz + "ís"), (raiz + "yan", raiz + "yáis"), (raiz + "yeron", raiz + "isteis"),
                raiz + "ye", inf, (raiz + "ían", raiz + "íais"))
    for inf, fuerte in _ACENTO.items():
        _regular(inf, fuerte)
    _regular("averiguar", None, ("averigü", "averigü"))


_construir()
# «sienten» es de «sentir», no de «sentar»; igual con el resto de choques: manda el indicativo.
for _forma in list(_SUBJUNTIVO):
    if _forma in _FORMAS:
        del _SUBJUNTIVO[_forma]
# «siéntense», «dígannos»: la forma pegada, sin tildes
_SUBJ_PLANO = {_sin_tildes(k): v[1] for k, v in _SUBJUNTIVO.items()}
_SUBJ_PLANO["sienten"] = "sentar"

# Verbos en los que «ustedes» no es quien hace la acción si llevan pronombre: «les gustan las flores»
_DE_GUSTAR = re.compile(r"^(?:gust|encant|import|duel|dol|parec|falt|molest|interes|qued|pas|bast|sobr|fascin|suel|sol[ií])")
# «no se admiten turistas»: no es «ustedes se admiten»
_IMPERSONAL = re.compile(r"^(?:admit|permit|acept|vend|sirv|busc|necesit|alquil|hac[eí]n|dic|oye|cuent)")
_DETRAS_SUJETO = re.compile(r"^(?:aparec|entr|est|son$|er[ai]|fue|va|vi[en]|pas|qued|gust|encant|import|falt|lleg|sal|exist|ocurr)")

_NO_VERBO = frozenset("""alguien bien también quien quién recién ambién amén ninguén tren joven orden imagen origen examen virgen
crimen volumen resumen almacén rehén andén sartén edén régimen abdomen semen polen himen dictamen satén sostén vaivén
tan pan plan gran san fan clan gan ademán capitán refrán sultán patán galán holgazán imán alemán catalán desván
huracán titán volcán afán charlatán guardián bastión en con sin ven ten den sudan divan diván ban buen
ningún algún según comodín sándwich gentleman superman batman órganos""".split()) - {"ven", "den"}
_PARECE_VERBO = re.compile(r"(?:an|en|án|én|aron|eron)$")
_ENCLITICA = re.compile(r"^(?P<verbo>\w{2,}n)(?P<se>se)?(?P<pron>me|nos|lo|la|los|las|le|les)?$")
_INF_PRON = re.compile(r"^(?P<raiz>\w*[aeiéí])r(?P<pron>se|los|las|les)$")
_GER_PRON = re.compile(r"^(?P<raiz>\w+(?:á|ié|yé)ndo)(?P<pron>se|los|las|les)$")

_CLITICOS = frozenset("me te se lo la los las le les nos os".split())
_DETERMINANTE_PL = frozenset("""los las mis tus sus unos unas estos estas esos esas aquellos aquellas nuestros nuestras
algunos algunas muchos muchas otros otras varios varias""".split())
_GRUPO_ES = frozenset("""dos tres cuatro demás ambos ambas todos todas mismos mismas juntos juntas chicos chicas veces
días noches""".split())
_ADVERBIO = frozenset("""no ya también tampoco siempre nunca solo sólo aún todavía realmente casi simplemente
ahora aquí ahí allí jamás apenas""".split())
_PIDE_SUBJUNTIVO = frozenset("""que cuando si como ojalá quizá quizás aunque donde mientras quien quienes cuanto cuanta
cualquiera siempre""".split())
_ANTES_IMPERATIVO = frozenset("""y pero entonces ahora solo sólo bueno vale así ustedes dos todos todas chicos chicas
venga luego después ya mejor simplemente ambos ambas favor eh oh hey oye e o""".split())
_CORTE = re.compile(r"[.!?¡¿,;:…\"“”«»()\n—–*]|\\n")

_TROZO = re.compile(
    r"\{[^{}]*\}|\[[^\[\]]*\]|<[^<>]*>|\\[A-Za-z]+(?:\[[^\]]*\]|<[^>]*>)|\\[nN]|\\.|" + _L + r"+|\s+|.",
    re.DOTALL)
_PALABRA = re.compile(rf"^{_L}+$")
_FEMENINO = re.compile(r"\b(?:las\s+dos|todas|ambas|chicas|juntas|vosotras)\b", re.IGNORECASE)


_DURACION = re.compile(r"(?:son|serán|serían) (?:solo |sólo )?(?:unos|unas|dos|tres|cinco|diez|pocos|pocas) "
                       r"(?:segundos|minutos|horas|días|semanas|meses|años)\b")
_SIN_OS = re.compile(r"\b(?:miren|mira|mirad)\s+a\s+(?:ustedes|vosotr[oa]s)\b|"
                     r"\b(?:la|lo)\s+\w+ó\s+a\s+(?:ustedes|los\s+dos|las\s+dos)\b", re.IGNORECASE)
# El verbo en plural es de otros: «los ruidos que vienen», «os mataron»; «su afecto hacia ti» no es de varios
_ES_DE_OTROS = re.compile(
    r"\b(?:los|las|sus|unos|unas|esos|esas|estos|estas)\s+(?!dos\b|tres\b|chic[oa]s\b)\w+s\s+que\s+(?:viene|venía|sale|salía|llega|llegaba|suena|sonaba|aparece|existe|ocurre)n\b|"
    r"\bos\s+\w+n\b|\bsu\s+\w+\s+hac[ií]a\s+ti\b|\bUds?\b", re.IGNORECASE)
# «no puedo obligarlos», «que las embarace»: el inglés no nombra a otros, así que eran ellos y no se ha sabido cambiar
_LOS_SUELTO = re.compile(r"\w[aeiáéí]rl[oa]s\b|\bque\s+l[oa]s\s+(?!dos\b|tres\b|cuatro\b|que\b)\w*[aeoé]\b", re.IGNORECASE)


class _Duda(Exception):
    """La frase no se puede pasar entera a «vosotros» con seguridad."""


def _como(modelo: str, nueva: str) -> str:
    if len(modelo) > 1 and modelo.isupper():
        return nueva.upper()
    return nueva[:1].upper() + nueva[1:] if modelo[:1].isupper() else nueva


def _imperativo(inf: str, reflexivo: bool = False, pron: str = "") -> str:
    if reflexivo:
        if pron:
            raise _Duda("dos pronombres")
        if inf == "ir":
            return "idos"
        base = _sin_tildes(inf)[:-1]
        return (base[:-1] + "í" if base.endswith("i") else base) + "os"
    if inf in ("oír", "reír", "sonreír"):
        return inf[:-1] + "d" if not pron else _sin_tildes(inf)[:-1] + "d" + pron
    return inf[:-1] + "d" + pron


class _Frase:
    def __init__(self, texto: str, original: str) -> None:
        self.t = _TROZO.findall(texto)
        self.p = [i for i, x in enumerate(self.t) if _PALABRA.match(x)]     # posiciones de las palabras
        self.b = [self.t[i].lower() for i in self.p]
        self.nuevo: dict[int, str] = {}
        self.verbos: list[int] = []
        self.original = original
        self.objeto = bool(_OBJETO_EN.search(original))
        self.pronombre = "vosotras" if _FEMENINO.search(texto) or re.search(r"\byou girls\b", original, re.I) \
            else "vosotros"

    def corte(self, k: int) -> bool:
        """¿Hay un signo entre la palabra ``k-1`` y la ``k`` (o es la primera)?"""
        return k == 0 or any(_CORTE.search(x) for x in self.t[self.p[k - 1] + 1:self.p[k]])

    def antes(self, k: int) -> int | None:
        """La palabra anterior al verbo ``k`` saltando pronombres y adverbios de la misma cláusula."""
        while not self.corte(k):
            k -= 1
            if self.b[k] not in _CLITICOS and (self.b[k] not in _ADVERBIO or self.b[k] == "no"):
                return k
        return None

    def poner(self, k: int, nueva: str) -> None:
        self.nuevo[k] = _como(self.t[self.p[k]], nueva)

    # ------------------------------------------------------------------ ¿Quién hace la acción?
    def comprobar_sujeto(self, k: int) -> None:
        a = self.antes(k)
        if a is not None and self.b[a] == "no":
            a = self.antes(a)
        if a is not None:
            palabra = self.b[a]
            previas = []
            j = a
            while len(previas) < 3 and not self.corte(j):
                j -= 1
                previas.append(self.b[j])
            if palabra in ("gente", "cosas", "algunos", "algunas", "muchos", "otros", "otras"):
                raise _Duda("otro sujeto")
            if palabra.endswith("s") and palabra not in _GRUPO_ES and palabra != "ustedes" \
                    and _DETERMINANTE_PL & set(previas[:2]):
                raise _Duda("otro sujeto en plural")
            if palabra in ("chicos", "chicas") and previas and previas[0] in ("estos", "estas", "esos", "esas"):
                raise _Duda("estos chicos")
            if previas and previas[0] in ("y", "e") and self.t[self.p[a]][:1].isupper():
                raise _Duda("dos nombres")
            inicio = a
            while not self.corte(inicio):
                inicio -= 1
            if self.b[inicio] in _DETERMINANTE_PL and inicio < a and self.b[inicio + 1] not in _GRUPO_ES \
                    and not _VERBO_SUELTO.match(self.b[inicio + 1]) \
                    and not {"ustedes", "ambos", "ambas", "dos"} & set(self.b[inicio:k]):
                raise _Duda("otro sujeto al principio")
        clitico = self.b[k - 1] if k and not self.corte(k) else ""
        gerundio = k + 1 < len(self.b) and self.b[k + 1].endswith("ndo")
        if clitico == "te" or (clitico == "os" and gerundio):
            raise _Duda("«te»/«os» con un verbo en plural")          # «que te llamen», «os están mirando»: son otros
        if k > 1 and self.b[k - 1] == "que" and self.b[k - 2] in ("los", "las"):
            raise _Duda("«de las que dan envidia»")                  # relativo: habla de otros
        if self.sujeto_con_de(a):
            raise _Duda("el sujeto es «los recuerdos del pasado»")
        if _DURACION.match(" ".join(self.b[k:k + 3])):
            raise _Duda("«serán unos minutos»")
        sigue = self.b[k + 1] if k + 1 < len(self.b) and not self.corte(k + 1) else ""
        if k and not self.corte(k) and self.b[k - 1] == "se" and sigue.endswith("s") \
                and _IMPERSONAL.match(self.b[k]):
            raise _Duda("«se» impersonal")                           # «no se admiten turistas»
        if _DE_GUSTAR.match(sigue) and _INF_PRON.match(sigue):
            raise _Duda("suelen gustarles")
        if sigue in ("tu", "mi", "su", "el", "la") and _DETRAS_SUJETO.match(self.b[k]) and "y" in self.b[k + 2:]:
            raise _Duda("sujeto doble detrás")
        if k + 2 < len(self.b) and not self.corte(k + 1) and not self.corte(k + 2) \
                and self.b[k + 1] in _DETERMINANTE_PL and self.b[k + 2] not in _GRUPO_ES \
                and _DETRAS_SUJETO.match(self.b[k]):
            raise _Duda("sujeto detrás")

    def sujeto_con_de(self, a: int | None) -> bool:
        """«los ecos de la guerra llegan»: antes del verbo hay un plural con su complemento."""
        if a is None:
            return False
        for j in (a - 1, a - 2):
            if j > 0 and self.b[j] in ("de", "del") and not any(self.corte(x) for x in range(j, a + 1)):
                nombre = self.b[j - 1]
                return nombre.endswith("s") and self.b[j - 2] in _DETERMINANTE_PL | {"mientras"} \
                    and nombre not in _GRUPO_ES
        return False

    def pide_subjuntivo(self, k: int) -> bool | None:
        """True = subjuntivo («que vengáis»), False = orden («venid»), None = no se sabe."""
        a = self.antes(k)
        clitico = k > 0 and not self.corte(k) and self.b[k - 1] in _CLITICOS
        if a is not None and self.b[a] == "no":
            return True
        j = k
        while not self.corte(j):
            j -= 1
            if self.b[j] in _PIDE_SUBJUNTIVO:
                if self.b[j] == "que" and j and not self.corte(j) and self.b[j - 1] == "así":
                    break
                return True
        if clitico:
            return None
        if a is None or self.b[a] in _ANTES_IMPERATIVO or (self.b[a] == "que" and self.b[a - 1] == "así"):
            return False
        return None

    # ------------------------------------------------------------------ Verbos
    def verbo(self, k: int) -> bool:
        w = self.b[k]
        clitico = self.b[k - 1] if k and not self.corte(k) else ""
        if w not in _FORMAS and w not in _SUBJUNTIVO:
            return False
        if clitico in ("me", "te", "le", "les", "nos") and _DE_GUSTAR.match(w):
            return True                                              # «les gustan»: se queda
        self.comprobar_sujeto(k)
        if w in _FORMAS:
            self.poner(k, _FORMAS[w])
        else:
            segunda, inf = _SUBJUNTIVO[w]
            sub = self.pide_subjuntivo(k)
            if sub is None:
                raise _Duda("subjuntivo u orden")
            self.poner(k, segunda if sub else _imperativo(inf))
        self.verbos.append(k)
        if clitico == "se":
            self.poner(k - 1, "os")
        elif clitico in ("lo", "la", "los", "las") and k > 1 and not self.corte(k - 1) and self.b[k - 2] == "se":
            raise _Duda("se lo")
        return True

    def pegada(self, k: int) -> bool:
        """«siéntense» -> «sentaos», «díganme» -> «decidme»."""
        w = self.b[k]
        m = _ENCLITICA.match(w)
        if not m or not (m["se"] or m["pron"]):
            return False
        inf = _SUBJ_PLANO.get(_sin_tildes(m["verbo"]))
        if inf is None or not (_sin_tildes(w) != w or m["verbo"] in ("den", "ven")):
            return False
        self.poner(k, _imperativo(inf, bool(m["se"]), m["pron"] or ""))
        self.verbos.append(k)
        return True

    def con_pronombre(self, k: int) -> None:
        """«pueden irse» -> «podéis iros», «quiero veros», «están peleándose»."""
        w = self.b[k]
        m = _INF_PRON.match(w) or _GER_PRON.match(w)
        if not m:
            return
        pron = m["pron"]
        infinitivo = not m["raiz"].endswith("ndo")
        if infinitivo and _sin_tildes(m["raiz"] + "r") not in {_sin_tildes(x) for x in ("ir",)} | _INF_PLANOS:
            if pron in ("se", "les") and _sin_tildes(w) not in _NO_INFINITIVO:
                raise _Duda("infinitivo desconocido: " + w)
            return
        if pron == "se":
            cerca = [v for v in self.verbos if 0 < k - v <= 4 and not any(self.corte(j) for j in range(v + 1, k + 1))]
            if not cerca:
                if self.sujeto_es_uno(k):
                    return                                  # «uno de ustedes tiene que quedarse»
                raise _Duda("¿de quién es el «se»?")
        elif pron in ("los", "las") and not self.objeto and not self.a_vosotros_detras(k):
            return
        self.poner(k, m["raiz"] + ("ros" if infinitivo else "os"))

    def sujeto_es_uno(self, k: int) -> bool:
        """«uno/ninguno de ustedes … quedarse»: en la misma parte de la frase, el sujeto es uno solo."""
        j = k
        while not self.corte(j):
            j -= 1
            if self.b[j] == "ustedes" and j > 1 and not self.corte(j) and not self.corte(j - 1) \
                    and self.b[j - 1] == "de" and self.b[j - 2] in ("uno", "una", "ninguno", "ninguna"):
                return j == 2 or self.corte(j - 2) or self.b[j - 3] != "a"    # «a uno de ustedes» no es sujeto
        return False

    def a_vosotros_detras(self, k: int) -> bool:
        """«los atrapó a ustedes dos», «recogerlos a los dos», «¿qué le pasó a ustedes?»."""
        for j in range(k + 1, min(k + 5, len(self.b) - 1)):
            if self.corte(j):
                return False
            if self.b[j] == "a" and not self.corte(j + 1):
                fin = self.b[j + 1:j + 3]
                return fin[0] in ("ustedes", "ambos", "ambas") or fin in (["los", "dos"], ["las", "dos"])
        return False

    # ------------------------------------------------------------------ Pronombres y posesivos
    def pronombres(self) -> None:
        for k, w in enumerate(self.b):
            if k in self.nuevo:
                continue
            siguiente = self.b[k + 1] if k + 1 < len(self.b) and not self.corte(k + 1) else ""
            if w == "ustedes":
                self.poner(k, self.pronombre)
            elif w == "les" and siguiente:
                self.poner(k, "os")
            elif w in ("le", "los", "las") and siguiente and siguiente not in _GRUPO_ES \
                    and self.a_vosotros_detras(k):
                self.poner(k, "os")
            elif w in ("los", "las") and self.objeto and siguiente and siguiente not in _GRUPO_ES \
                    and k + 1 not in self.nuevo and _VERBO_SUELTO.match(siguiente):
                self.poner(k, "os")
            elif w in ("los", "las") and _VERBO_SUELTO.match(siguiente):
                raise _Duda("¿«los» sois vosotros?")
            elif w in ("su", "sus"):
                de_you, de_otro = _YOUR_EN.search(self.original), _DE_OTRO_EN.search(
                    _MUTUO_EN.sub("", self.original))
                if not siguiente:
                    raise _Duda("«su» suelto")
                if de_you and not de_otro:
                    self.poner(k, _vuestro(siguiente))
                elif not de_otro:
                    raise _Duda("¿de quién es el «su»?")
                elif de_you:
                    raise _Duda("«su» de varios")
            elif w in ("suyo", "suya", "suyos", "suyas", "consigo", "sí") and w != "sí":
                raise _Duda(w)


_NO_INFINITIVO = frozenset("detalles".split())
_INF_PLANOS = {_sin_tildes(x) for x in _INFINITIVOS}
# «los veo», «los dejaré»: solo formas muy corrientes, para no confundir «los» artículo con pronombre
_VERBO_SUELTO = re.compile(
    r"^(?:v(?:eo|i|eré|eremos|emos|imos)|dej(?:o|a|é|aré|aremos|amos|e|en)|quiero|queremos|odio|amo|necesito|"
    r"necesitamos|llev(?:o|aré|aremos|é)|ayud(?:o|aré|é|aremos)|esper(?:o|aré|amos)|acompañ(?:o|aré)|"
    r"conozco|conocí|llam(?:o|aré|é)|invit(?:o|aré|é)|present(?:o|aré|é)|escuch(?:o|é)|oí|encontr(?:é|aré)|"
    r"he|hemos|voy|vamos|había|puedo|podemos)$")
_FEM_SIN_A = re.compile(r"(?:ción|sión|dad|tud|umbre|ez)$")
_MASC_EN_A = frozenset("problema problemas día días tema temas sistema programa mapa plan planes drama".split())
_FEM_EN_O = frozenset("mano manos foto fotos moto motos".split())
_GENERO_FIJO = {"madre": "a", "padre": "o", "padres": "o", "madres": "a", "coche": "o", "coches": "o", "nombre": "o",
                "nombres": "o", "relación": "a", "lugar": "o", "noche": "a", "parte": "a", "culpa": "a", "clase": "a",
                "clases": "a", "hogar": "o", "viaje": "o", "amor": "o", "plan": "o", "planes": "o", "equipaje": "o",
                "jefe": "o", "llave": "a", "llaves": "a", "suerte": "a", "mente": "a", "mentes": "a", "gente": "a",
                "sangre": "a", "pies": "o", "pantalones": "o", "corazón": "o", "corazones": "o", "móvil": "o",
                "móviles": "o", "opinión": "a", "reunión": "a", "bebé": "o", "hotel": "o", "base": "a", "favor": "o", "habitación": "a", "piel": "a", "polla": "a", "pollas": "a"}


def _vuestro(sustantivo: str) -> str:
    plural = "s" if sustantivo.endswith("s") else ""
    if sustantivo in _GENERO_FIJO:
        genero = _GENERO_FIJO[sustantivo]
    elif sustantivo in _MASC_EN_A:
        genero = "o"
    elif sustantivo in _FEM_EN_O or _FEM_SIN_A.search(sustantivo) or re.search(r"(?:ciones|siones|dades)$", sustantivo):
        genero = "a"
    elif re.search(r"as?$", sustantivo):
        genero = "a"
    elif re.search(r"os?$", sustantivo):
        genero = "o"
    else:
        raise _Duda("género de " + sustantivo)
    return f"vuestr{genero}{plural}"


def _convertir(traduccion: str, original: str) -> str:
    f = _Frase(traduccion, original)
    if {"ellos", "ellas"} & set(f.b):
        raise _Duda("ellos")
    if _SIN_OS.search(traduccion):
        raise _Duda("«mirad a vosotros», «la grabó a ustedes»: haría falta rehacer la frase")
    if _ES_DE_OTROS.search(traduccion):
        raise _Duda("el plural es de otros")
    for k, w in enumerate(f.b):
        if f.verbo(k) or f.pegada(k):
            continue
        palabra = f.t[f.p[k]]
        if _PARECE_VERBO.search(w) and w not in _NO_VERBO and not (palabra[:1].isupper() and not f.corte(k)) \
                and re.search(rf"(?<!{_L}){re.escape(w)}(?!{_L})", original, re.IGNORECASE) is None:
            raise _Duda("verbo desconocido: " + w)
        if re.search(r"[áéíóú]\w*n(?:se|me|nos|l[aoe]s?)$", w):
            raise _Duda("orden desconocida: " + w)
    for k in range(len(f.b)):
        if k not in f.nuevo:
            f.con_pronombre(k)
    f.pronombres()
    for k, nueva in f.nuevo.items():
        f.t[f.p[k]] = nueva
    res = "".join(f.t)
    if _LOS_SUELTO.search(res):
        raise _Duda("queda un «los/las» que era de ustedes")
    # «los dos de vosotros» (calco de «the two of you») -> «vosotros dos»; «ambos vosotros» -> «los dos»
    res = re.sub(r"\b(?:los|las)\s+dos\s+de\s+(vosotr[oa]s)\b", lambda m: _como(m.group(0), m.group(1) + " dos"), res,
                 flags=re.IGNORECASE)
    return re.sub(r"\bamb([oa]s)\s+(?:de\s+)?vosotr[oa]s\b", lambda m: _como(m.group(0), f"l{m.group(1)} dos"), res,
                  flags=re.IGNORECASE)


def a_vosotros(traduccion: str, original: str) -> str:
    """Pasa la traducción de «ustedes» a «vosotros» si el inglés habla a varios con confianza y se puede hacer
    entera sin dudas; si no, la devuelve igual."""
    original = _CODIGOS.sub("", original or "").replace("\\n", "\n")
    if not traduccion or not habla_a_varios(original) or _TRATO_FORMAL_ES.search(traduccion):
        return traduccion
    if _OTRO_PLURAL_EN.search(_GRUPO_EN.sub("you", original)) or _NOMBRE_Y_NOMBRE_EN.search(original) \
            or _TODOS_EN.search(_VOCATIVO_EN.sub("", original)):
        return traduccion
    try:
        return _convertir(traduccion, original)
    except _Duda:
        return traduccion
