import { auth } from "../firebase";

const BASE = (import.meta.env.VITE_API_URL ?? "").replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(status, body) {
    super(`HTTP ${status}`);
    this.status = status; // 0 = no hubo respuesta (sin conexión, CORS o servidor caído)
    this.body = body;     // en 400 trae { campo: ["mensaje"] }
  }
}

export async function api(path, { method = "GET", body, auth: necesitaAuth = false } = {}) {
  const headers = {};
  // Sin cuerpo no hace falta Content-Type: así los GET públicos son peticiones "simples" (sin preflight CORS)
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (necesitaAuth) {
    const token = await auth.currentUser?.getIdToken();
    if (!token) throw new ApiError(401, null);
    headers.Authorization = `Bearer ${token}`;
  }
  let res;
  try {
    res = await fetch(`${BASE}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch (e) {
    console.error("Sin respuesta de la API (¿CORS o servidor dormido?):", method, `${BASE}${path}`, e);
    throw new ApiError(0, null);
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, data);
  return data;
}

// Recorre todas las páginas de una lista (para selects de relaciones)
export async function traerTodo(path) {
  const todo = [];
  let url = path;
  for (let i = 0; url && i < 20; i++) {
    const d = await api(url);
    if (Array.isArray(d)) return d;
    todo.push(...d.results);
    // next puede venir con http:// detrás del proxy: usamos solo ruta + query
    url = d.next ? (({ pathname, search }) => pathname + search)(new URL(d.next)) : null;
  }
  return todo;
}
