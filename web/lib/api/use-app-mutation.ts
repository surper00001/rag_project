import { useMutation, useQueryClient, type QueryKey, type UseMutationOptions } from "@tanstack/react-query";
import { toast } from "sonner";
import { reportQueryError } from "@/lib/api/query-utils";

type AppMutationOptions<TData, TVariables> = UseMutationOptions<TData, unknown, TVariables, unknown> & {
  invalidateKeys?: QueryKey[];
  successMessage?: string;
  errorMessage?: string;
};

export function useAppMutation<TData, TVariables = void>(
  options: AppMutationOptions<TData, TVariables>
) {
  const queryClient = useQueryClient();
  const { invalidateKeys, successMessage, errorMessage, ...mutationOptions } = options;
  return useMutation({
    ...mutationOptions,
    onSuccess: async (data, variables, context, mutation) => {
      // 成功提示统一收口，业务层只传文案即可。
      if (successMessage) toast.success(successMessage);
      if (invalidateKeys?.length) {
        // 写操作后按声明的 key 失效，保证列表/详情最终一致。
        await Promise.all(invalidateKeys.map((key) => queryClient.invalidateQueries({ queryKey: key })));
      }
      await mutationOptions.onSuccess?.(data, variables, context, mutation);
    },
    onError: async (error, variables, context, mutation) => {
      // 统一错误日志，便于统计“哪个 mutation 经常失败”。
      reportQueryError(error, undefined, { scope: "mutation" });
      toast.error(errorMessage ?? "操作失败，请稍后再试");
      await mutationOptions.onError?.(error, variables, context, mutation);
    },
  });
}
