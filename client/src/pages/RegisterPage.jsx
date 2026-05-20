import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { useAuthStore } from "../stores/authStore";

export function RegisterPage() {
  const navigate = useNavigate();
  const register = useAuthStore((s) => s.register);
  const loading = useAuthStore((s) => s.loading);
  const [form, setForm] = useState({ name: "", email: "", password: "" });

  async function handleSubmit(e) {
    e.preventDefault();
    try {
      await register(form);
      navigate("/dashboard");
    } catch (err) {
      toast.error(err.message || "Registration failed.");
    }
  }

  return (
    <div className="grid grid-cols-[1fr_400px] gap-8 min-h-[calc(100vh-56px)] items-center max-md:grid-cols-1">
      <div className="py-8">
        <div className="font-mono text-xs text-muted-foreground mb-6 tracking-widest uppercase">
          Create account
        </div>
        <h1 className="text-4xl font-bold leading-tight mb-4 max-w-xs">
          Get started.<br />
          <span className="text-accent">JWT issued</span><br />
          on register.
        </h1>
        <p className="text-muted-foreground text-sm max-w-sm leading-relaxed">
          Registration returns a token immediately. The full auth lifecycle is visible in one pass.
        </p>
        <div className="mt-8 flex flex-col gap-2">
          {["Instant JWT on register", "bcrypt password hashing", "Role assigned at creation"].map((item) => (
            <div key={item} className="flex items-center gap-3 text-sm text-muted-foreground">
              <span className="w-1.5 h-1.5 bg-accent flex-shrink-0" />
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
          <h2 className="font-bold text-lg">Create account</h2>
          <p className="text-muted-foreground text-xs mt-1">Takes a few seconds.</p>
        </div>

        <div className="flex flex-col gap-4">
          <label className="flex flex-col gap-1.5 text-xs font-semibold uppercase tracking-wide">
            Name
            <input
              autoComplete="name"
              className="border border-border bg-background text-foreground px-3 py-2 text-sm outline-none focus:border-accent transition-colors"
              maxLength={120}
              minLength={2}
              name="name"
              onChange={(e) => setForm((s) => ({ ...s, name: e.target.value }))}
              required
              value={form.name}
            />
          </label>

          <label className="flex flex-col gap-1.5 text-xs font-semibold uppercase tracking-wide">
            Email
            <input
              autoComplete="email"
              className="border border-border bg-background text-foreground px-3 py-2 text-sm outline-none focus:border-accent transition-colors"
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
              autoComplete="new-password"
              className="border border-border bg-background text-foreground px-3 py-2 text-sm outline-none focus:border-accent transition-colors"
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
          className="bg-accent text-accent-foreground font-bold py-2.5 text-sm uppercase tracking-wide hover:opacity-90 transition-opacity disabled:opacity-50 cursor-pointer disabled:cursor-not-allowed"
          disabled={loading}
          type="submit"
        >
          {loading ? "Creating..." : "Create account"}
        </button>

        <p className="text-center text-xs text-muted-foreground">
          Already have an account?{" "}
          <Link to="/login" className="text-primary underline">
            Sign in
          </Link>
        </p>
      </form>
    </div>
  );
}
