import Link from "next/link";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export default function Home() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-8 bg-background p-8">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>AI Project</CardTitle>
          <CardDescription>
            Next.js + TypeScript + Tailwind + shadcn/ui 前端脚手架，后端为
            Python（含 RAG、数据库等），C 端支持登录、双 Token、人机验证与限流。
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <p className="text-sm text-muted-foreground">
            请求统一走 <code className="rounded bg-muted px-1">lib/api/client.ts</code>
            ，类型定义在 <code className="rounded bg-muted px-1">lib/types/</code>，
            与 Python 后端契约对齐。
          </p>
          <div className="flex gap-2">
            <Link
              href="/login"
              className="inline-flex h-8 items-center justify-center rounded-lg bg-primary px-2.5 text-sm font-medium text-primary-foreground hover:bg-primary/80"
            >
              登录
            </Link>
            <Link
              href="/register"
              className="inline-flex h-8 items-center justify-center rounded-lg border border-input bg-background px-2.5 text-sm font-medium hover:bg-muted"
            >
              注册
            </Link>
            <Link
              href="/dashboard"
              className="inline-flex h-8 items-center justify-center rounded-lg bg-secondary px-2.5 text-sm font-medium text-secondary-foreground hover:bg-secondary/80"
            >
              控制台
            </Link>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
