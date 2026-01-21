import logging
from typing import Any, Dict, List, Tuple
from spotipy import Spotify
from spotipy.exceptions import SpotifyException

from backend.services.ollama_service import ask_ollama, extract_json_from_text

logger = logging.getLogger(__name__)


def _safe_join(items: List[str], max_items: int = 12) -> str:
    """
    Une elementos para usarlos en prompts sin crear textos enormes.
    """
    items = [x.strip() for x in items if x and x.strip()]
    return ", ".join(items[:max_items])


def generate_playlist_prompt(user_top_tracks: List[Dict[str, Any]], user_top_artists: List[Dict[str, Any]]) -> str:
    """
    Prompt base (modo “sin user prompt”).
    """
    top_track_names = [t.get("name") for t in user_top_tracks if t.get("name")]
    top_artist_names = [a.get("name") for a in user_top_artists if a.get("name")]

    return f"""
Eres un asistente experto en música.
Quiero que generes una playlist personalizada.

Contexto del usuario:
- Artistas más escuchados: {_safe_join(top_artist_names)}
- Canciones más escuchadas: {_safe_join(top_track_names)}

Devuelve ÚNICAMENTE un JSON válido con este formato:
{{
  "playlist_name": "Nombre corto",
  "songs": [
    {{"song": "Título", "artist": "Artista"}},
    ...
  ]
}}

Reglas:
- 20 canciones
- Mezcla descubrimiento + coherencia con gustos
- No incluyas texto adicional fuera del JSON
""".strip()


def generate_playlist_prompt_with_user_input(
    user_top_tracks: List[Dict[str, Any]],
    user_top_artists: List[Dict[str, Any]],
    user_prompt: str
) -> str:
    """
    Prompt incorporando instrucciones del usuario.
    """
    base = generate_playlist_prompt(user_top_tracks, user_top_artists)

    return f"""
{base}

Instrucciones adicionales del usuario:
\"\"\"{user_prompt}\"\"\"

Asegúrate de respetar estas instrucciones sin perder la coherencia con el perfil.
""".strip()


def _fetch_user_context(sp: Spotify, limit: int = 25) -> Tuple[List[dict], List[dict]]:
    """
    Recupera un contexto ligero del usuario para construir prompts.

    Importante:
    - Aquí NO reautenticamos Spotify. Usamos el sp que ya tenemos.
    """
    top_tracks = sp.current_user_top_tracks(limit=limit, time_range="short_term").get("items", [])
    top_artists = sp.current_user_top_artists(limit=limit, time_range="short_term").get("items", [])
    return top_tracks, top_artists


def _search_track_id(sp: Spotify, song: str, artist: str) -> str | None:
    """
    Busca el ID del track en Spotify.

    Hacemos una búsqueda conservadora: track + artist.
    """
    q = f'track:"{song}" artist:"{artist}"'
    res = sp.search(q=q, type="track", limit=1)
    items = (res.get("tracks") or {}).get("items") or []
    return items[0].get("id") if items else None


def create_playlist_from_json(sp: Spotify, playlist_json: Dict[str, Any]) -> Dict[str, Any]:
    """
    Crea playlist en Spotify a partir del JSON devuelto por el LLM.

    Devuelve:
    - playlist_id
    - playlist_url (para frontend)
    - generated_songs (lista limpia)
    """
    playlist_name = playlist_json.get("playlist_name") or "AI Playlist"
    songs = playlist_json.get("songs") or []

    # Normalización mínima: quedarnos con dicts que tengan song y artist
    cleaned_songs = []
    for s in songs:
        if isinstance(s, dict) and s.get("song") and s.get("artist"):
            cleaned_songs.append({"song": s["song"], "artist": s["artist"]})

    # Si el modelo devolvió menos de 20, no petamos; seguimos.
    cleaned_songs = cleaned_songs[:20]

    me = sp.current_user()
    user_id = me.get("id")
    if not user_id:
        raise RuntimeError("No se pudo obtener el ID del usuario desde Spotify.")

    playlist = sp.user_playlist_create(user=user_id, name=playlist_name, public=False)
    playlist_id = playlist.get("id")
    playlist_url = (playlist.get("external_urls") or {}).get("spotify", "")

    if not playlist_id:
        raise RuntimeError("No se pudo crear la playlist (playlist_id vacío).")

    track_ids: List[str] = []
    for s in cleaned_songs:
        try:
            tid = _search_track_id(sp, s["song"], s["artist"])
            if tid:
                track_ids.append(tid)
        except SpotifyException:
            logger.exception("Error buscando track: %s - %s", s["song"], s["artist"])

    # Añadimos en bloques (Spotify tiene límites)
    chunk_size = 100
    for i in range(0, len(track_ids), chunk_size):
        sp.playlist_add_items(playlist_id, track_ids[i:i + chunk_size])

    return {
        "playlist_id": playlist_id,
        "playlist_url": playlist_url,
        "generated_songs": cleaned_songs,
    }


def generate_ai_playlist(sp: Spotify, user_prompt: str | None = None) -> Dict[str, Any]:
    """
    Flujo completo:
    1) Recuperar contexto del usuario
    2) Construir prompt (con o sin user_prompt)
    3) Llamar a Ollama
    4) Parsear JSON
    5) Crear playlist en Spotify
    """
    top_tracks, top_artists = _fetch_user_context(sp)

    if user_prompt and user_prompt.strip():
        prompt = generate_playlist_prompt_with_user_input(top_tracks, top_artists, user_prompt.strip())
    else:
        prompt = generate_playlist_prompt(top_tracks, top_artists)

    llm_text = ask_ollama(prompt)
    playlist_json = extract_json_from_text(llm_text)

    created = create_playlist_from_json(sp, playlist_json)
    return created
