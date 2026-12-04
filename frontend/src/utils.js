import { ESTADOS } from "./config";

// ¿La cita la creó el usuario autenticado? Compara creado_por con el id de /api/yo/
export function esMio(registro, yo) {
  if (!registro || !yo) return false;
  return registro.creado_por != null && yo.id != null && String(registro.creado_por) === String(yo.id);
}

export const textoEstado = (v) => ESTADOS.find((e) => e.valor === v)?.texto ?? v ?? "—";

const ZONA = "America/Bogota";

export function formatoFecha(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("es-CO", { dateStyle: "medium", timeStyle: "short", timeZone: ZONA });
}

export function formatoCOP(valor) {
  const n = Number(valor);
  if (valor == null || valor === "" || Number.isNaN(n)) return "—";
  return new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", maximumFractionDigits: 2 }).format(n);
}

// ISO de la API → valor de <input type="datetime-local"> (hora de Bogotá)
export function aInputFecha(iso) {
  if (!iso) return "";
  return new Date(iso).toLocaleString("sv-SE", { timeZone: ZONA }).replace(" ", "T").slice(0, 16);
}

// valor de <input type="datetime-local"> → ISO 8601 con -05:00 (Bogotá)
export function deInputFecha(v) {
  if (!v) return null;
  return v.length === 16 ? `${v}:00-05:00` : `${v}-05:00`;
}

export function mensajeError(e) {
  const detalle = typeof e?.body?.detail === "string" ? e.body.detail : "";
  switch (e?.status) {
    case 0: return "No se pudo conectar con el servidor. Reintenta en unos segundos; si sigue igual, abre la consola del navegador (F12): puede ser un problema de CORS.";
    case 400: return detalle || "La operación no es válida. Revisa los datos.";
    case 401: return "Necesitas iniciar sesión (o tu sesión expiró).";
    case 403: return "No tienes permiso para esta operación: el registro no es tuyo (la API respondió 403).";
    case 404: return "No se encontró el registro.";
    case 500:
    case 503: return "El servidor tuvo un problema. Inténtalo de nuevo en un momento.";
    default: return "Ocurrió un error inesperado. Inténtalo de nuevo.";
  }
}
