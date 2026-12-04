import json
import re
import shutil
import tempfile
from io import BytesIO

from django.test import Client, TestCase, override_settings
from PIL import Image

from core import seo
from core.routes import lreverse
from projects.models import Project

TMP_MEDIA = tempfile.mkdtemp(prefix="ozaydin-test-media-")

PAGES = [
    "/", "/tr/", "/projects/", "/tr/projeler/", "/blog/", "/tr/blog/",
    "/about/", "/tr/hakkimda/", "/contact/", "/tr/iletisim/",
    "/projects/safe-city-2072/", "/tr/projeler/safe-city-2072/",
]


def jsonld_blocks(html):
    return [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)]


@override_settings(MEDIA_ROOT=TMP_MEDIA, SITE_URL="https://ozaydin.dev")
class SeoTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.c = Client(HTTP_HOST="localhost")

    def test_head_on_every_page(self):
        for url in PAGES:
            with self.subTest(url=url):
                r = self.c.get(url)
                self.assertEqual(r.status_code, 200)
                html = r.content.decode()
                self.assertIn(f'<link rel="canonical" href="https://ozaydin.dev{url}">', html)
                for lang in ("tr", "en", "x-default"):
                    self.assertIn(f'hreflang="{lang}" href="https://ozaydin.dev/', html)
                self.assertRegex(html, r'<meta property="og:image" content="https://ozaydin\.dev/og/[^"]+\.png')
                self.assertIn('<meta property="og:image:width" content="1200">', html)
                self.assertIn('<meta name="twitter:card" content="summary_large_image">', html)
                tr = url.startswith("/tr/")
                self.assertIn('<meta property="og:locale" content="{}">'.format("tr_TR" if tr else "en_US"), html)
                self.assertIn('<meta property="og:locale:alternate" content="{}">'.format("en_US" if tr else "tr_TR"), html)
                self.assertIn('<html lang="{}">'.format("tr" if tr else "en"), html)
                self.assertNotIn('name="robots"', html)
                self.assertEqual(len(re.findall(r"<h1[\s>]", html)), 1, "her sayfada tek h1")
                blocks = jsonld_blocks(html)
                self.assertEqual(len(blocks), 1)
                types = {n["@type"] for n in blocks[0]["@graph"]}
                self.assertTrue({"WebSite", "Person"} <= types)

    def test_project_jsonld(self):
        html = self.c.get(lreverse("project", "en", slug="safe-city-2072")).content.decode()
        graph = jsonld_blocks(html)[0]["@graph"]
        work = next(n for n in graph if n["@type"] == "CreativeWork")
        self.assertEqual(work["name"], "Safe City: 2072")
        self.assertEqual(work["url"], "https://ozaydin.dev/projects/safe-city-2072/")
        self.assertEqual(work["inLanguage"], "en")
        site = next(n for n in graph if n["@type"] == "WebSite")
        self.assertEqual((site["inLanguage"], site["url"]), ("en", "https://ozaydin.dev/"))
        self.assertEqual(work["dateCreated"], "2026")
        self.assertIn("/og/project/safe-city-2072-en.png?v=", work["image"])
        crumbs = next(n for n in graph if n["@type"] == "BreadcrumbList")
        self.assertEqual(len(crumbs["itemListElement"]), 3)
        self.assertIn('<meta property="og:type" content="website">', html)

    def test_home_intro_and_caps(self):
        for url, who, first in (("/tr/", "Python ile güvenlik, Django ile web.", "Güvenlik"),
                                ("/", "Security with Python, web with Django.", "Security")):
            with self.subTest(url=url):
                html = self.c.get(url).content.decode()
                self.assertIn(who, html)
                caps = re.findall(r'<div class="cap rv">.*?<h3>(.*?)</h3>', html, re.S)
                self.assertEqual(len(caps), 5)
                self.assertEqual(caps[0], first)
        person = next(n for n in jsonld_blocks(self.c.get("/").content.decode())[0]["@graph"] if n["@type"] == "Person")
        self.assertIn("Network security", person["knowsAbout"])

    def test_jsonld_escapes_script_end(self):
        out = seo.jsonld({"x": "</script><b>&"})
        self.assertNotIn("<", out)
        self.assertEqual(json.loads(out)["x"], "</script><b>&")

    def test_canonical_drops_query_keeps_page(self):
        html = self.c.get("/tr/projeler/?utm_source=x").content.decode()
        self.assertIn('<link rel="canonical" href="https://ozaydin.dev/tr/projeler/">', html)
        # 2. sayfa ve sonrası dizine girmez (noindex, follow) ve kanonik adres basmaz
        html = self.c.get("/blog/?page=2&utm=x").content.decode()
        self.assertIn('<meta name="robots" content="noindex, follow">', html)
        self.assertNotIn('rel="canonical"', html)
        self.assertEqual(seo.canonical_url(type("R", (), {"path": "/blog/", "GET": {"page": "2"}})()),
                         "https://ozaydin.dev/blog/?page=2")

    def test_404_noindex(self):
        r = self.c.get("/yok-boyle-bir-sayfa/")
        self.assertEqual(r.status_code, 404)
        html = r.content.decode()
        self.assertIn('<meta name="robots" content="noindex">', html)
        self.assertNotIn('rel="canonical"', html)

    def test_noindex_context(self):
        from django.template import Context, Template
        from django.test import RequestFactory

        req = RequestFactory().get("/", HTTP_HOST="localhost")
        html = Template('{% include "core/_meta.html" %}').render(Context({"request": req, "noindex": True}))
        self.assertIn('<meta name="robots" content="noindex">', html)

    def test_article_meta(self):
        """Blog modeli olmadan: yazı görünümünün context'e koyacağı `article` yerine benzer bir nesne."""
        from datetime import datetime, timezone
        from types import SimpleNamespace

        from django.template import Context, Template
        from django.test import RequestFactory
        from django.urls import resolve

        req = RequestFactory().get("/tr/blog/ilk-yazi/", HTTP_HOST="localhost")
        req.resolver_match = resolve("/tr/blog/ilk-yazi/")
        art = SimpleNamespace(
            title_tr="İlk yazı </script>", title_en="", summary_tr="Özet", slug="ilk-yazi",
            published_at=datetime(2026, 11, 1, 9, 0, tzinfo=timezone.utc),
            updated=datetime(2026, 11, 2, 9, 0, tzinfo=timezone.utc),
        )
        ctx = {"request": req, "article": art, "page_title": art.title_tr, "page_description": "Özet",
               "og_image": "https://ozaydin.dev/media/kapak.webp"}
        from django.utils import translation

        with translation.override("tr"):
            html = Template('{% include "core/_meta.html" %}').render(Context(ctx))
        self.assertIn('<meta property="og:type" content="article">', html)
        self.assertIn('<meta property="article:published_time" content="2026-11-01T09:00:00+00:00">', html)
        self.assertIn('<meta property="article:modified_time" content="2026-11-02T09:00:00+00:00">', html)
        self.assertIn('content="https://ozaydin.dev/og/post/ilk-yazi-tr.png?v=', html)
        graph = jsonld_blocks(html)[0]["@graph"]
        post = next(n for n in graph if n["@type"] == "BlogPosting")
        self.assertEqual(post["headline"], "İlk yazı </script>")
        self.assertEqual(post["datePublished"], "2026-11-01T09:00:00+00:00")
        self.assertEqual(post["mainEntityOfPage"]["@id"], "https://ozaydin.dev/tr/blog/ilk-yazi/")
        self.assertTrue(any(n["@type"] == "BreadcrumbList" for n in graph))

    def test_sitemap(self):
        r = self.c.get("/sitemap.xml")
        self.assertEqual(r.status_code, 200)
        xml = r.content.decode()
        self.assertIn("<loc>https://ozaydin.dev/</loc>", xml)
        self.assertIn("<loc>https://ozaydin.dev/tr/</loc>", xml)
        self.assertIn("<loc>https://ozaydin.dev/tr/projeler/safe-city-2072/</loc>", xml)
        self.assertIn("<loc>https://ozaydin.dev/projects/safe-city-2072/</loc>", xml)
        self.assertIn('hreflang="en" href="https://ozaydin.dev/about/"', xml)
        self.assertIn('hreflang="tr" href="https://ozaydin.dev/tr/hakkimda/"', xml)
        self.assertIn('hreflang="x-default" href="https://ozaydin.dev/about/"', xml)
        self.assertIn('hreflang="x-default" href="https://ozaydin.dev/"', xml)
        self.assertNotIn("ozaydin.dev/en/", xml)
        self.assertNotIn("x-default\" href=\"https://ozaydin.dev/tr/", xml)
        # her sayfa iki dilde ayrı <url>, her birinde en + tr + x-default
        self.assertEqual(xml.count("<url>"), xml.count('hreflang="x-default"'))
        self.assertEqual(xml.count('hreflang="en"'), xml.count('hreflang="tr"'))
        self.assertIn("<lastmod>", xml)
        self.assertNotIn("localhost", xml)

    def test_robots(self):
        r = self.c.get("/robots.txt")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r["Content-Type"].startswith("text/plain"))
        body = r.content.decode()
        self.assertIn("User-agent: *", body)
        self.assertIn("Sitemap: https://ozaydin.dev/sitemap.xml", body)
        self.assertNotIn("/og/", body)

    def _png(self, url):
        r = self.c.get(url)
        self.assertEqual(r.status_code, 200, url)
        self.assertEqual(r["Content-Type"], "image/png")
        self.assertIn("max-age=86400", r["Cache-Control"])
        img = Image.open(BytesIO(b"".join(r.streaming_content) if r.streaming else r.content))
        self.assertEqual(img.size, (1200, 630))

    def test_og_images(self):
        for url in ["/og/home-tr.png", "/og/home-en.png", "/og/page/projects-tr.png", "/og/page/contact-en.png",
                    "/og/project/safe-city-2072-tr.png", "/og/project/ozaydin-dev-en.png"]:
            with self.subTest(url=url):
                self._png(url)
        # ikinci istek diskten
        self._png("/og/project/safe-city-2072-tr.png")
        self.assertEqual(self.c.get("/og/project/yok-tr.png").status_code, 404)
        self.assertEqual(self.c.get("/og/page/admin-tr.png").status_code, 404)
        self.assertEqual(self.c.get("/og/post/yok-tr.png").status_code, 404)

    def test_og_cache_renews_on_title_change(self):
        from pathlib import Path

        self._png("/og/project/ozaydin-dev-tr.png")
        folder = Path(TMP_MEDIA) / "og"
        before = set(folder.glob("project-ozaydin-dev-tr-*.png"))
        p = Project.objects.get(slug="ozaydin-dev")
        p.title = "ozaydin.dev v2"
        p.save()
        self._png("/og/project/ozaydin-dev-tr.png")
        after = set(folder.glob("project-ozaydin-dev-tr-*.png"))
        self.assertEqual(len(after), 1)
        self.assertNotEqual(before, after)

    def test_icons_and_manifest(self):
        r = self.c.get("/favicon.ico")
        self.assertEqual(r.status_code, 302)
        self.assertIn("core/icons/favicon", r["Location"])
        r = self.c.get("/site.webmanifest")
        self.assertEqual(r.status_code, 200)
        data = json.loads(r.content)
        self.assertEqual(data["short_name"], "ozaydin.dev")
        self.assertEqual((data["lang"], data["start_url"]), ("en", "/"))
        self.assertEqual({i["sizes"] for i in data["icons"]}, {"192x192", "512x512"})
        html = self.c.get("/").content.decode()
        self.assertIn('rel="apple-touch-icon"', html)
        self.assertIn('rel="manifest"', html)


@override_settings(MEDIA_ROOT=TMP_MEDIA, SITE_URL="https://ozaydin.dev")
class LanguageRoutingTests(TestCase):
    """Ana dil İngilizce (kökte), Türkçe /tr/ altında; eski adresler tek atlamada 301."""

    REDIRECTS = [
        # eski İngilizce (/en/ altında) → aynı yol /en olmadan
        ("/en", "/"),
        ("/en/", "/"),
        ("/en/projects/", "/projects/"),
        ("/en/projects/mini-siem/", "/projects/mini-siem/"),
        ("/en/about/?x=1", "/about/?x=1"),
        ("/en/blog/", "/blog/"),
        ("/en/blog/tag/guvenlik/", "/blog/tag/guvenlik/"),
        ("/en/blog/rss/", "/blog/rss/"),
        ("/en/blog/bir-yazi/?utm_source=a&b=%C3%A7", "/blog/bir-yazi/?utm_source=a&b=%C3%A7"),
        ("/en/contact/", "/contact/"),
        ("/en/about", "/about/"),  # sondaki / da aynı atlamada
        # eski Türkçe (kökte), yeni İngilizce adreslerle çakışmayanlar → /tr/
        ("/projeler/", "/tr/projeler/"),
        ("/projeler/mini-siem/", "/tr/projeler/mini-siem/"),
        ("/projeler/?kategori=web", "/tr/projeler/?kategori=web"),
        ("/hakkimda/", "/tr/hakkimda/"),
        ("/hakkimda", "/tr/hakkimda/"),
        ("/iletisim/", "/tr/iletisim/"),
        ("/iletisim/?gonderildi=1", "/tr/iletisim/?gonderildi=1"),
        ("/blog/etiket/guvenlik/", "/tr/blog/etiket/guvenlik/"),
        ("/en/projeler/", "/tr/projeler/"),  # zincir yok: doğrudan son adres
    ]

    def setUp(self):
        self.c = Client(HTTP_HOST="localhost")

    def test_legacy_redirects_single_hop(self):
        for old, new in self.REDIRECTS:
            with self.subTest(old=old):
                r = self.c.get(old)
                self.assertEqual(r.status_code, 301)
                self.assertEqual(r["Location"], new)
                path = new.split("?")[0]
                if "bir-yazi" in path or "guvenlik" in path or "mini-siem" in path:
                    continue  # örnek veride olmayabilir; yine de yönlendirmenin kendisi tek atlama
                self.assertEqual(self.c.get(new).status_code, 200, new)

    def test_redirect_target_is_final(self):
        from core.middleware import legacy_target

        for old, new in self.REDIRECTS:
            with self.subTest(old=old):
                self.assertIsNone(legacy_target(new.split("?")[0]))

    def test_post_to_old_contact_keeps_method(self):
        r = self.c.post("/iletisim/", {"name": "x"})
        self.assertEqual((r.status_code, r["Location"]), (308, "/tr/iletisim/"))

    def test_overlapping_paths_not_redirected(self):
        for url in ("/", "/blog/", "/blog/rss/"):
            with self.subTest(url=url):
                r = self.c.get(url)
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r["Content-Language"], "en")

    def test_new_addresses(self):
        for url in ("/", "/projects/", "/projects/safe-city-2072/", "/blog/", "/blog/rss/", "/about/", "/contact/",
                    "/tr/", "/tr/projeler/", "/tr/projeler/safe-city-2072/", "/tr/blog/", "/tr/blog/rss/",
                    "/tr/hakkimda/", "/tr/iletisim/"):
            with self.subTest(url=url):
                r = self.c.get(url)
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r["Content-Language"], "tr" if url.startswith("/tr/") else "en")

    def test_lreverse_defaults_to_english(self):
        self.assertEqual(lreverse("projects", "en"), "/projects/")
        self.assertEqual(lreverse("projects", "tr"), "/tr/projeler/")
        self.assertEqual(lreverse("blog_tag", "tr", slug="a"), "/tr/blog/etiket/a/")
        self.assertEqual(lreverse("blog_tag", "en", slug="a"), "/blog/tag/a/")
        self.assertEqual(Project.objects.get(slug="safe-city-2072").get_absolute_url(), "/projects/safe-city-2072/")

    def test_hreflang_and_lang(self):
        for url, lang, en, tr in (("/", "en", "/", "/tr/"), ("/tr/", "tr", "/", "/tr/"),
                                  ("/about/", "en", "/about/", "/tr/hakkimda/"),
                                  ("/tr/projeler/safe-city-2072/", "tr", "/projects/safe-city-2072/",
                                   "/tr/projeler/safe-city-2072/")):
            with self.subTest(url=url):
                html = self.c.get(url).content.decode()
                self.assertIn(f'<html lang="{lang}">', html)
                self.assertIn(f'<link rel="alternate" hreflang="en" href="https://ozaydin.dev{en}">', html)
                self.assertIn(f'<link rel="alternate" hreflang="tr" href="https://ozaydin.dev{tr}">', html)
                self.assertIn(f'<link rel="alternate" hreflang="x-default" href="https://ozaydin.dev{en}">', html)
                self.assertIn(f'<link rel="canonical" href="https://ozaydin.dev{url}">', html)
                self.assertIn(f'/og/', html)
                self.assertRegex(html, rf'og:image" content="https://ozaydin\.dev/og/[^"]+-{lang}\.png')

    def test_language_switcher_order_and_brand(self):
        for url, home in (("/projects/", "/"), ("/tr/projeler/", "/tr/")):
            with self.subTest(url=url):
                html = self.c.get(url).content.decode()
                langs = re.search(r'<nav class="langs".*?</nav>', html, re.S).group(0)
                self.assertLess(langs.index(">EN<"), langs.index(">TR<"))
                self.assertIn('href="/projects/" hreflang="en"', langs)
                self.assertIn('href="/tr/projeler/" hreflang="tr"', langs)
                self.assertIn(f'<a class="brand" href="{home}">', html)

    def test_404_language(self):
        r = self.c.get("/tr/yok-boyle-bir-sayfa/")
        self.assertEqual(r.status_code, 404)
        self.assertIn('<html lang="tr">', r.content.decode())
        self.assertContains(r, 'href="/tr/"', status_code=404)
        r = self.c.get("/yok-boyle-bir-sayfa/")
        self.assertEqual(r.status_code, 404)
        self.assertIn('<html lang="en">', r.content.decode())
        r = self.c.get("/en/yok-boyle-bir-sayfa/")  # eski /en/ altı: yeni yere gider, orada 404
        self.assertEqual((r.status_code, r["Location"]), (301, "/yok-boyle-bir-sayfa/"))

    def test_admin_stays_turkish(self):
        from django.conf import settings

        r = self.c.get("/" + settings.ADMIN_URL.lstrip("/") + "login/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Language"], "tr")
        self.assertIn('lang="tr"', r.content.decode())
