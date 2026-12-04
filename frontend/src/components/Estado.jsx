import { mensajeError } from "../utils";

// Envuelve cualquier contenido que depende de una petición (req. 9)
export default function Estado({ loading, error, lento, onReintentar, vacio, mensajeVacio = "Nada coincide con tu búsqueda.", children }) {
  if (loading)
    return (
      <div className="estado cargando" role="status">
        <p>Cargando...</p>
        {lento && <p>El servidor está despertando, puede tardar hasta un minuto...</p>}
      </div>
    );
  if (error)
    return (
      <div className="estado error" role="alert">
        <p>{mensajeError(error)}</p>
        {onReintentar && error.status !== 404 && <button onClick={onReintentar}>Reintentar</button>}
      </div>
    );
  if (vacio)
    return (
      <div className="estado vacio">
        <p>{mensajeVacio}</p>
      </div>
    );
  return children;
}
