"""İçerik migration'ları: Mini SIEM sonuçları ve görselleri (0006), video hattı projesi (0007).

Test veritabanı kurulurken migration'lar görselleri media/'ya yazar. Test modülleri veritabanından
önce yüklendiği için MEDIA_ROOT burada, modül yüklenirken geçici bir klasöre alınır: depoya dosya sızmaz.
"""
import atexit
import importlib
import shutil
import tempfile

from django.apps import apps as global_apps
from django.conf import settings
from django.test import TestCase, override_settings

from core.routes import lreverse

from .models import Project, ProjectImage

if not getattr(settings, "_ICERIK_MEDIA", None):
    _media = tempfile.mkdtemp(prefix="icerik-media-")
    override_settings(MEDIA_ROOT=_media, _ICERIK_MEDIA=_media).enable()
    atexit.register(shutil.rmtree, _media, True)

m0006 = importlib.import_module("projects.migrations.0006_mini_siem_sonuclar")
m0007 = importlib.import_module("projects.migrations.0007_video_hatti")


class MiniSiemContentTests(TestCase):
    def setUp(self):
        self.p = Project.objects.get(slug="mini-siem")

    def test_media_is_temporary(self):
        self.assertTrue(str(settings.MEDIA_ROOT).startswith(tempfile.gettempdir()))

    def test_result_has_real_numbers(self):
        self.assertIn("8.398", self.p.result_tr)
        self.assertIn("793", self.p.result_tr)
        self.assertIn("8,398", self.p.result_en)
        self.assertNotIn("—", self.p.result_tr + self.p.result_en)

    def test_cover_and_gallery(self):
        self.assertTrue(self.p.cover.name.startswith("projects/covers/mini-siem-dashboard"))
        self.assertTrue(self.p.cover.name.endswith(".webp"))
        self.assertTrue(self.p.cover.storage.exists(self.p.cover.name))
        images = list(self.p.images.all())
        self.assertEqual(len(images), 4)
        for im in images:
            self.assertTrue(im.image.name.endswith(".webp"))
            self.assertTrue(im.thumb.name.startswith("projects/gallery/thumbs/"))
            self.assertTrue(im.image.storage.exists(im.image.name))
            self.assertTrue(im.thumb.storage.exists(im.thumb.name))
            self.assertGreater(im.width, 0)
            self.assertGreater(im.height, 0)
            self.assertLessEqual(max(im.width, im.height), 2000)
            self.assertTrue(im.caption_tr and im.caption_en)
        self.assertIn("demo", images[-1].caption_tr)
        self.assertIn("2026", images[0].caption_tr)

    def test_card_thumb_ready(self):
        self.assertEqual(self.p.card_thumb_src, self.p.cover.name)
        self.assertEqual(self.p.card_w, 640)
        self.assertTrue(self.p.card_thumb.storage.exists(self.p.card_thumb.name))

    def test_rerun_makes_no_copies_and_reverse_cleans_up(self):
        cover = self.p.cover.name
        m0006.forward(global_apps, None)
        self.assertEqual(ProjectImage.objects.filter(project=self.p).count(), 4)
        self.assertEqual(Project.objects.get(pk=self.p.pk).cover.name, cover)

        files = [self.p.cover.name, self.p.card_thumb.name] + [
            n for im in self.p.images.all() for n in (im.image.name, im.thumb.name)
        ]
        m0006.backward(global_apps, None)
        p = Project.objects.get(pk=self.p.pk)
        self.assertFalse(p.cover)
        self.assertFalse(p.card_thumb)
        self.assertEqual(p.images.count(), 0)
        self.assertEqual(p.result_tr, m0006.OLD_RESULT_TR)
        storage = self.p.cover.storage
        self.assertEqual([f for f in files if storage.exists(f)], [])

        m0006.forward(global_apps, None)
        p = Project.objects.get(pk=self.p.pk)
        self.assertEqual(p.images.count(), 4)
        self.assertTrue(p.cover)

    def test_existing_cover_is_kept(self):
        from django.core.files.base import ContentFile
        from io import BytesIO
        from PIL import Image

        m0006.backward(global_apps, None)
        buf = BytesIO()
        Image.new("RGB", (64, 48), "gray").save(buf, "PNG")
        p = Project.objects.get(pk=self.p.pk)
        p.cover.save("kendi.png", ContentFile(buf.getvalue()), save=True)
        own = p.cover.name
        m0006.forward(global_apps, None)
        p = Project.objects.get(pk=self.p.pk)
        self.assertEqual(p.cover.name, own)
        self.assertEqual(p.images.count(), 4)
        m0006.backward(global_apps, None)
        p = Project.objects.get(pk=self.p.pk)
        self.assertEqual(p.cover.name, own)  # geri alma yalnızca kendi eklediğini siler

    def test_detail_page_shows_cover_and_gallery(self):
        for lang in ("tr", "en"):
            r = self.client.get(lreverse("project", lang, slug="mini-siem"), HTTP_HOST="localhost")
            self.assertEqual(r.status_code, 200)
            self.assertContains(r, 'class="panel glass rv cover"')
            self.assertContains(r, self.p.cover.url)
            self.assertContains(r, 'class="shot rv"', count=4)
            self.assertContains(r, "8.398" if lang == "tr" else "8,398")

    def test_index_row_has_card(self):
        for lang in ("tr", "en"):
            r = self.client.get(lreverse("projects", lang), HTTP_HOST="localhost")
            html = r.content.decode()
            href = html.index('href="%s"' % lreverse("project", lang, slug="mini-siem"))
            tag = html[html.rindex("<a", 0, href): html.index(">", href)]
            self.assertIn('class="item', tag)
            self.assertIn("data-peek=", tag)


class VideoPipelineContentTests(TestCase):
    def test_project_fields(self):
        p = Project.objects.get(slug="ozaydin-reels")
        self.assertEqual(p.number, 10)
        self.assertEqual(p.title, "Video Pipeline")
        self.assertEqual(p.repo_url, "")
        self.assertEqual(p.live_url, "https://www.youtube.com/@ozaydindev")
        self.assertFalse(p.featured)
        self.assertEqual(sorted(p.categories.values_list("slug", flat=True)), ["backend", "otomasyon"])
        self.assertEqual(len(p.did_tr.splitlines()), 3)
        self.assertEqual(len(p.did_en.splitlines()), 3)
        self.assertIn(len(p.flow_tr.splitlines()), (4, 5))
        self.assertEqual(len(p.flow_tr.splitlines()), len(p.flow_en.splitlines()))
        self.assertIn("yapay zekâ", p.result_tr)
        text = " ".join(getattr(p, f) for f in ("summary_tr", "problem_tr", "did_tr", "result_tr", "flow_tr"))
        self.assertNotIn("—", text)

    def test_detail_page_both_languages(self):
        for lang in ("tr", "en"):
            r = self.client.get(lreverse("project", lang, slug="ozaydin-reels"), HTTP_HOST="localhost")
            self.assertEqual(r.status_code, 200)
            self.assertContains(r, "Video Pipeline")
            self.assertNotContains(r, "GitHub ↗")
            self.assertContains(r, "youtube.com/@ozaydindev")

    def test_rerun_and_reverse(self):
        m0007.seed(global_apps, None)
        self.assertEqual(Project.objects.filter(slug="ozaydin-reels").count(), 1)
        m0007.unseed(global_apps, None)
        self.assertFalse(Project.objects.filter(slug="ozaydin-reels").exists())
        from .models import Category
        self.assertFalse(Category.objects.filter(slug="otomasyon").exists())
        self.assertTrue(Category.objects.filter(slug="backend").exists())
