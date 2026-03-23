"use client";

import { useEffect } from "react";
import { useRouter, usePathname } from "next/navigation";
import { isAuthenticated } from "@/lib/auth";
import { useIsClient } from "@/lib/use-is-client";

export function AuthGuard({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const isClient = useIsClient();
  const authed = isClient ? isAuthenticated() : false;

  useEffect(() => {
    if (!isClient) return;
    if (!authed) {
      router.replace(`/login?redirect=${encodeURIComponent(pathname || "/")}`);
    }
  }, [router, pathname, authed, isClient]);

  if (!isClient || !authed) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-muted-foreground">正在跳转到登录页…</p>
      </div>
    );
  }

  return <>{children}</>;
}
