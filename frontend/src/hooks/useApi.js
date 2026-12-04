import { useEffect, useState } from "react";
import { api } from "../api/client";

// GET con estado de carga, error, aviso de "servidor despertando" y reintento
export function useApi(path, { activo = true } = {}) {
  const [estado, setEstado] = useState({ data: null, loading: activo, error: null });
  const [lento, setLento] = useState(false);
  const [intento, setIntento] = useState(0);

  useEffect(() => {
    if (!activo || !path) return;
    let cancelado = false;
    setEstado((e) => ({ ...e, loading: true, error: null }));
    setLento(false);
    const t = setTimeout(() => setLento(true), 3000);
    api(path)
      .then((data) => !cancelado && setEstado({ data, loading: false, error: null }))
      .catch((error) => !cancelado && setEstado({ data: null, loading: false, error }))
      .finally(() => clearTimeout(t));
    return () => { cancelado = true; clearTimeout(t); };
  }, [path, activo, intento]);

  return { ...estado, lento, recargar: () => setIntento((n) => n + 1) };
}
