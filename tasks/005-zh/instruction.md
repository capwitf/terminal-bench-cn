# 重构为冻结的 pnpm workspace 与 Turborepo

/work 中的仓库已有 apps/web、apps/admin、packages/ui 和 packages/utils，但尚未成为 pnpm workspace。

创建包含 apps/* 和 packages/* 的 pnpm-workspace.yaml。根目录必须是 private，pnpm 固定为 9.15.4，Turbo 固定为 2.3.3，并提交更新后的 pnpm lockfile。四个包名称分别为 @app/web、@app/admin、@app/ui 和 @app/utils。两个应用都必须通过 workspace:* 依赖 UI 和工具包。添加 Turbo 的 build 与 dev 任务：build 缓存 dist/**，dev 不缓存。最终安装必须在 frozen-lockfile 和 offline 模式下可用。不得删除包或下载依赖。
