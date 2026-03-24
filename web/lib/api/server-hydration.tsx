import { QueryClient, dehydrate, HydrationBoundary, type DehydratedState } from "@tanstack/react-query";
import type { ReactNode } from "react";

export async function prefetchOnServer(prefetchers: Array<(queryClient: QueryClient) => Promise<unknown>>) {
  const queryClient = new QueryClient();
  await Promise.all(prefetchers.map((run) => run(queryClient)));
  return dehydrate(queryClient);
}

export function QueryHydrationBoundary({
  state,
  children,
}: {
  state: DehydratedState;
  children: ReactNode;
}) {
  return <HydrationBoundary state={state}>{children}</HydrationBoundary>;
}
