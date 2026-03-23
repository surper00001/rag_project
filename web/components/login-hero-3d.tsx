"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import type { ComponentProps } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { Environment, RoundedBox, Text3D } from "@react-three/drei";
import * as THREE from "three";
import helvetiker from "three/examples/fonts/helvetiker_regular.typeface.json";

// Text3D 的 `font` 运行时会区分“Font JSON 对象”与“URL 字符串”。
// three/examples 的 json 本质是对象，所以不要把它当成 string URL 传，否则内部可能对非字符串调用 `.replace()`。
const fontJson = helvetiker as unknown as ComponentProps<typeof Text3D>["font"];

function usePrefersReducedMotion() {
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    const m = window.matchMedia?.("(prefers-reduced-motion: reduce)");
    if (!m) return;
    const onChange = () => setReduced(m.matches);
    onChange();
    m.addEventListener?.("change", onChange);
    return () => m.removeEventListener?.("change", onChange);
  }, []);
  return reduced;
}

type TargetPose = {
  id: "front" | "threeQuarter" | "side";
  rot: THREE.Euler;
};

export type LoginHeroIntent = "idle" | "username" | "password" | "captcha" | "loading" | "error";
export type LoginHeroPhaseTarget = "none" | "username" | "password" | "button";

function damp(current: number, target: number, lambda: number, dt: number) {
  return THREE.MathUtils.damp(current, target, lambda, dt);
}

function clamp(n: number, min: number, max: number) {
  return Math.min(max, Math.max(min, n));
}

function nearestPoseIndex(poses: TargetPose[], e: THREE.Euler) {
  let best = 0;
  let bestScore = Number.POSITIVE_INFINITY;
  for (let i = 0; i < poses.length; i += 1) {
    const p = poses[i]!;
    const dx = e.x - p.rot.x;
    const dy = e.y - p.rot.y;
    const dz = e.z - p.rot.z;
    const score = dx * dx + dy * dy + dz * dz;
    if (score < bestScore) {
      bestScore = score;
      best = i;
    }
  }
  return best;
}

function Scene({
  intent = "idle",
  showHelperText = true,
  phaseTarget = "none",
  refractionEnabled,
}: {
  intent?: LoginHeroIntent;
  showHelperText?: boolean;
  phaseTarget?: LoginHeroPhaseTarget;
  refractionEnabled: boolean;
}) {
  const reducedMotion = usePrefersReducedMotion();
  const simplifyText = intent === "idle" || reducedMotion;
  const groupRef = useRef<THREE.Group | null>(null);
  const scanRef = useRef<THREE.Mesh | null>(null);
  const resinRef = useRef<THREE.Mesh | null>(null);
  const dragState = useRef({
    dragging: false,
    startX: 0,
    startY: 0,
    startEuler: new THREE.Euler(),
  });
  const pointer = useRef({ x: 0, y: 0, has: false });
  const [activePose, setActivePose] = useState<TargetPose["id"]>("threeQuarter");
  const updateActivePose = (poseId: TargetPose["id"]) => {
    // showHelperText=false 时 helper 文案隐藏，没必要频繁触发 React re-render
    if (!showHelperText) return;
    setActivePose(poseId);
  };

  const poses = useMemo<TargetPose[]>(
    () => [
      { id: "front", rot: new THREE.Euler(0.05, -0.1, 0) },
      { id: "threeQuarter", rot: new THREE.Euler(0.12, 0.55, 0) },
      { id: "side", rot: new THREE.Euler(0.07, 1.2, 0) },
    ],
    [],
  );

  const targetEuler = useRef(new THREE.Euler().copy(poses[1]!.rot));

  const { ceramicMat, metalEdgeMat, resinMat, scanMat } = useMemo(() => {
    const ceramicMat = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color("#EAF2FF"),
      roughness: 0.42, // 更“陶瓷磨砂”
      metalness: 0.04,
      clearcoat: 0.55,
      clearcoatRoughness: 0.32,
      sheen: 0.4,
      sheenRoughness: 0.85,
      sheenColor: new THREE.Color("#9FB5FF"),
    });

    const metalEdgeMat = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#C8D3FF"),
      roughness: 0.22,
      metalness: 0.9,
    });

    const resinMat = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color("#2A6AFF"),
      roughness: 0.14,
      metalness: 0.0,
      // 首屏如果没有环境贴图，transmission/refraction 很容易把画面“洗白”
      transmission: refractionEnabled ? 0.55 : 0.0,
      thickness: 1.2,
      ior: refractionEnabled ? 1.32 : 1.0,
      clearcoat: refractionEnabled ? 0.85 : 0.35,
      clearcoatRoughness: 0.18,
      transparent: true,
      opacity: refractionEnabled ? 0.35 : 0.25,
    });

    const scanMat = new THREE.MeshBasicMaterial({
      color: new THREE.Color("#2A6AFF"),
      transparent: true,
      opacity: 0.22,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });

    return { ceramicMat, metalEdgeMat, resinMat, scanMat };
  }, [refractionEnabled]);

  const lowPower = useRef(false);
  const avgDt = useRef(1 / 60);
  const stillForMs = useRef(0);
  const lastPointer = useRef({ x: 0, y: 0 });

  useFrame((_, dt: number) => {
    const g = groupRef.current;
    if (!g) return;

    // 简易性能探测：持续掉到 < ~28fps 时，进入低功耗模式（减少动态&透明感）
    avgDt.current = avgDt.current * 0.9 + dt * 0.1;
    if (!lowPower.current && avgDt.current > 1 / 28) lowPower.current = true;

    if (!reducedMotion && intent !== "idle" && !dragState.current.dragging) {
      // “呼吸态”：极小幅度的自运动，让物件更有生命感
      g.rotation.z = damp(g.rotation.z, Math.sin(Date.now() * 0.0006) * 0.03, 8, dt);
    }

    const intentLock =
      intent === "username" || intent === "password" || intent === "captcha" || intent === "loading" || intent === "error";

    // 语义 intent：用“表单状态”驱动 3D（更像一体化产品，而不是贴片）
    if (!reducedMotion && intent !== "idle") {
      const idx = intent === "username" ? 0 : intent === "password" ? 2 : 1;
      const pose = poses[idx]!;
      targetEuler.current.copy(pose.rot);
      if (pose.id !== activePose) updateActivePose(pose.id);
    }

    // 指针 hover 时，选择更“产品化”的展示角（磁吸对齐）
    if (!reducedMotion && !intentLock && pointer.current.has && !dragState.current.dragging) {
      const x = pointer.current.x;
      // “磁吸权重”来自指针是否稳定停留：越稳定越倾向吸附到语义角位
      const dx = Math.abs(x - lastPointer.current.x);
      const dy = Math.abs(pointer.current.y - lastPointer.current.y);
      const speed = dx + dy;
      lastPointer.current = { x, y: pointer.current.y };
      stillForMs.current = speed < 0.01 ? stillForMs.current + dt * 1000 : 0;
      const snapBias = clamp(stillForMs.current / 220, 0, 1); // 0..1

      const leftT = -0.2 - snapBias * 0.08;
      const rightT = 0.2 + snapBias * 0.08;
      const idx = x < leftT ? 0 : x > rightT ? 2 : 1;
      const pose = poses[idx]!;
      targetEuler.current.copy(pose.rot);
      if (pose.id !== activePose) updateActivePose(pose.id);
    }

    // 关键：阻尼吸附（克制、不花哨）
    g.rotation.x = damp(g.rotation.x, targetEuler.current.x, 10, dt);
    g.rotation.y = damp(g.rotation.y, targetEuler.current.y, 10, dt);
    g.rotation.z = damp(g.rotation.z, targetEuler.current.z, 10, dt);

    // 创意轻交互：指针/intent/phaseTarget 驱动“掠光扫过 + 折射偏移”
    if (!reducedMotion && !lowPower.current) {
      const sxByPhaseTarget = phaseTarget === "username" ? 0.2 : phaseTarget === "password" ? 0.82 : phaseTarget === "button" ? 0.5 : null;
      const sx =
        sxByPhaseTarget ??
        (intent === "idle"
          ? (pointer.current.x + 1) * 0.5
          : intent === "username"
            ? 0.2
            : intent === "password"
              ? 0.82
              : 0.5);
      const scan = scanRef.current;
      if (scan) scan.position.x = damp(scan.position.x, (sx - 0.5) * 1.2, intent === "loading" ? 6 : 12, dt);
      const resin = resinRef.current;
      if (resin) {
        resin.position.x = damp(resin.position.x, (sx - 0.5) * 0.08, 10, dt);
        resin.rotation.z = damp(resin.rotation.z, (sx - 0.5) * -0.08, 10, dt);
      }
      const scanObj = scanRef.current;
      if (scanObj) {
        const mat = scanObj.material as THREE.MeshBasicMaterial;
        const baseOpacity = intent === "error" ? 0.26 : 0.18;
        const extra = intent === "loading" ? 0.08 : 0;
        mat.opacity = damp(mat.opacity, baseOpacity + extra, 10, dt);
        mat.color.set(intent === "error" ? "#ef4444" : "#2A6AFF");
      }
      const resinObj = resinRef.current;
      if (resinObj) {
        const mat = resinObj.material as THREE.MeshPhysicalMaterial;
        const targetOpacity = intent === "password" ? 0.22 : intent === "error" ? 0.28 : 0.35;
        mat.opacity = damp(mat.opacity, targetOpacity, 10, dt);
      }
    } else {
      const scan = scanRef.current;
      if (scan) scan.position.x = damp(scan.position.x, 0, 10, dt);
      const resin = resinRef.current;
      if (resin) {
        resin.position.x = damp(resin.position.x, 0, 10, dt);
        resin.rotation.z = damp(resin.rotation.z, 0, 10, dt);
      }
    }
  });

  const { viewport } = useThree();

  const onPointerMove = (e: unknown) => {
    // @react-three/fiber pointer event
    const ev = e as { pointer?: { x: number; y: number }; clientX?: number; clientY?: number };
    pointer.current = { x: ev.pointer?.x ?? 0, y: ev.pointer?.y ?? 0, has: true };

    if (dragState.current.dragging && groupRef.current) {
      const dx = ((ev.clientX ?? dragState.current.startX) - dragState.current.startX) / 320;
      const dy = ((ev.clientY ?? dragState.current.startY) - dragState.current.startY) / 320;
      const base = dragState.current.startEuler;
      targetEuler.current.set(
        clamp(base.x + -dy * 0.6, -0.4, 0.5),
        base.y + dx * 1.2,
        0,
      );
    }
  };

  const onPointerLeave = () => {
    pointer.current.has = false;
    stillForMs.current = 0;
  };

  const onPointerDown = (e: unknown) => {
    const ev = e as { clientX?: number; clientY?: number };
    if (!groupRef.current) return;
    dragState.current.dragging = true;
    dragState.current.startX = ev.clientX ?? 0;
    dragState.current.startY = ev.clientY ?? 0;
    dragState.current.startEuler = groupRef.current.rotation.clone();
  };

  const onPointerUp = () => {
    dragState.current.dragging = false;
    if (!groupRef.current) return;
    const idx = nearestPoseIndex(poses, groupRef.current.rotation);
    const pose = poses[idx]!;
    targetEuler.current.copy(pose.rot);
    updateActivePose(pose.id);
  };

  const label = activePose === "front" ? "正面" : activePose === "side" ? "侧面" : "45°磁吸";

  return (
    <group>
      <RoundedBox args={[viewport.width * 0.92, viewport.height * 0.7, 0.14]} radius={0.28} smoothness={4}>
        <meshStandardMaterial color="#0B1324" transparent opacity={0.72} />
      </RoundedBox>

      {/* 捕获指针事件的透明面 */}
      <mesh
        position={[0, 0, 0.35]}
        onPointerMove={onPointerMove}
        onPointerOut={onPointerLeave}
        onPointerDown={onPointerDown}
        onPointerUp={onPointerUp}
        onPointerCancel={onPointerUp}
      >
        <planeGeometry args={[viewport.width * 0.96, viewport.height * 0.74]} />
        <meshBasicMaterial transparent opacity={0} />
      </mesh>

      {/* 树脂折射背板：让画面更“贵”且不大众 */}
      <mesh ref={resinRef} position={[0.18, 0.02, 0.55]}>
        <RoundedBox args={[2.8, 1.65, 0.06]} radius={0.26} smoothness={5}>
          <primitive attach="material" object={resinMat} />
        </RoundedBox>
      </mesh>

      <group ref={groupRef} position={[0.25, -0.05, 0.6]}>
        {/* 2 层材质：陶瓷主体 + 极细金属边（通过两次绘制模拟“倒角金属”） */}
        <Text3D
          font={fontJson}
          size={0.72}
          height={0.16}
          bevelEnabled={!simplifyText}
          bevelSize={0.02}
          bevelThickness={0.02}
          // 降低细分：减少首帧几何生成/三角面数量，明显提升首屏加载感受
          curveSegments={simplifyText ? 6 : 8}
          bevelSegments={simplifyText ? 2 : 4}
        >
          LEX
          <primitive attach="material" object={ceramicMat} />
        </Text3D>

        <group position={[0, 0, -0.02]}>
          <Text3D
            font={fontJson}
            size={0.72}
            height={0.165}
            bevelEnabled={!simplifyText}
            bevelSize={0.028}
            bevelThickness={0.028}
            curveSegments={simplifyText ? 6 : 8}
            bevelSegments={simplifyText ? 2 : 3}
          >
            LEX
            <primitive attach="material" object={metalEdgeMat} />
          </Text3D>
        </group>
      </group>

      {/* 掠光扫描：薄、柔、加法混合 */}
      <mesh ref={scanRef} position={[-0.2, -0.2, 0.92]} rotation={[0, 0, 0.2]}>
        <planeGeometry args={[1.9, 0.28]} />
        <primitive attach="material" object={scanMat} />
      </mesh>

      {showHelperText && (
        <group position={[-viewport.width * 0.4, -viewport.height * 0.3, 0.9]}>
          <Text3D
            font={fontJson}
            size={0.12}
            height={0.02}
            bevelEnabled={!simplifyText}
            curveSegments={simplifyText ? 4 : 8}
            bevelSegments={simplifyText ? 1 : 3}
          >
            {label}
            <meshStandardMaterial color="#A8C7FF" />
          </Text3D>
        </group>
      )}
    </group>
  );
}

export function LoginHero3D({
  className,
  showHelperText = true,
  intent = "idle",
  phaseTarget = "none",
}: {
  className?: string;
  showHelperText?: boolean;
  intent?: LoginHeroIntent;
  phaseTarget?: LoginHeroPhaseTarget;
}) {
  const reducedMotion = usePrefersReducedMotion();
  const [webglLost, setWebglLost] = useState(false);
  const [canvasKey, setCanvasKey] = useState(0);
  const [glDomElement, setGlDomElement] = useState<HTMLCanvasElement | null>(null);

  const idle = intent === "idle";
  const performanceIdle = idle && !reducedMotion;

  // 首屏（intent=idle）先别拉取/解析环境贴图，提升首屏可用速度；
  // 用户聚焦输入后（username/password/captcha...）再启用环境质感。
  const showEnvironment = !reducedMotion && intent !== "idle";
  const refractionEnabled = showEnvironment;

  useEffect(() => {
    if (!glDomElement) return;

    const onLost = (e: Event) => {
      // 防止浏览器继续派发默认行为导致额外错误
      (e as unknown as { preventDefault?: () => void }).preventDefault?.();
      setWebglLost(true);
    };

    const onRestored = () => {
      setWebglLost(false);
      // WebGL 上下文恢复通常需要重建渲染器/资源
      setCanvasKey((k) => k + 1);
    };

    glDomElement.addEventListener("webglcontextlost", onLost as EventListener);
    glDomElement.addEventListener("webglcontextrestored", onRestored as EventListener);

    return () => {
      glDomElement.removeEventListener("webglcontextlost", onLost as EventListener);
      glDomElement.removeEventListener("webglcontextrestored", onRestored as EventListener);
    };
  }, [glDomElement]);

  return (
    <div
      className={`relative overflow-hidden ${className ?? ""}`}
      role="img"
      aria-label="登录页 3D 主视觉：字形雕塑与磁吸交互"
    >
      <Canvas
        key={canvasKey}
        dpr={reducedMotion ? 1 : performanceIdle ? 1 : [1, 1.25]}
        gl={{
          antialias: reducedMotion ? false : performanceIdle ? false : true,
          alpha: false,
          powerPreference: "high-performance",
        }}
        onCreated={({ gl }) => {
          setGlDomElement(gl.domElement as HTMLCanvasElement);
          gl.setClearColor(new THREE.Color("#050816"), 1);
        }}
        camera={{ position: [0, 0, 4.2], fov: 38 }}
        // 在低端设备上避免频繁 re-render 导致掉帧
        frameloop={webglLost ? "never" : reducedMotion || performanceIdle ? "demand" : "always"}
        className={webglLost ? "opacity-0" : "opacity-100"}
      >
        <ambientLight intensity={0.45} />
        <directionalLight position={[3, 3, 2]} intensity={1.1} color="#EAF2FF" />
        <directionalLight position={[-3, -2, 1]} intensity={0.55} color="#2A6AFF" />
        {showEnvironment && <Environment preset="city" />}
        <Scene intent={intent} phaseTarget={phaseTarget} showHelperText={showHelperText} refractionEnabled={refractionEnabled} />
      </Canvas>

      {webglLost && (
        <div className="absolute inset-0 flex items-center justify-center bg-[#050816]/60">
          <div className="h-full w-full rounded-2xl border border-white/10 bg-black/20 p-4">
            <div className="flex h-full flex-col items-center justify-center text-center">
              <p className="text-sm font-medium text-slate-100">3D 已降级</p>
              <p className="mt-1 text-xs text-muted-foreground">检测到 WebGL 失效，已停止渲染以保证页面可用。</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

