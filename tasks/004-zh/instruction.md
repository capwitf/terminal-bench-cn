# 添加 Django 软删除与迁移

/work 中的 Django 项目目前会硬删除 Article 和 Comment 记录。请在 core/models.py 实现可复用的抽象 SoftDeleteMixin，并让两个模型都使用它。

它必须提供带索引的 is_deleted 和可空的 deleted_at 字段；默认 objects manager 隐藏软删记录；all_objects 不过滤；delete(soft=True)、restore()，以及 delete(soft=False) 的真实硬删除。为两个 app 创建正确迁移。验证器会直接检查数据库行为：默认可见性、未过滤可见性、恢复和硬删除。请使用已安装的 Django 离线完成。
