export const paletteThemes = ["ocean", "violet", "slate"] as const;

export type PaletteTheme = (typeof paletteThemes)[number];

export const themeClassByPalette: Record<PaletteTheme, string> = {
  ocean: "theme-ocean",
  violet: "theme-violet",
  slate: "theme-slate",
};

export const radiusToken = {
  sm: "var(--radius-sm)",
  md: "var(--radius-md)",
  lg: "var(--radius-lg)",
} as const;

export const semanticStatus = {
  info: "text-primary",
  success: "text-emerald-600 dark:text-emerald-400",
  warning: "text-amber-600 dark:text-amber-400",
  error: "text-destructive",
} as const;
