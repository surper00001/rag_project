"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useSyncExternalStore } from "react";

export type PaletteTheme = "ocean" | "violet" | "slate";

const STORAGE_KEY = "palette_theme";
const THEME_CLASSES: Record<PaletteTheme, string> = {
  ocean: "theme-ocean",
  violet: "theme-violet",
  slate: "theme-slate",
};

function applyThemeClass(theme: PaletteTheme) {
  if (typeof document === "undefined") return;
  const root = document.documentElement;
  for (const cls of Object.values(THEME_CLASSES)) root.classList.remove(cls);
  root.classList.add(THEME_CLASSES[theme]);
}

/** 仅客户端调用，用于同步 localStorage 到 state，避免 SSR 与首屏 hydration 不一致 */
function readStoredTheme(): PaletteTheme {
  if (typeof window === "undefined") return "ocean";
  const raw = window.localStorage.getItem(STORAGE_KEY);
  if (raw === "ocean" || raw === "violet" || raw === "slate") return raw;
  return "ocean";
}

type PaletteThemeContextValue = {
  theme: PaletteTheme;
  setTheme: (theme: PaletteTheme) => void;
};

const PaletteThemeContext = createContext<PaletteThemeContextValue | null>(null);

export function PaletteThemeProvider({ children }: { children: React.ReactNode }) {
  const bus = useMemo(() => new EventTarget(), []);

  const theme = useSyncExternalStore<PaletteTheme>(
    (onStoreChange) => {
      const onStorage = (e: StorageEvent) => {
        if (e.key !== STORAGE_KEY) return;
        onStoreChange();
      };
      const onBus = () => onStoreChange();
      window.addEventListener("storage", onStorage);
      bus.addEventListener("paletteThemeChange", onBus);
      return () => {
        window.removeEventListener("storage", onStorage);
        bus.removeEventListener("paletteThemeChange", onBus);
      };
    },
    () => readStoredTheme(),
    () => "ocean"
  );

  const setTheme = useCallback((next: PaletteTheme) => {
    if (typeof window !== "undefined") window.localStorage.setItem(STORAGE_KEY, next);
    applyThemeClass(next);
    bus.dispatchEvent(new Event("paletteThemeChange"));
  }, [bus]);

  useEffect(() => {
    applyThemeClass(theme);
  }, [theme]);

  const value = useMemo<PaletteThemeContextValue>(() => ({ theme, setTheme }), [setTheme, theme]);

  return <PaletteThemeContext.Provider value={value}>{children}</PaletteThemeContext.Provider>;
}

export function usePaletteTheme(): PaletteThemeContextValue {
  const ctx = useContext(PaletteThemeContext);
  if (!ctx) throw new Error("usePaletteTheme 必须在 PaletteThemeProvider 内使用");
  return ctx;
}

