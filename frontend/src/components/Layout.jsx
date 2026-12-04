import { Link, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Layout() {
  const { user, cargando, login, logout } = useAuth();
  const entrar = () => login().catch(() => {});

  return (
    <>
      <header className="barra">
        <Link to="/" className="marca">🐾 Clínica Veterinaria</Link>
        <nav>
          <Link to="/" className="boton boton-suave">Citas</Link>
        </nav>
        <div className="sesion">
          {cargando ? null : user ? (
            <>
              {user.foto && <img src={user.foto} alt="" width="32" height="32" referrerPolicy="no-referrer" />}
              <span>{user.nombre}</span>
              <button onClick={logout}>Salir</button>
            </>
          ) : (
            <button className="boton-primario" onClick={entrar}>Entrar con Google</button>
          )}
        </div>
      </header>
      <main className="contenido">
        <Outlet />
      </main>
    </>
  );
}
