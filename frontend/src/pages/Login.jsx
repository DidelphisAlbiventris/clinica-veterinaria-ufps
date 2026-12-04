import { useState } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Login() {
  const { user, cargando, login } = useAuth();
  const { state } = useLocation();
  const [error, setError] = useState("");
  const destino = state?.from ? state.from.pathname + (state.from.search ?? "") : "/";

  if (!cargando && user) return <Navigate to={destino} replace />; // vuelve a donde ibas

  async function entrar() {
    setError("");
    try {
      await login();
    } catch (e) {
      if (e.code !== "auth/popup-closed-by-user" && e.code !== "auth/cancelled-popup-request")
        setError("No se pudo iniciar sesión con Google. Inténtalo de nuevo.");
    }
  }

  return (
    <section>
      <h1>Iniciar sesión</h1>
      <p>Entra con tu cuenta de Google para crear y editar registros.</p>
      <button className="boton-primario" onClick={entrar}>Entrar con Google</button>
      {error && <p role="alert" className="aviso-error">{error}</p>}
    </section>
  );
}
