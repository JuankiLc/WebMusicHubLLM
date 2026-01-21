// src/components/ArtistExplorer.jsx
import React from "react";

/**
 * ArtistExplorer ahora es un componente “presentacional”.
 * Es decir: NO hace fetch por su cuenta.
 *
 * Ventajas:
 * - Evitamos peticiones duplicadas
 * - El estado (loading/error/data) vive en App.jsx de forma coherente
 * - Es más fácil testear y mantener
 */
export default function ArtistExplorer({ data = [], loading = false, error = null }) {
  if (loading) {
    return (
      <div className="max-w-5xl mx-auto">
        <p className="text-gray-600">Cargando artistas…</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-5xl mx-auto">
        <p className="text-red-600">Error: {error}</p>
      </div>
    );
  }

  if (!data || data.length === 0) {
    return (
      <div className="max-w-5xl mx-auto">
        <p className="text-gray-600">No hay datos para mostrar.</p>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <h1 className="text-3xl font-bold text-gray-900">Artist Explorer</h1>
      <p className="text-gray-600">
        Vista para explorar artistas top, con contexto (géneros, popularidad, seguidores)
        y una selección de sus álbumes/canciones destacadas.
      </p>

      <div className="space-y-6">
        {data.map((a, idx) => {
          const bg = a.image;

          return (
            <div
              key={`${a.name}-${idx}`}
              className="relative rounded-2xl overflow-hidden shadow-xl group flex flex-col"
            >
              {/* Fondo */}
              <div
                className="absolute inset-0 bg-cover bg-center group-hover:scale-105 transition-transform"
                style={{
                  backgroundImage: bg ? `url(${bg})` : "none",
                  filter: "brightness(0.55)",
                }}
              />

              <div className="relative z-10 p-6 text-white space-y-4">
                {/* Header */}
                <div className="backdrop-blur-sm bg-white/10 rounded-2xl p-4 flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
                    <div className="flex items-center gap-4">
                      {/* Foto del artista (más grande, cubre 3 líneas) */}
                      <div className="w-20 h-20 rounded-full overflow-hidden bg-black/30 shrink-0">
                        {a.image ? (
                          <img
                            src={a.image}
                            alt={a.name}
                            className="w-full h-full object-cover"
                          />
                        ) : (
                          <div className="w-full h-full flex items-center justify-center text-xs text-white/70">
                            N/A
                          </div>
                        )}
                      </div>

                      {/* Nombre, géneros y link */}
                      <div className="flex flex-col justify-center min-w-0">
                        <h2 className="text-2xl font-semibold leading-tight">
                          {a.name}
                        </h2>

                        <p className="text-sm text-white/80 mt-0.5 truncate">
                          {a.genres && a.genres.length > 0
                            ? a.genres.join(", ")
                            : "Géneros no disponibles"}
                        </p>

                        {a.spotify_url && (
                          <a
                            href={a.spotify_url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-sm underline underline-offset-4 mt-0.5"
                          >
                            Abrir perfil en Spotify
                          </a>
                        )}
                      </div>
                    </div>

                  <div className="text-sm text-white/90 grid grid-cols-2 gap-x-4 gap-y-1">
                    <div className="opacity-80">Followers:</div>
                    <div className="font-semibold">{a.followers ?? 0}</div>

                    <div className="opacity-80">Popularidad:</div>
                    <div className="font-semibold">{a.popularity ?? "-"}</div>
                  </div>
                </div>

                {/* Top albums */}
                <div className="backdrop-blur-sm bg-black/20 rounded-2xl p-4">
                  <h3 className="text-lg font-semibold mb-3">Top álbumes</h3>

                  {a.top_albums?.length > 0 ? (
                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                      {a.top_albums.map((al, i) => (
                        <a
                          key={`${al.name}-${i}`}
                          href={al.url || "#"}
                          target="_blank"
                          rel="noreferrer"
                          className="rounded-xl bg-white/10 hover:bg-white/15 transition p-3 flex flex-col gap-2"
                        >
                          <div className="w-full aspect-square rounded-lg overflow-hidden bg-black/30">
                            {al.image ? (
                              <img
                                src={al.image}
                                alt={al.name}
                                className="w-full h-full object-cover"
                              />
                            ) : (
                              <div className="w-full h-full flex items-center justify-center text-white/70 text-sm">
                                Sin imagen
                              </div>
                            )}
                          </div>
                          <div className="text-sm font-medium line-clamp-2">{al.name}</div>
                        </a>
                      ))}
                    </div>
                  ) : (
                    <p className="text-white/80 text-sm">No hay álbumes disponibles.</p>
                  )}
                </div>

                {/* Top tracks */}
                <div className="backdrop-blur-sm bg-black/20 rounded-2xl p-4">
                  <h3 className="text-lg font-semibold mb-3">Top canciones</h3>

                  {a.top_tracks?.length > 0 ? (
                    <ul className="space-y-2">
                      {a.top_tracks.map((t, i) => (
                        <li key={`${t.name}-${i}`} className="flex items-center justify-between gap-3">
                          <div className="min-w-0">
                            {t.url ? (
                              <a
                                href={t.url}
                                target="_blank"
                                rel="noreferrer"
                                className="underline underline-offset-4"
                              >
                                {t.name}
                              </a>
                            ) : (
                              <span>{t.name}</span>
                            )}
                          </div>
                          <div className="text-sm text-white/80">
                            Popularidad: <span className="font-semibold">{t.popularity ?? "-"}</span>
                          </div>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-white/80 text-sm">No hay canciones disponibles.</p>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
