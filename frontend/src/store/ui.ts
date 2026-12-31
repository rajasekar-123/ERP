import { create } from "zustand";
import { persist } from "zustand/middleware";

interface UI { collapsed: boolean; dark: boolean; toggleSidebar: () => void; toggleDark: () => void }

export const useUI = create<UI>()(
  persist(
    (set) => ({
      collapsed: false, dark: window.matchMedia?.("(prefers-color-scheme: dark)").matches ?? false,
      toggleSidebar: () => set((s) => ({ collapsed: !s.collapsed })),
      toggleDark: () => set((s) => ({ dark: !s.dark })),
    }),
    { name: "erp-ui" },
  ),
);
