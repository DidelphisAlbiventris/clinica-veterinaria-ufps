import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, ApiError } from "../api/client";
import { mensajeError } from "../utils";

// Formulario de creación reutilizable (propietarios y mascotas). Los errores 400 salen junto a cada campo.
export default function FormGenerico({ titulo, endpoint, campos, inicial = {}, alExito }) {
  const navigate = useNavigate();
  const [form, setForm] = useState(() => Object.fromEntries(campos.map((c) => [c.nombre, inicial[c.nombre] ?? ""])));
  const [errores, setErrores] = useState({});
  const [general, setGeneral] = useState("");
  const [enviando, setEnviando] = useState(false);

  const onChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });
  const errorDe = (n) => (errores[n] ? [].concat(errores[n]).join(" ") : "");
  const nombres = campos.map((c) => c.nombre);
  const sueltos = Object.entries(errores)
    .filter(([k]) => !nombres.includes(k))
    .map(([k, v]) => (["non_field_errors", "detail"].includes(k) ? "" : `${k}: `) + [].concat(v).join(" "));

  async function enviar(e) {
    e.preventDefault();
    const erroresLocales = Object.fromEntries(campos
      .map((c) => [c.nombre, c.validar?.(form[c.nombre])])
      .filter(([, error]) => error));
    setErrores(erroresLocales); setGeneral("");
    if (Object.keys(erroresLocales).length) return;
    setEnviando(true);
    const cuerpo = {};
    for (const c of campos) {
      const v = form[c.nombre];
      if (c.tipo === "relacion") cuerpo[c.nombre] = v === "" ? null : Number(v);
      else if (c.tipo === "date") cuerpo[c.nombre] = v === "" ? null : v;
      else if (v === "" && c.opcional) continue;
      else cuerpo[c.nombre] = v;
    }
    try {
      const creado = await api(endpoint, { method: "POST", body: cuerpo });
      alExito(creado);
    } catch (err) {
      if (err instanceof ApiError && err.status === 400 && err.body && typeof err.body === "object") setErrores(err.body);
      else setGeneral(mensajeError(err));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <form onSubmit={enviar} noValidate>
      <h1>{titulo}</h1>
      {campos.map((c) => {
        const err = errorDe(c.nombre);
        const p = { name: c.nombre, value: form[c.nombre], onChange, maxLength: c.maxLength, "aria-invalid": !!err };
        const input = c.tipo === "select" || c.tipo === "relacion" ? (
          <select {...p}>
            <option value="">{c.placeholder ?? "Selecciona..."}</option>
            {(c.opciones ?? []).map((o) => <option key={o.valor} value={o.valor}>{o.texto}</option>)}
          </select>
        ) : (
          <input type={c.tipo === "date" || c.tipo === "tel" ? c.tipo : "text"} {...p} />
        );
        return (
          <div key={c.nombre} className={`campo${err ? " con-error" : ""}`}>
            <label>{c.etiqueta}{input}</label>
            {err && <small role="alert" className="mensaje-campo">{err}</small>}
            {c.ayuda && <small className="ayuda">{c.ayuda}</small>}
          </div>
        );
      })}
      {sueltos.map((m, i) => <p key={i} role="alert" className="aviso-error">{m}</p>)}
      {general && <p role="alert" className="aviso-error">{general}</p>}
      <div className="acciones">
        <button type="submit" className="boton-primario" disabled={enviando}>{enviando ? "Guardando..." : "Guardar"}</button>
        <button type="button" onClick={() => navigate(-1)}>Cancelar</button>
      </div>
    </form>
  );
}
