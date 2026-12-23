# SOURCES.md — 来源与授权

许可证逐条从安装现场的包元数据读出（Python：`importlib.metadata`；
npm：`node_modules/<pkg>/package.json` 的 `license` 字段），不是凭记忆填写。
投标提案里写「均 MIT」，实测有 4 个依赖是 BSD-3-Clause / Apache-2.0 / PSF 组合，
本文件按实测结果为准（差异已在 EVIDENCE.md §10 说明）。

## 后端运行时与测试依赖（api/requirements.txt 锁定版本）

| 包 | 版本 | 许可证（实测） |
|---|---|---|
| fastapi | 0.165.0 | MIT |
| uvicorn | 0.54.0 | BSD-3-Clause |
| sqlalchemy | 2.1.9 | MIT |
| asyncpg | 0.32.0 | Apache-2.0 |
| greenlet | 3.5.6 | MIT AND PSF-2.0 |
| alembic | 1.20.1 | MIT |
| pydantic | 2.14.4 | MIT |
| pyyaml | 6.0.3 | MIT |
| httpx | 0.28.1 | BSD-3-Clause |
| pytest | 9.2.0 | MIT |
| pytest-asyncio | 1.5.0 | Apache-2.0 |
| jsonschema | 4.26.0 | MIT |

## 前端依赖（web/package.json + package-lock.json 锁定版本）

| 包 | 版本 | 许可证（实测） |
|---|---|---|
| react / react-dom | 18.3.1 | MIT |
| @tanstack/react-query | 5.108.9 | MIT |
| msw | 2.7.0 | MIT |
| vitest | 2.1.8 | MIT |
| vite | 5.4.11 | MIT |
| @testing-library/react | 16.1.0 | MIT |
| @testing-library/dom | 10.4.0 | MIT |
| @testing-library/user-event | 14.5.2 | MIT |
| @testing-library/jest-dom | 6.6.3 | MIT |
| @vitejs/plugin-react | 4.3.4 | MIT |
| jsdom（dev） | 25.0.1 | MIT |
| @types/react（dev，类型声明） | 18.3.33 | MIT |
| @types/react-dom（dev，类型声明） | 18.3.7 | MIT |
| @types/node（dev，类型声明） | 22.20.8 | MIT |

## 自写内容

- 题面（TASK.md）、轨迹（trajectory.md）、契约（api/openapi.yaml）、
  全部前后端源码、verifier、参考解/第二正确实现补丁、三类规避实现补丁：
  均为本单受托方原创，无第三方代码复制。
- 界面样式：仅内联少量 CSS，无外部样式库；无图标资源（不引外部图片）。
- 数据：api/seed.py 与 verifier 种子全部合成（SEED=20261222），
  申请人姓名是虚构的中文人名，不含真实企业或个人数据。

## 授权声明

- 上述开源依赖按各自许可证使用，均允许商用与再分发；本交付不修改依赖源码。
- 自写代码与文档授权委托方用于训练与改写加工。
