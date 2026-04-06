"""
Cliente para obtener contexto de documentación (ej. Microsoft Learn).
Permite inyectar uso de tecnologías / guías en el prompt del agente.
El MCP de MS Learn en Cursor es para el IDE; desde la app usamos HTTP a URLs de Learn.
"""

import logging
import re

import aiohttp

# Quitar etiquetas HTML de forma básica para obtener texto legible
HTML_TAG_PATTERN = re.compile(r"<[^>]+>")
MULTI_SPACE = re.compile(r"\s+")


async def fetch_learn_docs_context(
    url: str,
    *,
    max_chars: int = 5000,
    session: aiohttp.ClientSession | None = None,
) -> str:
    """
    Obtiene el contenido de una URL de documentación (ej. Learn) y lo devuelve como texto
    para usar como contexto en el prompt. Elimina etiquetas HTML de forma básica.
    """
    if not url or not url.strip():
        return ""
    url = url.strip()
    own_session = session is None
    if own_session:
        session = aiohttp.ClientSession()
    try:
        async with session.get(url) as resp:
            if resp.status != 200:
                return f"[Learn docs] No se pudo cargar {url} (status {resp.status})"
            text = await resp.text()
    except Exception as e:
        logging.getLogger(__name__).warning("Learn docs fetch failed for %s: %s", url, e)
        return f"[Learn docs] Error al cargar {url}: {e}"
    finally:
        if own_session and session:
            await session.close()
    # Quitar scripts y estilos
    text = re.sub(r"<script[^>]*>[\s\S]*?</script>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"<style[^>]*>[\s\S]*?</style>", " ", text, flags=re.IGNORECASE)
    text = HTML_TAG_PATTERN.sub(" ", text)
    text = MULTI_SPACE.sub(" ", text).strip()
    return text[:max_chars] if len(text) > max_chars else text
