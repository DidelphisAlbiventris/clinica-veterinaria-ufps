import { createContext, useContext, useEffect, useState } from "react";
import { onAuthStateChanged, signInWithPopup, signOut, GoogleAuthProvider } from "firebase/auth";
import { auth } from "../firebase";
import { api } from "../api/client";

const AuthContext = createContext(null);
// eslint-disable-next-line react-refresh/only-export-components
export const useAuth = () => useContext(AuthContext);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);          // datos de Google: nombre, foto
  const [cargando, setCargando] = useState(true);  // Firebase aún restaura la sesión
  const [yo, setYo] = useState(null);              // usuario según /api/yo/ (id de Django)
  const [yoCargando, setYoCargando] = useState(false);

  useEffect(() => {
    return onAuthStateChanged(auth, (fb) => {
      setUser(fb ? { uid: fb.uid, nombre: fb.displayName, foto: fb.photoURL, email: fb.email } : null);
      if (!fb) setYo(null);
      setCargando(false);
    });
  }, []);

  // /api/yo/ va aparte: si Render está dormido, la página no se queda en blanco
  const uid = user?.uid;
  useEffect(() => {
    if (!uid) return;
    let cancelado = false;
    setYoCargando(true);
    api("/api/yo/", { auth: true })
      .then((d) => !cancelado && setYo(d))
      .catch(() => !cancelado && setYo(null))
      .finally(() => !cancelado && setYoCargando(false));
    return () => { cancelado = true; };
  }, [uid]);

  const login = () => signInWithPopup(auth, new GoogleAuthProvider());
  const logout = () => signOut(auth);

  return (
    <AuthContext.Provider value={{ user, cargando, yo, yoCargando, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}
