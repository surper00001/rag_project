"use client";

import { motion } from "framer-motion";

/**
 * 统一入场动效组件：
 * - 只做轻量透明度/位移动画，避免过度炫技；
 * - 默认时长较短，保证后台系统操作响应感。
 */
export function FadeIn({
  children,
  delay = 0,
}: {
  children: React.ReactNode;
  delay?: number;
}) {
  return (
    <motion.div
      // 初始略微下沉，进入时上浮到位，阅读路径更自然。
      initial={{ opacity: 0, y: 8 }} 
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: "easeOut", delay }}
    >
      {children}
    </motion.div>
  );
}
