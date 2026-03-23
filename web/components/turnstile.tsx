"use client";

import { useEffect, useRef, useState } from "react";

const SCRIPT_URL = "https://challenges.cloudflare.com/turnstile/v0/api.js";

declare global {
  interface Window {
    turnstile?: {
      render: (el: HTMLElement, options: { sitekey: string; callback?: (token: string) => void }) => string;
      remove?: (widgetId: string) => void;
    };
  }
}

export function TurnstileWidget({ onVerify }: { onVerify: (token: string) => void }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const widgetIdRef = useRef<string | null>(null);
  const siteKey = process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY ?? "";
  const [loaded, setLoaded] = useState(() => {
    if (!siteKey) return false;
    if (typeof document === "undefined") return false;
    return Boolean(document.querySelector(`script[src="${SCRIPT_URL}"]`));
  });

  useEffect(() => {
    if (!siteKey || loaded) return;
    const script = document.createElement("script");
    script.src = SCRIPT_URL;
    script.async = true;
    script.defer = true;
    script.onload = () => setLoaded(true);
    document.head.appendChild(script);
  }, [siteKey, loaded]);

  useEffect(() => {
    if (!loaded || !siteKey || !containerRef.current || !window.turnstile) return;
    containerRef.current.innerHTML = "";
    widgetIdRef.current = window.turnstile.render(containerRef.current, {
      sitekey: siteKey,
      callback: (token) => onVerify(token),
    });
    return () => {
      if (widgetIdRef.current && window.turnstile?.remove) {
        window.turnstile.remove(widgetIdRef.current);
      }
    };
  }, [loaded, siteKey, onVerify]);

  if (!siteKey) return null;

  return <div ref={containerRef} className="flex justify-center [&_iframe]:max-w-full" />;
}
