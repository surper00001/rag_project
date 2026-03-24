"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useSyncExternalStore } from "react";
import { paletteThemes, type PaletteTheme, themeClassByPalette } from "@/lib/design/tokens";

const STORAGE_KEY = "palette_theme";

function applyThemeClass(theme: PaletteTheme) {
  if (typeof document === "undefined") return;
  const root = document.documentElement;
  for (const cls of Object.values(themeClassByPalette)) root.classList.remove(cls);
  root.classList.add(themeClassByPalette[theme]);
}

/** 仅客户端调用，用于同步 localStorage 到 state，避免 SSR 与首屏 hydration 不一致 */
function readStoredTheme(): PaletteTheme {
  if (typeof window === "undefined") return "ocean";
  const raw = window.localStorage.getItem(STORAGE_KEY);
  if (raw && paletteThemes.includes(raw as PaletteTheme)) return raw as PaletteTheme;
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

