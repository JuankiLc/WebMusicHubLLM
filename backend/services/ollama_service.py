import json
import logging
from typing import Any, Dict
import requests
from backend.core.config import get_settings

logger = logging.getLogger(__name__)


def ask_ollama(prompt: str) -> str:
    """
    Llama a Ollama y devuelve el texto generado.

    Mejoras respecto a la versión inicial:
    - timeout configurable
    - logs
    - errores controlados
    """
    s = get_settings()

    url = f"{s.ollama_base_url}/api/generate"
    payload = {"model": s.ollama_model, "prompt": prompt}

    try:
        resp = requests.post(url, json=payload, timeout=s.ollama_timeout_seconds)
        resp.raise_for_status()
        data = resp.json()
        return data.get("response", "")
    except requests.RequestException as e:
        logger.exception("Error llamando a Ollama")
        raise RuntimeError(f"Error llamando a Ollama: {e}") from e


def extract_json_from_text(text: str) -> Dict[str, Any]:
    """
    Intenta extraer un JSON válido de una respuesta del LLM.

    Muchos LLM mezclan texto + JSON. Aquí hacemos un parse robusto:
    - buscamos el primer '{' y el último '}'.
    - validamos con json.loads.
    """
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1 or end <= start:
        raise ValueError("La respuesta del modelo no contiene un bloque JSON reconocible.")

    candidate = text[start:end + 1]
    try:
        return json.loads(candidate)
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON inválido devuelto por el modelo: {e}") from e
