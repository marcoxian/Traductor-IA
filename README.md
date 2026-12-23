# Traductor IA: traducción de videojuegos con IA local

Herramientas para traducir videojuegos del inglés al **español de España** con un modelo de lenguaje que se
ejecuta en tu propio ordenador mediante [Ollama](https://ollama.com). Funciona con **RPG Maker MV/MZ**,
**Ren'Py**, **Unity** (a través de BepInEx y XUnity.AutoTranslator) y juegos con **CSV de idiomas**
(DKTools, Godot…).

No envía nada a internet: los textos del juego, la traducción y el modelo se quedan en tu máquina.

---

## Qué hace

- **Traduce el juego entero o en tiempo real.** En RPG Maker, Ren'Py y CSV inyecta la traducción en los archivos
  del juego, con copia del original. En Unity, un proxy local traduce mientras juegas.
- **Sabe quién habla.** El Paso 0 crea una *ficha de personajes* (protagonista, personajes y su género). El
  traductor la usa para que cada personaje hable con su género («Estoy cansado» o «Estoy cansada») y corrige
  después la concordancia de forma determinista.
- **Puerta de calidad.** Rechaza y reintenta las traducciones vacías, en inglés, recortadas, con bucles, con
  etiquetas rotas, con líneas de más o con nombres perdidos. Nada malo entra en la caché.
- **Palabras con dos sentidos.** Decide por el contexto de la frase si *chest* es «cofre» o «pecho», si *safe* es
  «caja fuerte» o si *hard* habla de dureza o de fuerza (y no de dificultad). Se lo indica al modelo y comprueba el
  resultado.
- **Vocabulario para juegos adultos.** Es opcional y editable (`glosarios/glosario_adulto.json`): mantiene el
  registro del original sin suavizarlo ni cambiar una palabra por otra. Los insultos se traducen con un insulto.
- **Modelo automático.** Elige el modelo según tenga o no ficha de personajes el juego. Puedes fijar otro para
  cada juego.
- **Retraducción selectiva.** Si cambias de modelo o mejoras las reglas, `--solo-genero` conserva lo que ya estaba
  bien y solo vuelve a pedir las frases afectadas. Funciona en RPG Maker y en CSV de idiomas.
- **Códigos del juego a salvo.** Si el modelo pierde una pausa (`\!`, `\|`, `\.`), se vuelve a poner entre las
  mismas frases; las celdas entrecomilladas de un CSV conservan su caja de nombre.
- **Centro de Control.** Aplicación de escritorio con todo el flujo, monitor de progreso en la bandeja del sistema
  y copias de seguridad.
- **Medidas, no impresiones.** Incluye un banco de pruebas de género (`9_evaluar_genero.py`) para comparar modelos
  con datos.

---

## Qué no incluye este repositorio (y por qué)

Este repositorio contiene **solo código**:

- pruebas con ejemplos inventados;
- diccionarios genéricos: términos de interfaz, vocabulario adulto y contexto de estilo;
- **plantillas de ejemplo** (`*.ejemplo.json`).

**No incluye, y no debe subirse nunca:**

| Qué | Por qué | Cómo lo consigues tú |
|---|---|---|
| Textos, traducciones o volcados de juegos | Tienen derechos de autor de sus creadores | Salen de los juegos que tengas tú (`workspace/`, ignorado por git) |
| Glosarios, fichas de personajes y correcciones de juegos concretos | Contienen nombres y textos de esos juegos | Créalos con las plantillas de `glosarios/*.ejemplo.json` y el Paso 0 |
| Datos de entrenamiento (`datasets/`) | Se construyen con textos de juegos o corpus con su propia licencia | Usa juegos que tengas o corpus públicos (p. ej. OPUS), respetando su licencia |
| Modelos entrenados (`modelos/`, GGUF) | Se entrenan con esos textos y además pesan varios GB | Usa un modelo base de Ollama (`ollama pull llama3.1`) o entrena el tuyo (ver *Entrenamiento*) |
| Partidas guardadas y cachés | Son datos personales de tu partida | Se generan solas en tu ordenador |

**Uso responsable:**

- Traduce solo juegos que tengas, y úsalos para tu uso personal.
- Respeta el EULA y los términos de cada juego y plataforma.
- No distribuyas archivos de un juego traducido sin permiso de sus autores. Si quieres compartir una traducción,
  pide permiso o distribuye solo un parche que no contenga el juego.
- Las herramientas de terceros (Ollama, BepInEx, XUnity.AutoTranslator, Unsloth, el modelo base…) tienen sus propias
  licencias. Este repositorio no las incluye: las instalas tú. Si redistribuyes un modelo derivado de Llama, cumple
  su licencia.

El `.gitignore` ya excluye `workspace/`, `datasets/`, `modelos/`, `privado/` y los glosarios propios. Si creas
herramientas para un juego concreto, guárdalas en `privado/`.

---

## Requisitos e instalación

- Windows 10/11 (la mayor parte funciona también en Linux).
- Python 3.10.
- [Ollama](https://ollama.com) instalado y en marcha (`http://localhost:11434`).
- Una GPU NVIDIA con unos 8 GB de VRAM para traducir con soltura. Para entrenar hacen falta unos 12 GB.

Instalación en Windows:

```bat
setup.bat
```

Crea el entorno `venv_traductor` con las dependencias: PyTorch con CUDA, Unsloth para entrenar y Flask para el
monitor web.

### El modelo

Los nombres de modelo por defecto (`IA_Traductora_v4` con ficha de personajes e `IA_Traductora` sin ella) son los
de modelos entrenados con este proyecto. Si no los tienes, tienes dos opciones:

- descargar un modelo base, `ollama pull llama3.1`, y elegirlo en el Centro de Control (se guarda para cada juego)
  o pasarlo con `--modelo llama3.1`;
- cambiar los de por defecto con variables de entorno: `TRADUCTOR_MODELO_CON_FICHA`, `TRADUCTOR_MODELO_SIN_FICHA` y
  `TRADUCTOR_MODELO`.

El Centro de Control avisa si el modelo elegido no está instalado en Ollama.

---

## Primeros pasos

1. Abre el **Centro de Control**: `iniciar_monitor_bandeja.bat`.
2. Elige la carpeta del juego con **Examinar carpeta…**. El motor se detecta solo.
3. **Paso 0, personajes:** analiza el juego y revisa su ficha, sobre todo el género del protagonista.
4. **Paso 1, traducir:** el **modo seguro** va frase a frase y con la conversación anterior como contexto; el **modo
   turbo** va por lotes y es más rápido. Si el juego ya estaba traducido, marca **«♻ Juego ya traducido»**.
5. Revisa en el juego. Las herramientas de los pasos 2 a 8 ayudan a corregir lo que quede.

Por consola es lo mismo:

```bash
python 0_analizar_juego.py --ruta "D:\Juegos\MiJuego"
python 1_traducir_juego.py --ruta "D:\Juegos\MiJuego" --modo seguro
python 1_traducir_juego.py --ruta "D:\Juegos\MiJuego" --solo-genero     # juego ya traducido
```

---

## Flujo de trabajo (pasos numerados)

| Paso | Programa | Qué hace |
|---|---|---|
| 0 | `0_analizar_juego.py` | Crea `personajes.json`: protagonista, personajes, género con evidencia (pronombres, tratamientos…), alias y códigos de hablante. En Ren'Py, una variable corta que es la inicial del nombre (`p` = «Pablo») no se toma por el protagonista; sin otra pista, lo es quien más habla. Las palabras que empiezan frase con coma («Maybe, …», «Now, …», «Ahhh, …») no salen como personajes. Si falta la ficha, el Paso 1 lo ejecuta solo. |
| 1 | `1_traducir_juego.py` | Traduce con Ollama (`--modo seguro/turbo`, `--modelo X` o `auto`, `--solo-genero`, `--archivo`, `--motor`). |
| 2 | `2_generar_revision.py` | Hoja CSV con el original, la traducción y los problemas, para revisar en una hoja de cálculo. |
| 3 | `3_reparar_etiquetas_ia.py` | Repara con la IA las etiquetas de formato rotas de esa hoja. |
| 4 | `4_aplicar_parches.py` | Inyecta tus correcciones o un diccionario en los archivos del juego. |
| 5 | `5_traducir_nombres_personajes.py` | Unifica los nombres de las cajas de diálogo con `workspace/<juego>/nombres_hablantes.csv` (`ingles;correccion`) y `nombres_propios.txt`. El motor CSV ya usa esa tabla al traducir. |
| 6 | `6_auditoria_semantica.py` | Corrige falsos amigos (*party* → grupo, *item* → objeto, *save* → guardar…). |
| 7 | `7_arreglar_partida_rpgmaker.py` | Aplica las correcciones a una partida guardada de RPG Maker (`.rpgsave`) sin empezar de nuevo. |
| 8 | `8_auditar_genero.py` | Audita y corrige el género de un juego ya traducido: RPG Maker, CSV de idiomas, Ren'Py (`game/tl/<idioma>`, con quién habla en cada línea) y XUnity (también sobre una copia de su archivo). La 2.ª persona que no nombra a quien escucha se marca como `probable` si todos los que están en la escena son del otro género ("¿Estás segura?" a un protagonista hombre), o si los turnos de la conversación dicen a quién se habla y la traducción lo contradice; se aplica solo con `--corregir --segunda`, tras revisar el informe. Lo mismo con el plural de grupo ("vosotros dos" a dos chicas → "vosotras dos"; "estamos solas", dicho a un hombre → "solos"). |
| 9 | `9_evaluar_genero.py` | Banco de pruebas: ¿respeta el modelo el género de quien habla? Condiciones A (sin ficha), B (con pista), C (proceso completo) y D (`--sin-hablante`: sin saber quién habla, como en Unity). Con `--banco`, un banco fijo de frases inventadas por categorías. |

---

## Perfil de cada juego (`workspace/<juego>/`, privado)

| Archivo | Para qué |
|---|---|
| `personajes.json` | Ficha de personajes (Paso 0); se puede editar con `herramientas_extra/editor_personajes.py` |
| `glosario.json` | Términos obligatorios de ese juego (`{"inglés": "español"}`) |
| `glosario_bd.json` | Nombres de objetos, habilidades… de RPG Maker, traducidos una vez para que el inventario y los diálogos digan lo mismo (se crea solo; puedes corregirlo) |
| `frases_fijas.json` | Frases enteras traducidas a mano (`{"frase inglesa": "traducción"}`): juegos de palabras y dobles sentidos que el modelo no sabe adaptar. Si el texto es exactamente esa frase, se copia la traducción sin preguntar al modelo (también con `--solo-genero`) |
| `contexto.txt` | Tono y ambientación; las líneas con `#` se ignoran |
| `nombres_protegidos.json` | Nombres que el modelo deforma (nombre -> expresión regular) |
| `ajustes.json` | Modelo de ese juego (`{"modelo": "auto"}` o uno concreto) y, en Unity, `tablas_unity` (ver `--pretraducir`) |
| `cache/` | Caché de traducciones por modelo |

Archivos **globales y privados** en `glosarios/`, a partir de sus plantillas `*.ejemplo.json`:

- `glosario_activo.json`: términos para todos los juegos. Los textos de menú que dentro de una frase significan otra
  cosa («ON» = «SÍ», «About» = «Acerca de», «Back», «Miss» = «Señorita»…; lista `_TERMINOS_DE_MENU` de
  `traductor/config.py`) solo se piden en textos de menú («Music: ON»), no en frases («worried about the exam»): ahí
  empeoraban la traducción. Los del `glosario.json` del juego se piden siempre.
- `nombres_protegidos.json`: nombres protegidos globales.
- `correcciones_locales.json`: tus correcciones de nombres y lugares que el modelo deforma, comodines del
  protagonista y códigos de hablante sin ficha. Se aplican al retocar cada traducción.
- `auditoria_semantica_local.json`: frases concretas para el Paso 6.

Genéricos y públicos: `contexto.txt` (estilo de español de España), `glosario_interfaz_rpgmaker.csv` (menús de RPG
Maker) y `glosario_adulto.json`.

---

## Calidad de la traducción

- **Concordancia de género.** Con la ficha, el prompt indica quién habla y a quién («Habla Ana (mujer).
  Probablemente se dirige al protagonista (hombre).»). Después se corrige la 1.ª persona, la 2.ª cuando se nombra a
  quien escucha y la 3.ª con nombre. El plural de grupo («nosotras», «estáis listos») solo cuando es seguro: si
  habla un hombre, «nosotros» va en masculino; si se nombra a un hombre que escucha, «vosotros» también; y si el
  inglés dice que el grupo son quien habla y quien escucha («both of us»), va en el género de los dos. En Ren'Py, los
  turnos de la conversación dicen quién escucha: «si estuviéramos solas», dicho a un hombre, pasa a «solos». Y si el
  inglés dice de qué es el grupo (*you girls*, *you boys*), manda el inglés: «¿estáis listos?» → «¿estáis listas?». También los
  sustantivos de persona tras «ser» que en inglés no tienen género («I'm an expert» → «Soy una experta», «soy su
  socia», «la elegida»). Las reglas son conservadoras: ante la duda, no se toca.
- **Cifras.** Si la traducción pierde, cambia o inventa un número («Charm+178» → «Encanto+96», «You have:5» →
  «Tienes:»), se reintenta diciendo al modelo las cifras del original. Un número escrito con letras («2 teams» →
  «dos equipos») vale.
- **Español de España** (`traductor/espana.py`). Cambia el vocabulario de Latinoamérica que se puede cambiar sin
  riesgo: «enojado» → «enfadado», «lindo» → «bonito», «apúrate» → «date prisa» y «te extraño» → «te echo de
  menos» (solo si el inglés dice *hurry* o *miss*). Además: «viejo», «viejo amigo» o «hermano» al llamar a alguien
  → «tío» (si el inglés dice *bro*, *buddy*, *dude* o *man*), «te amo» → «te quiero», «amo ver…» → «me encanta
  ver…» y «Buen día» como saludo → «Buenos días».
- **«Vosotros»** (`traductor/vosotros.py`). Si el inglés habla a varios con confianza (*you guys*, *you two*, *both of
  you*, «Guys, …»), «¿Están listos?» → «¿Estáis listos?» y «Siéntense, ustedes dos» → «Sentaos, vosotros dos». Cambia
  la frase entera (verbos, pronombres y posesivos) o no la toca: la deja igual si hay trato de respeto (*sir*,
  *ladies and gentlemen*; *you ladies* es de confianza salvo que lo diga quien atiende), si otro plural puede hacer la acción (*they*, *my parents*) o si no conoce algún verbo. No sabe si la escena
  es formal: si un personaje trata siempre de usted (un médico, una recepcionista), pon `"trato": "usted"` en su entrada
  de `personajes.json` y su «ustedes» se respeta. El «ustedes» que queda se avisa.
- **Narración en 3.ª persona** (`traductor/narracion.py`). Si el narrador cuenta lo que hace él o ella (*He watched her
  sleep*) y el modelo lo pone en 1.ª, «La observé dormir» → «La observó dormir» y «Me senté» → «Se sentó». Cambia la
  frase entera (verbos, «me», «mi», «conmigo») o no la toca: la deja igual si el inglés dice *I*, *me* o *you*, si
  puede faltar un *I* (*Told him so.*), con futuro, con *they* o si «me» va con el verbo de otro («me miró»). Lo que
  queda se avisa y se reintenta (`narracion_1p`).
- **Prohibiciones** (`traductor/prohibiciones.py`). «Don't pretend…» → «No finge que…» pasa a «No finjas que…», y «No
  pare» o «No se preocupe», a «No pares» y «No te preocupes». No toca nada si el inglés trata de usted (*sir*), si
  habla a varios o si quedaría algo de usted en la frase («No abra su bolso»).
- **Palabras con dos sentidos** (`traductor/ambiguas.py`). Pistas como «her chest», «stab you in the chest»,
  «treasure chest», «open the chest» o «get it off your chest» (frase hecha). Con *hard*, «you're so hard» es
  «duro» y «I want it harder» es «más fuerte»: si sale «difícil», se reintenta; «hard to explain» o «a hard
  question» no se tocan. Solo decide cuando el contexto es claro, y solo cambia la caché de esas frases.
- **Vocabulario adulto** (`glosarios/glosario_adulto.json`). Cada palabra lleva la traducción que prefieras; un
  valor vacío la desactiva. No se aplica en insultos ni en otros sentidos (el gallo, nombres propios, frases
  hechas). «You're a pussy» o «don't be a dick» son siempre insultos; la exclamación («What a pussy!») la decide
  la frase: con pistas de sexo es la parte del cuerpo, con pistas de cobardía o de mala persona es un insulto, y
  sin pistas se acepta cualquiera de los dos y decide el modelo con la frase anterior.
- **Coletillas pegadas.** Quita restos en inglés pegados al final de la traducción que algunos corpus de
  entrenamiento enseñan («ESTRELLAConstellation name (optional)»).
- **Nombres.** Restaura los nombres protegidos que el modelo deforma, sin pisar nunca un nombre que esté tal cual en
  el original. Los personajes de la ficha no necesitan regla: si salen con tilde («Lia» → «Lía») o en español
  («Paul» → «Pablo»), vuelven a su forma, salvo que el glosario pida la otra.
- **Ecos de la autocorrección.** Si el modelo repite la entrada de la corrección con otra etiqueta («Borrado a
  corregir:», «Corrección sugerida:», «El texto original es:…»), se queda solo la frase buena. Una traducción con
  saltos de línea que el original no tiene se rechaza y se reintenta.
- **Ren'Py.** Un salto de línea real nunca llega al `.rpy` (se escribe `\n`), y si el inglés escribe `10%%` la
  traducción también: con un `%` suelto Ren'Py da error.
- **A quién se habla, por los turnos** (Ren'Py). Si una frase va entre dos turnos de la misma persona (Ana, Luis,
  Ana), Luis le habla a Ana. Va como pista al modelo y, si la 2.ª persona sale en el otro género («¿eres amigo?» a
  una mujer), se reintenta con una nota. Nunca se corrige solo: no es seguro.
- **Frases hechas y palabrotas** (`traductor/modismos.py`). «Busting my ass», «damn good», «a hell of a race», «go
  fuck yourself», «not at all», «every last drop»… Las que el modelo falla casi siempre van como pista en el
  glosario de la frase; en todas, si sale la versión palabra por palabra («maldita buena», «carrera de mierda»,
  «En absoluto no»), se reintenta diciendo lo que significan. Dos se arreglan además en código, solo donde es
  seguro: «You're welcome» → «De nada» (no «Eres bienvenida», también tras una coma o una acotación: «En ese caso,
  de nada.») y «Later.» como despedida → «Hasta luego» o «Luego» (no «Después»), también con una variable de
  Ren'Py detrás («Later, [mc!t].»). «Every. Last. Drop.», partida con puntos, → «Hasta. La. Última. Gota.» (no
  «Cada soltar de semen»). Si el modelo copia en la frase la explicación de una pista («de nada, no hay de qué
  (respuesta a 'gracias'; no es 'bienvenido')»), se deja solo la primera opción («de nada»).
- **Calcos de conversación** (`traductor/modismos.py`). Se arreglan en código, solo si el inglés dice la frase
  hecha: «Lo aprecio» → «Lo agradezco», «Te escucho» (*I hear you*) → «Te entiendo», «Te veré luego» → «Nos vemos
  luego», «Nunca sabes» → «Nunca se sabe», «Haces un buen punto» → «Tienes razón», «Mi placer» → «Un placer»,
  «medio raro» → «poco hecho», «No puedo esperar por verte» → «Estoy deseando verte», «¡Sí mierda!» → «¡Joder, sí!»,
  «mis labios están sellados» → «seré una tumba», «Bueno chica» → «Buena chica». Y frases enteras: «Got it.» →
  «Entendido.», «Nope.» → «No.» (no «Paso.»), «You think so?» → «¿Tú crees?», «Well?» → «¿Y bien?», «Deal!» →
  «¡Trato hecho!», «Uh-huh.» → «Ajá.» (no «Mm-mm.»). También «Rómpete una pierna» (*Break a leg*) → «Mucha suerte»
  y «Fóllate» (*Fuck me*) → «Fóllame».
  Acotaciones de sonido entre asteriscos: «*gulp*» → «*traga
  saliva*», «*yawns*» → «*bosteza*», «*whimper*» → «*gimotea*», «*moans*» → «*gime*»; solo si la traducción es una
  de las malas conocidas. Las de un solo sentido se escriben siempre igual («*groan*» → «*gruñe*», «*loud moan*»
  → «*gime fuerte*», «*slurp*» → «*sorbe*», «*scream*» → «*grita*», «*hic*» → «*hip*», «*gasp*» →
  «*ahoga un grito*», «*ahem*» → «*ejem*», «*rolls eyes*» → «*pone los ojos en blanco*», «*phone rings*» → «*suena el
  teléfono*»…), pero solo si la del
  modelo está en el mismo sitio (principio, medio o final) que la del inglés.
- **Palabrotas que no son sexo.** Si el inglés maldice sin hablar de sexo («I was fucking right», «the fucking
  car», «Fucking do it!») y la traducción dice «follar» o «follón», se reintenta. Ante la duda (la frase habla de
  sexo o «fuck» lleva objeto: «fuck me», «we fucked») no se avisa. También se vigilan «fuck up» («cagarla»),
  «eye-fucking» («comerse con los ojos»), «fuck yes» («¡Joder, sí!»), «FUUUCK!» → «¡Mamada…!», «Holy shit» →
  «Santa mierda», «I'll fucking kill him» → «de puta madre» y «asshole» → «hijo de puta» (es «gilipollas» o
  «capullo»).
- **La palabrota sola** («FUCK!», «{b}FUUUCK!»): si la traducción no lleva ninguna palabrota de España («¡MAMÁ!»,
  «¡FUEEERROOOO!») o lleva «mamada/follón», se cambia en código por «¡JODER!» o «¡JODEEER!» (tantas «e» como «u»,
  y con las mayúsculas y los signos del inglés). «¡Mierda!» o «¡Mierdaaa!» se dejan.
- **Gramática** (`traductor/gramatica.py`). Se corrige solo el determinante masculino delante de un sustantivo que
  siempre es femenino («muchos actualizaciones», «un Navidad», «al recepción») y el tartamudeo mal partido («H-hi!» →
  «¡H-ola!» pasa a «¡H-hola!», «¿C-qué?» a «¿Q-qué?»; lista cerrada de palabras). Un saludo tartamudeado («H-hello!», «H-hi!»), que el modelo convertía en «¡E-espera!», se traduce
  sin el tartamudeo y se le vuelve a poner («¡H-hola!»). Se reintentan las prohibiciones mal
  conjugadas que `prohibiciones.py` no sabe arreglar («Don't mention it» → «No lo menciono») y el tartamudeo leído como «yo»
  («I-It threw her» → «Yo... la lanzó»). También el verbo imposible tras «mientras» o «quiero que» («as you fuck
  me» → «mientras me follaré», «mientras te follar»; es «mientras me follas»). Al llamar a alguien con tratamiento
  («Mr. Lopez, …») se quita el «El/La» que el modelo añade («El Sr. Lopez, …» → «Sr. Lopez, …»).
- **Inglés con signos de español.** Una frase corta que sale en inglés pero con «¡» o «¿» («¡DAMN THAT DOOR IS
  STUCK!») cuenta como `ingles_residual` y se reintenta.
- **«Coger» → «follar»** cuando el inglés habla de sexo (*fuck*, *bang*) y no de tomar algo (*take*, *grab*).
- **Frases muy cortas.** Si una frase de 1 a 3 palabras («\*coughs\*», «Help her.») se convierte en una frase
  entera inventada, se rechaza y se reintenta.
- **Líneas de estadísticas** (`traductor/cifras.py`). «★Q Exp + 550  ★Oil + 660», «★Charm+81 ★Mood+13» o
  «Power+20» no van enteras al modelo (se inventaba las cifras y traducía la misma etiqueta de diez formas): se
  traducen solo las etiquetas, una a una y con su caché, y las cifras, signos y estrellas se copian. Si detrás
  viene una frase («★ Strength+4★ Speed+9 While resting, recover…»), la frase se traduce aparte. «Day47»,
  «Chapter 3» o «Top 10 reasons» siguen el camino de siempre.
- **Gemidos y onomatopeyas.** «Mngh, ungh~», «\*Slurrrp\*~ Mmmf» o «\*toot\*~ \*toot\*~» pueden quedarse igual:
  ya no cuentan como «sin traducir» (el reintento hacía que el modelo se inventara palabras). Las palabras
  inglesas alargadas («Whaaaat?!», «Helloooo~») sí se traducen.
- **Pensamientos entre paréntesis y acotaciones** (`traductor/acotaciones.py`). El modelo perdía los paréntesis de
  los pensamientos («(Is he looking at me?)» → «¿Me está mirando?») o los descolocaba («¿(Fallo?)», «(No
  mires).»), y perdía las acotaciones («*pant* Oh, Bruno.» → «Oh, Bruno.», «*gulp*» → «(glupe)»). Se arreglan en
  código cuando se sabe dónde van: los signos se meten dentro del paréntesis, una frase que en inglés va entera
  entre paréntesis o asteriscos se vuelve a envolver, y las acotaciones conocidas del principio y del final se
  vuelven a poner aunque sean varias («*jadea* Oh, Bruno.», «¡Qué calentito!*gemido» → «¡Qué calentito!
  *gime*», «*respiro*» por «*pant* *pant*» → «*jadea* *jadea*», «< *risita* >» → «*risita*»). No se toca si el
  modelo usó asteriscos para resaltar una palabra («No me pongo *gruñona*.»), ni si partió la frase por otro
  sitio («¡Qué\ncoche más bonito!»: envolverla daría «¡Qué\n(coche…»). En Ren'Py se hace frase a frase después
  de recolocar los saltos `\n`, que ahora se
  ponen justo antes del paréntesis o la acotación y nunca dentro de ella. Si los paréntesis siguen mal, se
  reintenta (aviso `parentesis`). Una acotación conocida entre dos frases también se repone («Espera... ¿qué es eso?» →
  «Espera... *ahoga un grito* ¿qué es eso?»), y si el modelo la dijo como frase («El teléfono suena. Espera.») se
  cambia por la acotación. Un ruido conocido a mitad de frase se repone a la misma altura («I \*hic\* love you guys!» →
  «¡Os quiero \*hip\* a todos!»). Y si se pierden los paréntesis del pensamiento que abre o cierra la línea, se reponen
  si las frases cuadran («(Crap, crap!) Hi!» → «(¡Mierda! ¡Mierda!) ¡Hola!»). Si ni con los reintentos aparecen (el modelo se come
  lo que va fuera), el pensamiento y el resto se traducen por separado. Una acotación rara que se pierde solo da el aviso
  `acotacion`: al reintentarla, el modelo se inventaba palabras («*pacota pacota*»).
- **Narración en 3.ª persona contada en 1.ª.** «He sat by the door» → «Me senté junto a la puerta»: si el inglés
  no dice nada de «yo» ni de «tú» y una oración empieza por *He/She/They*, un «me», «mi» o «yo», o un verbo en
  1.ª persona («Le cogí el culo y sonreí», «La observo dormir»), en la traducción da el aviso `narracion_1p` y se reintenta. «mío» y
  «mía» solo cuentan con tilde: «Mio» es un nombre.
- **«Come» como orgasmo.** «I'm going to come!», «You're making me come», «He came inside me»: se pide «correrse»
  en el glosario de la frase y, si sale «venir» o «acabar» (de Latinoamérica), se reintenta. Vale también
  «tener un orgasmo». «Come here», «I'm coming!» (a la puerta) o «make him come back» no se tocan. Si tras los
  reintentos sigue mal, el código lo cambia por «correrse» en las formas fijas («¡Voy a acabarme!» → «¡Voy a
  correrme!», «se vino» → «se corrió»).
- **«Damn good» como «de mierda».** «She's a damn good mechanic» → «mecánica de mierda» dice lo contrario:
  se reintenta y, si no, queda «de puta madre» (salvo que el inglés también diga algo malo).
- **Notas pegadas.** Si el original es de una línea y el modelo añade debajo una nota en inglés («…\n\nThe
  speaker is a boy.», «### Context»), se quita.
- **Tratamientos del glosario.** Si el glosario dice «Mrs. Baker» = «señora Panadera», las variantes del modelo
  («Sra. Panadera», «la señora panadera») pasan a esa forma (con mayúscula al empezar la frase).

### Ren'Py: si el juego ya trae otro español

Si el juego trae su propio `tl/Spanish` dentro de un `.rpa`, no se puede poner el nuestro con el mismo nombre (los
dos chocan). Lo que funciona es usar un idioma nuevo:

1. Copia la carpeta traducida como `game/tl/castellano/` y cambia `translate Spanish ` por `translate castellano `
   en la cabecera de cada bloque. Los archivos `.original` no se copian.
2. Añade un `.rpy` suelto con `init offset = 1` que vuelva a definir la pantalla de idiomas del juego con un botón
   más (`Language("castellano")`). Las pantallas se definen en `init -500`, así que la tuya va después y la
   sustituye sin tocar el `.rpa`.
3. Comprueba con el propio juego antes de instalar: `lib\py3-windows-x86_64\python.exe <juego>.py . compile` y
   `... lint lint.txt`.

Para quitarla basta con borrar esos archivos.

---

## Unity y XUnity.AutoTranslator

`1_traducir_juego.py` sobre un juego de Unity instala la configuración de BepInEx y XUnity.AutoTranslator, y un
pequeño plugin que arranca el proxy de traducción (`ollama_proxy.py`) al abrir el juego. El plugin lee dónde está
este proyecto en `BepInEx/plugins/AutoProxyLauncher/traductor_ia_ruta.txt`, que se escribe al instalarlo, o en la
variable de entorno `TRADUCTOR_IA_RUTA`. Su código fuente está en `traductor/motores/recursos/AutoProxyPlugin.cs`.

Para corregir un juego de Unity ya traducido sin tocar el original, usa el Centro de Control: *Preparar copia
corregida* → *Instalar* / *Deshacer*.

**Quién habla.** XUnity manda las frases sueltas, sin decir quién las dice. Si el juego guarda sus diálogos como
objetos `Dialogue` y sus personajes como objetos `Character` (con nombre y sexo), el traductor los lee de los
archivos del juego (necesita `pip install UnityPy`) y crea `workspace/<juego>/hablantes_unity.json`. El proxy
usa esa tabla para el género de cada frase; los personajes que no están en la ficha toman el sexo que dice el
juego. La tabla guarda también quiénes hablan en cada conversación, y `8_auditar_genero.py` la usa para repasar
la 2.ª persona y el plural de un juego de Unity ya traducido. Si el juego no usa ese formato, todo funciona como
antes. Si sus tablas de texto traen ruso o ucraniano, la auditoría las usa como pista: esos idiomas dicen el sexo
de quien habla («я устала») y de quien escucha («ты уверена»).

**Juego ya traducido.** `--solo-genero` (o «♻ Juego ya traducido») en un juego de Unity no abre el proxy: repasa
`_AutoGeneratedTranslations.txt` y solo vuelve a pedir las frases con el género equivocado para quien habla,
una palabra de dos sentidos mal elegida o un fallo grave. La frase nueva solo entra si es mejor que la anterior;
el resto del archivo queda igual byte a byte. Conviene hacerlo sobre una copia.

**Traducir por adelantado (`--pretraducir`).** Muchos juegos de Unity llevan todo su texto dentro, en tablas
(`TextAsset` en CSV o TSV con una columna por idioma: `ID,ZH,EN,JA…`). Con `--pretraducir`, antes de abrir el
proxy se lee la columna inglesa de esas tablas (necesita UnityPy), se traduce en el orden de la historia y se
escribe en `_AutoGeneratedTranslations.txt`. Al jugar, XUnity encuentra las frases ya hechas y no hay esperas;
el proxy solo traduce lo que el juego monta al vuelo («Día 3», «Ánimo 50 %»).
- Si el archivo ya tenía otra traducción automática, la nueva la sustituye salvo que sea peor. Las líneas que
  no están en las tablas también se retraducen.
- Si la tabla trae ruso o ucraniano, sirve de pista del sexo de quien habla: en esos idiomas el pasado cambia
  con el sexo («я увидел» lo dice él, «я увидела» lo dice ella). Así «I'm sure» sale «estoy segura» cuando
  habla una chica, aunque el juego no diga quién habla.
- Se leen los `.assets`, los `level*` y también `data.unity3d` (juegos que lo empaquetan todo en un archivo).
- Al jugar, el proxy lee ese archivo para responder al momento, sin el modelo, a lo que XUnity no reconoce:
  frases que el juego escribe letra a letra tapando el resto con un color transparente
  (`Hol<color=#FFFFFF00>a</color>`), también cuando XUnity parte la frase y pide solo el trozo final (aunque
  el nombre de la variable aún venga vacío), etiquetas `<color>` que la tabla guarda como `{color}` y
  plantillas con números (`Owned:{0}` traduce «Owned:5») y líneas de estadísticas cuyas etiquetas ya están en el
  archivo («★Q Exp + 777  ★Oil + 12» con «Oil» ya traducido). Los textos que son solo cifras («2.0x», «x999») se dejan como están,
  y un texto corto con las cifras cambiadas se rechaza (se queda en inglés) en vez de enseñar un número falso.
- Se guarda cada 50 frases; si se corta, se puede relanzar y lo hecho sale de la caché.
- Lo propio de cada juego va en `ajustes.json` del perfil, sección `tablas_unity` (todo opcional):

  ```json
  "tablas_unity": {
    "omitir": ["tabla_vieja*"],
    "columna_hablante": {"TextData*": 1},
    "hablantes": {"莉莉": "Lily", "主角": "Protagonist", "？？？": ""},
    "variables": {"{flag=Flag_Heroine}": "Lily"},
    "otros_valores": {"{flag=Flag_Heroine}": [{"en": "the strange girl", "es": "la chica extraña"}]}
  }
  ```

  - `omitir`: tablas que el juego no enseña.
  - `columna_hablante` y `hablantes`: en qué columna dice la tabla quién habla y a qué personaje de la ficha
    corresponde cada valor (`""` = nadie de la ficha). Si la pista rusa de una línea contradice al personaje,
    gana la pista.
  - `variables`: códigos que el juego cambia por un nombre antes de enseñar la frase. XUnity ve la frase ya
    cambiada, así que se traduce con el nombre puesto.
  - `otros_valores`: lo que el juego enseña en otros momentos en lugar de ese nombre (por ejemplo, «the strange
    girl» antes de que el jugador le ponga nombre). De cada frase ya traducida con el nombre se crea su gemela
    cambiando el nombre por el texto en español (con mayúscula si empieza frase), sin volver a llamar al modelo.
    Si el nombre no sale en la traducción tantas veces como en el inglés, esa frase se deja.
- **Registro del proxy.** Cada petición de XUnity se apunta en `workspace/<juego>/registro_proxy/AAAA-MM-DD.jsonl`
  con quién la respondió (`diccionario`, `cache`, `modelo`, `fallo`…). Sirve para ver qué se traduce en directo
  al jugar y por qué no estaba ya hecho. Se desactiva con `--sin-registro`.

---

## Entrenamiento (opcional)

Puedes afinar un modelo propio con QLoRA y Unsloth y exportarlo a GGUF para Ollama:

```bash
python preparar_datos_v2.py                       # glosario y ejemplos con la misma instrucción que al traducir
python entrenar_v2.py --solo-datos --version 2    # resume los datos sin usar la GPU
python entrenar_v2.py --version 2 --casos-dificiles
ollama create IA_Traductora_v2 -f Modelfile_v2
python 9_evaluar_genero.py --modelo IA_Traductora_v2    # mídelo antes de usarlo
python 9_evaluar_genero.py --banco --modelo IA_Traductora_v2   # banco fijo de frases inventadas
python 9_evaluar_genero.py --comparar workspace/_evaluaciones/banco_A.json workspace/_evaluaciones/banco_B.json
```

- En la medida de género manda la columna «género CONTRARIO». Las frases sin marca se separan en «neutra natural»
  (un giro normal, como «Seguro que…» por *I'm sure*) y «otras neutras», para que un modelo que habla así no
  parezca peor.
- **Banco fijo** (`--banco`, `tests/datos/banco_traduccion.json`): unas 120 frases y personajes inventados por
  categorías (género de quien habla y de quien escucha, tú/usted, prohibiciones, frases hechas, palabras de España,
  dos sentidos, concordancia, opciones de menú, sonidos, tartamudeos, cifras y etiquetas). Mide el modelo solo
  (primer intento) y el traductor completo (con reintentos y arreglos). Usa una semilla fija: dos pasadas del mismo
  modelo dan lo mismo, así que la diferencia entre dos modelos es real. No necesita juegos.

- Los datos de entrenamiento son tuyos (`datasets/`, privado). `herramientas_extra/dataset_genero.py` genera
  ejemplos con la pista de quién habla, y sus espejos (no los hace si el inglés fija el sexo: anatomía,
  «I'm a maid»…), a partir de un corpus con hablantes.
- Los ejemplos SIN pista de hablante que tienen género en 1.ª o 2.ª persona («Estoy segura») pasan a una forma
  neutra («Seguro que…», «¿Todo listo?») o se quitan, para que el modelo no aprenda a adivinar. Se desactiva
  con `--sin-neutros`.
- Al cargar los datos, `entrenar_v2.py` corrige o descarta los ejemplos que enseñan fallos conocidos: sentido
  equivocado de *chest*, coletillas pegadas, vocabulario que no es de España («coger» sexual pasa a «follar»),
  palabras vulgares suavizadas y determinantes que no concuerdan («muchos actualizaciones»).
- Las frases que el traductor arregla en un reintento se guardan en `workspace/<juego>/casos_dificiles.jsonl`.
  Inclúyelas con `--casos-dificiles`.

---

## Herramientas

- `herramientas_extra/monitor_bandeja.py`: el Centro de Control (`iniciar_monitor_bandeja.bat`).
- `herramientas_extra/servidor_progreso.py`: monitor web del progreso en `http://localhost:5050`.
- `herramientas_extra/crear_respaldo.py`: copia de seguridad ZIP de la traducción de un juego y de su perfil.
- `herramientas_extra/gestor_rpgmaker.py`: busca, inspecciona y parchea diálogos de RPG Maker con registro de
  cambios.
- `herramientas_extra/editor_personajes.py` y `configurar_perfil_juego.py`: editar la ficha de personajes.
- `herramientas_extra/instalar_correccion.py`: preparar, instalar o deshacer una corrección de XUnity con
  comprobaciones de seguridad.
- `diagnostico.bat`, `iniciar_modo_depuracion.bat` y `consola_cmd.bat`: diagnóstico del sistema y depuración.

---

## Pruebas

```bash
python -m unittest discover -s tests
```

No necesitan Ollama ni ningún juego, porque el modelo se simula. Usan nombres y frases inventados, y archivos de
prueba en `tests/datos/`.

---

## Estructura

```text
traductor/              núcleo: configuración, prompts, ficha de personajes, género, palabras con dos sentidos,
                        retoque y puerta de calidad (texto.py), cliente de Ollama con caché
traductor/motores/      RPG Maker, Ren'Py, CSV de idiomas, Unity/XUnity y detección del motor
herramientas_extra/     Centro de Control, monitor web, editor de personajes, respaldos y utilidades
glosarios/              diccionarios genéricos y plantillas *.ejemplo.json (los propios, privados)
tests/                  pruebas unitarias (tests/datos: archivos de prueba)
0_ ... 9_*.py           pasos del flujo de trabajo
ollama_proxy.py         proxy de traducción en tiempo real para XUnity
preparar_datos_v2.py    datos de entrenamiento;  entrenar_v2.py: entrenamiento con Unsloth
workspace/ datasets/ modelos/ privado/    PRIVADOS: nunca se suben (ver arriba)
```

---

## Licencia

El código está bajo la licencia [MIT](LICENSE). No se incluyen ni se distribuyen textos, traducciones ni modelos
derivados de juegos comerciales.
