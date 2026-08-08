import React from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

interface ProtectedRouteProps {
  children: React.ReactElement;
}

/** Route guard — blocks unauthenticated access and redirects incomplete profiles to onboarding. */
const ProtectedRoute: React.FC<ProtectedRouteProps> = ({ children }) => {
  const { isAuthenticated, isLoading, user } = useAuth();
  const location = useLocation();

  // Wait for the initial session check (GET /auth/me/) to finish before
  // deciding, to avoid a false redirect to /signin on every page reload.
  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div
          className="w-8 h-8 rounded-full border-4 border-t-transparent animate-spin"
          style={{ borderColor: "#4F84A9", borderTopColor: "transparent" }}
        />
      </div>
    );
  }

  if (!isAuthenticated) {
    // Preserve the intended destination for a post-login redirect.
    return <Navigate to="/signin" replace state={{ from: location }} />;
  }

  // New accounts (any auth method) lack role/company — backend does not
  // collect them at signup. Centralizing the check here avoids repeating
  // it after every login call site.
  const needsOnboarding = !!user && (!user.role?.trim() || !user.company?.trim());
  if (needsOnboarding && location.pathname !== "/onboarding") {
    return <Navigate to="/onboarding" replace />;
  }

  return children;
};

export default ProtectedRoute;
