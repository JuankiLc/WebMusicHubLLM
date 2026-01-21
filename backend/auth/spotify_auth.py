import spotipy
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from backend.core.config import get_settings


def authenticate_spotify() -> spotipy.Spotify:
    """
    Autenticación con Spotify usando OAuth y devuelve el cliente de Spotipy.

    - Las credenciales se leen desde Settings (variables de entorno / .env).
    - cache_path guarda el token y evita tener que loguearse cada vez.
    """
    s = get_settings()

    auth_manager = SpotifyOAuth(
        client_id=s.spotify_client_id,
        client_secret=s.spotify_client_secret,
        redirect_uri=s.spotify_redirect_uri,
        scope=s.spotify_scope,
        cache_path=s.spotify_cache_path,
    )

    return spotipy.Spotify(auth_manager=auth_manager)
