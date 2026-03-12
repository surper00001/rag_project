"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useLogout } from "@/hooks/use-logout";

export default function DashboardPage() {
  const { logout } = useLogout();

  return (
    <div className="flex min-h-screen flex-col bg-background p-6">
      <header className="mb-6 flex items-center justify-between">
        <h1 className="text-lg font-semibold">控制台</h1>
        <div className="flex gap-2">
          <Link
            href="/"
            className="inline-flex h-8 items-center justify-center rounded-lg border border-input bg-background px-2.5 text-sm font-medium hover:bg-muted"
          >
            首页
          </Link>
          <Button variant="outline" onClick={() => logout()}>
            退出登录
          </Button>
        </div>
      </header>
      <Card className="max-w-md">
        <CardHeader>
          <CardTitle>已登录</CardTitle>
          <CardDescription>
            此页面需登录后访问。对话、知识库等后续可放在此处或独立路由。
          </CardDescription>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">访问受保护页面需先登录；未登录访问 /dashboard 会跳转至登录页。</p>
        </CardContent>
      </Card>
    </div>
  );
}
