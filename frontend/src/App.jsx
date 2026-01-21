import { useEffect, useMemo, useState } from "react";
import axios from "axios";

import Sidebar from "./components/Sidebar";
import Home from "./components/Home";
import PlaylistAI from "./components/PlaylistAI";
import ArtistExplorer from "./components/ArtistExplorer";
import Wallpaper from "./components/Wallpaper";

import { API_URL } from "./config";

export default function App() {
  const [activeTab, setActiveTab] = useState("home");

  // Datos del usuario
  const [profile, setProfile] = useState(null);
  const [profileError, setProfileError] = useState(null);

  // Top tracks / artists
  const [topTracks, setTopTracks] = useState(null);
  const [topArtists, setTopArtists] = useState(null);
  const [dataError, setDataError] = useState(null);

  // Artist Explorer
  const [artistExplorerData, setArtistExplorerData] = useState([]);
  const [loadingExplorer, setLoadingExplorer] = useState(false);
  const [explorerError, setExplorerError] = useState(null);

  // Wallpaper precarga géneros (si tu Wallpaper.jsx no lo usa, no pasa nada)
  const [prefetchedGenres, setPrefetchedGenres] = useState(null);

  // Playlist AI
  const [generatedSongs, setGeneratedSongs] = useState([]);
  const [isGenerating, setIsGenerating] = useState(false);
  const [progress, setProgress] = useState(0);

  // Axios instance con timeout para evitar “cargando infinito”
  const api = useMemo(() => {
    return axios.create({
      baseURL: API_URL,
      timeout: 20000, // 20s: si backend se queda colgado, aquí revienta y vemos error
    });
  }, []);

  // 1) Cargar HOME primero (solo /me)
  // 2) Cuando /me haya cargado, cargar el resto en background
  useEffect(() => {
    let cancelled = false;

    async function loadHomeFirst() {
      try {
        setProfileError(null);
        setDataError(null);

        // SOLO perfil primero
        const meRes = await api.get("/me");
        if (cancelled) return;
        setProfile(meRes.data);

        // En background: top tracks + top artists (sin bloquear Home)
        Promise.all([api.get("/top-tracks"), api.get("/top-artists")])
          .then(([tracksRes, artistsRes]) => {
            if (cancelled) return;
            setTopTracks(tracksRes.data);
            setTopArtists(artistsRes.data);
          })
          .catch((e) => {
            if (cancelled) return;
            const msg = e?.response?.data?.detail || e.message || "Error cargando tops";
            setDataError(msg);
          });

        // En background: precarga Explorer
        api
          .get("/top-artists-explorer")
          .then((res) => {
            if (cancelled) return;
            if (Array.isArray(res.data)) setArtistExplorerData(res.data);
          })
          .catch(() => {
            // silencioso; si falla, ya se verá al entrar en la pestaña
          });

        // En background: precarga géneros wallpaper
        api
          .get("/wallpaper/genres")
          .then((res) => {
            if (cancelled) return;
            setPrefetchedGenres(Array.isArray(res.data) ? res.data : []);
          })
          .catch(() => {
            // silencioso
          });
      } catch (e) {
        if (cancelled) return;

        // IMPORTANTE: con timeout o backend colgado, aquí tendrás mensaje
        const msg =
          e?.response?.data?.detail ||
          (e.code === "ECONNABORTED"
            ? "Timeout cargando /me (¿Spotify login/token bloqueado?)."
            : e.message) ||
          "Error cargando perfil";

        setProfileError(msg);
      }
    }

    loadHomeFirst();

    return () => {
      cancelled = true;
    };
  }, [api]);

  // Cargar Artist Explorer cuando entras en la pestaña (solo si no se precargó)
  useEffect(() => {
    async function loadExplorerOnDemand() {
      if (activeTab !== "explorer") return;
      if (artistExplorerData.length > 0) return;

      try {
        setLoadingExplorer(true);
        setExplorerError(null);

        const res = await api.get("/top-artists-explorer");
        setArtistExplorerData(res.data);
      } catch (e) {
        const msg = e?.response?.data?.detail || e.message || "Error cargando Artist Explorer";
        setExplorerError(msg);
      } finally {
        setLoadingExplorer(false);
      }
    }

    loadExplorerOnDemand();
  }, [activeTab, artistExplorerData.length, api]);

  const generatePlaylistLegacy = async () => {
    try {
      setIsGenerating(true);
      setProgress(5);

      const res = await api.post("/generate-ai-playlist");
      setProgress(90);

      setGeneratedSongs(res.data.generated_songs || []);
      alert(`Playlist creada: ${res.data.playlist_url}`);

      setProgress(100);
    } catch (e) {
      const msg = e?.response?.data?.detail || e.message || "Error generando playlist";
      alert(msg);
    } finally {
      setTimeout(() => setProgress(0), 600);
      setIsGenerating(false);
    }
  };

  const generatePlaylistWithPrompt = async (userPrompt) => {
    try {
      setIsGenerating(true);
      setProgress(5);

      const res = await api.post("/generate-ai-playlist", {
        user_prompt: userPrompt,
      });

      setProgress(90);
      setGeneratedSongs(res.data.generated_songs || []);
      alert(`Playlist creada: ${res.data.playlist_url}`);

      setProgress(100);
    } catch (e) {
      const msg = e?.response?.data?.detail || e.message || "Error generando playlist con prompt";
      alert(msg);
    } finally {
      setTimeout(() => setProgress(0), 600);
      setIsGenerating(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 flex">
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />

      <main className="flex-1 p-6">
        {activeTab === "home" && (
          <Home
            profile={profile}
            topTracks={topTracks}
            topArtists={topArtists}
            profileError={profileError}
            dataError={dataError}
          />
        )}

        {activeTab === "playlist" && (
          <PlaylistAI
            isGenerating={isGenerating}
            progress={progress}
            generatedSongs={generatedSongs}
            onGenerate={generatePlaylistLegacy}
            onGenerateWithPrompt={generatePlaylistWithPrompt}
          />
        )}

        {activeTab === "explorer" && (
          <ArtistExplorer data={artistExplorerData} loading={loadingExplorer} error={explorerError} />
        )}

        {activeTab === "wallpaper" && (
          // Si tu Wallpaper.jsx no acepta props, React simplemente las ignora, no pasa nada.
          <Wallpaper prefetchedGenres={prefetchedGenres} />
        )}
      </main>
    </div>
  );
}
