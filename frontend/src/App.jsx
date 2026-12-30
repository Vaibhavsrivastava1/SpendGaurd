
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import ProtectedRoute from "./components/common/ProtectedRoute";

import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import FlagQueue from "./pages/FlagQueue";
import ClaimInvestigation from "./pages/ClaimInvestigation";
import ControllerDecisions from "./pages/ControllerDecisions";
import PolicyAssistant from "./pages/PolicyAssistant";


import AppLayout from "./components/layout/AppLayout";

function AppRoutes() {
  const { token } = useAuth();

  return (
    <Routes>
      <Route
        path="/login"
        element={token ? <Navigate to="/" replace /> : <Login />}
      />

      <Route
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/" element={<Dashboard />} />
        <Route path="/flags" element={<FlagQueue />} />
        <Route path="/claims/:claimId" element={<ClaimInvestigation />} />
        <Route path="/policy-assistant" element={<PolicyAssistant />} />

        <Route
          path="/decisions"
          element={
            <ProtectedRoute allowedRoles={["APPROVER"]}>
              <ControllerDecisions />
            </ProtectedRoute>
          }
        />
      </Route>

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
