
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

export default function Sidebar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const links = [
    { label: "Dashboard", path: "/", roles: ["USER", "APPROVER"] },
    { label: "Flag Queue", path: "/flags", roles: ["USER", "APPROVER"] },
    { label: "Decisions", path: "/decisions", roles: ["APPROVER"] },
    { label: "Policy Assistant", path: "/policy-assistant", roles: ["USER", "APPROVER"] },
  ];

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <h2>SpendGuard</h2>
        <p>Expense Intelligence</p>
      </div>

      <nav className="sidebar-nav">
        {links
          .filter((link) => link.roles.includes(user?.role))
          .map((link) => (
            <NavLink
              key={link.path}
              to={link.path}
              end={link.path === "/"}
              className={({ isActive }) =>
                `sidebar-link ${isActive ? "active" : ""}`
              }
            >
              {link.label}
            </NavLink>
          ))}
      </nav>

      <div className="sidebar-footer">
        <div className="sidebar-user">
          <strong>{user?.username || "User"}</strong>
          <span>{user?.role || "USER"}</span>
        </div>

        <button onClick={handleLogout} className="sidebar-logout">
          Logout
        </button>
      </div>
    </aside>
  );
}
