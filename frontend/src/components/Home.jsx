import React, { useMemo, useState } from "react";

/**
 * Home = “primer vistazo”:
 * - Perfil arriba
 * - Abajo: rankings de canciones y artistas en dos columnas
 * - Un único selector de rango temporal (corto/medio/largo) que afecta a ambos
 *
 * Nota: topTracks y topArtists vienen del backend con claves:
 * - short_term
 * - medium_term
 * - long_term
 */
export default function Home({ profile, topTracks, topArtists, profileError, dataError }) {
  const [timeRange, setTimeRange] = useState("short_term");

  const ranges = useMemo(
    () => [
      { key: "short_term", label: "Corto plazo" },
      { key: "medium_term", label: "Medio plazo" },
      { key: "long_term", label: "Largo plazo" },
    ],
    []
  );

  // Datos según el rango seleccionado
  const tracksData = topTracks?.[timeRange];
  const artistsData = topArtists?.[timeRange];

  // Si el backend devolvió { error: "..." } en vez de lista
  const tracksIsError = tracksData && typeof tracksData === "object" && tracksData.error;
  const artistsIsError = artistsData && typeof artistsData === "object" && artistsData.error;

  if (profileError || dataError) {
    return (
      <div className="max-w-6xl mx-auto">
        <p className="text-red-600">Error cargando datos: {profileError || dataError}</p>
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="max-w-6xl mx-auto">
        <p className="text-gray-600">Cargando perfil…</p>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto space-y-8">
      {/* --- Perfil / resumen --- */}
      <div className="bg-white rounded-2xl shadow-lg p-6 border border-gray-100">
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-6">
          {/* Izquierda: foto + datos perfil */}
          <div className="flex items-center gap-5 min-w-0">
            {profile.image ? (
              <img
                src={profile.image}
                alt="Profile"
                className="w-20 h-20 rounded-full object-cover"
              />
            ) : (
              <div className="w-20 h-20 rounded-full bg-gray-200 flex items-center justify-center text-gray-600">
                N/A
              </div>
            )}

            <div className="min-w-0">
              <h1 className="text-3xl font-bold text-gray-900 truncate">
                {profile.display_name || "Usuario"}
              </h1>

              <p className="text-gray-600">
                Followers: <span className="font-semibold">{profile.followers}</span>
              </p>

              {profile.href && (
                <a
                  href={profile.href}
                  target="_blank"
                  rel="noreferrer"
                  className="text-sm text-blue-600 underline underline-offset-4"
                >
                  Ver perfil en Spotify
                </a>
              )}
            </div>
          </div>

          {/* Derecha: métrica única */}
          <div className="sm:self-start">
            <div className="bg-gray-50 rounded-xl p-4 border border-gray-100 w-full sm:w-[280px]">
              <div className="text-gray-500 text-sm">Popularidad media de escucha</div>
              <div className="mt-1 flex items-end gap-1">
                  <span className="text-2xl font-semibold text-gray-900">
                    {profile.popularity_global?.toFixed(1) ?? "-"}
                  </span>
                  <span className="text-l text-gray-400 pb-0.5">
                    /100
                  </span>
                </div>
            </div>
          </div>
        </div>
      </div>

      {/* --- Rankings (selector común + dos columnas) --- */}
      <div className="bg-white rounded-2xl shadow-lg p-6 border border-gray-100 space-y-5">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Rankings</h2>
            <p className="text-gray-600 text-sm mt-1">
              Selecciona el rango temporal para ajustar las listas.
            </p>
          </div>

          <RangeSelector ranges={ranges} value={timeRange} onChange={setTimeRange} />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* ===== Columna Tracks ===== */}
          <div className="bg-gray-50 rounded-2xl p-5 border border-gray-100">
            <div>
              <h3 className="text-xl font-bold text-gray-900">Top canciones</h3>
              <p className="text-gray-600 text-sm mt-1">
                Ranking por rango temporal (Spotify top tracks).
              </p>
            </div>

            <div className="mt-5">
              {!topTracks ? (
                <p className="text-gray-600">Cargando canciones…</p>
              ) : tracksIsError ? (
                <p className="text-red-600 text-sm">
                  Error obteniendo canciones: {tracksData.error}
                </p>
              ) : Array.isArray(tracksData) && tracksData.length > 0 ? (
                <ol className="space-y-3">
                  {tracksData.slice(0, 10).map((t, idx) => (
                    <li key={`${t["Spotify URL"] || t["Canción"]}-${idx}`} className="flex gap-3">
                      <div className="w-7 text-gray-500 font-semibold">{idx + 1}</div>

                      <div className="w-12 h-12 rounded-lg overflow-hidden bg-gray-100 shrink-0">
                        {t["Imagen"] ? (
                          <img
                            src={t["Imagen"]}
                            alt={t["Canción"]}
                            className="w-full h-full object-cover"
                          />
                        ) : null}
                      </div>

                      <div className="min-w-0 flex-1">
                        <div className="font-semibold text-gray-900 truncate">
                          {t["Spotify URL"] ? (
                            <a
                              href={t["Spotify URL"]}
                              target="_blank"
                              rel="noreferrer"
                              className="underline underline-offset-4"
                            >
                              {t["Canción"]}
                            </a>
                          ) : (
                            t["Canción"]
                          )}
                        </div>

                        <div className="text-sm text-gray-600 truncate">
                          {t["Artista"]} • {t["Álbum"]}
                        </div>

                        <div className="text-xs text-gray-500 mt-1">
                          Popularidad:{" "}
                          <span className="font-semibold">{t["Popularidad"] ?? "-"}</span>
                        </div>
                      </div>
                    </li>
                  ))}
                </ol>
              ) : (
                <p className="text-gray-600">No hay canciones para mostrar.</p>
              )}
            </div>
          </div>

          {/* ===== Columna Artists ===== */}
          <div className="bg-gray-50 rounded-2xl p-5 border border-gray-100">
            <div>
              <h3 className="text-xl font-bold text-gray-900">Top artistas</h3>
              <p className="text-gray-600 text-sm mt-1">
                Ranking por rango temporal (Spotify top artists).
              </p>
            </div>

            <div className="mt-5">
              {!topArtists ? (
                <p className="text-gray-600">Cargando artistas…</p>
              ) : artistsIsError ? (
                <p className="text-red-600 text-sm">
                  Error obteniendo artistas: {artistsData.error}
                </p>
              ) : Array.isArray(artistsData) && artistsData.length > 0 ? (
                <ol className="space-y-3">
                  {artistsData.slice(0, 10).map((a, idx) => (
                    <li key={`${a["Spotify URL"] || a["Artista"]}-${idx}`} className="flex gap-3">
                      <div className="w-7 text-gray-500 font-semibold">{idx + 1}</div>

                      <div className="w-12 h-12 rounded-lg overflow-hidden bg-gray-100 shrink-0">
                        {a["Imagen"] ? (
                          <img
                            src={a["Imagen"]}
                            alt={a["Artista"]}
                            className="w-full h-full object-cover"
                          />
                        ) : null}
                      </div>

                      <div className="min-w-0 flex-1">
                        <div className="font-semibold text-gray-900 truncate">
                          {a["Spotify URL"] ? (
                            <a
                              href={a["Spotify URL"]}
                              target="_blank"
                              rel="noreferrer"
                              className="underline underline-offset-4"
                            >
                              {a["Artista"]}
                            </a>
                          ) : (
                            a["Artista"]
                          )}
                        </div>

                        <div className="text-sm text-gray-600 truncate">
                          {a["Géneros"] || "Géneros no disponibles"}
                        </div>

                        <div className="text-xs text-gray-500 mt-1 flex flex-wrap gap-x-3 gap-y-1">
                          <span>
                            Followers:{" "}
                            <span className="font-semibold">{a["Followers"] ?? 0}</span>
                          </span>
                          <span>
                            Popularidad:{" "}
                            <span className="font-semibold">{a["Popularidad"] ?? "-"}</span>
                          </span>
                        </div>
                      </div>
                    </li>
                  ))}
                </ol>
              ) : (
                <p className="text-gray-600">No hay artistas para mostrar.</p>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

/**
 * Selector reusable para elegir rango temporal.
 * Es simple, pero deja el UI más limpio.
 */
function RangeSelector({ ranges, value, onChange }) {
  return (
    <div className="inline-flex bg-gray-50 border border-gray-200 rounded-xl p-1 gap-1">
      {ranges.map((r) => (
        <button
          key={r.key}
          onClick={() => onChange(r.key)}
          className={`px-3 py-1.5 rounded-lg text-sm font-medium transition
            ${value === r.key ? "bg-gray-900 text-white" : "text-gray-700 hover:bg-gray-100"}
          `}
        >
          {r.label}
        </button>
      ))}
    </div>
  );
}
