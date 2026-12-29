
import { createContext, useContext, useState } from "react";
import { loginRequest } from "../services/auth";

const AuthContext = createContext(null);

function getUserFromToken(token) {
  try {
    const payload = JSON.parse(atob(token.split(".")[1]));

    // Check token expiry
    if (!payload.exp || payload.exp * 1000 <= Date.now()) {
      return null;
    }

    return {
      username: payload.sub,
      role: payload.role || payload.user_role || null,
    };
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => {
    const storedToken = localStorage.getItem("access_token");

    if (!storedToken || !getUserFromToken(storedToken)) {
      localStorage.removeItem("access_token");
      return null;
    }

    return storedToken;
  });

  const [user, setUser] = useState(() =>
    token ? getUserFromToken(token) : null
  );

  async function login(username, password) {
    const data = await loginRequest(username, password);

    const newToken = data.access_token;
    const newUser = getUserFromToken(newToken);

    if (!newUser) {
      throw new Error("Invalid or expired token received from server");
    }

    localStorage.setItem("access_token", newToken);

    setToken(newToken);
    setUser(newUser);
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
