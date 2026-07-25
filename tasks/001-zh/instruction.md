# 配置离线 Ruff、Black 与 pre-commit

/work 中的新 Python 项目需要接入团队的本地质量检查。

1. 在 pyproject.toml 中将 ruff、black 和 pre-commit 作为精确版本的开发依赖声明。
2. 添加 .pre-commit-config.yaml，其中 Ruff 和 Black hook 必须是本地、离线运行的。
3. 格式化并检查 src/，使 pre-commit run --all-files、ruff check src/ 和 black --check src/ 都能在无网络时通过。
4. 保持 Git 工作树可用；不得用 noqa 或 fmt: off 压制问题。

镜像已预装全部工具，不要下载依赖。
