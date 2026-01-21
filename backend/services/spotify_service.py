import logging
from typing import Dict, Any, List, Optional
from spotipy import Spotify
from spotipy.exceptions import SpotifyException

logger = logging.getLogger(__name__)


def get_user_top_tracks(sp: Spotify, limit: int = 50) -> Dict[str, Any]:
    """
    Devuelve top tracks en 3 rangos de tiempo.
    Mantengo el formato que ya estabas usando (para no romper el frontend).
    """
    time_ranges = {
        "short_term": "Corto plazo",
        "medium_term": "Últimos meses",
        "long_term": "Historial completo",
    }

    results: Dict[str, Any] = {}
    for range_key in time_ranges.keys():
        try:
            top_tracks = sp.current_user_top_tracks(limit=limit, time_range=range_key)
            tracks = []
            for i, t in enumerate(top_tracks.get("items", [])):
                artists = ", ".join([a["name"] for a in t.get("artists", [])])
                tracks.append({
                    "Posición": i + 1,
                    "Canción": t.get("name"),
                    "Artista": artists,
                    "Álbum": (t.get("album") or {}).get("name"),
                    "Popularidad": t.get("popularity"),
                    "Spotify URL": (t.get("external_urls") or {}).get("spotify"),
                    "Imagen": (((t.get("album") or {}).get("images") or [{}])[0]).get("url"),
                })
            results[range_key] = tracks
        except SpotifyException as e:
            logger.exception("Error obteniendo top tracks (%s)", range_key)
            results[range_key] = {"error": str(e)}

    return results


def get_user_top_artists(sp: Spotify, limit: int = 50) -> Dict[str, Any]:
    """
    Devuelve top artists en 3 rangos de tiempo.
    """
    time_ranges = {
        "short_term": "Corto plazo",
        "medium_term": "Últimos meses",
        "long_term": "Historial completo",
    }

    results: Dict[str, Any] = {}
    for range_key in time_ranges.keys():
        try:
            top_artists = sp.current_user_top_artists(limit=limit, time_range=range_key)
            artists = []
            for i, a in enumerate(top_artists.get("items", [])):
                artists.append({
                    "Posición": i + 1,
                    "Artista": a.get("name"),
                    "Géneros": ", ".join(a.get("genres") or []) if a.get("genres") else "No disponible",
                    "Followers": (a.get("followers") or {}).get("total", 0),
                    "Popularidad": a.get("popularity"),
                    "Spotify URL": (a.get("external_urls") or {}).get("spotify"),
                    "Imagen": ((a.get("images") or [{}])[0]).get("url"),
                })
            results[range_key] = artists
        except SpotifyException as e:
            logger.exception("Error obteniendo top artists (%s)", range_key)
            results[range_key] = {"error": str(e)}

    return results


def get_popularity_stats(sp: Spotify, limit: int = 50) -> Dict[str, Optional[float]]:
    """
    Calcula popularidad media para top tracks en cada rango y global.

    Devuelve floats o None si algo falla.
    """
    def avg_pop(items: List[dict]) -> Optional[float]:
        pops = [t.get("popularity") for t in items if isinstance(t.get("popularity"), int)]
        return round(sum(pops) / len(pops), 2) if pops else None

    stats = {"avg_short": None, "avg_medium": None, "avg_long": None, "avg_global": None}
    ranges = ["short_term", "medium_term", "long_term"]

    all_pops: List[int] = []

    for r in ranges:
        try:
            top_tracks = sp.current_user_top_tracks(limit=limit, time_range=r).get("items", [])
            stats[f"avg_{r.split('_')[0]}"] = avg_pop(top_tracks)
            all_pops.extend([t.get("popularity") for t in top_tracks if isinstance(t.get("popularity"), int)])
        except SpotifyException:
            logger.exception("Error calculando stats de popularidad (%s)", r)

    if all_pops:
        stats["avg_global"] = round(sum(all_pops) / len(all_pops), 2)

    return stats


def get_profile(sp: Spotify) -> Dict[str, Any]:
    """
    Devuelve información básica del usuario y métricas de popularidad.
    """
    me = sp.current_user()
    images = me.get("images") or []

    return {
        "id": me.get("id"),
        "display_name": me.get("display_name"),
        "followers": (me.get("followers") or {}).get("total", 0),
        "image": images[0]["url"] if images else None,
        "country": me.get("country"),
        "product": me.get("product"),
        "href": (me.get("external_urls") or {}).get("spotify"),
    }


def get_artist_explorer_data(sp: Spotify, limit: int = 15) -> List[Dict[str, Any]]:
    """
    Construye el dataset para el Artist Explorer:
    - top artists short_term
    - para cada artista: géneros, followers, popularidad
    - top albums (a partir de tracks top del artista)
    - top tracks del artista
    """
    top = sp.current_user_top_artists(limit=limit, time_range="long_term")
    artists = top.get("items", [])

    result: List[Dict[str, Any]] = []

    for a in artists:
        artist_id = a.get("id")
        if not artist_id:
            continue

        # Top tracks del artista (mercado del usuario si existe)
        top_tracks = sp.artist_top_tracks(artist_id, country="DE").get("tracks", [])

        # Deducir “top albums” a partir de esos tracks
        album_map: Dict[str, Dict[str, Any]] = {}
        for t in top_tracks:
            album = t.get("album") or {}
            album_id = album.get("id")
            if not album_id:
                continue
            if album_id not in album_map:
                images = album.get("images") or []
                album_map[album_id] = {
                    "name": album.get("name"),
                    "image": images[0]["url"] if images else None,
                    "url": (album.get("external_urls") or {}).get("spotify"),
                }

        albums = list(album_map.values())[:6]

        tracks = []
        for t in top_tracks[:8]:
            tracks.append({
                "name": t.get("name"),
                "url": (t.get("external_urls") or {}).get("spotify"),
                "popularity": t.get("popularity"),
            })

        result.append({
            "name": a.get("name"),
            "image": ((a.get("images") or [{}])[0]).get("url"),
            "followers": (a.get("followers") or {}).get("total", 0),
            "popularity": a.get("popularity"),
            "genres": a.get("genres") or [],
            "spotify_url": (a.get("external_urls") or {}).get("spotify"),
            "top_albums": albums,
            "top_tracks": tracks,
        })

    return result
