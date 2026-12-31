import { create } from "zustand";
import { persist } from "zustand/middleware";

// Tokens live in localStorage (SPA, no cookie backend yet). Trade-off: readable by injected scripts;
// mitigated by short access-token life, refresh rotation + reuse detection, and a strict CSP at Nginx (Phase 6).
interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  setTokens: (a: string, r: string) => void;
  logout: () => void;
}

export const useAuth = create<AuthState>()(
  persist(
    (set) => ({
      accessToken: null, refreshToken: null,
      setTokens: (accessToken, refreshToken) => set({ accessToken, refreshToken }),
      logout: () => set({ accessToken: null, refreshToken: null }),
    }),
    { name: "erp-auth" },
  ),
);
