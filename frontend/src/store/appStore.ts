import { create } from "zustand";
import type { User } from "@/lib/types";

interface AppState {
  user: User | null;
  setUser: (user: User | null) => void;
  plantId: number | null;
  setPlantId: (id: number | null) => void;
  financialYear: string;
  setFinancialYear: (fy: string) => void;
  sidebarCollapsed: boolean;
  toggleSidebar: () => void;
  theme: "light" | "dark";
  toggleTheme: () => void;
  setTheme: (t: "light" | "dark") => void;
}

export const useAppStore = create<AppState>((set) => ({
  user: null,
  setUser: (user) => set({ user }),
  plantId: null,
  setPlantId: (plantId) => set({ plantId }),
  financialYear: "FY 2026-27",
  setFinancialYear: (financialYear) => set({ financialYear }),
  sidebarCollapsed: false,
  toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
  theme: "light",
  toggleTheme: () =>
    set((s) => {
      const next = s.theme === "light" ? "dark" : "light";
      if (typeof document !== "undefined") {
        document.documentElement.classList.toggle("dark", next === "dark");
      }
      return { theme: next };
    }),
  setTheme: (theme) => {
    if (typeof document !== "undefined") {
      document.documentElement.classList.toggle("dark", theme === "dark");
    }
    set({ theme });
  },
}));
