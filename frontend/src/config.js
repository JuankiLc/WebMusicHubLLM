// Centralizamos aquí la URL del backend.
// Así evitamos repetir "http://127.0.0.1:8000" en 5 sitios.
export const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
