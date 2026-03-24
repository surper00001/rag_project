"use client";

import { useEffect, useState } from "react";
import { QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider } from "next-themes";
import { Toaster } from "@/components/ui/sonner";
import { PaletteThemeProvider } from "@/components/palette-theme-provider";
import { createQueryClient } from "@/lib/api/query-client";
import { QueryDevtools } from "@/components/query-devtools";
import { setupQueryObservability } from "@/lib/api/query-observability";

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () => createQueryClient()
  );
  useEffect(() => {
    setupQueryObservability();
  }, []);

  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider attribute="class" defaultTheme="dark" enableSystem={false}>
        <PaletteThemeProvider>
          {children}
          <Toaster />
          <QueryDevtools />
        </PaletteThemeProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}
