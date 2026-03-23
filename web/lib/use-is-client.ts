import { useSyncExternalStore } from "react";

/**
 * 在不使用 useEffect(setState) 的前提下判断是否已在客户端 hydration 完成。
 * - server snapshot: false
 * - client snapshot: true
 */
export function useIsClient(): boolean {
  return useSyncExternalStore(
    () => () => {},
    () => true,
    () => false
  );
}

