"""Frases hechas y palabrotas que el modelo traduce palabra por palabra (funciones puras).

"Busting my ass" no es "darme una patada en el culo" sino "matarme a trabajar"; "damn good" no es "maldita
buena" sino "buenísima"; "a hell of a race" no es "una carrera de mierda" sino "menuda carrera". Cada
modismo tiene:

- ``patron``: cuándo aparece en el inglés.
- ``sentido``: lo que significa en España. Si ``pista`` es True, entra en el GLOSARIO OBLIGATORIO de la
  frase (prevención: el modelo lo ve antes de traducir). Solo se ponen como pista los que el modelo falla
  casi siempre; los demás solo se comprueban (la clave de caché de esas frases no cambia).
- ``mal``: la traducción literal que delata el fallo. Si aparece, ``calcos`` lo avisa y el traductor
  reintenta con una nota (detección).
- ``bien``: (opcional) lo que TIENE que aparecer ("drop of blood" -> "gota").

Las frases de las pruebas son inventadas; los patrones salen de fallos vistos en juegos reales.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

__all__ = ["Modismo", "MODISMOS", "terminos", "calcos", "nota_reintento", "arreglar"]

_I = re.IGNORECASE
_POS = r"(?:my|your|his|her|our|their|yer|ur)"
_ELOGIO = (r"(?:hot|perfect|beautiful|gorgeous|amazing|awesome|incredible|great|good|sexy|tight|nice|lovely|"
           r"delicious|best|brilliant|cute|pretty|fine)")
# Lo que puede rodear una frase suelta sin cambiar su sentido: etiquetas ({i}, {w}), códigos (\C[2], \N[1]),
# comillas, asteriscos y puntos suspensivos al principio ("... Later, bro!").
_ANTES = r"(?:\{[^}]*\}|\\[A-Za-z]+(?:\[[^\]]*\]|<[^>]*>)?|[\s\"'‘’“”*(]|\.\.\.|…)*"
_DESPUES = r"(?:\{[^}]*\}|\\[A-Za-z]+(?:\[[^\]]*\]|<[^>]*>)?|[\s\"'’”*)])*"
# A quién se despide: [mc], \N[1], un nombre con mayúscula ("Later, Ana.") o un apelativo ("Later, bro.").
_VOCATIVO = (r"(?:\[\w+(?:[!.]\w+)*\]|\\[A-Za-z]+\[\d+\]|(?-i:[A-Z][\w'’-]*)(?:\s+(?-i:[A-Z][\w'’-]*))?|"
             r"bro|buddy|dude|man|guys|girls?|babe|kids?|sis|pal|mate|honey|sweetie|everyone|everybody|folks|"
             r"all|then)")

# "Fuck" de sexo frente a "fuck" de palabrota. Ante la duda se toma por sexo (no se avisa): solo se busca
# "follar" en frases donde el inglés maldice sin hablar de sexo ("I was fucking right", "the fucking car").
_SEXO_VOCAB = (r"\b(?:sex\w*|cocks?|dicks?|puss(?:y|ies)|cunts?|cum\w*|horny|naked|nude|tits|titties|boobs?|"
               r"nipples?|orgasm\w*|moan\w*|clit\w*|condoms?|penis|vagina|bang(?:s|ed|ing)?|rail(?:s|ed|ing)|"
               r"blowjobs?|handjobs?|bj|creampie|anal|threesome|sluts?|whores?|naughty|kinky|lewd|"
               r"inside\s+(?:me|you|her|him)|ride\s+(?:me|you|him|her|it)|in\s+(?:my|your|her|his)\s+(?:ass|mouth))\b")
_FUCK = r"fu+ck(?:s|ed|ing|in['’])?"
_FUCK_SEXO = (
    # con objeto: "fuck me", "fucking her", "fucked Ana", "fuck the first woman", "fuck [mc]"
    rf"\b{_FUCK}(?:\s|…|\.\.\.)+(?:me|you|ya|him|her|them|us|each\s+other|someone|somebody|anyone|anybody|everyone|"
    rf"every\w*|my|your|his|their|our|a|an|the|some|girls?|women|guys?|men)\b|"
    r"\b(?:is|was|were|are|am|be|been|['’]s|['’]re)\s+fucking\s+(?:that|this|those|these)\b|"
    r"\b(?:is|was|were|are|am|be|been|['’]s|['’]re)\s+fucking\s+(?=(?:in|on|at|for|all|like|again|while|when|every)\b)|"
    r"\b(?:who|that|women|girls|guys|men|people)\s+(?:\w+\s+){0,3}fucked\b(?!\s+(?:up|off|around))|"
    rf"\b{_FUCK}\s+(?:\[\w+\]|(?-i:[A-Z][a-z]))|"
    # sin objeto: "want to fuck", "let's fuck", "we fucked", "get fucked", "fucked like mad"
    r"\b(?:to|wanna|gonna|let['’]?s|lets|will|would|could|can|should|must|might|did|never|we|they|you|i|he|she)"
    r"\s+(?:\w+\s+)?fuck(?:s|ed)?\b(?!\s+(?:around|up|off|with|over|it|that|this|yourself|yourselves|himself|herself|"
    r"themselves))|"
    r"\b(?:get|gets|got|getting|be|been|being)\s+fucked\b(?!\s+up)|"
    # "fuck hard", pero no "that/so/too fucking hard": ahí "fucking" solo refuerza ("This lid shouldn't be that
    # fucking hard to open" -> "tan difícil de follar")
    r"(?<!\bthat\s)(?<!\bso\s)(?<!\btoo\s)(?<!\bhow\s)(?<!\bvery\s)(?<!\bthis\s)"
    rf"\b{_FUCK}\s+(?:like|hard|harder|deeper|rough|senseless|silly|all\s+night)\b|"
    # sustantivo: "a good fuck", "fuck buddy", "hate-fucked", "much fucking", "start fucking!"
    r"\b(?:good|great|quick|amazing|luxurious)\s+fuck\b|\bfuck[\s-]*(?:buddy|buddies|toy|doll|boy|girl|fest)\w*|"
    r"\bhate[\s-]fuck\w*|\b(?:much|more|less|some|any|good|great|love|enjoy|about|without)\s+fucking\b|"
    r"\b(?:start|stop|keep|go|be|been|was|were|are|is|am|['’]re)\s+fucking\b(?=\s*(?:[,.!?…\[{]|$))|"
    # más formas de sexo que daban avisos falsos en un juego ("FUCK MEEE!", "feel like fucking", "end up fucking",
    # "no longer fucking", "good of a fuck", "fucking these girls", "be thoroughly fucked", "shit and fuck")
    r"\bfu+ck\s+me{2,}\b|\b(?:feel|felt|feeling|feels)\s+like\s+fucking\b|\b(?:end|ends|ended|ending)\s+up\s+"
    r"fucking\b|\bno\s+longer\s+fucking\b|\bof\s+an?\s+fuck\b|\bfucking\s+(?:these|those)\s+(?:girls?|women|guys?|"
    r"men|chicks)\b|\b(?:get|gets|got|getting|be|been|being)\s+\w+ly\s+fucked\b(?!\s+up)|"
    r"\b(?:and|or)\s+fuck\b(?=\s*(?:more\b|[.!?…]|$))|\bfuck\s+(?:this|that|her|my|your)\s+(?:ass|pussy|cunt|mouth|tits)\b")
_LIO = r"\b(?:mess|chaos|fuss|ruckus|commotion|racket|shitshow|clusterfuck)\b"


@dataclass(frozen=True)
class Modismo:
    clave: str                  # cómo aparece en el glosario ("busting my ass")
    patron: re.Pattern          # en el inglés
    sentido: str                # lo que significa en España
    mal: re.Pattern | None = None   # traducción literal que delata el fallo
    bien: re.Pattern | None = None  # lo que tiene que aparecer en la traducción
    pista: bool = False         # ¿se pone en el glosario de la frase antes de traducir?


def _re(patron: str) -> re.Pattern:
    return re.compile(patron, _I)


MODISMOS: tuple[Modismo, ...] = (
    Modismo("busting my ass", _re(rf"\bbust(?:s|ed|ing)?\s+{_POS}\s+(?:ass|butt|balls|hump)\b"),
            "matarse a trabajar, dejarse la piel (no es una patada)",
            mal=_re(r"\bpatadas?\b"), pista=True),
    # "So you want it rough?" -> "¿quieres que sea difícil?"; "be rough with me" -> "sé grosero"
    Modismo("rough (sexo o trato físico)", _re(r"\b(?:want|wants|wanted|like|likes|liked|love|loves|loved)\s+"
                                               r"(?:it|me\s+to\s+be|you\s+to\s+be)\s+(?:(?:a\s+little|a\s+bit)\s+)?"
                                               r"rough(?:er)?\b|\brough\s+sex\b|\brough\s+with\s+(?:me\b|my\s+body)"),
            "duro, brusco, a lo bruto (con fuerza, en el sexo)",
            mal=_re(r"\bdif[ií]cil|\bgroser"), pista=True),
    # "As much as it needs to happen, I don't want..." -> "Cuanto más necesaria sea, no quiero..."
    Modismo("as much as (aunque)", _re(r"\bas\s+much\s+as\s+(?:i|it|you|we|he|she|they)\b[^.!?]*,"),
            "aunque..., por mucho que...", mal=_re(r"\bcuanto\s+más\b")),
    Modismo("kick your ass", _re(rf"\bkick(?:s|ed|ing)?\s+{_POS}\s+(?:\w+\s+)?(?:ass|butt)\b"),
            "darle una paliza a alguien", mal=_re(r"\bpatadas?\s+en\s+(?:el|tu|su|mi)\s+culo\b")),
    Modismo("kick ass", _re(r"\bkick(?:s|ed|ing)?[\s-]+(?:some\s+)?ass\b"),
            "arrasar, ser la leche (en positivo)", mal=_re(r"\bpatadas?\s+(?:en\s+el\s+)?culo")),
    Modismo("damn good", _re(r"\b(?:damn(?:ed)?|fucking|bloody)\s+(?:good|well|fine|great)\b"),
            "buenísimo, de puta madre, jodidamente bueno",
            # "She's a damn good mechanic" -> "mecánica de mierda": dice lo contrario (mo-02)
            mal=_re(r"\bmaldit[oa]s?\s+(?:buen[oa]?s?|bien|gran(?:de)?s?|mejor(?:es)?)\b|\bde\s+mierda\b"),
            pista=True),
    Modismo("a hell of a", _re(r"\bhell\s+of\s+an?\b"),
            "menudo/menuda..., un ... de la leche (en positivo, no 'de mierda' ni 'demoníaco')",
            mal=_re(r"\bdemon[ií]ac[oa]s?\b|\bde\s+mierda\b|\bmaldit[oa]s?\s+buen"),
            pista=True),
    Modismo("fucking (en positivo)", _re(rf"\bfucking\s+{_ELOGIO}\b|\b{_ELOGIO}\s+fucking\b"),
            "puto/jodidamente en positivo ('su puto cuerpo perfecto'), nunca 'de mierda'",
            mal=_re(r"\bde\s+mierda\b"), pista=True),
    Modismo("fuck! (exclamación)", _re(r"^(?:\{[^}]*\}|[^\w{])*(?:(?:oh|ah|aw|ugh),?\s+)?(?:fu+cking\s+)?fu+ck"
                                       r"(?:ing\s+hell|ing\s+fuck)?(?:\{[^}]*\}|[^\w{])*$"),
            "¡Joder! (exclamación, no es una orden)",
            mal=_re(r"\bf[oó]ll\w*|\bc[oó]g\w*|\bc[oó]j(?!ones)\w*|\bmamad\w*"),
            # "FUUUCK!" -> "¡FUEEERROOOO!": sin ninguna palabrota de España también es un fallo
            bien=_re(r"\bjod\w*|\bmierd\w*|\bhostia\w*|\bco[ñn]o+\b|\bme\s+cago\b|\bmaldit[oa]\b|\bmaldici[oó]n\b|"
                     r"\bputa\b|\bostra+s\b"),
            pista=True),
    Modismo("holy fuck", _re(r"\bholy\s+(?:fu+ck\w*|shit+|crap)\b"), "¡Hostia!, ¡Joder!, ¡La hostia!",
            mal=_re(r"\bsant[oa]s?\s+(?:puta|mierda|joder)\w*|\bsagrad[oa]\s+mierda\b"), pista=False),
    # "Fuck yes!" -> "¡Sí mierda!" (58 de 91 en un juego): se arregla en código a "¡Joder, sí!"
    Modismo("fuck yes", _re(r"\bfu+ck(?:ing)?[\s,!.]+(?:yes+|yeah+|yea|yep)\b"), "¡Joder, sí!, ¡Sí, joder!, ¡Y tanto!",
            mal=_re(r"\bf[oó]ll\w*[\s,!¡.]*s[ií]+\b|\bs[ií]\W{0,3}mierda\b|\bmierda\W{0,3}s[ií]\b"), pista=True),
    Modismo("fuck my life", _re(r"\bfuck\W+my\W+life\b|\bfml\b"), "¡Qué asco de vida!, ¡Mi vida es una mierda!",
            mal=_re(r"\b(?:mierda|joder)\W+(?:de\s+)?mi\W+vida\b"), pista=True),
    Modismo("fuck you (insulto)", _re(r"\bfuck\s+you\b"), "¡Que te jodan!, ¡Vete a la mierda!",
            mal=_re(r"\bjoder\s+a\s+ti\b")),
    Modismo("go fuck yourself", _re(r"\b(?:go\s+)?fuck\s+(?:yourself|yourselves|himself|herself|themselves|off)\b"),
            "vete a la mierda, que te jodan, que le den",
            mal=_re(r"\bc[oó]g\w*|\bcoj\w*|\bf[oó]ll\w*|\ba\s+s[ií]\s+mism[oa]\b"),
            pista=True),
    # "fucked this whole thing up"; no "shut the fuck up" ni "fucking me close up"
    Modismo("fuck up", _re(rf"(?<!\bthe\s)\b{_FUCK}\s+(?:(?:it|this|that|these|those|things?|everything|me|you|him|her|"
                           r"us|them|my|your|his|our|their|the|a|an|whole|entire|stuff|plan|job|life)\s+){0,3}up\b|"
                           r"(?<!\bthe\s)\bfuck[\s-]?ups?\b"),
            "cagarla, joderla, joder algo ('fucked up' = jodido, hecho polvo; no es sexo)",
            mal=_re(r"\bf[oó]ll\w*"), pista=True),
    Modismo("eye-fucking", _re(r"\beye[\s-]?fuck\w*|\bfuck\w*\s+(?:\w+\s+){0,3}with\s+(?:her|his|their|your|my)\s+eyes\b"),
            "comerse con los ojos (a alguien)", mal=_re(r"\bf[oó]ll\w*"), pista=True),
    Modismo("fuck around", _re(rf"\b{_FUCK}\s+around\b"),
            "hacer el tonto, perder el tiempo, tontear (si habla de sexo: acostarse con cualquiera)", pista=True),
    # "Fuck" de palabrota (sin sexo en la frase) traducido "follar" o "follón": "I was fucking right" ->
    # "Yo estaba follando", "the fucking desert" -> "el follón del desierto", "Fucking do it!" -> "¡Fóllalo!".
    Modismo("fuck (palabrota, no sexo)",
            re.compile(rf"^(?!.*{_SEXO_VOCAB})(?!.*(?:{_FUCK_SEXO}))(?!.*{_LIO})(?=.*\bfu+ck)", re.I | re.S),
            "aquí 'fuck/fucking' es una palabrota, no sexo: 'joder', 'puto/a' (delante del nombre), 'de los "
            "cojones' o nada; nunca 'follar' ni 'follón'",
            mal=_re(r"\bf[oó]ll\w*")),
    Modismo("fucking + verbo", _re(r"\b(?:fucking|fuckin['’]?)\s+(?:kill|hate|murder|destroy|end|hurt|smash|punch|"
                                   r"beat|break|ruin|strangle)\w*"),
            "intensificador ('lo mato, te lo juro', 'lo odio, joder'); 'de puta madre' es 'genial'",
            mal=_re(r"\bde\s+puta\s+madre\b")),
    Modismo("asshole", re.compile(r"^(?!.*\b(?:son\s+of\s+a|sonofa|motherfuck\w*|bastards?)\b)(?=.*\bassholes?\b)",
                                  re.I | re.S),
            "gilipollas, capullo, cabrón (no 'hijo de puta' ni 'puta')",
            mal=_re(r"\bhij[oa]s?\s+de\s+puta\b|\bputa\b|\bputas\b"), pista=True),
    Modismo("can't be fucked", _re(r"\bcan['’]?t\s+be\s+(?:fucked|bothered|arsed|assed)\b"),
            "no tener ganas de, pasar de ('paso de correr ahora')",
            mal=_re(r"\bc[oó]gid[oa]\b|\bfollad[oa]\b|\bmolestad[oa]\b"), pista=True),
    Modismo("shut it", _re(r"\bshut\s+it\b"), "cállate (ya), corta el rollo", mal=_re(r"\bc[aá]llalo\b")),
    Modismo("not at all", _re(r"\bnot\s+at\s+all\b"),
            "para nada, en absoluto (sin 'no' detrás)", mal=_re(r"\ben\s+absoluto,?\s+no\b|\bno\s+en\s+todo\b")),
    Modismo("every last drop", _re(r"\b(?:every|each|last|single)\s+(?:last\s+|single\s+)?drops?\s+of\b|\bdrops?\s+of\s+(?:my|your|his|her|their|our|blood|water|sweat|rain|cum)\b"),
            "gota (de sangre, de agua...)", bien=_re(r"\bgot(?:a|as|ita|itas)\b"), pista=True),
    Modismo("pain in the ass", _re(r"\bpain\s+in\s+(?:the|my|your|his|her)\s+(?:ass|butt|neck|arse)\b"),
            "un coñazo, un grano en el culo, un pesado",
            mal=_re(r"\bdolor\s+(?:en|de)\s+(?:el|mi|tu|su)\s+(?:culo|trasero|cuello)\b")),
    Modismo("my bad", _re(r"\bmy\s+bad\b"), "culpa mía, error mío", mal=_re(r"\bmi\s+mal[oa]?\b")),
    # "It's not like that" (niega lo que el otro insinúa): el modelo puso "No es así de fácil" en 7 de 40
    # frases de un juego, aunque el inglés no habla de nada fácil.
    Modismo("it's not like that",
            re.compile(r"^(?!.*\b(?:easy|easier|simple|simpler)\b).*\bnot\s+like\s+that\b", _I),
            "no es eso, no es lo que piensas, no es lo que parece",
            mal=_re(r"\bas[ií]\s+de\s+f[aá]cil\b|\bno\s+es\s+como\s+eso\b")),
    # "rack" del cuerpo ("nice rack", "her rack") son las tetas, no la cadera ni la barriga.
    Modismo("rack (tetas)",
            _re(rf"\b(?:nice|good|great|best|better|glorious|amazing|huge|big|perfect|that|an?|{_POS}|"
                r"[A-Z]\w+['’]s)\s+rack\b(?!\s+of\b)"),
            "tetas, delantera (parte del cuerpo)",
            mal=_re(r"\bcaderas?\b|\bpanzas?\b|\bbarrigas?\b")),
    # Bloque de calcos de conversación (contados en un juego de 34 000 frases: "Lo aprecio" 45, "te escucho"
    # 21, "buen punto" 17, "medio raro" 27...). Los que tienen arreglo seguro están también en ``arreglar``.
    Modismo("I appreciate it", _re(r"\bappreciat(?:e|es|ed)\s+(?:it|that|this|you|everything|all)\b"),
            "agradecer ('te lo agradezco', 'gracias'), no 'apreciar'",
            mal=_re(r"\blo\s+aprecio\b|\baprecio\s+(?:mucho\s+|de\s+verdad\s+|realmente\s+)?(?:que|eso|esto)\b|"
                    r"\bte\s+aprecio\s+(?:que|por)\b|\blo\s+apreciamos\b")),
    Modismo("I hear you", _re(r"\bi\s+hear\s+you(?=\s*(?:$|[.,!?…~—-]))"),
            "te entiendo, ya te entiendo (no es 'te escucho')", mal=_re(r"\b(?:te|lo|la|os)\s+escucho\b")),
    Modismo("you never know", _re(r"\byou\s+never\s+know\b"), "nunca se sabe", mal=_re(r"\bnunca\s+sabes\b")),
    Modismo("good point", _re(r"\bgood\s+point\b"), "bien visto, tienes razón, buena observación",
            mal=_re(r"\bbuen\s+punto\b")),
    Modismo("my pleasure", _re(r"(?:^\W*|\b(?:it['’]?s|it\s+is|it\s+was|was|all|the)\s+)my\s+pleasure\b(?=\s*(?:$|[.,!…]))"),
            "un placer, no hay de qué", mal=_re(r"(?<!\bpara\s)\bmi\s+placer\b")),
    Modismo("medium rare", _re(r"\bmedium[\s-]+rare\b"), "poco hecho (la carne)",
            mal=_re(r"\bmedi[oa]\s+rar[oa]s?\b|\bmedi[oa]\s+crud[oa]\b"), pista=True),
    Modismo("spoilsport", _re(r"\bspoil\s*-?\s*sports?\b"), "aguafiestas", bien=_re(r"\baguafiestas\b"), pista=True),
    Modismo("can't wait to", _re(r"\bcan['’]?t\s+wait\s+(?:to|for|until|till)\b"),
            "estar deseando, morirse de ganas de, qué ganas de (no 'no puedo esperar por')",
            mal=_re(r"\bno\s+(?:puedo|puedes|puede|podemos|podéis|pueden)\s+esperar\s+(?:por|para|a)\b"), pista=True),
    # "Not sure what else I can tell you" / "That's all I can tell you" sí es "decirte"
    Modismo("I can tell", _re(r"(?<!what\s)(?<!else\s)(?<!all\s)\bi\s+can\s+tell\b(?!\s+(?:you|him|her|them|everyone|anyone|people)\s+"
                              r"(?:that|this|plainly|something|what|about|how|why|a|the)\b)"),
            "se nota, ya se ve, ya lo veo", mal=_re(r"\bpuedo\s+(?:decir(?:te|le|lo|os)?|verlo)\b")),
    Modismo("make it happen", _re(r"\bmake\s+(?:it|that|this)\s+happen\b"), "conseguirlo, hacerlo realidad",
            mal=_re(r"\b(?:hac|har)\w*\s+suceder\b|\bhacerlo\s+suceder\b")),
    Modismo("my lips are sealed", _re(r"\blips\s+are\s+sealed\b"), "seré una tumba, no diré nada",
            mal=_re(r"\bsellad[oa]s\b")),   # la pista no bastaba (banco cc-16): se arregla en código
    Modismo("I owe you", _re(r"\bowe\s+you\s+(?:for|one|big)\b"), "te debo una", mal=_re(r"\bte\s+debo\s+por\b")),
    # "every last drop of cum" -> "cada soltar de semen" (3 veces en un juego): se arregla también en código
    # y "Every. Last. Drop." (partida con puntos) -> "Cada soltar de semen"
    Modismo("every last drop", _re(r"\bevery\W+(?:last\W+|single\W+)?drop\b"), "hasta la última gota",
            mal=_re(r"\bcada\W+soltar\b")),
    # "She licks up every last drop" -> "Se la traga todo": sin la gota
    Modismo("every last drop (sin la gota)", _re(r"\bevery\W+(?:last|single)\W+drop\b"), "hasta la última gota",
            bien=_re(r"\bgot(?:a|as|ita|itas)\b")),
    Modismo("what was that about", _re(r"\bwhat\s+was\s+that\s+(?:all\s+)?about\b"),
            "¿a qué ha venido eso?, ¿y eso?", mal=_re(r"\bse\s+trataba\s+eso\b|\bde\s+qu[eé]\s+se\s+trataba\b")),
    Modismo("break a leg", _re(r"\bbreak\s+a\s+leg\b"), "mucha suerte",
            mal=_re(r"\bromp\w*\s+(?:una|la)\s+pierna\b"), pista=True),
    Modismo("screw it", _re(r"\bscrew\s+(?:it|that|this)\b"), "a la mierda, que le den",
            mal=_re(r"\batornill\w*|\btornillo")),
    Modismo("I'm screwed", _re(r"\b(?:I['’]m|we['’]re|you['’]re|he['’]s|she['’]s|they['’]re|so|totally|completely)\s+screwed\b"),
            "estar jodido", mal=_re(r"\batornillad\w*")),
    Modismo("out of my league", _re(rf"\bout\s+of\s+{_POS}\s+league\b"),
            "demasiado para mí/ti, no estar a su altura", mal=_re(r"\bligas?\b")),
    Modismo("are you kidding me", _re(r"\bkidding\s+me\b|\byou\s+kidding\b"),
            "¿me tomas el pelo?, ¿en serio?", mal=_re(r"\bniñ[oa]s?\b|\bbromeando\s+conmigo\b")),
    Modismo("pissed off", _re(r"\bpiss(?:ed|es|ing)?\s+(?:\w+\s+)?off\b|\bpissed\b(?!\s+(?:on|in|myself|himself|herself))"),
            "cabreado, mosqueado, cabrear ('piss off' a secas = lárgate)", mal=_re(r"\bmead[oa]\b|\borina\w*|\bmeó\b")),
    Modismo("blow my mind", _re(rf"\bblow\w*\s+{_POS}\s+mind\b|\bmind[\s-]+blowing\b"),
            "alucinar, flipar, dejar sin palabras", mal=_re(r"\bexplot\w*\s+(?:la|mi|tu|su)\s+mente\b|\bsopl\w*")),
    # "Try harder" es esforzarse más; el modelo puso "intentar más duro" o "tan duro" (5 de 18 en un juego).
    # Solo se comprueba (sin pista: acierta casi siempre) y ``arreglar`` cambia las formas fijas.
    Modismo("try harder", _re(r"\b(?:try|tries|tried|trying)\s+" + r"(?:(?:so|too|very|really|real|extra|even|much|"
                              r"any|a\s+(?:little|bit|lot))\s+)*hard(?:er|est)?\b"),
            "esforzarse (más), poner más empeño, intentarlo con más ganas",
            mal=_re(r"\bint[eé]nt\w*(?:\s+(?!(?:ser|estar|parecer|sonar|verte|verse|mostrarte|mostrarse|ponerte|"
                    r"ponerse|volverte|volverse)\b)[^\s.,;:!?¡¿…]+){0,3}?\s+(?:(?:m[aá]s|tan|muy)\s+)?"
                    r"dur(?:[oa]s?|amente)\b")),
    # "Teo found out the hard way" -> "Teo lo descubrió de la dura manera": es "por las malas". Solo al final de una
    # oración ("We took the hard way up the hill" es un camino de verdad).
    Modismo("the hard way", _re(r"\bthe\s+hard\s+way\b(?=\s*(?:[.!?,…;:)~*\"”'’-]|$|or\b|and\b))"),
            "por las malas, a base de palos",
            mal=_re(r"\b(?:dur[oa]|dif[ií]cil)\s+(?:manera|forma|camino|modo)\b|"
                    r"\b(?:manera|forma|camino|modo)\s+(?:dur[oa]|dif[ií]cil)\b")),
    # Respuesta a "gracias": el modelo la tradujo mal 9 de cada 10 veces ("Eres bienvenida", "Está bien",
    # "¡Bienvenido!"). Solo cuenta si detrás viene un signo o el final ("You're welcome, Ana."): "You're
    # welcome to stay" y "You're always welcome here" sí son "bienvenido".
    Modismo("you're welcome", _re(r"\byou(?:['’]re|\s+are)\s+(?:so\s+|very\s+|most\s+|more\s+than\s+)?welcome\b"
                                  r"(?=\s*(?:$|[.!?,~…\"'’”*{\\\-—]))"),
            "de nada, no hay de qué (respuesta a 'gracias'; no es 'bienvenido')",
            bien=_re(r"\bde\s+nada\b|\bno\s+hay\s+(?:de|por)\s+qu[eé]\b|\bcuando\s+quieras\b|\bun\s+placer\b|"
                     r"\bcon\s+(?:mucho\s+)?gusto\b|\bfaltar[ií]a\s+m[aá]s\b|\bpara\s+(?:eso|servir\w*)\b|"
                     r"\bno\s+es\s+nada\b"),
            pista=True),
    # "Later." / "Later, bro!" como frase entera es una despedida; el modelo pone casi siempre "Después".
    # No cuenta "Later..." (salto de tiempo: "Más tarde..."), "Later?" ni "Later today".
    Modismo("later (despedida)",
            _re(rf"^{_ANTES}(?:(?:ok(?:ay)?|alright|all\s+right|right|yeah|yep|well|anyway|cool|bye)[,.!]*\s+)?"
                rf"later,?\s*(?:{_VOCATIVO}\s*)?(?:!+|\.(?!\.)|~)?{_DESPUES}$"),
            "Hasta luego, Nos vemos, Luego (no es 'Después')",
            mal=_re(r"\bdespu[eé]s\b|\bdesp[ií]d\w*"),
            bien=_re(r"\bluego\b|\bnos\s+vemos\b|\bm[aá]s\s+tarde\b|\badi[oó]s\b|\bchao\b|"
                     r"\bhasta\s+(?:pronto|la\s+vista|otra|ma[ñn]ana)\b"),
            pista=True),
)

# Para arreglar en código lo que los reintentos no arreglan (ver ``arreglar``).
_LATER = next(m for m in MODISMOS if m.clave == "later (despedida)")
_WELCOME = next(m for m in MODISMOS if m.clave == "you're welcome")
_LATER_SIN_NADA = _re(rf"^{_ANTES}later\.?{_DESPUES}$")       # "Later." a secas: despedida o "¿cuándo?"
_DESPUES_SUELTO = re.compile(r"\b([Dd])espu[eé]s\b(?!\s+de\b)")
_SOLO_WELCOME = _re(rf"^{_ANTES}(?:\w+[.!]+\s+)?you(?:['’]re|\s+are)\s+(?:so\s+|very\s+|most\s+)?welcome,?\s*"
                    rf"(?:{_VOCATIVO}\s*)?[.!]*{_DESPUES}$")
# Inicio de frase: principio, tras . ! ? … o tras ¡, comillas, etiquetas y códigos.
# También tras una coma o una acotación ("En cualquier caso, eres bienvenida", "*risita* Eres bienvenido").
_INICIO = r"(?:^|(?<=[.!?…¡\"'“‘*}\]>])|(?<=[.!?…,*]\s))"
_ERES_BIENVENIDO = re.compile(
    _INICIO + r"(?:(?:t[uú]|usted)\s+)?(?:eres|es|est[aá]s|est[aá]n?|te\s+est[aá]s)\s+(?:muy\s+)?bienvenid[oa]s?\b",
    re.IGNORECASE)
_BIENVENIDO_SOLO = re.compile(_INICIO + r"(?:bienvenid[oa]s?|est[aá]\s+bien)\b(?=\s*[,.!…]|\s*$)", re.IGNORECASE)
# "FUCK!" / "{b}FUUUCK!" como frase entera (sin "oh", "fucking hell"...): la única palabra es la palabrota
_EXCLAMACION = next(m for m in MODISMOS if m.clave == "fuck! (exclamación)")
_FUCK_SOLO = _re(r"^(?:\{[^}]*\}|[^\w{])*(fu+ck)((?:\{[^}]*\}|[^\w{])*)$")
_ETIQUETA = re.compile(r"\{[^}]*\}")
# Acotación que abre o cierra la línea: "*loud moan* FUUUCK!", "FUUUUCK! *grunt*"
_ACOT_DELANTE = re.compile(r"^\s*(\*[^*\n]+\*)\s*(\S.*?)\s*$", re.S)
_ACOT_DETRAS = re.compile(r"^\s*(.*?\S)\s*(\*[^*\n]+\*)\s*$", re.S)
# "¡JODER PIERDA EL…!": palabras pegadas a la exclamación que el inglés no dice
_JODER_CON_COLA = _re(r"\bjode+r\s+[^\W\d_]")
# "OH, GOD!" -> "¡OH DIO!"
_OH_DIO = _re(r"\b(oh,?\s+dio)\b(?=\s*(?:[!?.,…]|$))")
# "It's not like that" -> "No es así de fácil" / "no es como eso": el reintento no lo arregla (el modelo lo repite)
_NO_ES_ASI = next(m for m in MODISMOS if m.clave == "it's not like that")
_ASI_DE_FACIL = re.compile(r"\b([Nn])o\s+es\s+(?:as[ií]\s+de\s+f[aá]cil|como\s+eso)\b")


def _joder_como(original: str) -> str | None:
    """"FUUUCK!" -> "¡JODEEER!", "Fuck..." -> "Joder...", "fuck?!" -> "¡¿joder?!" (None si no es la exclamación
    sola). Tantas "e" como "u" tiene el inglés si la alarga, y en mayúsculas si el inglés va en mayúsculas."""
    m = _FUCK_SOLO.search(original)
    if not m:
        return None
    palabra, detras = m.group(1), _ETIQUETA.sub("", m.group(2))
    us = len(palabra) - 3
    joder = "jod" + ("e" * us if us > 1 else "e") + "r"
    if palabra.isupper():
        joder = joder.upper()
    elif palabra[0].isupper():
        joder = joder.capitalize()
    signos = re.sub(r"[^!?.…]", "", detras)
    abrir = "".join("¡" if c == "!" else "¿" for c in reversed(signos) if c in "!?")
    return abrir + joder + signos


def _arreglar_exclamacion(original: str, traduccion: str) -> str:
    """La exclamación sola mal traducida ("¡MAMADA!", "¡FUEEERROOOO!") pasa a "¡Joder!". Las etiquetas de la
    traducción ({b}, {/i}) se conservan: las de apertura delante y las de cierre detrás."""
    for patron, delante in ((_ACOT_DELANTE, True), (_ACOT_DETRAS, False)):
        en, es = patron.match(original), patron.match(traduccion)
        if en and es:
            i, j = (2, 1) if delante else (1, 2)
            resto = _arreglar_exclamacion(en.group(i), es.group(i))
            if resto == es.group(i):
                return traduccion
            return f"{es.group(j)} {resto}" if delante else f"{resto} {es.group(j)}"
    joder = _joder_como(original)
    if joder is None or (_EXCLAMACION.bien.search(traduccion) and not _EXCLAMACION.mal.search(traduccion)
                         and not _JODER_CON_COLA.search(traduccion)):
        return traduccion
    m = re.match(r"^((?:\{[^}]*\}|[\s\"'‘’“”*])*)(.*?)((?:\{[^}]*\}|[\s\"'‘’“”*])*)$", traduccion, re.S)
    antes, medio, despues = m.group(1), m.group(2), m.group(3)
    etiquetas = _ETIQUETA.findall(medio)
    apertura = "".join(e for e in etiquetas if not e.startswith("{/"))
    cierre = "".join(e for e in etiquetas if e.startswith("{/"))
    return f"{antes}{apertura}{joder}{cierre}{despues}"


def _como(modelo: str, nueva: str) -> str:
    """``nueva`` con las mayúsculas de ``modelo`` (todo mayúsculas, primera mayúscula o nada)."""
    letras = [c for c in modelo if c.isalpha()]
    if len(letras) > 1 and all(c.isupper() for c in letras):
        return nueva.upper()
    if modelo[:1].isupper():
        return nueva[:1].upper() + nueva[1:]
    return nueva


def _cambiar(patron: re.Pattern, nueva, texto: str) -> str:
    """Sustituye conservando las mayúsculas. ``nueva`` es texto o una función que recibe el Match."""
    return patron.sub(lambda m: _como(m.group(0), nueva(m) if callable(nueva) else nueva), texto)


def _solo(texto: str) -> str:
    """El texto visible sin etiquetas, para comparar frases enteras ("{i}Got it." -> "Got it.")."""
    return _ETIQUETA.sub("", texto).strip()


# Frases enteras con su arreglo: (inglés entero, traducción entera mala, traducción buena)
_FRASES_ENTERAS = (
    (_re(r"^\W*(?:ok(?:ay)?,?\s+)?got\s+it\.$"), _re(r"^lo\s+tengo$"), "entendido"),
    (_re(r"^\W*nope[.!]*$"), _re(r"^paso$"), "no"),
    (_re(r"^\W*(?:do\s+)?you\s+think(?:\s+so)?\?+$"), _re(r"^crees(?:\s+que\s+s[ií])?$"), "tú crees"),
    (_re(r"^\W*well\?+$"), _re(r"^bien$"), "y bien"),
    (_re(r"^\W*deal[.!]*$"), _re(r"^trato$"), "trato hecho"),
    (_re(r"^\W*(?:sort|kind)\s+of[.…]*$"), _re(r"^as[ií]\s+es$"), "más o menos"),
    (_re(r"^\W*good\s+point[.!]*$"), _re(r"^buena\s+idea$"), "bien visto"),
)
# "Uh-huh", "Mm-hmm", "Mhm" (sí); no los gemidos largos sin guion ("MMmmhmmm", "MMMmmm Hmmmmm!")
_UH_HUH = _re(r"^\W*(?:uh[\s-]?huh+|m{1,3}[\s-]h?m{1,4}|mhm|uh[\s-]?hum+)[.!…~]*$")
_RUIDO_M = re.compile(r"(?<![{\w])[MmHhUu]+(?:[\s-]+[MmHhUu]+)*(?![\w}])")
_SOLO_RUIDO_M = _re(r"^\W*(?:mm+|m+[\s-]*(?:m+|h+m+|huh|hum+))\W*$")

_FUCK_YES = next(m for m in MODISMOS if m.clave == "fuck yes")
_SI_MIERDA = _re(r"\bs[ií](?:\s*,?\s*)mierda\b|\bmierda(?:\s*,?\s*)s[ií]\b")
_MI_VIDA = _re(r"\b(?:mierda|joder)\W+(?:de\s+)?mi\W+vida\b")
_JODER_A_TI = _re(r"\bjoder\s+a\s+ti\b")
_APRECIO_TE = _re(r"\bte\s+aprecio\b(?=\s+(?:que|por)\b)")
_APRECIO_LO = _re(r"\blo\s+aprecio\b")
_APRECIO_SOLO = _re(r"\baprecio\b(?=\s+(?:mucho\s+|de\s+verdad\s+|realmente\s+)?(?:que|eso|esto)\b)")
_APRECIAMOS = _re(r"\blo\s+apreciamos\b")
_ESCUCHO = _re(r"\b(te|lo|la|os)\s+escucho\b")
# "Nunca sabes." / "Nunca sabes lo que..." -> "Nunca se sabe..."; no "Nunca sabes tu suerte"
_NUNCA_SABES = _re(r"\bnunca\s+sabes\b(?=\s*(?:[,.!?…;:]|$)|\s+(?:lo|qué|cuándo|cómo|si|dónde|quién|cuál|cuánto)\b)")
_TIENES_BUEN_PUNTO = _re(r"\b(tienes|haces|has\s+hecho|tiene|hace|ha\s+hecho)\s+(?:un\s+)?(?:muy\s+)?buen\s+punto\b")
_BUEN_PUNTO_SOLO = _re(r"(?:(?<=^)|(?<=[¡¿.!?…*]\s)|(?<=[¡¿\"«“*}]))(?:un\s+)?buen\s+punto\b(?=\s*[,.!…]|\s*$)")
_UN_BUEN_PUNTO = _re(r"\bun\s+(?:muy\s+)?buen\s+punto\b")
_MI_PLACER = _re(r"(?:(?<=^)|(?<=[¡¿.!?…]\s)|(?<=[¡¿\"«“*}]))mi\s+placer\b|\b(es|fue|ha\s+sido|será)\s+mi\s+placer\b")
_MEDIO_RARO = _re(r"\bmedi[oa]\s+(rar|crud)([oa]s?)\b")
_DESEANDO = {"puedo": "estoy", "puedes": "estás", "puede": "está", "podemos": "estamos", "podéis": "estáis",
             "pueden": "están"}
_NO_PUEDO_ESPERAR = _re(r"\bno\s+(puedo|puedes|puede|podemos|podéis|pueden)\s+esperar\s+(?:por|para|a)\s+"
                        r"(?=\w+(?:ar|er|ir|ír)(?:me|te|se|lo|la|le|los|las|les|nos|os)?\b)")
_PUEDO_VERLO = _re(r"\bpuedo\s+(?:verlo|decirlo)(?=\s*[.!…]|\s*$)")
_I_CAN_TELL_SOLO = _re(r"\bi\s+can\s+tell\s*[.!…]")
_TE_DEBO_POR = _re(r"\bte\s+debo\s+por\s+(?:esto|eso|ello)\b")
_TE_VERE = _re(r"(?:(?<=^)|(?<=[¡¿.,!?…:;]\s)|(?<=[¡¿\"«“*}]))te\s+ver[eé]"
               r"(?=\s+(?:luego|pronto|mañana|más\s+tarde|allí|ahí|allá|entonces|en\s|el\s+(?:lunes|martes|miércoles|"
               r"jueves|viernes|sábado|domingo|fin|próximo)|esta\s+(?:noche|tarde)|por\s+(?:la|ahí|aquí)|a\s+las?\s|"
               r"dentro\b|después\b|otro\s+día|cuando\b|la\s+próxima)|\s*[.!…,]|\s*$)")
_SEE_YOU = _re(r"\bsee(?:ing)?\s+you\b")
_LABIOS_SELLADOS = _re(r"\b(mis|nuestros)\s+labios\s+(?:están|estarán|permanecerán|quedan)\s+sellados\b")
_RINCON_DEL_OJO = _re(r"\b(?:con|desde|por|en)\s+(?:el|un|la|una)\s+(?:rinc[oó]n|esquina)\s+"
                      r"(?:del?\s+(?:(?:su|mi|tu)\s+)?ojo)\b")
_DAMN_GOOD_EN = _re(r"\b(?:damn(?:ed)?|fucking|bloody)\s+(?:good|great|fine)\b")
# Si el original también dice algo malo ("shitty", "crap"), "de mierda" puede venir de ahí: no se toca.
_MALO_EN = _re(r"\b(?:shit\w*|crap\w*|bad|worse|worst|terrible|awful|suck\w*|lousy|trash|garbage|useless)\b")
_DE_MIERDA = _re(r"\bde\s+mierda\b")
_CADA_GOTA_PUNTOS_EN = _re(r"\bevery\.\s*last\.\s*drop\b")
# "Cada soltar de semen", "Cada. Última. Gota", "Cada gota": la frase entera, sin lo que se inventó ("de semen")
_CADA_SOLTAR_PUNTOS = _re(r"\bcada\W+(?:[uú]ltim[oa]\W+)?(?:soltar|gota)\b(?:\s+de\s+(?:semen|leche|corrida))?")
_SEMEN_EN = _re(r"\b(?:cum|semen|sperm|jizz|seed|spunk|milk|load)\b")
_SOLTAR_INVENTADO = _re(r"\b(cada\s+soltar)\s+de\s+(?:semen|leche|corrida)\b")
_TRY_HARD = next(m for m in MODISMOS if m.clave == "try harder")
_HARD_WAY = next(m for m in MODISMOS if m.clave == "the hard way")
_HARD_EN = _re(r"\bhard(?:er|est)?\b")
# "Try harder to convince her" -> "Intenta convencerla más duro"; "tried so hard" -> "intentado tan duro".
# Entre "intentar" y "duro" no puede haber puntuación ("Inténtalo más, aún no está duro" no se toca) ni "ser",
# "parecer"…: en "Intenta no ser tan duro" el "duro" describe a alguien y está bien.
_INTENTAR_DURO = _re(r"\b(int[eé]nt\w*(?:\s+(?!(?:ser|estar|parecer|sonar|verte|verse|mostrarte|mostrarse|ponerte|"
                     r"ponerse|volverte|volverse)\b)[^\s.,;:!?¡¿…]+){0,3}?)\s+(?:(m[aá]s|tan|muy)\s+)?"
                     r"dur(?:[oa]|amente)\b")
_GANAS = {"más": "con más ganas", "mas": "con más ganas", "tan": "con tantas ganas", "muy": "con muchas ganas",
          "": "con ganas"}
# "try extra hard not to yawn" -> "intentaré con mucha más fuerza no bostezar". Solo si detrás del "try" viene lo que
# se intenta y no es fuerza física ("Try harder to push it" -> "empujarlo con más fuerza" está bien).
_INTENTAR_FUERZA = _re(r"\b(int[eé]nt\w*(?:\s+[^\s.,;:!?¡¿…]+){0,2}?)\s+con\s+(?:(mucha)\s+)?(m[aá]s\s+)?fuerza\b")
_TRY_ALGO_EN = _re(r"\b(?:try|tries|tried|trying)\b[^.!?]{0,25}?\bhard(?:er|est)?\s+(?:to|not|at|and)\b")
_FISICO_EN = _re(r"\b(?:push|pull|squeez|press|hit|punch|kick|lift|grip|grab|hold|pound|thrust|throw|break|shove|"
                 r"slam|bite|suck|ram|rub|lift|carry|open)\w*")
_MANERA_DURA = _re(r"\b(?:(?:de|por|a)\s+)?(?:la|el)\s+(?:(?:dur[oa]|dif[ií]cil)\s+(?:manera|forma|camino|modo)|"
                   r"(?:manera|forma|camino|modo)\s+(?:dur[oa]|dif[ií]cil))\b")
_BUENO_ELOGIO_EN = _re(r"\bgood\s+(?:girl|boy|man|dog|kitty|pup|puppy|lad|wife|woman|kid)\b")
_BUENO_FEM = _re(r"\bbueno\s+(?=(?:chica|niña|perra|gatita|esposa|mujer|cría)\b)")
_BUENO_MASC = _re(r"\bbueno\s+(?=(?:chico|niño|perro|hombre|gatito|muchacho|crío)\b)")


def _frase_entera(original: str, traduccion: str) -> str:
    """"Got it." -> "Lo tengo." pasa a "Entendido."; "Nope." -> "Paso." a "No."; "You think so?" -> "¿Crees que
    sí?" a "¿Tú crees?"... Solo si las dos frases son eso y nada más (signos y etiquetas aparte)."""
    o = _solo(original)
    t = _solo(traduccion)
    nucleo = re.sub(r"^[\W_]+|[\W_]+$", "", t)
    for en, mal, bien in _FRASES_ENTERAS:
        if en.search(o) and mal.search(nucleo):
            return traduccion.replace(nucleo, _como(nucleo, bien), 1)
    if _UH_HUH.search(o) and _SOLO_RUIDO_M.search(t):
        return _RUIDO_M.sub(lambda m: _como(m.group(0), "ajá"), traduccion, count=1)
    return traduccion


# Acotaciones de sonido entre asteriscos mal traducidas: inglés -> (bien, formas malas conocidas).
# Solo se cambia si la traducción es una de las malas; cualquier otra se respeta.
# "*moan*" sale también en pasado ("*gimió*"), contado por un narrador ("*mujer gimiendo*") o como otro ruido.
_MOAN_MAL = {"solloza", "sollozo", "sollozo suave", "mujer solloza", "murmur", "murmura", "murmullo", "murmurio",
             "murmuración", "susurro", "susurro de placer", "suspira", "suspira suave", "suspiro", "suspiro suave",
             "dar un suspiro", "jadeo", "jamarse los dientes", "gimi", "gimió", "gimió suavemente", "gimiendo",
             "mujer", "mujer gimiendo", "mujer gimiendo de placer", "mujer suspira", "mujer suspirando", "groan",
             "moan"}
_ACOTACIONES = {
    "huff": ("jadeo", {"asfixia", "asfiado", "asfixio"}),
    "huffs": ("resopla", {"asfixia", "asfiado", "asfixio"}),
    "gulp": ("traga saliva", {"guloso", "gulp", "glotón"}),
    "gulps": ("traga saliva", {"guloso", "gulp", "glotón"}),
    "yawn": ("bosteza", {"y boste", "y bostezo", "yawn"}),
    "yawns": ("bosteza", {"y boste", "y bostezo", "yawns"}),
    "whimper": ("gimotea", {"solloza", "suspiro", "lloriqueo"}),
    "whimpers": ("gimotea", {"solloza", "suspiro", "lloriqueo"}),
    "moan": ("gime", _MOAN_MAL | {"gimo"}),
    "moans": ("gime", _MOAN_MAL),
    "hngh": ("mmf", {"asfixia"}),
}
# Acotaciones de un solo sentido: se escriben SIEMPRE igual, diga lo que diga el modelo ("*pout*" salió como
# "*y pestañeando*", "*grunt*" como "*Sollozo*").
_ACOTACIONES_FIJAS = {
    "chuckle": "risita", "chuckles": "risita", "nervous chuckle": "risita nerviosa",
    "chuckles nervously": "ríe con nerviosismo", "evil chuckle": "risa malvada",
    "giggle": "risita", "giggles": "risita", "laugh": "ríe", "laughs": "ríe",
    "sigh": "suspira", "sighs": "suspira", "deep sigh": "suspira hondo", "heavy sigh": "suspira hondo",
    "sigh of relief": "suspiro de alivio", "sigh of pleasure": "suspiro de placer",
    "pant": "jadea", "pants": "jadea", "panting": "jadeando", "heavy breathing": "respiración agitada",
    "grunt": "gruñe", "grunts": "gruñe", "grumble": "refunfuña", "scoff": "resopla", "scoffs": "resopla",
    "smooch": "muac", "pout": "hace un puchero", "pouting": "haciendo pucheros", "gloat": "se regodea",
    "smirk": "sonrisa pícara", "wink": "guiña un ojo", "shrug": "se encoge de hombros",
    "cough": "tose", "coughs": "tose", "sniff": "sorbe la nariz", "sniffs": "sorbe la nariz",
    "sniffles": "sorbe la nariz", "sobs": "solloza", "sobbing": "sollozando",
    "inhale": "inhala", "inhales": "inhala", "exhale": "exhala", "exhales": "exhala",
    "deep inhale": "inhala hondo", "whispers": "susurra", "whispering": "susurrando",
    "mumble": "murmura", "mumbles": "murmura", "mutters": "murmura", "mumbling": "murmurando",
    "indistinct mumbling": "murmullo ininteligible", "inaudible mumbling": "murmullo inaudible",
    "moaning": "gimiendo", "gag": "arcada", "gags": "arcada", "quietly": "en voz baja",
    "silently": "en silencio", "humming a tune": "tarareando", "knock, knock": "toc, toc",
    "knock knock": "toc, toc", "knock": "toc", "knocks": "toc", "muffled": "voz ahogada", "hic": "hip",
    "hiccup": "hip", "cough cough": "cof, cof", "cough, cough": "cof, cof", "sniff sniff": "snif, snif",
    "sniff, sniff": "snif, snif", "blush": "se sonroja", "blushes": "se sonroja", "blushing": "sonrojándose",
    "gulp, gulp": "glup, glup", "gulp, gulp, gulp": "glup, glup, glup", "glug, glug": "glu, glu",
    "groan": "gruñe", "groans": "gruñe", "loud groan": "gruñe fuerte", "loud moan": "gime fuerte",
    "soft moan": "gime suavemente", "quiet moan": "gime bajito", "muffled moan": "gemido ahogado",
    "moans louder": "gime más fuerte", "moans silently": "gime en silencio",
    "burp": "eructa", "burps": "eructa", "loud burp": "eructa fuerte", "slurp": "sorbe", "slurps": "sorbe",
    "sip": "da un sorbo", "sips": "da un sorbo",
    "scream": "grita", "screams": "grita", "yell": "grita", "yells": "grita", "hums": "tararea",
    "voice cracks": "se le quiebra la voz", "deep breath": "respira hondo", "whisper": "susurra",
    "long breath": "respira hondo", "snort": "resopla", "snorts": "resopla", "whistle": "silba",
    "whistles": "silba", "buzz": "bzz", "glug": "glu",
    "gasp": "ahoga un grito", "gasps": "ahoga un grito", "ahem": "ejem", "ahem ahem": "ejem, ejem",
    "ahem, ahem": "ejem, ejem", "clears throat": "carraspea", "clears her throat": "carraspea",
    "clears his throat": "carraspea", "roll eyes": "pone los ojos en blanco",
    "rolls eyes": "pone los ojos en blanco", "rolls her eyes": "pone los ojos en blanco",
    "rolls his eyes": "pone los ojos en blanco", "eye roll": "pone los ojos en blanco",
    "rolling eyes": "poniendo los ojos en blanco", "phone rings": "suena el teléfono",
    "phone ringing": "suena el teléfono", "phone buzzes": "vibra el teléfono",
    "phone vibrates": "vibra el teléfono",
}
_ASTERISCOS = re.compile(r"\*([^*\n]{1,30})\*")


def acotacion_conocida(en: str) -> str | None:
    """Traducción fija de una acotación inglesa ("pant" -> "jadea", "gasps" -> "ahoga un grito") o None."""
    clave = (en or "").strip().lower().rstrip(".!…")
    if clave in _ACOTACIONES_FIJAS:
        return _ACOTACIONES_FIJAS[clave]
    if clave in _ACOTACIONES:
        return _ACOTACIONES[clave][0]
    return None


def _sitio(texto: str, m: re.Match) -> str:
    """Dónde va la acotación: "solo", "inicio", "fin" o "medio" (sin contar etiquetas ni signos)."""
    antes = re.search(r"[^\W\d_]", _ETIQUETA.sub("", texto[:m.start()]))
    despues = re.search(r"[^\W\d_]", _ETIQUETA.sub("", texto[m.end():]))
    return "solo" if not (antes or despues) else "inicio" if not antes else "fin" if not despues else "medio"


def _arreglar_acotaciones(original: str, r: str) -> str:
    """"*gasps*" -> "*asfixia*" pasa a "*ahoga un grito*"; "*gulp*" -> "*guloso*" pasa a "*traga saliva*"...
    Las de ``_ACOTACIONES_FIJAS`` se escriben siempre igual ("*pout*" -> "*hace un puchero*").
    Las acotaciones del original y de la traducción se emparejan por orden (si no son las mismas, no se toca).
    Una línea que es solo la acotación y se tradujo como palabra suelta ("¡Joder!", "beso") también se arregla."""
    en = [m.group(1).strip().lower().rstrip(".!…") for m in _ASTERISCOS.finditer(original)]
    if not any(e in _ACOTACIONES or e in _ACOTACIONES_FIJAS for e in en):
        return r
    spans = list(_ASTERISCOS.finditer(r))
    if spans and len(spans) == len(en):
        sitios_o = [_sitio(original, m) for m in _ASTERISCOS.finditer(original)]
        for e, m, sitio_o in reversed(list(zip(en, spans, sitios_o))):
            # "*loud moan* Damn! O-OOH!" -> "¡Mierda... *ooh!*": la del final es el "O-OOH", no la acotación
            if _sitio(r, m) != sitio_o:
                continue
            actual = m.group(1).strip().lower().lstrip("¡¿").rstrip(".!…")
            if e in _ACOTACIONES_FIJAS:
                bien = _ACOTACIONES_FIJAS[e]
                if actual == bien:
                    continue
            elif e in _ACOTACIONES and actual in _ACOTACIONES[e][1]:
                bien = _ACOTACIONES[e][0]
            else:
                continue
            inicio = m.start(1)
            if "!" in m.group(1) and r[:m.start()].endswith("¡"):  # "¡*gemido largo!*" -> "*gime fuerte*"
                r, inicio = r[:m.start() - 1] + r[m.start():], inicio - 1
            r = r[:inicio] + (bien.upper() if m.group(1).isupper() else bien) + r[inicio + len(m.group(1)):]
        return r
    if not spans and len(en) == 1 and _ASTERISCOS.sub("", _solo(original)).strip(" .!?…~") == "":
        nucleo = re.sub(r"^[\W_]+|[\W_]+$", "", _solo(r)).lower()
        if en[0] in _ACOTACIONES_FIJAS:
            return f"*{_ACOTACIONES_FIJAS[en[0]]}*"
        bien, malas = _ACOTACIONES[en[0]]
        if nucleo in malas or "¡" + nucleo + "!" in malas:
            return f"*{bien}*"
    return r


# "Break a leg" -> "Rómpete una pierna" / "Que te rompas una pierna": es "mucha suerte"
_BREAK_A_LEG = next(m for m in MODISMOS if m.clave == "break a leg")
_ROMPE_PIERNA = re.compile(r"\b(?:(?:que\s+)?te\s+romp[ae]s|r[oó]mpete|rompe(?:os)?|romp[eé]os)\s+(?:una|la)\s+pierna\b",
                           re.IGNORECASE)
# "Fuck me right now" -> "Fóllate" / "Fóllateme" (manda al otro a follarse): es "fóllame". "Fóllate a Ana" no se
# toca, ni nada si el inglés también dice "fuck you(rself)".
_FUCK_ME_EN = _re(r"\bfu+ck\s+me+\b")
_FUCK_TU_EN = _re(r"\bfuck\w*\s+(?:you\b|your\s?sel(?:f|ves))")
_FOLLATE = re.compile(r"\b(?:(?:f[oó]ll[ae]te(?:me)?|c[oó]geme)(?:\s+de\s+m[ií](?!\w))?|f[oó]llame\s+de\s+m[ií](?!\w))"
                      r"(?!\w)(?!\s+a\b)", re.IGNORECASE)


def _arreglar_calcos(original: str, r: str) -> str:
    """Calcos de conversación con arreglo seguro (cada uno solo si el inglés dice la frase hecha)."""
    r = _frase_entera(original, r)
    if _BREAK_A_LEG.patron.search(original):
        r = _ROMPE_PIERNA.sub(lambda m: _como(m.group(0), "que tengas mucha suerte" if m.group(0).lower().startswith(
            ("que", "te")) else "mucha suerte"), r)
    if _FUCK_ME_EN.search(original) and not _FUCK_TU_EN.search(original):
        r = _cambiar(_FOLLATE, "fóllame", r)
    if _FUCK_YES.patron.search(original):
        r = _cambiar(_SI_MIERDA, "joder, sí", r)
    if re.search(r"\bfuck\W+my\W+life\b", original, _I):
        r = _cambiar(_MI_VIDA, "qué asco de vida", r)
    if re.search(r"\bfuck\s+you\b", original, _I):
        r = _cambiar(_JODER_A_TI, "que te jodan", r)
    if re.search(r"\bappreciat(?:e|es|ed)\s+(?:it|that|this|you|everything|all)\b", original, _I):
        r = _cambiar(_APRECIO_TE, "te agradezco", r)
        r = _cambiar(_APRECIO_LO, "lo agradezco", r)
        r = _cambiar(_APRECIAMOS, "lo agradecemos", r)
        r = _cambiar(_APRECIO_SOLO, "agradezco", r)
    if re.search(r"\bi\s+hear\s+you(?=\s*(?:$|[.,!?…~—-]))", original, _I):
        r = _ESCUCHO.sub(lambda m: f"{m.group(1)} " + _como(m.group(0)[-7:], "entiendo"), r)
    if re.search(r"\byou\s+never\s+know\b", original, _I):
        r = _cambiar(_NUNCA_SABES, "nunca se sabe", r)
    if re.search(r"\bgood\s+point\b", original, _I):
        r = _TIENES_BUEN_PUNTO.sub(lambda m: _como(m.group(0), "tiene razón" if m.group(1).lower() in
                                                  ("tiene", "hace", "ha hecho") else "tienes razón"), r)
        r = _cambiar(_BUEN_PUNTO_SOLO, "bien visto", r)
        r = _cambiar(_UN_BUEN_PUNTO, "una buena observación", r)
    if re.search(r"\bmy\s+pleasure\b", original, _I):
        r = _MI_PLACER.sub(lambda m: _como(m.group(0), (m.group(1) + " un placer") if m.group(1) else "un placer"), r)
    if re.search(r"\bmedium[\s-]+rare\b", original, _I):
        r = _MEDIO_RARO.sub(lambda m: _como(m.group(0), "poco hech" + m.group(2).lower()), r)
    if re.search(r"\bcan['’]?t\s+wait\s+(?:to|for|until|till)\b", original, _I):
        r = _NO_PUEDO_ESPERAR.sub(lambda m: _como(m.group(0), _DESEANDO[m.group(1).lower()] + " deseando "), r)
    if _I_CAN_TELL_SOLO.search(original):
        r = _cambiar(_PUEDO_VERLO, "se nota", r)
    if re.search(r"\bowe\s+you\s+(?:for|one|big)\b", original, _I):
        r = _cambiar(_TE_DEBO_POR, "te debo una", r)
    if _SEE_YOU.search(original):
        r = _cambiar(_TE_VERE, "nos vemos", r)
    if re.search(r"\bcorner\s+of\s+(?:his|her|my|your)\s+eyes?\b", original, _I):
        r = _cambiar(_RINCON_DEL_OJO, "por el rabillo del ojo", r)
    if _CADA_GOTA_PUNTOS_EN.search(original):
        r = _CADA_SOLTAR_PUNTOS.sub("Hasta. La. Última. Gota", r)
    elif re.search(r"\bevery\W+(?:last\W+|single\W+)?drop\b", original, _I):
        if not _SEMEN_EN.search(original):  # "cada soltar de leche": eso no lo dice el inglés
            r = _SOLTAR_INVENTADO.sub(r"\1", r)
        r = re.sub(r"\bcada\s+soltar(?:\s+gota)?\b", lambda m: _como(m.group(0), "hasta la última gota"), r, flags=_I)
    if re.search(r"\blips\s+are\s+sealed\b", original, _I):
        r = _LABIOS_SELLADOS.sub(lambda m: _como(m.group(0), "seré una tumba" if m.group(1).lower() == "mis"
                                                 else "seremos una tumba"), r)
    if _DAMN_GOOD_EN.search(original) and not _MALO_EN.search(original):
        r = _cambiar(_DE_MIERDA, "de puta madre", r)  # "un mecánico de mierda" por "a damn good mechanic"
    if _TRY_HARD.patron.search(original) and \
            len(_HARD_EN.findall(original)) == len(_TRY_HARD.patron.findall(original)):
        # todo "hard" del inglés es de "try hard": ningún "duro" de la traducción puede ser físico
        r = _INTENTAR_DURO.sub(lambda m: f"{m.group(1)} {_GANAS[(m.group(2) or '').lower()]}", r)
        if _TRY_ALGO_EN.search(original) and not _FISICO_EN.search(original):
            r = _INTENTAR_FUERZA.sub(lambda m: f"{m.group(1)} con " + ("muchas " if m.group(2) else "")
                                     + ("más " if m.group(3) else "") + "ganas", r)
    if _HARD_WAY.patron.search(original):
        r = _cambiar(_MANERA_DURA, "por las malas", r)
    if _BUENO_ELOGIO_EN.search(original):
        r = _cambiar(_BUENO_FEM, "buena ", r)
        r = _cambiar(_BUENO_MASC, "buen ", r)
    return r


def _sin_tildes(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn").casefold()


def quitar_pista_copiada(original: str, traduccion: str) -> str:
    """El modelo copió la explicación de la pista en la traducción: "Y de nada, no hay de qué (respuesta a
    'gracias'; no es 'bienvenido')." pasa a "Y de nada.". Se deja la primera opción de la pista, y si solo copió el
    paréntesis, se quita el paréntesis. Solo con pistas de modismos que el inglés dice."""
    if not original or not traduccion or "(" not in traduccion:
        return traduccion
    plano = _sin_tildes(traduccion)
    for m in MODISMOS:
        if not m.pista or "(" not in m.sentido or not m.patron.search(original):
            continue
        sentido = _sin_tildes(m.sentido)
        parentesis = sentido[sentido.index("("):]
        if "(" in original or parentesis not in plano:
            continue
        i = plano.index(parentesis)
        entera = sentido.rstrip()
        inicio = plano.rfind(entera[:entera.index("(")].rstrip(), 0, i + 1)
        if inicio >= 0 and plano.startswith(entera, inicio):
            primera = m.sentido.split(",")[0].split("(")[0].strip(" '")
            if traduccion[inicio].isupper():
                primera = primera[0].upper() + primera[1:]
            return (traduccion[:inicio] + primera + traduccion[inicio + len(entera):]).replace("  ", " ")
        return re.sub(r"\s+$", "", traduccion[:i]) + traduccion[i + len(parentesis):]
    return traduccion


def arreglar(original: str, traduccion: str) -> str:
    """Arreglos seguros de dos frases hechas, por si los reintentos no bastan (si no aplica, no cambia nada):

    - "Later, Ana!" -> "¡Después, Ana!" pasa a "¡Hasta luego, Ana!". "Later." a secas pasa a "Luego.", que
      vale como despedida y como respuesta a "¿cuándo?". "Después de eso" no se toca.
    - "You're welcome" -> "Eres bienvenida" (al principio de una frase) pasa a "De nada". "Está bien" o
      "¡Bienvenido!" solo se cambian si el original no dice nada más ("Ha! You're welcome, Ana!").
    - "FUUUCK!" (la palabrota sola) -> "¡MAMADA!" o "¡FUEEERROOOO!" pasa a "¡JODEEER!".
    - "It's not like that" -> "No es así de fácil" / "no es como eso" pasa a "No es lo que piensas" (si el
      inglés no habla de algo fácil o simple).
    - Calcos de conversación (``_arreglar_calcos``): "¡Sí mierda!" -> "¡Joder, sí!", "Lo aprecio" -> "Lo
      agradezco", "Te escucho" ("I hear you") -> "Te entiendo", "Te veré luego" -> "Nos vemos luego",
      "Nunca sabes" -> "Nunca se sabe", "Haces un buen punto" -> "Tienes razón", "Mi placer" -> "Un placer",
      "medio raro" -> "poco hecho", "No puedo esperar por verte" -> "Estoy deseando verte", "Bueno chica" ->
      "Buena chica"; y frases enteras: "Got it." "Lo tengo." -> "Entendido.", "Nope." "Paso." -> "No.",
      "You think so?" "¿Crees que sí?" -> "¿Tú crees?", "Well?" "¿Bien?" -> "¿Y bien?", "Deal!" "¡Trato!" ->
      "¡Trato hecho!", "Uh-huh." "Mm-mm." -> "Ajá.", "Rómpete una pierna" ("Break a leg") -> "Mucha suerte",
      "Fóllate" ("Fuck me") -> "Fóllame".
    - Acotaciones de sonido (``_arreglar_acotaciones``): "*gasps*" "*asfixia*" -> "*ahoga un grito*", "*gulp*"
      "*guloso*" -> "*traga saliva*", "*yawns*" -> "*bosteza*", "*whimper*" -> "*gimotea*", "*moans*" -> "*gime*".
    """
    if not original or not traduccion:
        return traduccion
    r = quitar_pista_copiada(original, traduccion)
    if "<" not in original:  # etiquetas inventadas: "*risita* <río> No creo"
        r = re.sub(r"<[^<>\n]{0,20}>[ \t]*", "", r)
    r = _arreglar_exclamacion(original, r)
    if re.search(r"\boh,?\s+god\b", original, _I):
        r = _OH_DIO.sub(lambda m: m.group(1) + ("S" if m.group(1).isupper() else "s"), r)
    r = _arreglar_calcos(original, r)
    r = _arreglar_acotaciones(original, r)
    if "*" in original and not re.search(r"\*\s*!", original):  # "¡*jadeo*! ¡Mierda!" -> "*jadeo* ¡Mierda!"
        r = re.sub(r"¡\s*(\*[^*\n]+\*)\s*!(?![!?])", r"\1", r)
    if _NO_ES_ASI.patron.search(original):
        r = _ASI_DE_FACIL.sub(lambda m: f"{m.group(1)}o es lo que piensas", r)
    if _LATER.patron.search(original):
        sustituto = "luego" if _LATER_SIN_NADA.search(original) else "hasta luego"
        r = _DESPUES_SUELTO.sub(lambda m: (sustituto[0].upper() if m.group(1) == "D" else sustituto[0])
                                + sustituto[1:], r)
    if _WELCOME.patron.search(original) and not _WELCOME.bien.search(r):
        r = _ERES_BIENVENIDO.sub(lambda m: "de nada" if r[:m.start()].rstrip().endswith(",") else "De nada", r)
        if _SOLO_WELCOME.search(original):
            r = _BIENVENIDO_SOLO.sub("De nada", r)
    return r


def terminos(texto: str, ya: list[tuple[str, str]] | tuple = ()) -> list[tuple[str, str]]:
    """Modismos de la frase que van al glosario obligatorio (solo los de ``pista``), sin repetir lo que ya
    está. Vacío si la frase no tiene ninguno: la clave de caché de esa frase no cambia."""
    if not texto:
        return []
    ya_claves = {en.casefold() for en, _ in ya}
    return [(m.clave, m.sentido) for m in MODISMOS
            if m.pista and m.clave.casefold() not in ya_claves and m.patron.search(texto)]


def calcos(original: str, traduccion: str) -> list[Modismo]:
    """Modismos del inglés traducidos palabra por palabra (vacío = bien o no hay ninguno)."""
    if not original or not traduccion:
        return []
    fallos = []
    for m in MODISMOS:
        if not m.patron.search(original):
            continue
        if (m.mal is not None and m.mal.search(traduccion)) or (m.bien is not None and not m.bien.search(traduccion)):
            fallos.append(m)
    return fallos


def nota_reintento(fallos: list[Modismo]) -> str:
    """Nota para el reintento: qué significa cada modismo que salió literal."""
    if not fallos:
        return ""
    partes = [f"'{m.clave}' significa: {m.sentido}" for m in fallos]
    return "Frases hechas que no se traducen palabra por palabra: " + "; ".join(partes) + "."
