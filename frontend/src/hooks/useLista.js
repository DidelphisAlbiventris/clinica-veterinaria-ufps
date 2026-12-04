import { useEffect, useState } from "react";
import { traerTodo } from "../api/client";
import { useAuth } from "../context/AuthContext";

// Carga todas las páginas para los selectores de relaciones propias.
export function useLista(path) {
  const { user, cargando } = useAuth();
  const [respuesta, setRespuesta] = useState({ clave: null, lista: null, error: null });
  const [intento, setIntento] = useState(0);
  const uid = user?.uid;
  const clave = uid && !cargando ? `${uid}:${path}:${intento}` : null;

  useEffect(() => {
    if (!clave) return;
    const controller = new AbortController();
    traerTodo(path, { uid, signal: controller.signal })
      .then((lista) => setRespuesta({ clave, lista, error: null }))
      .catch((error) => { if (!controller.signal.aborted) setRespuesta({ clave, lista: null, error }); });
    return () => controller.abort();
  }, [clave, path, uid]);

  const vigente = respuesta.clave === clave;
  const lista = vigente ? respuesta.lista : null;
  const error = vigente ? respuesta.error : null;
  return { lista, error, cargando: !!clave && !vigente, recargar: () => setIntento((n) => n + 1) };
}
