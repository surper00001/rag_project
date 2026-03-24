import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const packageJson = JSON.parse(readFileSync(resolve(process.cwd(), "package.json"), "utf-8"));
const deps = { ...(packageJson.dependencies ?? {}), ...(packageJson.devDependencies ?? {}) };

const required = ["@tanstack/react-query", "@tanstack/react-query-devtools", "framer-motion", "recharts"];
const missing = required.filter((name) => !deps[name]);

if (missing.length > 0) {
  console.error(`缺少关键依赖: ${missing.join(", ")}`);
  process.exit(1);
}

console.log("UI/Query 关键依赖检查通过");
