from typing import List, Optional
from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    detail: str = Field(..., description="Descripción del error.")


class PlaylistRequest(BaseModel):
    """
    Request opcional para el endpoint de IA.

    - Si user_prompt es None o vacío, se genera playlist “a pelo” (modo antiguo).
    - Si viene texto, se incorpora al prompt del LLM.
    """
    user_prompt: Optional[str] = Field(default=None, description="Instrucciones del usuario para la playlist.")


class GeneratedSong(BaseModel):
    song: str
    artist: str


class GeneratePlaylistResponse(BaseModel):
    message: str
    playlist_id: str
    playlist_url: str
    generated_songs: List[GeneratedSong]


class TopTracksResponse(BaseModel):
    """
    Estructura flexible: tu frontend ya espera un dict con claves por time_range.
    Mantengo esa forma para no romperlo, pero lo tipamos de forma razonable.
    """
    short_term: list
    medium_term: list
    long_term: list


class TopArtistsResponse(BaseModel):
    short_term: list
    medium_term: list
    long_term: list


class ProfileResponse(BaseModel):
    id: Optional[str]
    display_name: Optional[str]
    followers: int
    image: Optional[str]
    country: Optional[str]
    product: Optional[str]
    href: Optional[str]

    popularity_short: Optional[float] = None
    popularity_medium: Optional[float] = None
    popularity_long: Optional[float] = None
    popularity_global: Optional[float] = None


class WallpaperResponse(BaseModel):
    """
    No lo usamos como response_model porque devolvemos bytes (image/png),
    pero lo dejo aquí como referencia de “contrato” si algún día devuelves
    metadata adicional (tamaño, número de portadas, etc.).
    """
    note: str
