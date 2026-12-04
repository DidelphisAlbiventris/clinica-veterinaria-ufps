import { useLista } from "./useLista";

// El backend ya filtra los registros por el UID autenticado.
export function useMios(path) {
  return useLista(path);
}
