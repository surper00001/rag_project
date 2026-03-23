import type { ReactNode } from "react";
import { ThemeSwitcher } from "@/components/theme-switcher";

export function AuthLayout({
  eyebrow,
  title,
  subtitle,
  children,
  cardBackground,
  layoutStyle = "split",
  heroContent,
  heroFootnote,
}: {
  eyebrow: string;
  title: string;
  subtitle: string;
  children: ReactNode;
  cardBackground?: ReactNode;
  layoutStyle?: "split" | "integrated";
  heroContent?: ReactNode;
  heroFootnote?: string;
}) {
  return (
    <div className="auth-bg h-screen overflow-hidden">
      <div className="auth-bg-motion" aria-hidden />
      <div className="mx-auto grid h-full min-h-0 w-full max-w-6xl grid-cols-1 grid-rows-[minmax(0,42vh)_minmax(0,1fr)] items-stretch gap-6 p-4 md:grid-rows-1 md:grid-cols-[1.35fr_1fr] md:gap-10 md:p-10">
        {layoutStyle === "split" && (
          <>
            {/* Mobile: Hero card (matches UI: hero on top)，限制高度避免整页滚动 */}
            <div className="flex min-h-0 flex-col md:hidden">
              <div className="glass-surface glass-surface--hero relative min-h-0 shrink-0 overflow-hidden shadow-[0_22px_70px_-44px_rgba(0,0,0,0.75)]">
                <div className="glass-surface-noise" />
                <div className="glass-surface-edge" />
                <div className="glass-surface-refraction" aria-hidden />

                <div className="relative p-5">
                  <p className="text-xs font-semibold tracking-wide text-slate-200/75">{eyebrow}</p>
                  <h2 className="mt-2 text-3xl font-semibold leading-tight text-slate-50">
                    {subtitle}
                  </h2>
                </div>

                <div className="relative px-4 pb-5">
                  <div className="relative overflow-hidden rounded-2xl border border-white/10 bg-black/20">
                    <div className="absolute inset-0 bg-[radial-gradient(circle_at_20%_35%,color-mix(in_oklch,var(--primary)_22%,transparent),transparent_56%),radial-gradient(circle_at_78%_20%,rgba(255,255,255,0.10),transparent_60%)]" />
                    <div className="relative aspect-video min-h-44">{heroContent}</div>
                  </div>
                  <p className="mt-3 text-xs text-slate-200/60">{heroFootnote ?? "3D 主视觉：磁吸交互、轻交互、可拖拽"}</p>
                </div>
              </div>
            </div>

            {/* Desktop: left hero card (matches UI: hero as its own card) */}
            <div className="glass-surface glass-surface--hero relative hidden shadow-[0_30px_92px_-54px_rgba(0,0,0,0.8)] md:block">
              <div className="glass-surface-noise" />
              <div className="glass-surface-edge" />
              <div className="glass-surface-refraction" aria-hidden />

              <div className="relative flex h-full flex-col justify-between p-10">
                <div>
                  <p className="text-sm font-semibold tracking-wide text-slate-200/75">{eyebrow}</p>
                  <h2 className="mt-5 text-5xl font-semibold leading-tight text-slate-50">
                    {title}
                    <br />
                    <span className="text-slate-200/85">{subtitle}</span>
                  </h2>
                  <p className="mt-5 max-w-xl text-sm leading-relaxed text-slate-200/70">
                    检索增强 + 对话练习，让每一次提问都有依据。你的知识库，永远在线。
                  </p>
                </div>

                <div className="mt-8">
                  <div className="relative overflow-hidden rounded-2xl border border-white/10 bg-black/20">
                    <div className="absolute inset-0 bg-[radial-gradient(circle_at_18%_40%,color-mix(in_oklch,var(--primary)_24%,transparent),transparent_56%),radial-gradient(circle_at_78%_20%,rgba(255,255,255,0.10),transparent_60%)]" />
                    <div className="relative aspect-video min-h-72">{heroContent}</div>
                  </div>
                  <p className="mt-4 text-xs text-slate-200/60">{heroFootnote ?? "3D 主视觉：磁吸交互、轻交互、可拖拽"}</p>
                </div>
              </div>
            </div>
          </>
        )}

        {/* Right: form — 固定视口内滚动，避免整页滚动 */}
        <div className="flex min-h-0 flex-1 items-center justify-center overflow-y-auto py-4 md:py-6">
          <div className="glass-surface glass-surface--form relative w-full max-w-sm shrink-0 p-6 shadow-[0_26px_80px_-44px_rgba(0,0,0,0.75)] md:p-7">
            {layoutStyle === "integrated" && cardBackground && (
              <div className="pointer-events-none absolute inset-0">
                {cardBackground}
                {/* 暗色玻璃材质：顶部克制高光 + 轻纹理 + 边缘高光（避免“洗白”） */}
                <div className="absolute inset-0 bg-[radial-gradient(900px_420px_at_50%_0%,rgba(255,255,255,0.16),transparent_60%),radial-gradient(900px_520px_at_20%_18%,color-mix(in_oklch,var(--primary)_18%,transparent),transparent_62%),linear-gradient(180deg,rgba(0,0,0,0.25),rgba(0,0,0,0.55))]" />
                <div className="absolute inset-0 opacity-[0.08] bg-[radial-gradient(circle_at_1px_1px,rgba(255,255,255,0.22)_1px,transparent_0)] bg-size-[18px_18px]" />
              </div>
            )}
            <div className="glass-surface-noise" />
            <div className="glass-surface-edge" />
            <div className="glass-surface-refraction" aria-hidden />
            <div className="mb-6">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="grid size-10 place-items-center rounded-xl border bg-background/70 shadow-sm">
                    <span className="text-sm font-semibold text-primary">LEX</span>
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-foreground">Lexi</p>
                    <p className="text-xs text-muted-foreground">随问随学的 AI 学习伙伴</p>
                  </div>
                </div>
                <ThemeSwitcher className="shrink-0 -translate-y-0.5" />
              </div>
            </div>

            <div className="relative">{children}</div>

            <p className="mt-5 text-center text-xs text-muted-foreground">
              继续即表示你同意我们的 <span className="underline underline-offset-4">服务条款</span> 与{" "}
              <span className="underline underline-offset-4">隐私政策</span>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

