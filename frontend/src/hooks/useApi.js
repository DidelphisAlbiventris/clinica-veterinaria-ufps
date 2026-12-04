import { useEffect, useState } from "react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

// GET con estado ligado a la petición y a la cuenta actual.
export function useApi(path, { activo = true } = {}) {
  const { user, cargando } = useAuth();
  const [respuesta, setRespuesta] = useState({ clave: null, data: null, error: null });
  const [lenta, setLenta] = useState(null);
  const [intento, setIntento] = useState(0);
  const uid = user?.uid;
  const clave = activo && path && !cargando && uid ? `${uid}:${path}:${intento}` : null;

  useEffect(() => {
    if (!clave) return;
    const controller = new AbortController();
    const t = setTimeout(() => setLenta(clave), 3000);
    api(path, { uid, signal: controller.signal })
      .then((data) => setRespuesta({ clave, data, error: null }))
      .catch((error) => { if (!controller.signal.aborted) setRespuesta({ clave, data: null, error }); })
      .finally(() => clearTimeout(t));
    return () => { controller.abort(); clearTimeout(t); };
  }, [clave, path, uid]);

  const vigente = respuesta.clave === clave;
  return {
    data: vigente ? respuesta.data : null,
    error: vigente ? respuesta.error : null,
    loading: !!clave && !vigente,
    lento: lenta === clave && !vigente,
    recargar: () => setIntento((n) => n + 1),
  };
}
