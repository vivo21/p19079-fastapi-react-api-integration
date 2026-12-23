/// <reference types="vitest" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { mkdirSync } from "node:fs";
import { resolve } from "node:path";

// vitest 的模块代理会把转译结果写进系统临时目录；Windows 上偶发
// EPERM（杀软/权限）导致测试文件不被收集，表现为假阴性「文件没跑」。
// 配置加载时把临时目录改到工作区内，forks 子进程继承该环境变量。
const localTmp = resolve(__dirname, "node_modules/.tmp");
mkdirSync(localTmp, { recursive: true });
process.env.TMP = localTmp;
process.env.TMPDIR = localTmp;
process.env.TEMP = localTmp;

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5180,
    proxy: { "/api": "http://127.0.0.1:8010" },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test/setup.ts"],
    include: ["src/**/*.spec.tsx", "src/**/*.spec.ts"],
    // 见文件头注释：forks 池 + 工作区内临时目录，双保险消除
    // Windows 上「测试文件不被收集」的偶发假阴性。
    pool: "forks",
  },
});
