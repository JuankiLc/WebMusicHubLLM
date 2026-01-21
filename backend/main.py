# Backend para recomendador musical con integración Spotify y IA (Ollama)
import requests
from typing import Dict, Any, List
import json
from spotipy import SpotifyException
from backend.auth.spotify_auth import authenticate_spotify
from io import BytesIO
from PIL import Image
import math
import colorsys

# Consulta al modelo de IA Ollama y devuelve la respuesta generada
def ask_ollama(prompt):
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={"model": "gemma3:270m", "prompt": prompt},
        stream=True
    )
    result = ""
    for line in response.iter_lines():
        if line:
            data = json.loads(line)
            result += data.get("response", "")
    return result

# Muestra las canciones más escuchadas del usuario por período temporal
def show_user_top_tracks():
    sp = authenticate_spotify()  #autenticación local

    time_ranges = {
        "short_term": "Últimas semanas",
        "medium_term": "Últimos meses",
        "long_term": "Historial completo"
    }

    top_tracks_data = {}
    limit = 5

    for range_key, range_label in time_ranges.items():
        try:
            top_tracks = sp.current_user_top_tracks(limit=limit, time_range=range_key)
            tracks = [
                {
                    "Posición": i + 1,
                    "Canción": t["name"],
                    "Artista": ", ".join([a["name"] for a in t["artists"]]),
                    "Popularidad": t["popularity"]
                }
                for i, t in enumerate(top_tracks["items"])
            ]
            top_tracks_data[range_label] = tracks
        except Exception as e:
            print(f"Error obteniendo top tracks ({range_label}): {e}")
            top_tracks_data[range_label] = []

    return top_tracks_data

# Muestra los artistas más escuchados del usuario por período temporal
def show_user_top_artists():
    sp = authenticate_spotify()
    limit = 5

    time_ranges = {
        "short_term": "Últimas semanas",
        "medium_term": "Últimos meses",
        "long_term": "Historial completo"
    }

    top_artists_data = {}

    for range_key, range_label in time_ranges.items():
        try:
            top_artists = sp.current_user_top_artists(limit=limit, time_range=range_key)
            artists = [
                {
                    "Posición": i + 1,
                    "Artista": a["name"],
                    "Géneros": ", ".join(a["genres"]) if a["genres"] else "No disponible",
                    "Popularidad": a["popularity"]
                }
                for i, a in enumerate(top_artists["items"])
            ]
            top_artists_data[range_label] = artists
        except Exception as e:
            print(f"Error obteniendo top artistas ({range_label}): {e}")
            top_artists_data[range_label] = []

    return top_artists_data

# Obtiene lista de canciones top del usuario formateadas para prompts de IA
def get_user_top_songs():
    sp = authenticate_spotify()
    limit = 15
    user_top_songs = {}
    time_ranges = {
        "short_term": "Corto plazo (últimas semanas)",
        "medium_term": "Medio plazo (últimos meses)",
        "long_term": "Largo plazo (historial completo)"
    }
    for range_key, range_label in time_ranges.items():
        try:
            top_tracks = sp.current_user_top_tracks(limit=limit, time_range=range_key)
            songs = [
                f"{t['name']} - {', '.join([a['name'] for a in t['artists']])}"
                for t in top_tracks["items"]
            ]
            user_top_songs[range_key] = songs

        except Exception as e:
            print(f"Error obteniendo top tracks ({range_label}): {e}")
            user_top_songs[range_key] = []

    return user_top_songs

# Obtiene lista de artistas top del usuario formateados para prompts de IA
def get_user_top_artists():
    sp = authenticate_spotify()
    limit = 10
    user_top_artists = {}
    time_ranges = {
        "short_term": "Corto plazo (últimas semanas)",
        "medium_term": "Medio plazo (últimos meses)",
        "long_term": "Largo plazo (historial completo)"
    }

    for range_key, range_label in time_ranges.items():
        try:
            top_artists = sp.current_user_top_artists(limit=limit, time_range=range_key)
            artists = [a["name"] for a in top_artists["items"]]
            user_top_artists[range_key] = artists
        except Exception as e:
            print(f"Error obteniendo top artistas ({range_label}): {e}")
            user_top_artists[range_key] = []

    return user_top_artists

# Genera una playlist de IA basada en el perfil del usuario y opcionalmente en un prompt personalizado
def generate_ai_playlist(sp, user_prompt: str | None = None):
    user_top_songs = get_user_top_songs()
    user_top_artists = get_user_top_artists()

    if user_prompt:
        prompt = generate_playlist_prompt_with_user_input(
            user_top_songs,
            user_top_artists,
            user_prompt=user_prompt,
        )
    else:
        # tu prompt anterior “clásico”
        prompt = generate_playlist_prompt(user_top_songs, user_top_artists)

    response = ask_ollama(prompt)

    # Extraer JSON de la respuesta
    text = response.strip()
    start = text.find("{")
    end = text.rfind("}") + 1
    json_block = text[start:end]

    songs = []
    try:
        parsed = json.loads(json_block)
        raw_songs = parsed.get("generated_songs", [])

        normalized = []
        for item in raw_songs:
            if isinstance(item, dict):
                # Formato correcto: {"song": "...", "artist": "..."}
                title = item.get("song")
                artist = item.get("artist")
                if title and artist:
                    normalized.append({"song": title, "artist": artist})
            elif isinstance(item, str):
                # Formato alternativo: "Título - Artista"
                if " - " in item:
                    title, artist = item.split(" - ", 1)
                    normalized.append({"song": title.strip(), "artist": artist.strip()})
                else:
                    print(f"[WARN] No se pudo parsear la entrada de canción: {item}")

        songs = normalized

    except Exception as e:
        print(f"Error al parsear JSON de Ollama: {e}")
        print("Texto recibido del modelo:")
        print(text)

    playlist_url = None
    if songs:
        # usa aquí la función que ya tenías
        playlist_url = create_playlist_from_json(songs)

    return {
        "songs": songs,
        "playlist_url": playlist_url,
    }

# Calcula estadísticas de popularidad promedio de los top artistas por período
def get_popularity_stats(sp, limit=50):
    stats = {}
    medias = []

    ranges = [
        ("short_term", "short"),
        ("medium_term", "medium"),
        ("long_term", "long"),
    ]

    for time_range, label in ranges:
        try:
            resp = sp.current_user_top_tracks(limit=limit, time_range=time_range)
            tracks = resp.get("items", [])
            print(f"[DEBUG] {time_range} -> {len(tracks)} canciones")

            if not tracks:
                stats[f"avg_{label}"] = None
                stats[f"n_{label}"] = 0
                continue

            n = len(tracks)

            # Pesos, el primero pesa 3 veces mas que el ultimo
            weights = [
                3 - 2 * (i / (n - 1)) if n > 1 else 1
                for i in range(n)
            ]

            pops = [(t.get("popularity", 0) or 0) for t in tracks]
            weighted_sum = sum(p * w for p, w in zip(pops, weights))
            weight_total = sum(weights)

            avg_pop_weighted = weighted_sum / weight_total if weight_total else None

            stats[f"avg_{label}"] = avg_pop_weighted
            stats[f"n_{label}"] = len(tracks)

            if avg_pop_weighted is not None:
                medias.append(avg_pop_weighted)

        except Exception as e:
            print(f"[ERROR] get_track_popularity_stats_weighted {time_range}: {e}")
            stats[f"avg_{label}"] = None
            stats[f"n_{label}"] = 0

    stats["avg_global"] = sum(medias) / len(medias) if medias else None

    print("[DEBUG] popularity stats (tracks, weighted):", stats)
    return stats

# Obtiene datos detallados de artistas top para el explorador (tracks, álbumes, relacionados)
def get_artist_explorer_data(limit: int = 5, time_range: str = "long_term") -> Dict[str, Any]:
    sp = authenticate_spotify()
    results = sp.current_user_top_artists(limit=limit, time_range=time_range)
    artists: List[Dict[str, Any]] = []

    for artist in results["items"]:
        artist_id = artist["id"]

        # Obtener top tracks del artista
        try:
            top_tracks_raw = sp.artist_top_tracks(artist_id)["tracks"][:5]
        except SpotifyException as e:
            print(f"[WARN] Error al obtener top_tracks de {artist_id}: {e}")
            top_tracks_raw = []

        # Obtener álbumes oficiales del artista
        try:
            albums_raw = sp.artist_albums(artist_id, include_groups="album")["items"]
        except SpotifyException as e:
            print(f"[WARN] Error al obtener álbumes de {artist_id}: {e}")
            albums_raw = []

        seen = set()
        albums = []
        for a in albums_raw:
            name = a.get("name")
            if name and name not in seen:
                seen.add(name)
                albums.append(a)

        # Obtener artistas relacionados
        try:
            related_resp = sp.artist_related_artists(artist_id)
            related_raw = related_resp.get("artists", [])[:5]
        except SpotifyException as e:
            print(f"[WARN] Error al obtener related_artists de {artist_id}: {e}")
            related_raw = []

        artists.append({
            "id": artist_id,
            "name": artist.get("name"),
            "images": artist.get("images", []),
            "genres": artist.get("genres", []),
            "followers": artist.get("followers", {}).get("total", 0),
            "popularity": artist.get("popularity", 0),
            "external_url": artist.get("external_urls", {}).get("spotify"),

            "top_albums": [
                {
                    "name": a.get("name"),
                    "release_date": a.get("release_date"),
                    "image": (a.get("images") or [{}])[0].get("url"),
                }
                for a in albums[:3]
            ],

            "top_tracks": [
                {
                    "name": t.get("name"),
                    "popularity": t.get("popularity", 0),
                    "preview_url": t.get("preview_url"),
                    "album_image": (t.get("album", {}).get("images") or [{}])[0].get("url"),
                }
                for t in top_tracks_raw
            ],

            "related_artists": [
                {
                    "name": r.get("name"),
                    "image": (r.get("images") or [{}])[0].get("url"),
                    "popularity": r.get("popularity", 0),
                }
                for r in related_raw
            ],
        })

    return {"artists": artists}

# Crea prompt para IA basado únicamente en perfil musical del usuario
def generate_playlist_prompt(user_top_songs, user_top_artists):
    # Extraer canciones
    short_songs = user_top_songs.get("short_term", [])
    medium_songs = user_top_songs.get("medium_term", [])
    long_songs = user_top_songs.get("long_term", [])

    # Extraer artistas
    short_artists = user_top_artists.get("short_term", [])
    medium_artists = user_top_artists.get("medium_term", [])
    long_artists = user_top_artists.get("long_term", [])

    prompt = f"""
Eres un experto musical que analiza los hábitos de escucha de un usuario y crea playlists personalizadas.
A continuación tienes las canciones y artistas más escuchados del usuario, clasificados por periodo temporal:

🎵 **CANCIONES**
Corto plazo (últimas semanas):
{chr(10).join('- ' + song for song in short_songs)}

Medio plazo (últimos meses):
{chr(10).join('- ' + song for song in medium_songs)}

Largo plazo (historial completo):
{chr(10).join('- ' + song for song in long_songs)}

🎤 **ARTISTAS**
Corto plazo (últimas semanas):
{chr(10).join('- ' + artist for artist in short_artists)}

Medio plazo (últimos meses):
{chr(10).join('- ' + artist for artist in medium_artists)}

Largo plazo (historial completo):
{chr(10).join('- ' + artist for artist in long_artists)}

Tu tarea es crear una lista de reproducción personalizada de 30 canciones con base en los estilos predominantes y las canciones y artistas más repetidos, 
combinando artistas favoritos con nuevos del mismo estilo (por favor no repitas canciones ni un artista mas de 5 veces). 
No incluyas ningún texto explicativo, análisis ni comentarios fuera del formato JSON.

Devuelve **únicamente** un JSON con el siguiente formato exacto (y nada más):

{{
  "generated_songs": [
    {{"song": "Título de la canción", "artist": "Nombre del artista"}},
    ...
  ]
}}

Reglas:
- No escribas introducciones, explicaciones ni texto antes o después del JSON.
- No devuelvas varios JSON.
- No incluyas secciones como "análisis" o "recomendaciones".
- Solo debe existir **un único bloque JSON** que empiece por `{{` y termine por `}}`.
"""
    return prompt.strip()

# Genera prompt para IA incluyendo input personalizado del usuario
def generate_playlist_prompt_with_user_input(user_top_songs, user_top_artists, user_prompt: str | None = None):

    extra = user_prompt.strip() if user_prompt else "El usuario no ha dado instrucciones adicionales."

    songs_text = ""
    for rango, songs in user_top_songs.items():
        songs_text += f"\n[{rango}]\n"
        for s in songs:
            songs_text += f"- {s}\n"

    artists_text = ""
    for rango, artists in user_top_artists.items():
        artists_text += f"\n[{rango}]\n"
        for a in artists:
            artists_text += f"- {a}\n"

    prompt = f"""
    Eres un experto en recomendación musical y creación de playlists personalizadas en Spotify.

    Conoces el perfil del usuario gracias a sus canciones y artistas más escuchados, y además el usuario
    te explica lo que quiere en lenguaje natural.

    ### Perfil del usuario

    Top canciones (por rango de tiempo):
    {songs_text}

    Top artistas (por rango de tiempo):
    {artists_text}

    ### Instrucciones concretas del usuario para esta playlist

    \"\"\"{extra}\"\"\"


    ### Objetivo

    Genera una playlist personalizada que:
    - Esté influenciada por los gustos del usuario solo si el prompt asi lo indica(canciones/artistas de arriba).
    - Tenga muy en cuenta las instrucciones del usuario (géneros, artistas, mood, idioma, etc.).
    - Combine temas que ya escuche con descubrimientos nuevos, pero coherentes con su perfil.
    - Sea apta para escuchar en Spotify (canciones reales, artistas reales).
    - No repitas canciones y no pongas más de 5 canciones del mismo artista.
    - Tenga 40 canciones.

    ### Formato de salida

    Devuélveme **EXCLUSIVAMENTE** un JSON válido con esta estructura exacta:

    {{
      "generated_songs": [
        {{"song": "Título de la canción", "artist": "Nombre del artista"}},
        {{"song": "Otra canción", "artist": "Otro artista"}}
      ]
    }}

    Reglas:
    - No añadas comentarios, explicaciones ni texto fuera del JSON.
    - No devuelvas claves adicionales, solo "generated_songs".
    - No devuelvas varios JSON, únicamente uno.
    """

    return prompt.strip()

# Crea una playlist en Spotify a partir de lista de canciones generada por IA
def create_playlist_from_json(songs):
    sp = authenticate_spotify()
    if not songs:
        print("No se recibieron canciones para crear la playlist.")
        return None

    try:
        user_id = sp.current_user()["id"]
        playlist_name = "Playlist generada por IA 🤖"
        playlist_description = "Playlist creada automáticamente en función de tus hábitos musicales recientes"

        # Crear la playlist
        playlist = sp.user_playlist_create(
            user=user_id,
            name=playlist_name,
            public=False,
            description=playlist_description
        )
        playlist_id = playlist["id"]

        track_ids = []
        for s in songs:
            song = s.get("song")
            artist = s.get("artist")

            track_id = get_track_id(song, artist)
            if track_id:
                track_ids.append(track_id)
            else:
                print(f"No se encontró: {song} - {artist}")

        if track_ids:
            sp.playlist_add_items(playlist_id, track_ids)
            print(f"\nPlaylist '{playlist_name}' creada con {len(track_ids)} canciones.")
        else:
            print("No se encontraron canciones válidas para añadir a la playlist.")

        return playlist_id

    except Exception as e:
        print(f"Error al crear la playlist: {e}")
        return None

# Busca y devuelve el ID de Spotify de un artista por nombre
def get_artist_id(name):
    sp = authenticate_spotify()
    results = sp.search(q=f"artist:{name}", type="artist", limit=1)
    if results["artists"]["items"]:
        return results["artists"]["items"][0]["id"]
    return None

# Busca y devuelve el ID de Spotify de una canción por nombre y artista opcional
def get_track_id(name, artist=None):
    sp = authenticate_spotify()
    query = f"track:{name}"
    if artist:
        query += f" artist:{artist}"
    results = sp.search(q=query, type="track", limit=1)
    if results["tracks"]["items"]:
        return results["tracks"]["items"][0]["id"]
    return None


# ============================================================
# =====================  WALLPAPER (NUEVO)  ====================
# ============================================================

def get_favorites_cover_urls(
    scan_limit_tracks: int = 4000,
    target_count: int = 1200,
) -> list[str]:
    """
    Obtiene URLs únicas de covers desde las canciones guardadas en Favoritos (Saved Tracks).
    Deduplica por album.id (más robusto que por URL).
    """
    sp = authenticate_spotify()

    seen_album_ids: set[str] = set()
    urls: list[str] = []

    limit = 50
    offset = 0

    while offset < scan_limit_tracks and len(urls) < target_count:
        try:
            resp = sp.current_user_saved_tracks(limit=limit, offset=offset)
            items = resp.get("items", [])
        except Exception as e:
            print(f"[WARN] Error obteniendo saved tracks offset={offset}: {e}")
            break

        if not items:
            break

        for it in items:
            track = it.get("track") or {}
            album = track.get("album") or {}
            album_id = album.get("id")
            images = album.get("images") or []

            if not album_id or not images:
                continue

            if album_id in seen_album_ids:
                continue

            cover_url = images[0].get("url")  # mayor resolución
            if not cover_url:
                continue

            seen_album_ids.add(album_id)
            urls.append(cover_url)

            if len(urls) >= target_count:
                break

        offset += limit

        # si no hay siguiente página, paramos
        if resp.get("next") is None:
            break

    print("[DEBUG] covers (favoritos) obtenidas para wallpaper:", len(urls))
    return urls[:target_count]


def _choose_grid_for_wallpaper(
    n: int,
    max_cells: int = 1200,
    target_ratio: float = 16 / 9,
) -> tuple[int, int]:
    """
    Elige (rows, cols) para que el collage sea agradable (aprox. 16:9),
    y permita dejar fuera covers si sobran.
    """
    if n <= 0:
        return (0, 0)

    n = min(n, max_cells)

    best = None
    for cols in range(6, 80):
        rows = math.ceil(n / cols)
        cells = rows * cols
        if cells > max_cells:
            continue

        ratio = cols / rows
        empty = cells - n
        score = abs(ratio - target_ratio) + (empty / max_cells) * 0.15

        if best is None or score < best["score"]:
            best = {"rows": rows, "cols": cols, "score": score}

    if best:
        return best["rows"], best["cols"]

    cols = math.ceil(math.sqrt(n))
    rows = math.ceil(n / cols)
    return rows, cols


def build_wallpaper_from_cover_urls(
    urls: list[str],
    cell_size: int = 70,
    rows: int | None = None,
    cols: int | None = None,
) -> BytesIO:
    """
    Construye un wallpaper en grid 2D organizando covers por color (HSV) en un lienzo.
    """
    if not urls:
        raise ValueError("No se proporcionaron URLs de covers")

    items: list[dict] = []

    # 1) Descargar imágenes y calcular HSV
    for url in urls:
        try:
            resp = requests.get(url, timeout=10)
            resp.raise_for_status()
            img = Image.open(BytesIO(resp.content)).convert("RGB")
            img = img.resize((cell_size, cell_size))

            # Color medio aproximado
            small = img.resize((1, 1), Image.LANCZOS)
            r, g, b = small.getpixel((0, 0))
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)

            items.append({"img": img, "h": h, "s": s, "v": v})

        except Exception as e:
            print(f"[WARN] Error descargando cover {url}: {e}")

    if not items:
        raise ValueError("No se pudo descargar ninguna cover")

    n = len(items)

    # 2) Definir tamaño del grid
    if rows is None or cols is None:
        cols = math.ceil(math.sqrt(n))
        rows = math.ceil(n / cols)
    else:
        max_cells = rows * cols
        if n > max_cells:
            items = items[:max_cells]
            n = len(items)

    assert rows is not None and cols is not None

    width = cols * cell_size
    height = rows * cell_size

    # ---- NORMALIZAR H y V PARA USAR TODO EL GRID ----
    h_values = [it["h"] for it in items]
    v_values = [it["v"] for it in items]

    h_min, h_max = min(h_values), max(h_values)
    v_min, v_max = min(v_values), max(v_values)
    eps = 1e-6

    grid: list[list[Image.Image | None]] = [[None for _ in range(cols)] for _ in range(rows)]
    max_dim = max(rows, cols)

    # 3) Asignar portadas por (Hue -> col) y (Value -> row)
    for item in items:
        img = item["img"]
        h = item["h"]
        v = item["v"]

        h_norm = (h - h_min) / (h_max - h_min + eps)
        v_norm = (v - v_min) / (v_max - v_min + eps)

        col_target = int(round(h_norm * (cols - 1)))
        row_target = int(round((1.0 - v_norm) * (rows - 1)))

        col_target = max(0, min(cols - 1, col_target))
        row_target = max(0, min(rows - 1, row_target))

        placed = False
        for radius in range(0, max_dim):
            for dr in range(-radius, radius + 1):
                for dc in range(-radius, radius + 1):
                    rr = row_target + dr
                    cc = col_target + dc
                    if 0 <= rr < rows and 0 <= cc < cols and grid[rr][cc] is None:
                        grid[rr][cc] = img
                        placed = True
                        break
                if placed:
                    break
            if placed:
                break

        if not placed:
            for rr in range(rows):
                for cc in range(cols):
                    if grid[rr][cc] is None:
                        grid[rr][cc] = img
                        placed = True
                        break
                if placed:
                    break

    # 4) Pintar canvas
    canvas = Image.new("RGB", (width, height), color=(0, 0, 0))
    for row in range(rows):
        for col in range(cols):
            img = grid[row][col]
            if img is not None:
                canvas.paste(img, (col * cell_size, row * cell_size))

    buf = BytesIO()
    canvas.save(buf, format="PNG")
    buf.seek(0)
    return buf


def generate_wallpaper_image() -> BytesIO:
    """
    Wallpaper basado en favoritos del usuario.
    Más celdas + más pequeño para que entren MUCHAS portadas.
    """
    max_cells = 1200
    cell_size = 70

    urls = get_favorites_cover_urls(scan_limit_tracks=4000, target_count=max_cells)

    if not urls:
        raise ValueError("No se pudieron obtener covers desde favoritos")

    rows, cols = _choose_grid_for_wallpaper(len(urls), max_cells=max_cells, target_ratio=16/9)
    urls = urls[: rows * cols]

    return build_wallpaper_from_cover_urls(
        urls,
        cell_size=cell_size,
        rows=rows,
        cols=cols,
    )


# Función principal (código legacy cuando era un script standalone)
def main():
    pass


if __name__ == "__main__":
    main()
