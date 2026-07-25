#!/usr/bin/env bash
set -euo pipefail
cd /work
cat > core/models.py <<'EOF'
from django.db import models
from django.utils import timezone


class SoftDeleteManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)


class SoftDeleteMixin(models.Model):
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        abstract = True

    def delete(self, soft=True, *args, **kwargs):
        if soft:
            self.is_deleted = True
            self.deleted_at = timezone.now()
            self.save(update_fields=["is_deleted", "deleted_at"])
            return None
        return super().delete(*args, **kwargs)

    def restore(self):
        self.is_deleted = False
        self.deleted_at = None
        self.save(update_fields=["is_deleted", "deleted_at"])
EOF
cat > articles/models.py <<'EOF'
from django.db import models

from core.models import SoftDeleteMixin


class Article(SoftDeleteMixin):
    title = models.CharField(max_length=200)
    body = models.TextField()
EOF
cat > comments/models.py <<'EOF'
from django.db import models

from core.models import SoftDeleteMixin


class Comment(SoftDeleteMixin):
    article_id = models.IntegerField()
    body = models.TextField()
EOF
python manage.py makemigrations articles comments
