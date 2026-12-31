import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { z } from "zod";
import { Button, Card, Field, Input } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../store/auth";

type Tokens = { access_token: string; refresh_token: string };

const loginSchema = z.object({ email: z.string().email("Enter a valid email"), password: z.string().min(1, "Required") });
const regSchema = z.object({
  company_name: z.string().min(2, "At least 2 characters"), admin_name: z.string().min(2, "At least 2 characters"),
  email: z.string().email("Enter a valid email"),
  password: z.string().min(10, "10+ characters").regex(/[a-z]/, "Needs a lowercase letter").regex(/[A-Z]/, "Needs an uppercase letter").regex(/\d/, "Needs a digit"),
});

function Shell({ title, children, footer }: { title: string; children: React.ReactNode; footer: React.ReactNode }) {
  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <Card className="w-full max-w-sm space-y-4 p-6">
        <h1 className="text-lg font-semibold">{title}</h1>{children}<div className="text-muted">{footer}</div>
      </Card>
    </div>
  );
}

export function Login() {
  const nav = useNavigate(); const setTokens = useAuth((s) => s.setTokens); const [err, setErr] = useState("");
  const f = useForm<z.infer<typeof loginSchema>>({ resolver: zodResolver(loginSchema) });
  const submit = f.handleSubmit(async (v) => {
    try { const t = await api<Tokens>("/auth/login", { method: "POST", body: v }); setTokens(t.access_token, t.refresh_token); nav("/"); }
    catch (e) { setErr(e instanceof ApiError ? e.message : "Something went wrong"); }
  });
  return (
    <Shell title="Sign in" footer={<>No account? <Link className="text-accent" to="/register">Register your company</Link></>}>
      <form onSubmit={submit} className="space-y-3">
        <Field label="Email" error={f.formState.errors.email?.message}><Input type="email" autoComplete="username" {...f.register("email")} /></Field>
        <Field label="Password" error={f.formState.errors.password?.message}><Input type="password" autoComplete="current-password" {...f.register("password")} /></Field>
        {err && <div role="alert" className="text-danger">{err}</div>}
        <Button type="submit" className="w-full" disabled={f.formState.isSubmitting}>Sign in</Button>
      </form>
    </Shell>
  );
}

export function Register() {
  const nav = useNavigate(); const setTokens = useAuth((s) => s.setTokens); const [err, setErr] = useState("");
  const f = useForm<z.infer<typeof regSchema>>({ resolver: zodResolver(regSchema) });
  const e = f.formState.errors;
  const submit = f.handleSubmit(async (v) => {
    try { const t = await api<Tokens>("/auth/register-company", { method: "POST", body: v }); setTokens(t.access_token, t.refresh_token); nav("/"); }
    catch (x) { setErr(x instanceof ApiError ? x.message : "Something went wrong"); }
  });
  return (
    <Shell title="Register your company" footer={<>Have an account? <Link className="text-accent" to="/login">Sign in</Link></>}>
      <form onSubmit={submit} className="space-y-3">
        <Field label="Company name" error={e.company_name?.message}><Input {...f.register("company_name")} /></Field>
        <Field label="Your name" error={e.admin_name?.message}><Input {...f.register("admin_name")} /></Field>
        <Field label="Email" error={e.email?.message}><Input type="email" autoComplete="username" {...f.register("email")} /></Field>
        <Field label="Password" error={e.password?.message}><Input type="password" autoComplete="new-password" {...f.register("password")} /></Field>
        {err && <div role="alert" className="text-danger">{err}</div>}
        <Button type="submit" className="w-full" disabled={f.formState.isSubmitting}>Create company</Button>
      </form>
    </Shell>
  );
}
