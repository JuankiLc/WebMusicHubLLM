import os
from dataclasses import dataclass
from typing import List
from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """
    Configuración centralizada del backend.

    - Se carga desde variables de entorno (y opcionalmente desde un .env).
    - No metemos secretos en el código.
    """
    spotify_client_id: str
    spotify_client_secret: str
    spotify_redirect_uri: str
    spotify_scope: str
    spotify_cache_path: str

    cors_allow_origins: List[str]

    ollama_base_url: str
    ollama_model: str
    ollama_timeout_seconds: int


def _split_csv(value: str) -> List[str]:
    """
    Convierte un string CSV tipo "a,b,c" a lista ["a","b","c"].
    Limpia espacios y evita valores vacíos.
    """
    if not value:
        return []
    return [x.strip() for x in value.split(",") if x.strip()]


def get_settings() -> Settings:
    """
    Carga .env (si existe) y construye el objeto Settings.

    Nota:
    - load_dotenv() no “expone” el .env al navegador.
    - Simplemente mete variables en el entorno del proceso (backend).
    """
    load_dotenv()

    client_id = os.getenv("SPOTIFY_CLIENT_ID", "").strip()
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET", "").strip()
    redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback").strip()
    scope = os.getenv(
        "SPOTIFY_SCOPE",
        "user-library-read user-top-read playlist-modify-private playlist-modify-public"
    ).strip()
    cache_path = os.getenv("SPOTIFY_CACHE_PATH", ".cache").strip()

    origins = _split_csv(os.getenv("CORS_ALLOW_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"))

    ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").strip()
    ollama_model = os.getenv("OLLAMA_MODEL", "gemma3:270m").strip()
    timeout_str = os.getenv("OLLAMA_TIMEOUT_SECONDS", "60").strip()

    # Validación mínima “amable”
    if not client_id or not client_secret:
        raise RuntimeError(
            "Faltan credenciales de Spotify. Revisa tu .env (SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET)."
        )

    try:
        timeout_seconds = int(timeout_str)
    except ValueError:
        timeout_seconds = 60

    return Settings(
        spotify_client_id=client_id,
        spotify_client_secret=client_secret,
        spotify_redirect_uri=redirect_uri,
        spotify_scope=scope,
        spotify_cache_path=cache_path,
        cors_allow_origins=origins,
        ollama_base_url=ollama_base_url,
        ollama_model=ollama_model,
        ollama_timeout_seconds=timeout_seconds,
    )
