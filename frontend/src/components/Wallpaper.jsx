import { useEffect, useMemo, useState } from "react";
import axios from "axios";
import { API_URL } from "../config";

export default function Wallpaper({ prefetchedGenres = null }) {
  const [imageUrl, setImageUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const [loadingGenres, setLoadingGenres] = useState(false);
  const [error, setError] = useState(null);

  const [genres, setGenres] = useState([]); // [{genre, count}, ...]
  const [selectedGenres, setSelectedGenres] = useState([]); // multi

  // desktop | mobile
  const [preset, setPreset] = useState("desktop");

  // Limpieza de blob url (evita leaks si generas muchas veces)
  useEffect(() => {
    return () => {
      if (imageUrl && imageUrl.startsWith("blob:")) {
        URL.revokeObjectURL(imageUrl);
      }
    };
  }, [imageUrl]);

  // Si llegan géneros precargados, úsalos directamente
  useEffect(() => {
    if (Array.isArray(prefetchedGenres)) {
      setGenres(prefetchedGenres);
    }
  }, [prefetchedGenres]);

  // Cargar géneros + counts al entrar (solo si NO estaban precargados)
  useEffect(() => {
    async function loadGenres() {
      // Si ya están puestos (por prefetch), no repitas request
      if (Array.isArray(prefetchedGenres)) return;

      setLoadingGenres(true);
      setError(null);
      try {
        const res = await axios.get(`${API_URL}/wallpaper/genres`);
        setGenres(Array.isArray(res.data) ? res.data : []);
      } catch (e) {
        const msg = e?.response?.data?.detail || e.message || "Error cargando géneros";
        setError(msg);
      } finally {
        setLoadingGenres(false);
      }
    }

    loadGenres();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const topGenres = useMemo(() => (genres || []).slice(0, 30), [genres]);

  const toggleGenre = (g) => {
    setSelectedGenres((prev) => {
      const lower = (g || "").toLowerCase();
      const exists = prev.some((x) => x.toLowerCase() === lower);

      if (exists) {
        return prev.filter((x) => x.toLowerCase() !== lower);
      }
      return [...prev, g];
    });
  };

  const clearGenres = () => setSelectedGenres([]);

  const handleGenerate = async () => {
    setLoading(true);
    setError(null);

    try {
      if (imageUrl && imageUrl.startsWith("blob:")) {
        URL.revokeObjectURL(imageUrl);
      }

      const params = new URLSearchParams();
      params.set("preset", preset);

      // multi: genres=rap&genres=rock...
      selectedGenres.forEach((g) => params.append("genres", g));

      const res = await axios.get(`${API_URL}/wallpaper?${params.toString()}`, {
        responseType: "blob",
      });

      const url = URL.createObjectURL(res.data);
      setImageUrl(url);
    } catch (e) {
      const msg = e?.response?.data?.detail || e.message || "Error generando wallpaper";
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const presetLabel =
    preset === "mobile" ? "Mobile (1080×1920)" : "Desktop (2560×1440)";

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div className="min-w-[280px]">
          <h1 className="text-3xl font-bold text-gray-900">Wallpaper</h1>
          <p className="text-gray-600">
            Mosaico de portadas a partir de tus canciones guardadas (Liked Songs).
          </p>
          <p className="text-gray-500 text-sm mt-1">
            Selecciona uno o varios géneros para controlar el estilo visual y el tiempo de generación.
          </p>
        </div>

        <div className="flex items-center gap-2">
          {/* Preset selector */}
          <div className="inline-flex bg-gray-50 border border-gray-200 rounded-xl p-1 gap-1">
            <button
              onClick={() => setPreset("desktop")}
              className={`px-3 py-2 rounded-lg text-sm font-medium transition
                ${preset === "desktop" ? "bg-gray-900 text-white" : "text-gray-700 hover:bg-gray-100"}
              `}
              disabled={loading}
            >
              Desktop
            </button>
            <button
              onClick={() => setPreset("mobile")}
              className={`px-3 py-2 rounded-lg text-sm font-medium transition
                ${preset === "mobile" ? "bg-gray-900 text-white" : "text-gray-700 hover:bg-gray-100"}
              `}
              disabled={loading}
            >
              Mobile
            </button>
          </div>

          {/* Generate */}
          <button
            onClick={handleGenerate}
            disabled={loading}
            className={`px-6 py-3 rounded-full text-white font-semibold shadow-md transition
              ${loading ? "bg-gray-300 cursor-not-allowed" : "bg-gray-900 hover:bg-gray-800"}
            `}
          >
            {loading ? "Generando..." : "Generar wallpaper"}
          </button>
        </div>
      </div>

      {/* Estado + filtros */}
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <div className="text-sm text-gray-700">
          <span className="font-semibold">Resolución:</span>{" "}
          <span className="text-gray-600">{presetLabel}</span>
        </div>

        <div className="text-sm text-gray-700">
          <span className="font-semibold">Filtro:</span>{" "}
          {selectedGenres.length > 0 ? (
            <span className="text-gray-600">
              {selectedGenres.join(", ")}{" "}
              <button
                onClick={clearGenres}
                className="text-gray-500 hover:text-gray-800 underline underline-offset-4 ml-2"
                disabled={loading}
              >
                quitar filtro
              </button>
            </span>
          ) : (
            <span className="text-gray-500">ninguno (todas las canciones guardadas)</span>
          )}
        </div>
      </div>

      {/* Géneros (multi-select) */}
      <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-5 space-y-3">
        <div className="flex items-baseline justify-between gap-3 flex-wrap">
          <h2 className="text-lg font-semibold text-gray-900">Tus géneros</h2>
          <p className="text-sm text-gray-500">
            (cuenta basada en géneros del artista principal)
          </p>
        </div>

        {loadingGenres ? (
          <p className="text-gray-600">Cargando géneros…</p>
        ) : topGenres.length === 0 ? (
          <p className="text-gray-600">No hay géneros para mostrar.</p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {topGenres.map((g) => {
              const active = selectedGenres.some(
                (x) => x.toLowerCase() === (g.genre || "").toLowerCase()
              );

              return (
                <button
                  key={g.genre}
                  onClick={() => toggleGenre(g.genre)}
                  disabled={loading}
                  className={`px-3 py-2 rounded-xl border text-sm transition flex items-center gap-2
                    ${active
                      ? "bg-gray-900 text-white border-gray-900"
                      : "bg-gray-50 text-gray-800 border-gray-200 hover:bg-gray-100"}
                  `}
                  title="Añadir/quitar género"
                >
                  <span className="font-medium">{g.genre}</span>
                  <span className={`${active ? "text-white/70" : "text-gray-500"}`}>
                    {g.count}
                  </span>
                </button>
              );
            })}
          </div>
        )}
      </div>

      {error && <p className="text-red-600">Error: {error}</p>}

      {/* Resultado */}
      {imageUrl ? (
        <div className="rounded-2xl overflow-hidden shadow-xl border border-gray-200">
          <img src={imageUrl} alt="Wallpaper musical" className="w-full h-auto block" />
        </div>
      ) : (
        !loading && (
          <p className="text-gray-600">
            Pulsa en <strong>“Generar wallpaper”</strong> para crear la imagen.
          </p>
        )
      )}
    </div>
  );
}
