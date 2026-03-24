import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const packageJsonPath = resolve(process.cwd(), "package.json");
const packageJson = JSON.parse(readFileSync(packageJsonPath, "utf-8"));
const deps = { ...(packageJson.dependencies ?? {}), ...(packageJson.devDependencies ?? {}) };

const riskyGlobalUiPackages = ["antd", "bootstrap", "@mui/material"];
const found = riskyGlobalUiPackages.filter((name) => deps[name]);

if (found.length > 0) {
  console.error(`检测到高冲突 UI 库: ${found.join(", ")}`);
  process.exit(1);
}

console.log("样式冲突检查通过");
