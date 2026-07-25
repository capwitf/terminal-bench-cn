# 修复 UTF-8 BOM 导致的导入失败

src/lib/handlers.py 被 Windows 编辑器保存过，现在文件开头含有 UTF-8 字节顺序标记。请修复文件，使得在 PYTHONPATH 包含 src/ 时能够导入 lib.handlers.handle。

必须保持公开行为、函数签名和 docstring 不变。需要真正删除 BOM；不得删除模块、修改 PYTHONPATH，也不能通过添加编码声明绕过。验证将在离线环境执行。
