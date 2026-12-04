import { auth } from "../firebase";

const BASE = (import.meta.env.VITE_API_URL ?? "").replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(status, body) {
    super(`HTTP ${status}`);
    this.status = status; // 0 = no hubo respuesta (sin conexión, CORS o servidor caído)
    this.body = body;     // en 400 trae { campo: ["mensaje"] }
  }
}

export async function api(path, { method = "GET", body, signal, uid } = {}) {
  const headers = {};
  // Sin cuerpo no hace falta Content-Type.
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const usuario = auth.currentUser;
  if (!usuario || (uid && usuario.uid !== uid)) throw new ApiError(401, null);
  let token;
  try {
    token = await usuario.getIdToken();
  } catch (error) {
    if (error.code === "auth/user-token-expired" || error.code === "auth/user-disabled")
      throw new ApiError(401, null);
    throw new ApiError(503, null);
  }
  if (signal?.aborted) throw new DOMException("Petición cancelada", "AbortError");
  if (auth.currentUser?.uid !== usuario.uid) throw new ApiError(401, null);
  headers.Authorization = `Bearer ${token}`;
  let res;
  try {
    res = await fetch(`${BASE}${path}`, {
      method,
      headers,
      signal,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch (e) {
    if (e.name === "AbortError") throw e;
    console.error("Sin respuesta de la API (¿CORS o servidor dormido?):", method, `${BASE}${path}`, e);
    throw new ApiError(0, null);
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (auth.currentUser?.uid !== usuario.uid) throw new ApiError(401, null);
  if (!res.ok) throw new ApiError(res.status, data);
  return data;
}

// Recorre todas las páginas de una lista (para selects de relaciones)
export async function traerTodo(path, options = {}) {
  const todo = [];
  let url = path;
  while (url) {
    const d = await api(url, options);
    if (Array.isArray(d)) return d;
    todo.push(...d.results);
    // next puede venir con http:// detrás del proxy: usamos solo ruta + query
    url = d.next ? (({ pathname, search }) => pathname + search)(new URL(d.next)) : null;
  }
  return todo;
}
