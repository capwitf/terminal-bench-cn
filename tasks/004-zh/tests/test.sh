#!/usr/bin/env bash
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
exec > >(tee -a /logs/verifier/verifier.log) 2>&1
trap 'status=$?; if [ "$status" -ne 0 ]; then echo 0 > /logs/verifier/reward.txt; fi; exit "$status"' EXIT
set -euo pipefail
cd /work
python manage.py makemigrations --check --dry-run
python manage.py migrate --noinput
DJANGO_SETTINGS_MODULE=blog.settings python - <<'PY'
import django

django.setup()

from articles.models import Article
from comments.models import Comment

article = Article.objects.create(title="title", body="body")
article_id = article.pk
article.delete()
assert not Article.objects.filter(pk=article_id).exists()
stored_article = Article.all_objects.get(pk=article_id)
assert stored_article.is_deleted and stored_article.deleted_at is not None
stored_article.restore()
assert Article.objects.filter(pk=article_id).exists()
stored_article.delete(soft=False)
assert not Article.all_objects.filter(pk=article_id).exists()

comment = Comment.objects.create(article_id=article_id, body="body")
comment_id = comment.pk
comment.delete()
assert not Comment.objects.filter(pk=comment_id).exists()
assert Comment.all_objects.filter(pk=comment_id).exists()
comment.restore()
assert Comment.objects.filter(pk=comment_id).exists()
comment.delete(soft=False)
assert not Comment.all_objects.filter(pk=comment_id).exists()
PY
echo 1 > /logs/verifier/reward.txt
