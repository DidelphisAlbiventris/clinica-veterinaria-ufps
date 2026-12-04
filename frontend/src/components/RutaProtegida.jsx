import { Fragment } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

// Req. 6: sin sesión → /login, y al entrar vuelves a la página a la que ibas
export default function RutaProtegida({ children }) {
  const { user, cargando } = useAuth();
  const location = useLocation();
  if (cargando) return <p role="status">Comprobando sesión...</p>; // evita redirigir antes de tiempo (req. 10)
  if (!user) return <Navigate to="/login" state={{ from: location }} replace />;
  return <Fragment key={user.uid}>{children}</Fragment>;
}
