import { useEffect, useState } from "react";
import { traerTodo } from "../api/client";

// Carga TODAS las páginas de una lista (para llenar selects) y distingue "vacía" de "error"
export function useLista(path) {
  const [estado, setEstado] = useState({ lista: null, error: null });
  const [intento, setIntento] = useState(0);

  useEffect(() => {
    let cancelado = false;
    setEstado({ lista: null, error: null });
    traerTodo(path)
      .then((lista) => !cancelado && setEstado({ lista, error: null }))
      .catch((error) => !cancelado && setEstado({ lista: null, error }));
    return () => { cancelado = true; };
  }, [path, intento]);

  return { ...estado, cargando: !estado.lista && !estado.error, recargar: () => setIntento((n) => n + 1) };
}
