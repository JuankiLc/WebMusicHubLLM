import logging
import math
import colorsys
from dataclasses import dataclass
from io import BytesIO
from typing import Dict, List, Optional, Tuple

import requests
from PIL import Image
from spotipy import Spotify

logger = logging.getLogger(__name__)


# ----------------------------
# Modelos internos
# ----------------------------

@dataclass(frozen=True)
class LikedTrackEntry:
    """
    Entrada mínima para el pipeline del wallpaper:
    - artist_id: para mapear géneros del artista principal
    - cover_url: portada del álbum (URL)
    """
    artist_id: str
    cover_url: str


@dataclass
class TileItem:
    """
    Tile listo para el mosaico + su "firma de color".
    - key: tupla ordenable (h, v, s) para ordenar visualmente
    - img: tile redimensionado (tile_size x tile_size)
    """
    key: Tuple[float, float, float]
    img: Image.Image


# ----------------------------
# Helpers
# ----------------------------

def _dedupe_preserve_order(urls: List[str]) -> List[str]:
    """Elimina URLs repetidas preservando el orden de aparición."""
    seen = set()
    out = []
    for u in urls:
        if u and u not in seen:
            seen.add(u)
            out.append(u)
    return out


def _compute_grid(n: int, aspect: float) -> Tuple[int, int]:
    """
    Calcula (rows, cols) intentando respetar el aspecto objetivo.
    aspect = width / height
    """
    if n <= 0:
        return 1, 1

    cols = max(1, math.ceil(math.sqrt(n * aspect)))
    rows = max(1, math.ceil(n / cols))
    return rows, cols


def _compute_tile_size_to_cover_target(rows: int, cols: int, target_w: int, target_h: int) -> int:
    """
    Queremos que el grid CUBRA la resolución objetivo (para recortar sin estirar):
      cols * tile >= target_w
      rows * tile >= target_h
    """
    return int(math.ceil(max(target_w / cols, target_h / rows)))


def _center_crop(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Recorte centrado al tamaño objetivo."""
    w, h = img.size
    if w < target_w or h < target_h:
        img = img.resize((max(w, target_w), max(h, target_h)))

    left = (img.size[0] - target_w) // 2
    top = (img.size[1] - target_h) // 2
    right = left + target_w
    bottom = top + target_h
    return img.crop((left, top, right, bottom))


def _diagonal_positions(rows: int, cols: int) -> List[Tuple[int, int]]:
    """
    Devuelve una lista de posiciones (r,c) en un orden "diagonal" (↘):
    primero se llenan diagonales por r+c:
      (0,0)
      (0,1),(1,0)
      (0,2),(1,1),(2,0)
      ...
    Esto ayuda a que un orden 1D de colores se perciba como gradiente diagonal.
    """
    positions = [(r, c) for r in range(rows) for c in range(cols)]
    positions.sort(key=lambda rc: (rc[0] + rc[1], rc[1]))  # (diagonal, luego columna)
    return positions


def _average_rgb_for_color(img_rgb: Image.Image, sample_size: int = 16) -> Tuple[int, int, int]:
    """
    Calcula un color medio rápido:
    - Redimensiona SOLO para estimar color (no afecta al render final del tile).
    """
    small = img_rgb.resize((sample_size, sample_size))
    pixels = list(small.getdata())

    if not pixels:
        return (0, 0, 0)

    r = sum(p[0] for p in pixels) / len(pixels)
    g = sum(p[1] for p in pixels) / len(pixels)
    b = sum(p[2] for p in pixels) / len(pixels)

    return int(r), int(g), int(b)


def _hvs_key_from_rgb(r: int, g: int, b: int) -> Tuple[float, float, float]:
    """
    Convierte RGB -> HSV y devuelve una key ordenable.
    - h: tono (0..1)
    - v: luminosidad (0..1)
    - s: saturación (0..1)

    Orden recomendado para gradiente suave:
      (h, v, s)
    """
    rf, gf, bf = r / 255.0, g / 255.0, b / 255.0
    h, s, v = colorsys.rgb_to_hsv(rf, gf, bf)
    return (h, v, s)


# ----------------------------
# Spotify: Liked songs + géneros
# ----------------------------

def _fetch_all_liked_track_entries(sp: Spotify) -> List[LikedTrackEntry]:
    """
    Lee TODAS las canciones guardadas (Liked Songs) y devuelve:
      (artist_id principal, cover_url)
    """
    entries: List[LikedTrackEntry] = []

    limit = 50
    offset = 0
    total = None

    logger.info("Wallpaper: leyendo Liked Songs...")

    while True:
        page = sp.current_user_saved_tracks(limit=limit, offset=offset)
        items = page.get("items", [])

        if total is None:
            total = page.get("total", 0)
            logger.info("Wallpaper: total liked songs según Spotify: %s", total)

        if not items:
            break

        for it in items:
            track = (it or {}).get("track") or {}
            artists = track.get("artists") or []
            if not artists:
                continue

            artist_id = artists[0].get("id")
            if not artist_id:
                continue

            album = track.get("album") or {}
            images = album.get("images") or []
            if not images:
                continue

            cover_url = images[0].get("url")  # imagen grande
            if not cover_url:
                continue

            entries.append(LikedTrackEntry(artist_id=artist_id, cover_url=cover_url))

        offset += limit

        if total and offset % 500 == 0:
            logger.info("Wallpaper: progreso lectura liked songs: %s/%s", min(offset, total), total)

    logger.info("Wallpaper: entradas leídas (con repetidas): %s", len(entries))
    return entries


def _fetch_artist_genres_map(sp: Spotify, artist_ids: List[str]) -> Dict[str, List[str]]:
    """
    artist_id -> [genres...] usando batch calls (máx 50 por llamada).
    """
    unique_ids = list(dict.fromkeys([aid for aid in artist_ids if aid]))
    genres_map: Dict[str, List[str]] = {}

    logger.info("Wallpaper: obteniendo géneros de artistas (únicos): %s", len(unique_ids))

    batch_size = 50
    for i in range(0, len(unique_ids), batch_size):
        batch = unique_ids[i:i + batch_size]
        try:
            data = sp.artists(batch)
            artists = data.get("artists") or []
            for a in artists:
                aid = a.get("id")
                if not aid:
                    continue
                genres_map[aid] = a.get("genres") or []
        except Exception:
            logger.exception("Wallpaper: error obteniendo batch de artistas (i=%s)", i)

    for aid in unique_ids:
        genres_map.setdefault(aid, [])

    return genres_map


def compute_genre_counts_from_liked_songs(sp: Spotify) -> List[Dict[str, int]]:
    """
    Cuenta canciones guardadas por género.
    Nota: el género se toma del ARTISTA principal del track.
    Una canción puede contar en varios géneros.
    """
    entries = _fetch_all_liked_track_entries(sp)
    if not entries:
        return []

    artist_ids = [e.artist_id for e in entries]
    genres_map = _fetch_artist_genres_map(sp, artist_ids)

    counts: Dict[str, int] = {}
    for e in entries:
        for g in genres_map.get(e.artist_id, []):
            counts[g] = counts.get(g, 0) + 1

    sorted_items = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    return [{"genre": g, "count": c} for g, c in sorted_items]


def _filter_entries_by_genres(
    entries: List[LikedTrackEntry],
    genres_map: Dict[str, List[str]],
    selected_genres: Optional[List[str]],
) -> List[LikedTrackEntry]:
    """
    Filtro múltiple (OR):
    - Si selected_genres vacío/None => no filtra
    - Si hay varios => entra si el artista tiene AL MENOS UNO
    """
    if not selected_genres:
        return entries

    wanted = {g.strip().lower() for g in selected_genres if g and g.strip()}
    if not wanted:
        return entries

    out: List[LikedTrackEntry] = []
    for e in entries:
        artist_genres = [g.lower() for g in (genres_map.get(e.artist_id, []) or [])]
        if any(g in wanted for g in artist_genres):
            out.append(e)

    return out


def get_cover_urls_for_wallpaper(
    sp: Spotify,
    selected_genres: Optional[List[str]] = None,
) -> List[str]:
    """
    Devuelve URLs de portada:
    - Liked Songs
    - filtro múltiple por géneros (OR)
    - dedupe por URL
    """
    entries = _fetch_all_liked_track_entries(sp)
    if not entries:
        return []

    artist_ids = [e.artist_id for e in entries]
    genres_map = _fetch_artist_genres_map(sp, artist_ids)

    filtered = _filter_entries_by_genres(entries, genres_map, selected_genres)

    cover_urls = _dedupe_preserve_order([e.cover_url for e in filtered])

    logger.info(
        "Wallpaper: covers únicas tras filtro (genres=%s): %s",
        ",".join(selected_genres) if selected_genres else "ALL",
        len(cover_urls),
    )
    return cover_urls


# ----------------------------
# Construcción del wallpaper (con orden por color)
# ----------------------------

def _download_and_prepare_tiles(
    cover_urls: List[str],
    tile_size: int,
    color_sample: int = 16,
) -> List[TileItem]:
    """
    Descarga portadas y crea TileItem (tile + key de color).
    - La key de color se calcula con una versión 16x16 (rápida), SOLO para ordenar.
    - El tile que se pega en el mosaico es tile_size x tile_size.
    """
    session = requests.Session()
    tiles: List[TileItem] = []

    for idx, url in enumerate(cover_urls):
        try:
            resp = session.get(url, timeout=25)
            resp.raise_for_status()

            img = Image.open(BytesIO(resp.content)).convert("RGB")

            # Color medio SOLO para ordenación (no afecta al render final)
            r, g, b = _average_rgb_for_color(img, sample_size=color_sample)
            key = _hvs_key_from_rgb(r, g, b)

            # Tile final (lo que se pega)
            tile = img.resize((tile_size, tile_size))

            tiles.append(TileItem(key=key, img=tile))
        except Exception:
            logger.exception("Wallpaper: error descargando/procesando portada: %s", url)

        if (idx + 1) % 300 == 0:
            logger.info("Wallpaper: descargadas/procesadas %s/%s portadas...", idx + 1, len(cover_urls))

    return tiles


def build_wallpaper_from_cover_urls(
    cover_urls: List[str],
    target_w: int,
    target_h: int,
    min_tile: int = 24,
    max_tile: int = 128,
    order_by_color: bool = True,
) -> BytesIO:
    """
    Genera un wallpaper PNG de tamaño EXACTO (target_w x target_h):
    - Grid según aspect ratio
    - Tile size dinámico para cubrir el target
    - Descarga + crea tiles
    - Orden por color (HSV) para gradiente diagonal ↘
    - Pega en orden diagonal
    - Recorte centrado final al target exacto
    """
    if not cover_urls:
        raise RuntimeError("No se encontraron portadas para generar el wallpaper.")

    aspect = target_w / target_h
    rows, cols = _compute_grid(len(cover_urls), aspect)

    tile = _compute_tile_size_to_cover_target(rows, cols, target_w, target_h)
    tile = max(min_tile, min(max_tile, tile))

    canvas_w = cols * tile
    canvas_h = rows * tile

    logger.info(
        "Wallpaper: target=%sx%s | grid=%sx%s | tile=%s | canvas=%sx%s | urls=%s",
        target_w, target_h, cols, rows, tile, canvas_w, canvas_h, len(cover_urls)
    )

    # Descarga y prepara tiles
    tiles = _download_and_prepare_tiles(cover_urls, tile_size=tile, color_sample=16)

    if not tiles:
        raise RuntimeError("No se pudieron descargar portadas para generar el wallpaper.")

    # Orden de tiles por color (HSV): key=(h, v, s)
    if order_by_color:
        tiles.sort(key=lambda t: (t.key[0], -t.key[1]))

    # Orden de pegado: diagonal ↘
    positions = _diagonal_positions(rows, cols)

    # Canvas
    canvas = Image.new("RGB", (canvas_w, canvas_h), color=(15, 15, 15))

    count = min(len(tiles), len(positions))
    logger.info("Wallpaper: pegando tiles: %s (de %s disponibles)", count, len(tiles))

    for i in range(count):
        r, c = positions[i]
        x = c * tile
        y = r * tile
        canvas.paste(tiles[i].img, (x, y))

        if (i + 1) % 500 == 0:
            logger.info("Wallpaper: pegados %s/%s tiles...", i + 1, count)

    # Recorte exacto
    final_img = _center_crop(canvas, target_w, target_h)

    buf = BytesIO()
    final_img.save(buf, format="PNG")
    buf.seek(0)

    logger.info("Wallpaper: terminado.")
    return buf


def generate_wallpaper_image(
    sp: Spotify,
    selected_genres: Optional[List[str]],
    preset: str,
) -> BytesIO:
    """
    Presets:
    - desktop: 2560x1440
    - mobile: 1080x1920

    Tile size se calcula automáticamente según nº de portadas y preset.
    Orden por color para gradiente diagonal ↘ activado por defecto.
    """
    preset = (preset or "desktop").lower().strip()

    if preset == "mobile":
        target_w, target_h = 1080, 1920
        min_tile, max_tile = 20, 96
    else:
        target_w, target_h = 2560, 1440
        min_tile, max_tile = 24, 128

    cover_urls = get_cover_urls_for_wallpaper(sp, selected_genres=selected_genres)

    return build_wallpaper_from_cover_urls(
        cover_urls=cover_urls,
        target_w=target_w,
        target_h=target_h,
        min_tile=min_tile,
        max_tile=max_tile,
        order_by_color=True,
    )
