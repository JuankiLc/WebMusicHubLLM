import logging
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware

from backend.auth.spotify_auth import authenticate_spotify
from backend.core.config import get_settings
from backend.core.logging import setup_logging
from backend.models.schemas import GeneratePlaylistResponse, PlaylistRequest, ProfileResponse
from backend.services.playlist_service import generate_ai_playlist
from backend.services.spotify_service import (
    get_artist_explorer_data,
    get_popularity_stats,
    get_profile,
    get_user_top_artists,
    get_user_top_tracks,
)
from backend.services.wallpaper_service import (
    compute_genre_counts_from_liked_songs,
    generate_wallpaper_image,
)

# ------------------------------------------------------------
# App setup
# ------------------------------------------------------------
setup_logging()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(
    title="Music Recommender API",
    description="Backend API para el proyecto (Spotify + LLM + Visual Analytics)",
    version="2.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ------------------------------------------------------------
# Basic health
# ------------------------------------------------------------
@app.get("/")
def root():
    return {"message": "Backend funcionando correctamente 🎶"}


# ------------------------------------------------------------
# Spotify: Top tracks / artists
# ------------------------------------------------------------
@app.get("/top-tracks")
def top_tracks():
    try:
        sp = authenticate_spotify()
        return get_user_top_tracks(sp)
    except Exception as e:
        logger.exception("Error en /top-tracks")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/top-artists")
def top_artists():
    try:
        sp = authenticate_spotify()
        return get_user_top_artists(sp)
    except Exception as e:
        logger.exception("Error en /top-artists")
        raise HTTPException(status_code=500, detail=str(e))


# ------------------------------------------------------------
# Spotify: Profile (solo popularidad global)
# ------------------------------------------------------------
@app.get("/me", response_model=ProfileResponse)
def me():
    try:
        sp = authenticate_spotify()

        profile = get_profile(sp)
        stats = get_popularity_stats(sp)

        # Devolvemos solo la popularidad global (media) para no saturar el perfil.
        return {
            **profile,
            "popularity_global": stats.get("avg_global"),
        }
    except Exception as e:
        logger.exception("Error en /me")
        raise HTTPException(status_code=500, detail=str(e))


# ------------------------------------------------------------
# Artist Explorer
# ------------------------------------------------------------
@app.get("/top-artists-explorer")
def top_artists_explorer(limit: int = Query(default=15, ge=1, le=50)):
    try:
        sp = authenticate_spotify()
        return get_artist_explorer_data(sp, limit=limit)
    except Exception as e:
        logger.exception("Error en /top-artists-explorer")
        raise HTTPException(status_code=500, detail=str(e))


# ------------------------------------------------------------
# AI playlist
# ------------------------------------------------------------
@app.post("/generate-ai-playlist", response_model=GeneratePlaylistResponse)
def generate_ai_playlist_endpoint(req: Optional[PlaylistRequest] = None):
    """
    - Si viene req.user_prompt, se usa como guía adicional.
    - Si no viene, se genera con el prompt base (perfil del usuario).
    """
    try:
        sp = authenticate_spotify()
        user_prompt = req.user_prompt if req else None

        created = generate_ai_playlist(sp, user_prompt=user_prompt)

        return {
            "message": "Playlist generada con IA",
            "playlist_id": created["playlist_id"],
            "playlist_url": created["playlist_url"],
            "generated_songs": created["generated_songs"],
        }

    except ValueError as e:
        logger.exception("Error de validación en /generate-ai-playlist")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Error en /generate-ai-playlist")
        raise HTTPException(status_code=500, detail=str(e))


# ------------------------------------------------------------
# Wallpaper: géneros + generación
# ------------------------------------------------------------
@app.get("/wallpaper/genres")
def wallpaper_genres():
    """
    Devuelve un listado de géneros con nº de canciones guardadas asociadas.

    Nota:
    - Spotify no da "género por canción".
    - Aquí el conteo se basa en los géneros del ARTISTA principal del track.
    - Una canción puede contar en varios géneros si el artista tiene varios.
    """
    try:
        sp = authenticate_spotify()
        return compute_genre_counts_from_liked_songs(sp)
    except Exception as e:
        logger.exception("Error en /wallpaper/genres")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/wallpaper")
def wallpaper(
    # Multi-select: ?genres=rap&genres=rock
    genres: list[str] = Query(default=[]),
    # Preset: "desktop" o "mobile"
    preset: str = Query(default="desktop"),
):
    """
    Genera un wallpaper PNG en mosaico:
    - Fuente: canciones guardadas (Liked Songs)
    - Dedup: portadas no repetidas
    - Filtro: múltiple por género (OR)
    - Resolución: preset desktop/mobile
    - Tile size: se calcula automáticamente para cubrir la resolución y luego se recorta al tamaño final.
    """
    try:
        sp = authenticate_spotify()
        buf = generate_wallpaper_image(sp, selected_genres=genres, preset=preset)
        return Response(buf.getvalue(), media_type="image/png")
    except Exception as e:
        logger.exception("Error en /wallpaper")
        raise HTTPException(status_code=500, detail=str(e))
