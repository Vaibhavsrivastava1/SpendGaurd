
import { createContext, useContext, useState } from "react";
import { loginRequest } from "../services/auth";

const AuthContext = createContext(null);

function getUserFromToken(token) {
  try {
    const payload = JSON.parse(atob(token.split(".")[1]));

    return {
      username: payload.sub,
      role: payload.role || payload.user_role || null,
    };
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(
    () => localStorage.getItem("access_token")
  );

  const [user, setUser] = useState(() =>
    token ? getUserFromToken(token) : null
  );

  async function login(username, password) {
    const data = await loginRequest(username, password);

    localStorage.setItem("access_token", data.access_token);
    setToken(data.access_token);
    setUser(getUserFromToken(data.access_token));
  }

  function logout() {
    localStorage.removeItem("access_token");
    setToken(null);
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ token, user, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
