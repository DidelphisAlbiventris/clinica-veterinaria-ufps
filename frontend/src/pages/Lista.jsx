import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ESTADOS } from "../config";
import { useApi } from "../hooks/useApi";
import { useAuth } from "../context/AuthContext";
import { esMio, formatoCOP, formatoFecha, textoEstado } from "../utils";
import Estado from "../components/Estado";
import Paginacion from "../components/Paginacion";
import BotonesCita from "../components/BotonesCita";

// Lista de citas propias y acciones permitidas por la API.
export default function Lista() {
  const { user, yo } = useAuth();
  const [params, setParams] = useSearchParams();
  const page = Number(params.get("page")) || 1;
  const buscar = params.get("buscar") ?? "";
  const estado = params.get("estado") ?? "";
  const [escrito, setEscrito] = useState(buscar);
  const [msg, setMsg] = useState("");

  // Todo se resuelve en la API: página, búsqueda y filtro viajan como query params
  const qs = new URLSearchParams({ page });
  if (buscar) qs.set("search", buscar);
  if (estado) qs.set("estado", estado);
  const { data, loading, error, lento, recargar } = useApi(`/api/citas/?${qs}`);

  const cambiar = (nuevos) => {
    const p = new URLSearchParams(params);
    for (const [k, v] of Object.entries(nuevos)) (v ? p.set(k, v) : p.delete(k));
    setParams(p);
  };
  const irA = (n) => cambiar({ page: n > 1 ? String(n) : "" });

  const filas = data?.results ?? [];

  const hecho = (tipo) => {
    setMsg("");
    if (tipo === "borrada" && filas.length === 1 && page > 1) irA(page - 1);
    else recargar();
  };

  return (
    <section>
      <h1>Citas</h1>

      <div className="herramientas">
        <form onSubmit={(e) => { e.preventDefault(); cambiar({ buscar: escrito, page: "" }); }}>
          <input type="search" placeholder="Buscar por motivo o mascota..." value={escrito} onChange={(e) => setEscrito(e.target.value)} />
          <button type="submit">Buscar</button>
        </form>
        <select value={estado} onChange={(e) => cambiar({ estado: e.target.value, page: "" })} aria-label="Filtrar por estado">
          <option value="">Todos los estados</option>
          {ESTADOS.map((o) => <option key={o.valor} value={o.valor}>{o.texto}</option>)}
        </select>
        {user && <Link to="/citas/nueva" className="boton boton-primario">+ Nueva cita</Link>}
      </div>

      {msg && <p role="alert" className="aviso-error">{msg}</p>}

      <Estado loading={loading} error={error} lento={lento} onReintentar={recargar} vacio={!loading && !error && filas.length === 0}>
        <div className="tabla-wrap">
        <table>
          <thead>
            <tr><th>Fecha y hora</th><th>Mascota</th><th>Motivo</th><th>Estado</th><th>Costo</th><th></th></tr>
          </thead>
          <tbody>
            {filas.map((c) => (
              <tr key={c.id}>
                <td>
                  {formatoFecha(c.fecha_hora)}
                  <small className="subtexto" title={c.creador_nombre}>{esMio(c, yo) ? "creada por ti" : `creada por ${c.creador_nombre}`}</small>
                </td>
                <td>{c.mascota == null ? "—" : <Link to={`/mascotas/${c.mascota}/historial`} className="chip" title={`Ver historial de ${c.mascota_nombre}`}><span aria-hidden="true">🐾</span><span className="chip-texto">{c.mascota_nombre ?? "—"}</span></Link>}</td>
                <td className="motivo">{c.motivo}</td>
                <td><span className={`insignia insignia-${c.estado}`}>{textoEstado(c.estado)}</span></td>
                <td>{formatoCOP(c.costo)}</td>
                <td><div className="acciones">
                  <Link to={`/citas/${c.id}`} className="boton boton-chico">Ver detalle</Link>
                  <BotonesCita cita={c} onHecho={hecho} onError={setMsg} compacto etiquetaCancelar="Cancelar" />
                </div></td>
              </tr>
            ))}
          </tbody>
        </table>
        </div>
        <Paginacion data={data} page={page} onPage={irA} />
      </Estado>
    </section>
  );
}
