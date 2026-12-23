/// <reference types="vitest" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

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
    // threads 池的模块代理会往系统临时目录写转译缓存，Windows 上
    // 偶发 EPERM 导致测试文件不被收集（假阴性）。forks 池无此路径。
    pool: "forks",
  },
});
