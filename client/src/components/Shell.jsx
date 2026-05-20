import { Link, useLocation, useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { ThemeToggle } from "./ThemeToggle";
import { useAuthStore } from "../stores/authStore";

export function Shell({ children }) {
  const location = useLocation();
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);

  async function handleLogout() {
    try {
      await logout();
      toast.success("Signed out.");
      navigate("/login");
    } catch {
      toast.error("Sign out failed.");
    }
  }

  return (
    <div className="min-h-screen bg-background text-foreground font-sans">
      <header className="border-b border-border bg-background">
        <div className="max-w-5xl mx-auto px-4 flex items-center justify-between h-14">
          <Link
            to={user ? "/dashboard" : "/login"}
            className="flex items-center gap-3 no-underline text-foreground"
          >
            <span className="bg-primary text-primary-foreground font-bold text-sm px-2 py-1 font-mono">
              PT
            </span>
            <span className="font-semibold text-sm tracking-tight">PrimeTrade</span>
          </Link>

          <nav className="flex items-center gap-2">
            <ThemeToggle />
            {user ? (
              <>
                <span className="border border-border px-3 py-1 text-xs font-mono bg-muted text-muted-foreground">
                  {user.name} / <span className="text-primary">{user.role}</span>
                </span>
                <button
                  onClick={handleLogout}
                  type="button"
                  className="border border-border px-3 py-1 text-sm bg-background text-foreground hover:bg-muted cursor-pointer transition-colors"
                >
                  Sign out
                </button>
              </>
            ) : (
              <>
                {location.pathname !== "/login" && (
                  <Link
                    to="/login"
                    className="border border-border px-3 py-1 text-sm no-underline text-foreground hover:bg-muted transition-colors"
                  >
                    Login
                  </Link>
                )}
                {location.pathname !== "/register" && (
                  <Link
                    to="/register"
                    className="bg-primary text-primary-foreground px-3 py-1 text-sm no-underline hover:opacity-90 transition-opacity font-medium"
                  >
                    Register
                  </Link>
                )}
              </>
            )}
          </nav>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 py-8">{children}</main>
    </div>
  );
}
