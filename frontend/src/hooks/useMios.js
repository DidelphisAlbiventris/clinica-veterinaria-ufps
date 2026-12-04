import { useLista } from "./useLista";
import { useAuth } from "../context/AuthContext";
import { ApiError } from "../api/client";
import { esMio } from "../utils";

// Lista completa filtrada a los registros que creó la cuenta actual (creado_por === id de /api/yo/).
// La API devuelve todos los registros (las lecturas son públicas); este filtro es de presentación.
export function useMios(path) {
  const base = useLista(path);
  const { yo, yoCargando } = useAuth();
  const sinIdentidad = !yoCargando && !yo; // /api/yo/ falló o no hay sesión
  const lista = base.lista && yo ? base.lista.filter((r) => esMio(r, yo)) : null;
  const error = base.error ?? (base.lista && sinIdentidad ? new ApiError(401, null) : null);
  return { lista, error, cargando: lista === null && error === null, recargar: base.recargar };
}
