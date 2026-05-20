import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { useAuthStore } from "../stores/authStore";

export function LoginPage() {
  const navigate = useNavigate();
  const login = useAuthStore((s) => s.login);
  const loading = useAuthStore((s) => s.loading);
  const [form, setForm] = useState({ email: "", password: "" });

  async function handleSubmit(e) {
    e.preventDefault();
    try {
      await login(form);
      navigate("/dashboard");
    } catch (err) {
      toast.error(err.message || "Login failed.");
    }
  }

  return (
    <div className="grid grid-cols-[1fr_400px] gap-8 min-h-[calc(100vh-56px)] items-center max-md:grid-cols-1">
      <div className="py-8">
        <div className="font-mono text-xs text-muted-foreground mb-6 tracking-widest uppercase">
          Backend-first assignment
        </div>
        <h1 className="text-4xl font-bold leading-tight mb-4 max-w-xs">
          Task manager.<br />
          <span className="text-primary">JWT auth.</span><br />
          Role-based access.
        </h1>
        <p className="text-muted-foreground text-sm max-w-sm leading-relaxed">
          FastAPI + PostgreSQL + Redis. Clean REST API with caching and RBAC.
        </p>
        <div className="mt-8 flex flex-col gap-2">
          {["FastAPI + PostgreSQL", "JWT authentication", "Redis cache layer", "Role-based access"].map((item) => (
            <div key={item} className="flex items-center gap-3 text-sm text-muted-foreground">
              <span className="w-1.5 h-1.5 bg-primary flex-shrink-0" />
              {item}
            </div>
          ))}
        </div>
      </div>

      <form
        onSubmit={handleSubmit}
        className="border border-border bg-card text-card-foreground p-6 flex flex-col gap-5 shadow-md"
      >
        <div>
          <h2 className="font-bold text-lg">Sign in</h2>
          <p className="text-muted-foreground text-xs mt-1">Access your task dashboard.</p>
        </div>

        <div className="flex flex-col gap-4">
          <label className="flex flex-col gap-1.5 text-xs font-semibold uppercase tracking-wide">
            Email
            <input
              autoComplete="email"
              className="border border-border bg-background text-foreground px-3 py-2 text-sm outline-none focus:border-primary transition-colors"
              name="email"
              onChange={(e) => setForm((s) => ({ ...s, email: e.target.value }))}
              required
              type="email"
              value={form.email}
            />
          </label>

          <label className="flex flex-col gap-1.5 text-xs font-semibold uppercase tracking-wide">
            Password
            <input
              autoComplete="current-password"
              className="border border-border bg-background text-foreground px-3 py-2 text-sm outline-none focus:border-primary transition-colors"
              maxLength={128}
              minLength={8}
              name="password"
              onChange={(e) => setForm((s) => ({ ...s, password: e.target.value }))}
              required
              type="password"
              value={form.password}
            />
          </label>
        </div>


        <button
          className="bg-primary text-primary-foreground font-bold py-2.5 text-sm uppercase tracking-wide hover:opacity-90 transition-opacity disabled:opacity-50 cursor-pointer disabled:cursor-not-allowed"
          disabled={loading}
          type="submit"
        >
          {loading ? "Signing in..." : "Sign in"}
        </button>

        <p className="text-center text-xs text-muted-foreground">
          No account?{" "}
          <Link to="/register" className="text-accent underline">
            Create one
          </Link>
        </p>
      </form>
    </div>
  );
}
