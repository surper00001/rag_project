export default function Home() {
  return (
    <div className="auth-bg min-h-screen">
      <div className="auth-bg-motion" aria-hidden />

      <div className="mx-auto flex min-h-screen w-full max-w-3xl items-center p-4 md:p-10">
        <div className="glass-surface relative w-full p-8 shadow-[0_30px_92px_-54px_rgba(0,0,0,0.8)] md:p-10">
          <div className="glass-surface-noise" />
          <div className="glass-surface-edge" />
          <div className="glass-surface-refraction" aria-hidden />

          <div className="relative">
            <p className="text-xs font-semibold tracking-wide text-slate-200/75 md:text-sm">应用已切换业务方向</p>
            <h1 className="mt-4 text-4xl font-semibold leading-tight text-slate-50 md:text-5xl">
              正在重新设计
              <br />
              <span className="text-slate-200/85">新业务软件将逐步上线</span>
            </h1>
            <p className="mt-5 text-sm leading-relaxed text-slate-200/70 md:text-base">
              当前页面用于占位。后端能力（聊天、RAG、知识库管理等）仍可复用到你的新业务场景中。
            </p>
            <p className="mt-4 text-xs text-slate-200/60">
              你可以先在控制台/后端接口上验证逻辑是否满足新需求，然后我们再把前端页面补齐。
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
