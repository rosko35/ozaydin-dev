"""İçerik migration'ı: mini-siem ile iki hafta yazısı (0004)."""
import datetime
import importlib

from django.apps import apps as global_apps
from django.test import TestCase

from core.routes import lreverse
from projects import tests_icerik  # noqa: F401  (MEDIA_ROOT'u geçici klasöre alır)

from .models import Post

m0004 = importlib.import_module("blog.migrations.0004_mini_siem_iki_hafta")


class MiniSiemPostTests(TestCase):
    def test_post_fields(self):
        p = Post.objects.get(slug="mini-siem-iki-hafta")
        self.assertEqual(p.status, "published")
        self.assertEqual(p.published_at, datetime.datetime(2026, 12, 3, 18, 0, tzinfo=datetime.timezone.utc))
        self.assertEqual(p.related_project.slug, "mini-siem")
        self.assertEqual(sorted(p.tags.values_list("slug", flat=True)), ["guvenlik", "sunucu"])
        self.assertTrue(p.body_html_tr and p.body_html_en)
        self.assertNotIn("```", p.body_tr)
        self.assertNotIn("—", p.body_tr + p.body_en)
        words = len(p.body_tr.replace("#", " ").split())
        self.assertTrue(150 <= words <= 220, words)

    def test_pages(self):
        for lang in ("tr", "en"):
            r = self.client.get(lreverse("post", lang, slug="mini-siem-iki-hafta"), HTTP_HOST="localhost")
            self.assertEqual(r.status_code, 200)
            self.assertContains(r, "8.398" if lang == "tr" else "8,398")

    def test_rerun_and_reverse(self):
        m0004.seed(global_apps, None)
        self.assertEqual(Post.objects.filter(slug="mini-siem-iki-hafta").count(), 1)
        m0004.unseed(global_apps, None)
        self.assertFalse(Post.objects.filter(slug="mini-siem-iki-hafta").exists())
        from .models import Tag
        self.assertTrue(Tag.objects.filter(slug="guvenlik").exists())
