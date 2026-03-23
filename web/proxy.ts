import type { NextRequest } from "next/server";
import { NextResponse } from "next/server";

export function proxy(req: NextRequest) {
  // 重要：token 存在 sessionStorage，服务端 proxy 无法识别登录态。
  // 因此这里不做“未登录重定向”，统一交给客户端的 AuthGuard 处理。
  // 这样首页 `/` 对未登录可见，且登录成功后的跳转不会被 proxy 反复踢回登录页。
  void req;
  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!.*\\..*).*)", "/"],
};
