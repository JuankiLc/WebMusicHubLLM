import { useState } from "react";

export default function PlaylistAI({
  isGenerating,
  progress,
  generatedSongs,
  onGenerate,
  onGenerateWithPrompt,
}) {
  const [userPrompt, setUserPrompt] = useState("");

  const handleClick = async () => {
    await onGenerateWithPrompt(userPrompt);
  };

  return (
    <div className="flex flex-col items-center gap-8">
      <div className="w-full max-w-2xl bg-white shadow-lg rounded-2xl p-6 border border-purple-100">
        <h1 className="text-3xl font-bold text-purple-800 mb-2 text-center">
          Generación de playlist con IA
        </h1>

        <p className="text-gray-600 text-center">
          Puedes generar una playlist automática (modo rápido) o añadir un prompt para guiar el estilo.
        </p>

        <div className="flex justify-center mt-6">
          <button
            onClick={onGenerate}
            disabled={isGenerating}
            className={`flex items-center gap-2 px-6 py-3 rounded-full text-white font-semibold shadow-md transition
              ${isGenerating ? "bg-purple-300 cursor-not-allowed" : "bg-purple-600 hover:bg-purple-700"}
            `}
          >
            {isGenerating ? "Generando..." : "Generar playlist (sin prompt)"}
          </button>
        </div>

        {/* Barra de progreso */}
        {isGenerating && (
          <div className="mt-5 w-full">
            <div className="w-full bg-purple-100 rounded-full h-3">
              <div
                className="bg-purple-600 h-3 rounded-full transition-all"
                style={{ width: `${progress}%` }}
              />
            </div>
            <p className="text-center text-sm text-gray-600 mt-2">
              Generando playlist…
            </p>
          </div>
        )}
      </div>

      {/* Resultado */}
      {generatedSongs?.length > 0 && (
        <div className="bg-white shadow-lg rounded-2xl p-6 max-w-2xl w-full mx-auto border border-purple-100">
          <h2 className="text-2xl font-semibold mb-3 text-purple-700 text-center">
            Playlist generada por IA
          </h2>

          <ul className="list-disc pl-5 space-y-1 text-gray-700">
            {generatedSongs.map((s, i) => (
              <li key={`${s.song}-${s.artist}-${i}`}>
                <span className="font-medium">{s.song}</span>{" "}
                <span className="text-gray-500">— {s.artist}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Prompt del usuario */}
      <div className="bg-white shadow-lg rounded-2xl p-6 max-w-2xl w-full mx-auto border border-indigo-100">
        <h2 className="text-xl font-semibold mb-2 text-indigo-700">
          O mejor, da tus ideas
        </h2>

        <p className="text-gray-600 mb-4">
          Escribe un prompt para orientar la playlist (estilo, mood, artistas, contexto…).
        </p>

        <textarea
          value={userPrompt}
          onChange={(e) => setUserPrompt(e.target.value)}
          placeholder="Ejemplo: Quiero una playlist de pop en español con Bad Bunny y Avicii para ir al gimnasio."
          className="w-full min-h-[120px] p-3 border border-indigo-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-400 focus:border-transparent"
        />

        <div className="flex justify-start mt-4">
          <button
            onClick={handleClick}
            disabled={isGenerating}
            className={`flex items-center gap-2 px-6 py-3 rounded-full text-white font-semibold shadow-md transition
              ${isGenerating ? "bg-indigo-300 cursor-not-allowed" : "bg-indigo-600 hover:bg-indigo-700"}
            `}
          >
            Generar playlist con prompt
          </button>
        </div>
      </div>
    </div>
  );
}
