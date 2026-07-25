# 将 ESLint 9 迁移到 flat ESM 配置

/work 中的 Node 项目使用 type: module，并保留了旧的 .eslintrc.json。请把它迁移到适用于 ESLint 9 的 eslint.config.js。

删除所有旧 .eslintrc 变体。最终 JavaScript 必须无 error 地通过 lint，同时以下规则必须真实启用：no-unused-vars 为 warning，semi 为始终要求分号的 error，quotes 为单引号 warning。不得关闭规则或下载包；node_modules 和 lockfile 已在镜像中。
