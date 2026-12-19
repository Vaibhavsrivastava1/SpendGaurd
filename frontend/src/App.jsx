
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import ProtectedRoute from "./components/common/ProtectedRoute";

import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import FlagQueue from "./pages/FlagQueue";
import ClaimInvestigation from "./pages/ClaimInvestigation";
import ControllerDecisions from "./pages/ControllerDecisions";

function AppRoutes() {
  const { token } = useAuth();

  return (
    <Routes>
      <Route
        path="/login"
        element={token ? <Navigate to="/" replace /> : <Login />}
      />

      <Route path="/" element={
        <ProtectedRoute><Dashboard /></ProtectedRoute>
      } />

      <Route path="/flags" element={
        <ProtectedRoute><FlagQueue /></ProtectedRoute>
      } />

      <Route path="/claims/:claimId" element={
        <ProtectedRoute><ClaimInvestigation /></ProtectedRoute>
      } />

      <Route path="/decisions" element={
        <ProtectedRoute allowedRoles={["APPROVER"]}>
          <ControllerDecisions />
        </ProtectedRoute>
      } />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
