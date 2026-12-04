import { api } from "./client";

// POST /api/citas/{id}/cancelar/  (solo el creador; solo citas programadas)
export const cancelarCita = (id) => api(`/api/citas/${id}/cancelar/`, { method: "POST", body: {}, auth: true });

// DELETE /api/citas/{id}/  (204, sin cuerpo)
export const borrarCita = (id) => api(`/api/citas/${id}/`, { method: "DELETE", auth: true });
