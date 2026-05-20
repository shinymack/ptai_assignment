import { Navigate } from "react-router-dom";

import { useAuthStore } from "../stores/authStore";

export function ProtectedRoute({ children }) {
  // No token in state anymore - gate on user profile presence.
  // hydrateUser() in DashboardPage will re-validate the cookie on mount.
  const user = useAuthStore((state) => state.user);

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return children;
}
