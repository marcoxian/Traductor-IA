"""ollama_proxy.py — Servidor Proxy de traducción para plugins como XUnity.AutoTranslator.

Mejoras de fiabilidad (oct-2026):
  - Deduplicación de peticiones en vuelo y bloqueo de generación para no saturar Ollama con hilos paralelos.
  - Si la traducción falla o no supera la puerta de calidad, responde HTTP 503 en lugar de HTTP 200 con
    el texto en inglés (evita que XUnity guarde el inglés como "traducción" permanente en disco).
  - Resuelve el perfil de juego aunque la carpeta lleve sufijos como ``_demo`` y lee el modelo preferido
    de ``workspace/<juego>/ajustes.json`` cuando no se pasa ``--modelo`` explícito.
  - Precalienta el modelo en VRAM al arrancar para evitar timeouts en el primer diálogo.
"""
from __future__ import annotations

import argparse
import logging
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from traductor import cifras, config
from traductor.ollama import OllamaTranslator, TraduccionFallida, ruta_cache_por_defecto
from traductor.texto import evaluar_traduccion, tiene_fallo_grave, tiene_texto_visible
from traductor.unity_dialogos import TablaHablantes, ruta_tabla

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
log = logging.getLogger("ProxyUnity")

# --------------------------------------------------------------------------- Frases a medio escribir
# Algunos juegos escriben la frase letra a letra tapando el resto con un color transparente
# ("Hola, qu<color=#FFFFFF00>é tal?</color>") o con "<alpha=#00>". XUnity ve cada trozo como una frase
# nueva, no la encuentra entre las ya traducidas y se la pide al proxy: hay que traducir la frase entera.
_OCULTO_COLOR = re.compile(r"(.*?)<color=#[0-9A-Fa-f]{6}00>(.*)</color>", re.DOTALL)
_OCULTO_ALFA = re.compile(r"(.*?)<alpha=#00>(.*)", re.DOTALL)


def quitar_texto_oculto(texto: str) -> str | None:
    """Frase completa si ``texto`` es una frase a medio escribir (con el resto transparente); si no, None."""
    for patron in (_OCULTO_COLOR, _OCULTO_ALFA):
        m = patron.fullmatch(texto)
        if m and (m.group(1) + m.group(2)).strip():
            return m.group(1) + m.group(2)
    return None


# Textos que son solo cifras y signos ("2.0x", "x999", "1/4", "+300"): se dejan como están. El modelo, sin
# contexto, a veces cambia el número ("2.0x" -> "1.5x").
_SOLO_CIFRAS = re.compile(r"[\s\d.,:;+\-%/()\[\]xX×*#~]*\d[\s\d.,:;+\-%/()\[\]xX×*#~]*")


def es_solo_cifras(texto: str) -> bool:
    return bool(_SOLO_CIFRAS.fullmatch(texto))


# Textos cortos (menús, botones) con las cifras cambiadas aun después del reintento: mejor dejarlos en inglés
# que enseñar un número falso ("(8 Times)" -> "(Antes de que tú...").
MAX_PALABRAS_CIFRAS_ESTRICTAS = 4


def cifras_mal_en_texto_corto(original: str, problemas: list[str]) -> bool:
    return "numeros" in problemas and len(original.split()) <= MAX_PALABRAS_CIFRAS_ESTRICTAS


# Etiquetas con llaves: hay juegos que guardan "{color=#f00}{i}…{/i}{/color}" en sus tablas y lo enseñan como
# "<color=#f00><i>…</i></color>". La pretraducción se hizo con las llaves.
_ETIQUETA_ANGULAR = re.compile(r"<(/?(?:color|i|b|u|s|size)(?:=[^<>]*)?)>")
_ETIQUETA_LLAVES = re.compile(r"\{(/?(?:color|i|b|u|s|size)(?:=[^{}]*)?)\}")


def con_llaves(texto: str) -> str:
    return _ETIQUETA_ANGULAR.sub(r"{\1}", texto)


def con_angulos(texto: str) -> str:
    return _ETIQUETA_LLAVES.sub(r"<\1>", texto)


# Plantillas con huecos que el juego rellena ("Owned:{0}" se ve como "Owned:2"). Solo se rellenan con números,
# para no confundir "Dish {0}" con "Dish List".
_HUECO = re.compile(r"\{(\d)\}")
_VALOR_HUECO = r"[-+]?\d[\d.,]*"


def compilar_plantilla(clave: str) -> re.Pattern[str] | None:
    """Expresión que reconoce ``clave`` con sus huecos ``{0}``, ``{1}``… rellenos de números; None si no tiene."""
    partes = _HUECO.split(clave)
    if len(partes) == 1:
        return None
    patron, vistos = "", set()
    for i, parte in enumerate(partes):
        if i % 2 == 0:
            patron += re.escape(parte)
        elif parte in vistos:
            patron += f"(?P=h{parte})"
        else:
            patron += f"(?P<h{parte}>{_VALOR_HUECO})"
            vistos.add(parte)
    return re.compile(patron, re.DOTALL)


def rellenar_plantilla(traduccion: str, valores: dict[str, str]) -> str | None:
    """Pone los valores en los huecos de la traducción; None si la traducción usa un hueco desconocido."""
    huecos = set(_HUECO.findall(traduccion))
    if not huecos <= set(valores):
        return None
    return _HUECO.sub(lambda m: valores[m.group(1)], traduccion)


# Frase + sufijo de solo cifras y signos ("Stamina Limit+500", "Dish 3", "Power 15%")
_FRASE_MAS_CIFRAS = re.compile(r"(\S.*?)(\s*[-+]?\s*\d[\d.,]*\s*%?)", re.DOTALL)

# Trozo final de una frase conocida. Con HandleRichText, XUnity parte la frase a medio escribir
# "A<color=#FFFFFF00>s the sun sets…</color>" y pide "A" y "s the sun sets…" por separado. El trozo final va en
# color transparente; se contesta con la traducción de la frase entera (ya revisada), sin el modelo.
# A veces el juego aún no ha puesto el nombre de la variable y deja un doble espacio ("I see  back"): ese hueco
# puede ser un nombre de 1 a 4 palabras.
MIN_LETRAS_TROZO = 20
MIN_PALABRAS_TROZO = 4
_HUECO_NOMBRE = r"(?:  | \S+(?: \S+){0,3} )"


def patron_trozo_final(trozo: str) -> re.Pattern[str] | None:
    """Expresión que reconoce una frase que acaba en ``trozo`` (grupo 1: lo de delante, no vacío); None si el
    trozo es demasiado corto para fiarse."""
    if len(trozo.strip()) < MIN_LETRAS_TROZO or len(trozo.split()) < MIN_PALABRAS_TROZO:
        return None
    cuerpo = _HUECO_NOMBRE.join(re.escape(p) for p in trozo.split("  "))
    return re.compile(r"(.+?)" + cuerpo, re.DOTALL)


class DiccionarioJuego:
    """Traducciones ya hechas del juego (el ``_AutoGeneratedTranslations.txt`` de XUnity).

    Sirve para responder al momento las variantes que XUnity no reconoce (frase a medio escribir, etiquetas
    con ángulos en vez de llaves, plantillas con números) con la traducción ya revisada. Se vuelve a leer si el
    archivo cambia.
    """

    def __init__(self, ruta: Path | None):
        self.ruta = ruta
        self._marca: tuple[float, int] | None = None
        self._datos: dict[str, str] = {}
        self._plantillas: list[tuple[re.Pattern[str], str]] = []
        self._lock = threading.Lock()

    def _preparar_plantillas(self) -> None:
        plantillas = []
        for clave, traduccion in self._datos.items():
            patron = compilar_plantilla(clave)
            if patron is not None and traduccion:
                plantillas.append((len(_HUECO.sub("", clave)), patron, traduccion))
        plantillas.sort(key=lambda p: -p[0])  # la más concreta primero ("Dish List ({0}/4)" antes que "Dish {0}")
        self._plantillas = [(p, t) for _, p, t in plantillas]

    def _por_plantilla(self, texto: str) -> str | None:
        for patron, traduccion in self._plantillas:
            m = patron.fullmatch(texto)
            if m:
                valores = {nombre[1:]: valor for nombre, valor in m.groupdict().items()}
                return rellenar_plantilla(traduccion, valores)
        return None

    def _cargar_si_cambio(self) -> None:
        if self.ruta is None:
            return
        try:
            st = self.ruta.stat()
        except OSError:
            return
        marca = (st.st_mtime, st.st_size)
        if marca == self._marca:
            return
        from traductor import xunity
        try:
            self._datos = xunity.leer_traducciones(self.ruta)
            self._marca = marca
            self._preparar_plantillas()
        except Exception as e:  # el juego puede estar escribiendo el archivo
            log.debug("No se pudo leer %s: %s", self.ruta, e)

    def buscar(self, texto: str) -> str | None:
        return self.buscar_con_via(texto)[0]

    def buscar_con_via(self, texto: str) -> tuple[str | None, str]:
        """Traducción ya hecha y cómo se encontró: "frase", "llaves" (etiquetas cambiadas) o "plantilla"."""
        with self._lock:
            self._cargar_si_cambio()
            hecho = self._datos.get(texto)
            if hecho:
                return hecho, "frase"
            llaves = con_llaves(texto)
            if llaves != texto and self._datos.get(llaves):
                return con_angulos(self._datos[llaves]), "llaves"
            plantilla = self._por_plantilla(texto)
            if plantilla:
                return plantilla, "plantilla"
            # Frase conocida + cifras pegadas ("Stamina Limit+500"): su traducción y el mismo sufijo
            m = _FRASE_MAS_CIFRAS.fullmatch(texto)
            if m and any(c.isalpha() for c in m.group(1)):
                base = self._datos.get(m.group(1))
                if base:
                    return base + m.group(2), "sufijo"
            # Línea de estadísticas ("★Q Exp + 550  ★Oil + 660") con todas sus etiquetas ya en el archivo
            piezas = cifras.traducir_por_piezas(texto, self._datos.get)
            if piezas:
                return piezas, "piezas"
            entera = self._por_trozo_final(texto)
            if entera:
                return entera, "trozo"
            return None, "plantilla"

    def _por_trozo_final(self, trozo: str) -> str | None:
        """Traducción de la frase conocida que acaba en ``trozo``. Si encaja con frases distintas (lo de delante
        no es igual en todas), no se adivina: None. Las que solo cambian en el nombre del hueco valen."""
        patron = patron_trozo_final(trozo)
        if patron is None:
            return None
        final = trozo.split("  ")[-1]
        delante, traduccion = None, None
        for clave, valor in self._datos.items():
            if not valor or not clave.endswith(final):
                continue
            m = patron.fullmatch(clave)
            if not m:
                continue
            if delante is None:
                delante, traduccion = m.group(1), valor
            elif m.group(1) != delante:
                return None
        return traduccion


class RegistroProxy:
    """Registro a archivo (JSON por líneas) de lo que pide XUnity y de quién lo responde.

    Sirve para medir cuánto se traduce en directo al jugar y por qué XUnity no encontró la frase en su archivo.
    Va a ``workspace/<juego>/registro_proxy/`` (privado). Sin ruta no hace nada.
    """

    def __init__(self, ruta: Path | None):
        self.ruta = ruta
        self._lock = threading.Lock()

    def anotar(self, **campos) -> None:
        if self.ruta is None:
            return
        import json
        campos = {"hora": time.strftime("%H:%M:%S"), **campos}
        linea = json.dumps(campos, ensure_ascii=False) + "\n"
        with self._lock:
            try:
                self.ruta.parent.mkdir(parents=True, exist_ok=True)
                with open(self.ruta, "a", encoding="utf-8") as f:
                    f.write(linea)
            except OSError as e:
                log.debug("No se pudo escribir el registro %s: %s", self.ruta, e)


def ruta_registro_por_defecto(juego: str | None) -> Path | None:
    """``workspace/<juego>/registro_proxy/AAAA-MM-DD.jsonl``; None sin perfil de juego."""
    if not juego:
        return None
    return config.carpeta_juego(juego) / "registro_proxy" / f"{time.strftime('%Y-%m-%d')}.jsonl"


def ruta_traducciones_del_juego(pid: int | None, idioma: str = "es") -> Path | None:
    """Archivo de traducciones de XUnity del juego que tiene ``pid`` (carpeta del ejecutable)."""
    if not pid:
        return None
    try:
        import psutil
        carpeta = Path(psutil.Process(pid).exe()).parent
    except Exception:
        return None
    ruta = carpeta / "BepInEx" / "Translation" / idioma / "Text" / "_AutoGeneratedTranslations.txt"
    return ruta if ruta.exists() else None


class TranslationHandler(BaseHTTPRequestHandler):
    translator: OllamaTranslator
    hablantes: TablaHablantes = TablaHablantes({})  # quién dice cada frase (si el juego lo guarda)
    diccionario: DiccionarioJuego = DiccionarioJuego(None)  # traducciones ya hechas del juego
    registro: RegistroProxy = RegistroProxy(None)  # qué pide XUnity y quién responde (a archivo)
    _lock_vuelo = threading.Lock()
    _lock_gpu = threading.Lock()
    _en_vuelo: dict[str, threading.Event] = {}
    _resultados_vuelo: dict[str, tuple[int, str]] = {}

    def _responder(self, codigo: int, texto: str, content_type: str = "text/plain; charset=utf-8") -> None:
        data = texto.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    @classmethod
    def _llamadas_al_modelo(cls) -> int:
        """Frases que el traductor ha mandado al modelo (para saber si una respuesta salió de la caché)."""
        est = getattr(cls.translator, "estadisticas", None)
        if not isinstance(est, dict):
            return 0
        return sum(est.get(k, 0) for k in ("traducidas", "rechazadas_calidad", "errores"))

    def _traducir_coordinado(self, text: str) -> tuple[int, str]:
        codigo, traducido, _via = self._resolver(text)
        return codigo, traducido

    @classmethod
    def _resolver(cls, text: str) -> tuple[int, str, str]:
        """(código HTTP, traducción, vía). La vía dice quién respondió, para el registro: "igual" (sin
        letras o solo cifras), "diccionario:frase|llaves|plantilla|sufijo|piezas|trozo" (con "oculto+" si era una frase a medio
        escribir), "cache", "modelo", "espera" (otra petición igual ya en curso) o "fallo"."""
        # Respuesta inmediata para textos de 1 carácter o sin letras visibles (evita saturar GPU y spam)
        texto_limpio_zalgo = re.sub(r"[\u0300-\u036f\u1dc0-\u1dff\u20d0-\u20ff\ufe20-\ufe2f]", "", text)
        if len(text.strip()) <= 1 or not any(c.isalnum() for c in text) or es_solo_cifras(text):
            return (200, text, "igual")

        # Frase a medio escribir o con etiquetas cambiadas: la traducción de la frase entera, si ya existe
        completo = quitar_texto_oculto(text)
        oculto = "oculto+" if completo is not None else ""
        hecho, via_dicc = cls.diccionario.buscar_con_via(completo if completo is not None else text)
        if hecho:
            return (200, hecho, f"{oculto}diccionario:{via_dicc}")

        with cls._lock_vuelo:
            evento_existente = cls._en_vuelo.get(text)
            if evento_existente is not None:
                esperar = True
            else:
                evento_existente = threading.Event()
                cls._en_vuelo[text] = evento_existente
                esperar = False

        if esperar:
            evento_existente.wait(timeout=120)
            with cls._lock_vuelo:
                return (*cls._resultados_vuelo.get(text, (503, "")), "espera")

        via = "fallo"
        try:
            if completo is not None:
                texto_a_traducir = completo  # se devuelve la frase entera traducida, ya visible
            elif texto_limpio_zalgo != text and len(texto_limpio_zalgo.strip()) >= 2:
                texto_a_traducir = texto_limpio_zalgo
            else:
                texto_a_traducir = text
            with cls._lock_gpu:
                antes = cls._llamadas_al_modelo()
                traducido = cls.translator.translate(texto_a_traducir, info=cls.hablantes.info(texto_a_traducir))
                via = oculto + ("modelo" if cls._llamadas_al_modelo() != antes else "cache")
            problemas = evaluar_traduccion(texto_a_traducir, traducido)
            if tiene_fallo_grave(problemas):
                raise TraduccionFallida(f"rechazado por puerta de calidad ({problemas})")
            if cifras_mal_en_texto_corto(texto_a_traducir, problemas):
                raise TraduccionFallida(f"cifras cambiadas en un texto corto: {traducido!r}")
            resultado = (200, traducido)
        except Exception as e:
            log.error("❌ [Unity] Error traduciendo '%s': %s", text[:80], e)
            resultado = (503, "")
            via = f"fallo({via})" if via != "fallo" else via
        finally:
            with cls._lock_vuelo:
                cls._resultados_vuelo[text] = resultado
                cls._en_vuelo.pop(text, None)
                evento_existente.set()
        return (*resultado, via)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)

        if parsed.path == "/health":
            self._responder(200, '{"status": "ok"}', "application/json; charset=utf-8")
            return

        if parsed.path in ("/translate", "/"):
            params = parse_qs(parsed.query)
            text = params.get("text", [""])[0]

            if not text.strip() or not tiene_texto_visible(text):
                self._responder(200, text if text.strip() else "")
                return

            origen = params.get("from", ["en"])[0]
            destino = params.get("to", ["es"])[0]
            t0 = time.time()
            log.info("📩 [Unity] Solicitud (%s->%s): %s", origen, destino, text)

            codigo, traducido, via = self._resolver(text)
            duracion = time.time() - t0
            if codigo == 200:
                log.info("✨ [Unity] Traducido (%.2fs, %s): %s", duracion, via, traducido)
            self.registro.anotar(via=via, codigo=codigo, seg=round(duracion, 2), texto=text, respuesta=traducido,
                                 cliente=self.headers.get("User-Agent", ""))
            self._responder(codigo, traducido)
            return

        self.send_response(404)
        self.end_headers()

    def log_message(self, format: str, *args) -> None:
        # Suprimir logs HTTP por defecto para que la salida de consola sea limpia
        pass


def iniciar_servidor_proxy(translator: OllamaTranslator, puerto: int = 11435, host: str = "127.0.0.1",
                           ruta_traducciones: Path | None = None,
                           ruta_registro: Path | None = None) -> ThreadingHTTPServer:
    class CustomHandler(TranslationHandler):
        _lock_vuelo = threading.Lock()
        _lock_gpu = threading.Lock()
        _en_vuelo = {}
        _resultados_vuelo = {}

    CustomHandler.translator = translator
    CustomHandler.diccionario = DiccionarioJuego(ruta_traducciones)
    CustomHandler.registro = RegistroProxy(ruta_registro)
    if ruta_traducciones is not None:
        log.info("📖 Traducciones del juego: %s", ruta_traducciones)
    if ruta_registro is not None:
        log.info("📝 Registro de peticiones: %s", ruta_registro)
    juego = getattr(translator.perfil, "juego", None)
    if isinstance(juego, str) and juego:
        CustomHandler.hablantes = TablaHablantes.cargar(ruta_tabla(juego))
        if len(CustomHandler.hablantes):
            log.info("🗣 %d frases con hablante conocido (sacado de los archivos del juego).",
                     len(CustomHandler.hablantes))
    servidor = ThreadingHTTPServer((host, puerto), CustomHandler)
    return servidor


def ajustar_prioridad_baja() -> None:
    """Reduce la prioridad de Ollama en Windows para que el juego siempre tenga preferencia en CPU/GPU."""
    try:
        import psutil
        for p in psutil.process_iter(["name"]):
            name = (p.info["name"] or "").lower()
            if any(x in name for x in ["llama-server", "ollama"]):
                try:
                    p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
                except Exception:
                    pass
    except Exception:
        pass


def vigilar_juego(pid: int | None, juego_slug: str | None) -> None:
    """Monitorea el proceso del juego mediante el kernel de Windows y se apaga en 5ms cuando el juego se cierra."""
    def _bucle():
        import ctypes
        target_pid = pid
        if not target_pid and juego_slug:
            try:
                import psutil
                palabras = [p for p in juego_slug.replace("_", " ").split() if len(p) > 2]
                for _ in range(15):
                    for p in psutil.process_iter(["name"]):
                        try:
                            pname = (p.info["name"] or "").lower()
                            if any(palabra in pname for palabra in palabras):
                                target_pid = p.pid
                                break
                        except Exception:
                            pass
                    if target_pid:
                        break
                    time.sleep(1)
            except Exception:
                pass

        if not target_pid or target_pid <= 0:
            return

        SYNCHRONIZE = 0x00100000
        hProcess = ctypes.windll.kernel32.OpenProcess(SYNCHRONIZE, False, int(target_pid))
        if hProcess:
            log.info("👁️ Kernel de Windows vigilando cierre del juego (PID: %d)...", target_pid)
            try:
                ctypes.windll.kernel32.WaitForSingleObject(hProcess, 0xFFFFFFFF)
            finally:
                ctypes.windll.kernel32.CloseHandle(hProcess)

            log.info("🛑 Juego cerrado detectado por el kernel. Finalizando servidor proxy...")
            try:
                os._exit(0)
            except Exception:
                pass

    hilo = threading.Thread(target=_bucle, daemon=True)
    hilo.start()


def ejecutar_proxy(translator: OllamaTranslator, puerto: int = 11435, host: str = "127.0.0.1", pid: int | None = None,
                   juego: str | None = None, registro: bool = True) -> None:
    ajustar_prioridad_baja()
    vigilar_juego(pid, juego)
    perfil_juego = getattr(translator.perfil, "juego", None)
    try:
        servidor = iniciar_servidor_proxy(
            translator, puerto, host, ruta_traducciones=ruta_traducciones_del_juego(pid),
            ruta_registro=ruta_registro_por_defecto(perfil_juego if isinstance(perfil_juego, str) else None)
            if registro else None)
    except OSError as e:
        import requests
        try:
            r = requests.get(f"http://{host}:{puerto}/health", timeout=2)
            if r.status_code == 200:
                log.info("ℹ️ El servidor proxy de traducción ya está activo en http://%s:%d/translate", host, puerto)
                log.info("🎮 Puedes abrir el juego directamente; los textos se traducirán automáticamente.")
                return
        except Exception:
            pass
        log.error("❌ El puerto %d está ocupado por otra aplicación: %s", puerto, e)
        raise

    log.info("============================================================")
    log.info("🚀 Servidor Proxy de Traducción para Unity ACTIVO")
    log.info("🌐 Escuchando en: http://%s:%d/translate (perfil: %s | modelo: %s)",
             host, puerto, translator.perfil.juego or "global", translator.model_name)
    log.info("🎮 Abre tu juego en Steam/PC para que los textos se traduzcan en tiempo real")
    log.info("⏹  Presiona Ctrl+C o el botón 'Detener' para finalizar la sesión")
    log.info("============================================================")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        log.info("Deteniendo servidor proxy...")
    finally:
        servidor.server_close()
        translator.cerrar()
        log.info("Servidor proxy detenido.")


def _rutas_ejecutable_ollama() -> list[str]:
    import shutil
    local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    candidatos = [
        shutil.which("ollama"),
        str(Path(local_app) / "Programs" / "Ollama" / "ollama app.exe"),
        str(Path(local_app) / "Programs" / "Ollama" / "ollama.exe"),
    ]
    return [c for c in candidatos if c and Path(c).exists()]


def main() -> None:
    parser = argparse.ArgumentParser(description="Proxy de traducción para XUnity.AutoTranslator")
    parser.add_argument("--juego", "-j", help="Nombre o slug del juego para cargar su perfil")
    parser.add_argument("--modelo", "-m", default=None, help="Modelo de Ollama a usar")
    parser.add_argument("--endpoint", "-e", default=config.OLLAMA_URL, help="Endpoint de Ollama")
    parser.add_argument("--puerto", "-p", type=int, default=11435, help="Puerto del proxy HTTP")
    parser.add_argument("--pid", type=int, default=None, help="PID del juego a vigilar para cerrarse con él")
    parser.add_argument("--debug", action="store_true", help="Activar modo depuración")
    parser.add_argument("--sin-registro", action="store_true",
                        help="No guardar las peticiones en workspace/<juego>/registro_proxy/")
    args = parser.parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    juego_resuelto = config.resolver_perfil_existente(args.juego)
    modelo = config.modelo_para_juego(juego_resuelto, args.modelo)
    if config.es_automatico(args.modelo or config.ajustes_juego(juego_resuelto).get("modelo")):
        log.info("🤖 Modelo automático: %s (%s).", modelo, config.modelo_automatico(juego_resuelto)[1])

    perfil = config.cargar_perfil(juego_resuelto)
    ruta_cache = ruta_cache_por_defecto(juego_resuelto, modelo)
    translator = OllamaTranslator(
        model_name=modelo,
        endpoint=args.endpoint,
        perfil=perfil,
        ruta_cache=ruta_cache,
        usar_historial=True,
    )
    translator.activar_casos_dificiles()  # frases arregladas en un reintento -> ejemplos para reentrenar
    try:
        translator.comprobar_conexion()
    except Exception as e:
        log.warning("Ollama no responde en %s (%s). Intentando iniciar el servicio...", args.endpoint, e)
        import subprocess
        iniciado = False
        for exe in _rutas_ejecutable_ollama():
            try:
                cmd = [exe] if "app" in exe.lower() else [exe, "serve"]
                subprocess.Popen(cmd, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                iniciado = True
                break
            except Exception:
                pass
        if iniciado:
            log.info("Esperando a que Ollama esté listo...")
            for _ in range(20):
                time.sleep(0.5)
                try:
                    translator.comprobar_conexion()
                    log.info("Ollama conectado correctamente.")
                    break
                except Exception:
                    pass
            else:
                log.error("No se pudo conectar con Ollama tras iniciarlo: %s", e)
                sys.exit(1)
        else:
            log.error("No se pudo conectar con Ollama ni encontrar su ejecutable: %s", e)
            sys.exit(1)

    log.info("Precalentando modelo '%s' en VRAM...", modelo)
    translator.precalentar()
    ejecutar_proxy(translator, puerto=args.puerto, pid=args.pid, juego=args.juego, registro=not args.sin_registro)


if __name__ == "__main__":
    main()
