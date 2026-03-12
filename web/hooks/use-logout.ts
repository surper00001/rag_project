"use client";

import { useRouter } from "next/navigation";
import { apiClient } from "@/lib/api/client";
import { clearTokens, getRefreshToken } from "@/lib/auth";
import { endpoints } from "@/lib/api/endpoints";

export function useLogout() {
  const router = useRouter();

  async function logout() {
    const refresh = getRefreshToken();
    try {
      if (refresh) {
        await apiClient.post(endpoints.logout, { refresh_token: refresh });
      }
    } finally {
      clearTokens();
      router.push("/login");
      router.refresh();
    }
  }

  return { logout };
}
