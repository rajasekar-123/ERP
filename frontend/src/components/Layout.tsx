import clsx from "clsx";
import { useQuery } from "@tanstack/react-query";
import { ChevronRight, LayoutDashboard, LogOut, Moon, PanelLeft, ScrollText, ShieldCheck, Sun, Users } from "lucide-react";
import { useEffect } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { api } from "../lib/api";
import type { Me } from "../lib/types";
import { useAuth } from "../store/auth";
import { useUI } from "../store/ui";

// Only routes that exist are listed. Modules are added here as they are built.
const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, perm: "dashboard:view", end: true },
  { to: "/settings/users", label: "Users", icon: Users, perm: "users:view" },
  { to: "/settings/roles", label: "Roles & Permissions", icon: ShieldCheck, perm: "roles:view" },
  { to: "/settings/audit", label: "Audit Log", icon: ScrollText, perm: "audit:view" },
];

export function useMe() {
  return useQuery({ queryKey: ["me"], queryFn: () => api<Me>("/auth/me") });
}

export default function Layout() {
  const { collapsed, toggleSidebar, dark, toggleDark } = useUI();
  const { logout, refreshToken } = useAuth();
  const me = useMe();
  const loc = useLocation();
  useEffect(() => { document.documentElement.classList.toggle("dark", dark); }, [dark]);

  const crumbs = loc.pathname.split("/").filter(Boolean);
  const doLogout = async () => {
    if (refreshToken) await api("/auth/logout", { method: "POST", body: { refresh_token: refreshToken } }).catch(() => {});
    logout();
  };
  const perms = new Set(me.data?.permissions ?? []);

  return (
    <div className="flex h-screen">
      <aside className={clsx("flex shrink-0 flex-col border-r border-border bg-surface transition-[width]", collapsed ? "w-14" : "w-60")}>
        <div className="flex h-14 items-center border-b border-border px-4 font-semibold">{collapsed ? "E" : "ERP Platform"}</div>
        <nav className="flex-1 space-y-1 p-2" aria-label="Main">
          {NAV.filter((n) => perms.has(n.perm)).map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} title={label}
              className={({ isActive }) => clsx("flex h-9 items-center gap-3 rounded-md px-2.5", isActive ? "bg-accent/10 text-accent" : "text-muted hover:bg-bg hover:text-fg")}>
              <Icon size={18} className="shrink-0" />{!collapsed && <span>{label}</span>}
            </NavLink>
          ))}
        </nav>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center gap-3 border-b border-border bg-surface px-4">
          <button aria-label="Toggle sidebar" onClick={toggleSidebar} className="text-muted hover:text-fg"><PanelLeft size={20} /></button>
          <nav aria-label="Breadcrumb" className="flex items-center gap-1 text-muted">
            <Link to="/" className="hover:text-fg">Home</Link>
            {crumbs.map((c, i) => (
              <span key={i} className="flex items-center gap-1"><ChevronRight size={14} /><span className={i === crumbs.length - 1 ? "text-fg capitalize" : "capitalize"}>{c}</span></span>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-3">
            <span className="hidden text-muted sm:inline">{me.data?.company_name}</span>
            <button aria-label="Toggle theme" onClick={toggleDark} className="text-muted hover:text-fg">{dark ? <Sun size={18} /> : <Moon size={18} />}</button>
            <span className="hidden sm:inline">{me.data?.user.full_name}</span>
            <button aria-label="Log out" onClick={doLogout} className="text-muted hover:text-fg"><LogOut size={18} /></button>
          </div>
        </header>
        <main className="flex-1 overflow-auto p-6"><Outlet /></main>
      </div>
    </div>
  );
}
