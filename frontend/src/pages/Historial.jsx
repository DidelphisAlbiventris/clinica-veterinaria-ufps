import { useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { useApi } from "../hooks/useApi";
import { useAuth } from "../context/AuthContext";
import { esMio, formatoCOP, formatoFecha, textoEstado } from "../utils";
import Estado from "../components/Estado";
import Paginacion from "../components/Paginacion";
import BotonesCita from "../components/BotonesCita";

// Req. 3 y requisito del grupo: historial de una mascota.
// GET /api/mascotas/{id}/historial/ y, en cada cita programada, POST /api/citas/{id}/cancelar/
export default function Historial() {
  const { id } = useParams();
  const { user, yo } = useAuth();
  const [params, setParams] = useSearchParams();
  const page = Number(params.get("page")) || 1;
  const [aviso, setAviso] = useState({ tipo: "", texto: "" });

  const mascota = useApi(`/api/mascotas/${id}/`);
  const historial = useApi(`/api/mascotas/${id}/historial/?page=${page}`);
  const filas = historial.data?.results ?? [];

  const irA = (n) => setParams(n > 1 ? { page: String(n) } : {});
  const hecho = () => { setAviso({ tipo: "ok", texto: "Cita cancelada." }); historial.recargar(); };
  const fallo = (texto) => setAviso(texto ? { tipo: "error", texto } : { tipo: "", texto: "" });

  return (
    <Estado loading={mascota.loading} error={mascota.error} lento={mascota.lento} onReintentar={mascota.recargar}>
      {mascota.data && (
        <section>
          <Link to="/" className="boton boton-suave">‹ Volver a las citas</Link>
          <h1>Historial de {mascota.data.nombre}</h1>
          <p>{mascota.data.especie} · Propietario: {mascota.data.propietario_nombre}</p>

          {user && <Link to={`/citas/nueva?mascota=${id}`} className="boton boton-primario">+ Nueva cita</Link>}

          {aviso.texto && (
            <p role={aviso.tipo === "error" ? "alert" : "status"} className={aviso.tipo === "error" ? "aviso-error" : "aviso-ok"}>
              {aviso.texto}
            </p>
          )}

          <Estado
            loading={historial.loading}
            error={historial.error}
            lento={historial.lento}
            onReintentar={historial.recargar}
            vacio={!historial.loading && !historial.error && filas.length === 0}
            mensajeVacio="Esta mascota todavía no tiene citas."
          >
            <div className="tabla-wrap">
            <table>
              <thead>
                <tr><th>Fecha y hora</th><th>Motivo</th><th>Estado</th><th>Costo</th><th></th></tr>
              </thead>
              <tbody>
                {filas.map((c) => (
                  <tr key={c.id}>
                    <td>
                      {formatoFecha(c.fecha_hora)}
                      <small className="subtexto" title={c.creador_nombre}>{esMio(c, yo) ? "creada por ti" : `creada por ${c.creador_nombre}`}</small>
                    </td>
                    <td className="motivo">{c.motivo}</td>
                    <td><span className={`insignia insignia-${c.estado}`}>{textoEstado(c.estado)}</span></td>
                    <td>{formatoCOP(c.costo)}</td>
                    <td><div className="acciones">
                      <Link to={`/citas/${c.id}`} className="boton boton-chico">Ver detalle</Link>
                      <BotonesCita cita={c} acciones={["cancelar"]} onHecho={hecho} onError={fallo} mostrarAjeno={false} compacto />
                    </div></td>
                  </tr>
                ))}
              </tbody>
            </table>
            </div>
            <Paginacion data={historial.data} page={page} onPage={irA} />
          </Estado>
        </section>
      )}
    </Estado>
  );
}
