"use client";

import { Button } from "@/components/ui/button";
import { type PaletteTheme } from "@/lib/design/tokens";
import { cn } from "@/lib/utils";
import { usePaletteTheme } from "@/components/palette-theme-provider";

const items: Array<{ id: PaletteTheme; label: string }> = [
  { id: "ocean", label: "海" },
  { id: "violet", label: "紫" },
  { id: "slate", label: "灰" },
];

export function ThemeSwitcher({ className }: { className?: string }) {
  const { theme, setTheme } = usePaletteTheme();

  return (
    <div
      className={cn(
        "group/theme-switcher inline-flex items-center gap-1 rounded-xl border border-white/10 bg-background/20 p-1 backdrop-blur transition-[opacity,transform,background-color,border-color] opacity-55 hover:opacity-100 focus-within:opacity-100 hover:bg-background/35 focus-within:bg-background/35 hover:border-white/16 focus-within:border-white/16",
        className
      )}
    >
      {items.map((item) => {
        const active = theme === item.id;
        return (
          <Button
            key={item.id}
            type="button"
            variant={active ? "secondary" : "ghost"}
            size="xs"
            aria-pressed={active}
            onClick={() => setTheme(item.id)}
            className={cn(
              "min-w-8 px-2 text-muted-foreground/90 hover:text-foreground",
              active && "shadow-sm text-foreground"
            )}
          >
            {item.label}
          </Button>
        );
      })}
    </div>
  );
}

