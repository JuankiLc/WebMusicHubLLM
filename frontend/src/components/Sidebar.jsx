import React from "react";

export default function Sidebar({ activeTab, setActiveTab }) {
  const items = [
    { id: "home", label: "Home" },
    { id: "playlist", label: "Playlist AI" },
    { id: "explorer", label: "Artist Explorer" },
    { id: "wallpaper", label: "Wallpaper" },
  ];

  return (
    <aside className="w-64 bg-white border-r border-gray-100 p-6 hidden sm:block">
      <h2 className="text-xl font-bold text-gray-900 mb-6">Music Recommender</h2>

      <nav className="space-y-2">
        {items.map((it) => (
          <button
            key={it.id}
            onClick={() => setActiveTab(it.id)}
            className={`w-full text-left px-4 py-3 rounded-xl transition font-medium
              ${
                activeTab === it.id
                  ? "bg-gray-900 text-white"
                  : "bg-gray-50 text-gray-800 hover:bg-gray-100"
              }`}
          >
            {it.label}
          </button>
        ))}
      </nav>
    </aside>
  );
}
