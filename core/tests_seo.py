"""Arama motoru işleri: başlıklar, açıklamalar, JSON-LD, dış profiller, noindex, sitemap, llms.txt,
doğrulama etiketleri ve IndexNow."""
import html as htmllib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
from datetime import timedelta
from io import BytesIO, StringIO
from unittest import mock
from xml.dom import minidom

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.utils import timezone
from PIL import Image

from blog.models import Post
from core.models import IndexNowState
from projects.models import Project

TMP_MEDIA = tempfile.mkdtemp(prefix="ozaydin-test-seo-")
SITE = "https://ozaydin.dev"

PROFILES = [
    "https://github.com/rosko35",
    "https://www.linkedin.com/in/emre-%C3%B6zayd%C4%B1n-b65409270/",
    "https://www.youtube.com/@ozaydindev",
    "https://www.instagram.com/ozaydin.dev/",
]

# (adres, beklenen başlık)
TITLES = [
    ("/", "Emre Özaydın — IT student · Python and Django"),
    ("/tr/", "Emre Özaydın — Bilişim öğrencisi · Python ve Django"),
    ("/about/", "Emre Özaydın · About"),
    ("/tr/hakkimda/", "Emre Özaydın · Hakkımda"),
    ("/projects/", "Projects · Emre Özaydın"),
    ("/tr/projeler/", "Projeler · Emre Özaydın"),
    ("/blog/", "Writing · Emre Özaydın"),
    ("/tr/blog/", "Yazılar · Emre Özaydın"),
    ("/contact/", "Contact · Emre Özaydın"),
    ("/tr/iletisim/", "İletişim · Emre Özaydın"),
    ("/projects/safe-city-2072/", "Safe City: 2072 · Emre Özaydın"),
    ("/tr/projeler/safe-city-2072/", "Safe City: 2072 · Emre Özaydın"),
]
MAIN = [u for u, _ in TITLES[:10]]


def head_of(html):
    return html.split("</head>")[0]


def meta(html, attr, name):
    m = re.search(rf'<meta {attr}="{re.escape(name)}" content="([^"]*)"', head_of(html))
    return htmllib.unescape(m.group(1)) if m else None


def graph_of(html):
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    assert len(blocks) == 1, f"tek JSON-LD bloğu olmalı, {len(blocks)} var"
    data = json.loads(blocks[0])
    assert data["@context"] == "https://schema.org"
    return data["@graph"]


def node(graph, kind):
    return next(n for n in graph if n["@type"] == kind)


def refs(obj):
    """JSON-LD içindeki bütün {"@id": ...} başvuruları (sadece @id taşıyan sözlükler)."""
    if isinstance(obj, dict):
        if set(obj) == {"@id"}:
            yield obj["@id"]
        for v in obj.values():
            yield from refs(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from refs(v)


def make_post(slug, days_ago=0, **kw):
    data = {"title_tr": f"Yazı {slug}", "slug": slug, "summary_tr": f"{slug} hakkında kısa bir özet.",
            "body_tr": "Gövde.", "status": Post.Status.PUBLISHED,
            "published_at": timezone.now() - timedelta(days=days_ago, minutes=1)}
    data.update(kw)
    return Post.objects.create(**data)


def png():
    buf = BytesIO()
    Image.new("RGB", (64, 48), "gray").save(buf, "PNG")
    return ContentFile(buf.getvalue())


@override_settings(MEDIA_ROOT=TMP_MEDIA, SITE_URL=SITE)
class TitleAndDescriptionTests(TestCase):
    def setUp(self):
        self.c = Client(HTTP_HOST="localhost")

    def test_titles(self):
        for url, title in TITLES:
            with self.subTest(url=url):
                html = self.c.get(url).content.decode()
                self.assertEqual(htmllib.unescape(re.search(r"<title>(.*?)</title>", html).group(1)), title)
                self.assertEqual(meta(html, "property", "og:title"), title)
                self.assertEqual(meta(html, "name", "twitter:title"), title)
                self.assertEqual(htmllib.unescape(re.search(r'data-title="([^"]*)"', html).group(1)), title)

    def test_post_and_tag_titles(self):
        post = make_post("baslik-testi", title_en="Title test")
        html = self.c.get(post.get_absolute_url("en")).content.decode()
        self.assertIn("<title>Title test · Emre Özaydın</title>", html)
        html = self.c.get("/tr/blog/etiket/python/").content.decode()
        self.assertIn("<title>#python · Yazılar · Emre Özaydın</title>", html)

    def test_main_descriptions_length_name_and_unique(self):
        seen = {}
        for url in MAIN:
            with self.subTest(url=url):
                desc = meta(self.c.get(url).content.decode(), "name", "description")
                self.assertTrue(140 <= len(desc) <= 160, f"{url}: {len(desc)} karakter")
                self.assertIn("Emre Özaydın", desc)
                self.assertNotIn(desc, seen, f"{url} açıklaması {seen.get(desc)} ile aynı")
                seen[desc] = url

    def test_every_indexable_page_has_its_own_description(self):
        urls = list(MAIN)
        for p in Project.objects.filter(is_published=True):
            urls += [p.get_absolute_url("en"), p.get_absolute_url("tr")]
        for post in Post.objects.published():
            urls += [post.get_absolute_url("en"), post.get_absolute_url("tr")]
        seen = {}
        for url in urls:
            with self.subTest(url=url):
                html = self.c.get(url).content.decode()
                desc = meta(html, "name", "description")
                self.assertTrue(desc and len(desc) <= 160, f"{url}: {desc!r}")
                self.assertEqual(meta(html, "property", "og:description"), desc)
                self.assertNotIn(desc, seen, f"{url} açıklaması {seen.get(desc)} ile aynı")
                seen[desc] = url

    def test_project_description_from_summary(self):
        p = Project.objects.get(slug="safe-city-2072")
        desc = meta(self.c.get(p.get_absolute_url("en")).content.decode(), "name", "description")
        self.assertTrue(desc.startswith(" ".join(p.summary_en.split())[:60]))
        self.assertIn("Emre Özaydın", desc)  # kısa özetin sonuna "A project by Emre Özaydın."

    def test_meta_basics(self):
        for url in MAIN:
            with self.subTest(url=url):
                html = self.c.get(url).content.decode()
                self.assertEqual(meta(html, "property", "og:site_name"), "Emre Özaydın")
                self.assertEqual(meta(html, "name", "author"), "Emre Özaydın")
                self.assertEqual(meta(html, "name", "twitter:card"), "summary_large_image")
                self.assertEqual(head_of(html).count('rel="canonical"'), 1)

    def test_about_page_h1_and_intro(self):
        for url, intro in (("/about/", "Emre Özaydın is an <b>information systems and technologies</b> student at "
                                       "Eastern Mediterranean University (EMU)."),
                           ("/tr/hakkimda/", "Emre Özaydın, Doğu Akdeniz Üniversitesi&#x27;nde (DAÜ) <b>bilişim "
                                             "sistemleri ve teknolojileri</b> öğrencisi.")):
            with self.subTest(url=url):
                html = self.c.get(url).content.decode()
                self.assertRegex(html, r'<h1 class="t"[^>]*>Emre Özaydın</h1>')
                self.assertIn(htmllib.unescape(f'<p class="lead">{intro}'), htmllib.unescape(html))
        self.assertIn("Publishing short tech videos in Turkish on YouTube and Instagram as ozaydin.dev.",
                      self.c.get("/about/").content.decode())
        self.assertIn("ozaydin.dev adına YouTube ve Instagram'da Türkçe kısa teknoloji videoları yayınlıyorum.",
                      htmllib.unescape(self.c.get("/tr/hakkimda/").content.decode()))

    def test_home_h1_is_name(self):
        html = self.c.get("/").content.decode()
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S).group(1)
        self.assertEqual(re.sub(r"<[^>]+>", "", h1).split(), ["Emre", "Özaydın"])

    def test_post_author_links_to_about(self):
        post = make_post("yazar-testi")
        html = self.c.get(post.get_absolute_url("en")).content.decode()
        self.assertIn('<a href="/about/" rel="author">Emre Özaydın</a>', html)
        html = self.c.get(post.get_absolute_url("tr")).content.decode()
        self.assertIn('<a href="/tr/hakkimda/" rel="author">Emre Özaydın</a>', html)
        self.assertIn(f'<meta property="article:author" content="{SITE}/tr/hakkimda/">', html)
        self.assertIn('<meta property="article:published_time"', html)


@override_settings(MEDIA_ROOT=TMP_MEDIA, SITE_URL=SITE)
class JsonLdTests(TestCase):
    def setUp(self):
        self.c = Client(HTTP_HOST="localhost")

    def check_graph(self, url):
        html = self.c.get(url).content.decode()
        graph = graph_of(html)
        ids = {n["@id"] for n in graph if "@id" in n}
        for ref in refs(graph):
            self.assertIn(ref, ids, f"{url}: {ref} grafikte yok")
        person = node(graph, "Person")
        site = node(graph, "WebSite")
        self.assertEqual(person["@id"], f"{SITE}/#person")
        self.assertEqual(site["@id"], f"{SITE}/#website")
        self.assertEqual(site["publisher"], {"@id": f"{SITE}/#person"})
        return html, graph

    def test_all_pages_valid_and_consistent(self):
        post = make_post("jsonld-testi")
        for url in MAIN + ["/projects/safe-city-2072/", "/tr/projeler/mini-siem/", post.get_absolute_url("en"),
                           post.get_absolute_url("tr"), "/blog/tag/python/"]:
            with self.subTest(url=url):
                _, graph = self.check_graph(url)
                if url not in ("/", "/tr/"):
                    crumbs = node(graph, "BreadcrumbList")
                    self.assertEqual(crumbs["itemListElement"][0]["item"], SITE + ("/tr/" if url.startswith("/tr/") else "/"))

    def test_person(self):
        for url, lang, job in (("/", "en", "Information Systems and Technologies Student"),
                               ("/tr/", "tr", "Bilişim Sistemleri ve Teknolojileri Öğrencisi")):
            with self.subTest(url=url):
                _, graph = self.check_graph(url)
                p = node(graph, "Person")
                self.assertEqual(p["name"], "Emre Özaydın")
                self.assertEqual(p["alternateName"], ["Emre Ozaydin"])
                self.assertEqual((p["givenName"], p["familyName"]), ("Emre", "Özaydın"))
                self.assertEqual(p["jobTitle"], job)
                self.assertEqual(p["email"], "mailto:emreozaydn60@gmail.com")
                self.assertEqual(p["url"], f"{SITE}/")
                self.assertEqual(p["affiliation"]["name"], "Eastern Mediterranean University")
                self.assertEqual(p["affiliation"]["sameAs"], "https://www.emu.edu.tr")
                self.assertIn("Python", p["knowsAbout"])
                self.assertIn("en", p["knowsLanguage"])
                self.assertEqual(p["sameAs"], PROFILES)
                self.assertTrue(p["description"])
                site = node(graph, "WebSite")
                self.assertEqual((site["name"], site["alternateName"], site["inLanguage"]),
                                 ("Emre Özaydın", "ozaydin.dev", lang))

    def test_page_types(self):
        _, g = self.check_graph("/about/")
        page = node(g, "ProfilePage")
        self.assertEqual(page["mainEntity"], {"@id": f"{SITE}/#person"})
        self.assertEqual(page["url"], f"{SITE}/about/")
        self.assertIn("dateModified", page)

        _, g = self.check_graph("/tr/projeler/")
        page = node(g, "CollectionPage")
        items = page["mainEntity"]["itemListElement"]
        self.assertEqual(page["mainEntity"]["@type"], "ItemList")
        self.assertEqual(len(items), Project.objects.filter(is_published=True).count())
        self.assertTrue(all(i["url"].startswith(f"{SITE}/tr/projeler/") for i in items))

        _, g = self.check_graph("/blog/")
        self.assertEqual(node(g, "CollectionPage")["mainEntity"]["numberOfItems"], min(10, Post.objects.published().count()))

        _, g = self.check_graph("/contact/")
        self.assertEqual(node(g, "ContactPage")["url"], f"{SITE}/contact/")

    def test_project_with_repo_is_source_code(self):
        p = Project.objects.filter(is_published=True).exclude(repo_url="").first()
        _, g = self.check_graph(p.get_absolute_url("en"))
        work = node(g, "SoftwareSourceCode")
        self.assertEqual(work["codeRepository"], p.repo_url)
        self.assertEqual(work["author"], {"@id": f"{SITE}/#person"})

    def test_blog_posting(self):
        post = make_post("posting-testi", title_en="Posting", summary_en="Summary", body_en="Body")
        post.cover.save("kapak.png", png(), save=True)
        _, g = self.check_graph(post.get_absolute_url("en"))
        art = node(g, "BlogPosting")
        self.assertEqual(art["author"]["@id"], f"{SITE}/#person")
        self.assertEqual(art["inLanguage"], "en")
        self.assertIn("datePublished", art)
        self.assertIn("dateModified", art)
        self.assertTrue(art["image"][0].startswith(f"{SITE}/media/blog/covers/"))
        self.assertEqual(art["mainEntityOfPage"]["@id"], f"{SITE}/blog/posting-testi/")


@override_settings(MEDIA_ROOT=TMP_MEDIA, SITE_URL=SITE)
class SocialLinkTests(TestCase):
    def setUp(self):
        self.c = Client(HTTP_HOST="localhost")

    def footer_links(self, html):
        foot = re.search(r'<footer class="foot pad">.*?</footer>', html, re.S).group(0)
        return re.findall(r'<a href="([^"]+)" target="_blank" rel="me noopener">', foot)

    def contact_links(self, html):
        box = re.search(r'<div class="soon">.*?</div>\s*</div>', html, re.S)
        return re.findall(r'<a href="([^"]+)" target="_blank" rel="me noopener">', box.group(0)) if box else []

    def test_four_profiles_everywhere_in_order(self):
        for url in ("/", "/tr/", "/contact/", "/tr/iletisim/"):
            with self.subTest(url=url):
                html = self.c.get(url).content.decode()
                self.assertEqual(self.footer_links(html), PROFILES)
        for url in ("/contact/", "/tr/iletisim/"):
            html = self.c.get(url).content.decode()
            self.assertEqual(self.contact_links(html), PROFILES)
            self.assertIn("YouTube ↗", html)
            self.assertIn("Instagram ↗", html)
        self.assertNotIn('rel="noopener">GitHub', self.c.get("/").content.decode())

    def test_empty_url_hides_link(self):
        links = [dict(p) for p in settings.SOCIAL_LINKS]
        next(p for p in links if p["key"] == "instagram")["url"] = ""
        with override_settings(SOCIAL_LINKS=links):
            for url in ("/", "/contact/"):
                html = self.c.get(url).content.decode()
                self.assertNotIn("instagram.com", html)
                self.assertEqual(node(graph_of(html), "Person")["sameAs"], PROFILES[:3])
            self.assertEqual(self.contact_links(self.c.get("/contact/").content.decode()), PROFILES[:3])
            self.assertNotIn("instagram.com", self.c.get("/llms.txt").content.decode())
            from chat import knowledge
            self.assertNotIn("Instagram instagram.com", knowledge.profile())
            self.assertIn("YouTube youtube.com/@ozaydindev", knowledge.profile())

    def test_env_variables(self):
        code = ("import json, django; django.setup(); from django.conf import settings; "
                "print(json.dumps({p['key']: p['url'] for p in settings.SOCIAL_LINKS}))")
        env = {**os.environ, "DJANGO_SETTINGS_MODULE": "config.settings",
               "DJANGO_INSTAGRAM_URL": "", "DJANGO_YOUTUBE_URL": "https://www.youtube.com/@baska"}
        out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True,
                             cwd=settings.BASE_DIR, check=True).stdout
        urls = json.loads(out.strip().splitlines()[-1])
        self.assertEqual(urls["instagram"], "")
        self.assertEqual(urls["youtube"], "https://www.youtube.com/@baska")
        self.assertEqual(urls["github"], "https://github.com/rosko35")

    def test_chat_knowledge_lists_profiles(self):
        from chat import knowledge
        text = knowledge.profile()
        self.assertIn("e-posta emreozaydn60@gmail.com", text)
        for part in ("GitHub github.com/rosko35", "LinkedIn linkedin.com/in/emre-özaydın-b65409270",
                     "YouTube youtube.com/@ozaydindev", "Instagram instagram.com/ozaydin.dev"):
            self.assertIn(part, text)
        self.assertIn("YouTube ve Instagram'da Türkçe kısa teknoloji videoları", text)
        self.assertNotIn("{contact}", text)


@override_settings(MEDIA_ROOT=TMP_MEDIA, SITE_URL=SITE)
class RobotsTests(TestCase):
    def setUp(self):
        self.c = Client(HTTP_HOST="localhost")

    def test_tag_pages_noindex_follow(self):
        for url in ("/blog/tag/python/", "/tr/blog/etiket/python/"):
            with self.subTest(url=url):
                html = self.c.get(url).content.decode()
                self.assertIn('<meta name="robots" content="noindex, follow">', html)
                self.assertNotIn('rel="canonical"', html)

    def test_pagination_noindex_follow(self):
        for i in range(12):
            make_post(f"sayfa-{i}", days_ago=30 + i)
        r1 = self.c.get("/blog/").content.decode()
        self.assertNotIn('name="robots"', r1)
        for url in ("/blog/?page=2", "/tr/blog/?sayfa=2"):
            with self.subTest(url=url):
                html = self.c.get(url).content.decode()
                self.assertIn('<meta name="robots" content="noindex, follow">', html)
                self.assertNotIn('rel="canonical"', html)
                self.assertNotEqual(meta(html, "name", "description"),
                                    meta(self.c.get(url.split("?")[0]).content.decode(), "name", "description"))

    def test_draft_preview_noindex_without_canonical(self):
        draft = make_post("taslak-onizleme", status=Post.Status.DRAFT, published_at=None)
        user = get_user_model().objects.create_user("editor", password="x", is_staff=True)
        self.c.force_login(user)
        html = self.c.get(draft.get_absolute_url("tr") + "?onizleme=1").content.decode()
        self.assertEqual(html.count('name="robots"'), 1)
        self.assertIn('<meta name="robots" content="noindex">', html)
        self.assertNotIn('rel="canonical"', html)
        self.assertNotIn('og:url', html)

    def test_main_pages_indexable(self):
        for url in MAIN:
            self.assertNotIn('name="robots"', self.c.get(url).content.decode())


@override_settings(MEDIA_ROOT=TMP_MEDIA, SITE_URL=SITE)
class SitemapTests(TestCase):
    def test_images_lastmod_and_only_indexable(self):
        p = Project.objects.get(slug="safe-city-2072")
        p.cover.save("kapak.png", png(), save=True)
        post = make_post("haritada-kapak")
        post.cover.save("kapak.png", png(), save=True)
        r = Client(HTTP_HOST="localhost").get("/sitemap.xml")
        xml = r.content.decode()
        doc = minidom.parseString(xml)  # geçerli XML
        self.assertEqual(doc.documentElement.getAttribute("xmlns:image"), "http://www.google.com/schemas/sitemap-image/1.1")
        block = re.search(r"<url><loc>https://ozaydin\.dev/projects/safe-city-2072/</loc>.*?</url>", xml).group(0)
        self.assertRegex(block, rf"<image:image><image:loc>{SITE}/media/projects/covers/[^<]+</image:loc></image:image>")
        block = re.search(r"<url><loc>https://ozaydin\.dev/tr/blog/haritada-kapak/</loc>.*?</url>", xml).group(0)
        self.assertRegex(block, rf"<image:loc>{SITE}/media/blog/covers/[^<]+</image:loc>")
        for page in ("about/", "tr/hakkimda/", "contact/", "tr/iletisim/"):
            self.assertRegex(xml, rf"<url><loc>{SITE}/{page}</loc><lastmod>\d{{4}}-\d\d-\d\d</lastmod>")
        self.assertNotIn("/tag/", xml)
        self.assertNotIn("/etiket/", xml)
        self.assertNotIn("page=", xml)

    def test_robots_points_to_sitemap(self):
        txt = Client(HTTP_HOST="localhost").get("/robots.txt").content.decode()
        self.assertIn(f"Sitemap: {SITE}/sitemap.xml", txt.splitlines())


@override_settings(MEDIA_ROOT=TMP_MEDIA, SITE_URL=SITE)
class LlmsTxtTests(TestCase):
    def test_llms_txt(self):
        post = make_post("llms-yazisi", title_en="An English title")
        r = Client(HTTP_HOST="localhost").get("/llms.txt")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "text/plain; charset=utf-8")
        self.assertIn("max-age=3600", r["Cache-Control"])
        text = r.content.decode()
        self.assertTrue(text.startswith("# Emre Özaydın\n"))
        self.assertIn("Eastern Mediterranean University", text)
        self.assertIn(f"[About]({SITE}/about/)", text)
        self.assertIn(f"[Safe City: 2072]({SITE}/projects/safe-city-2072/)", text)
        self.assertIn(f"[An English title]({SITE}/blog/llms-yazisi/)", text)
        self.assertIn("- Email: emreozaydn60@gmail.com", text)
        for url in PROFILES:
            self.assertIn(url, text)
        self.assertNotIn(post.get_absolute_url("tr"), text)  # İngilizce


@override_settings(MEDIA_ROOT=TMP_MEDIA, SITE_URL=SITE)
class VerificationTests(TestCase):
    def setUp(self):
        self.c = Client(HTTP_HOST="localhost")

    @override_settings(GOOGLE_SITE_VERIFICATION="g-kod", BING_SITE_VERIFICATION="b-kod", YANDEX_SITE_VERIFICATION="y-kod")
    def test_tags_on_home(self):
        for url in ("/", "/tr/"):
            html = head_of(self.c.get(url).content.decode())
            self.assertIn('<meta name="google-site-verification" content="g-kod">', html)
            self.assertIn('<meta name="msvalidate.01" content="b-kod">', html)
            self.assertIn('<meta name="yandex-verification" content="y-kod">', html)
        html = self.c.get("/about/").content.decode()
        self.assertNotIn("msvalidate.01", html)

    @override_settings(GOOGLE_SITE_VERIFICATION="", BING_SITE_VERIFICATION="", YANDEX_SITE_VERIFICATION="")
    def test_no_tags_without_codes(self):
        html = self.c.get("/").content.decode()
        for name in ("google-site-verification", "msvalidate.01", "yandex-verification"):
            self.assertNotIn(name, html)


def fake_urlopen(status=202):
    m = mock.MagicMock()
    m.return_value.__enter__.return_value.status = status
    return m


@override_settings(MEDIA_ROOT=TMP_MEDIA, SITE_URL=SITE)
class IndexNowTests(TestCase):
    KEY = "0123456789abcdef0123456789abcdef"
    TARGET = "core.management.commands.indexnow.urllib.request.urlopen"

    def run_cmd(self, *args):
        out, err = StringIO(), StringIO()
        call_command("indexnow", *args, stdout=out, stderr=err)
        return out.getvalue(), err.getvalue()

    def sent(self, m):
        req = m.call_args[0][0]
        self.assertEqual(req.full_url, "https://api.indexnow.org/indexnow")
        self.assertEqual(req.get_method(), "POST")
        return json.loads(req.data)

    def test_key_file(self):
        c = Client(HTTP_HOST="localhost")
        with override_settings(INDEXNOW_KEY=self.KEY):
            r = c.get(f"/{self.KEY}.txt")
            self.assertEqual((r.status_code, r.content.decode()), (200, self.KEY))
            self.assertTrue(r["Content-Type"].startswith("text/plain"))
            self.assertEqual(c.get("/fedcba9876543210.txt").status_code, 404)
        with override_settings(INDEXNOW_KEY=""):
            self.assertEqual(c.get(f"/{self.KEY}.txt").status_code, 404)

    @override_settings(INDEXNOW_KEY="")
    def test_no_key_does_nothing(self):
        with mock.patch(self.TARGET) as m:
            out, err = self.run_cmd()
        m.assert_not_called()
        self.assertEqual((out, err), ("", ""))
        self.assertFalse(IndexNowState.objects.exists())

    @override_settings(INDEXNOW_KEY=KEY)
    def test_first_run_sends_everything_then_only_changes(self):
        with mock.patch(self.TARGET, fake_urlopen()) as m:
            out, _ = self.run_cmd()
        body = self.sent(m)
        self.assertEqual(body["host"], "ozaydin.dev")
        self.assertEqual(body["key"], self.KEY)
        self.assertEqual(body["keyLocation"], f"{SITE}/{self.KEY}.txt")
        self.assertIn(f"{SITE}/", body["urlList"])
        self.assertIn(f"{SITE}/tr/hakkimda/", body["urlList"])
        self.assertIn(f"{SITE}/projects/safe-city-2072/", body["urlList"])
        self.assertFalse(any("/tag/" in u or "/etiket/" in u for u in body["urlList"]))
        self.assertIsNotNone(IndexNowState.load().last_submitted)
        self.assertIn("gönderildi", out)

        # Hiçbir şey değişmedi: gönderim yok
        with mock.patch(self.TARGET, fake_urlopen()) as m:
            out, _ = self.run_cmd()
        m.assert_not_called()
        self.assertIn("değişen adres yok", out)

        # Bir proje değişti: o projenin iki dildeki adresi (ve tarihi ona bağlı listeler) gider
        p = Project.objects.get(slug="safe-city-2072")
        p.save()
        with mock.patch(self.TARGET, fake_urlopen()) as m:
            self.run_cmd()
        urls = self.sent(m)["urlList"]
        self.assertIn(f"{SITE}/projects/safe-city-2072/", urls)
        self.assertIn(f"{SITE}/tr/projeler/safe-city-2072/", urls)
        self.assertNotIn(f"{SITE}/about/", urls)
        self.assertNotIn(f"{SITE}/projects/mini-siem/", urls)

        # --all: hepsi
        with mock.patch(self.TARGET, fake_urlopen()) as m:
            self.run_cmd("--all")
        self.assertIn(f"{SITE}/contact/", self.sent(m)["urlList"])

    @override_settings(INDEXNOW_KEY=KEY)
    def test_network_error_does_not_fail(self):
        for exc in (urllib.error.URLError("ağ yok"), TimeoutError("zaman aşımı"),
                    urllib.error.HTTPError("https://api.indexnow.org/indexnow", 422, "x", {}, None)):
            with self.subTest(exc=type(exc).__name__):
                with mock.patch(self.TARGET, side_effect=exc):
                    _, err = self.run_cmd()  # istisna fırlatmamalı
                self.assertIn("UYARI", err)
                self.assertIsNone(IndexNowState.load().last_submitted)

    @override_settings(INDEXNOW_KEY=KEY)
    def test_dry_run_does_not_send(self):
        with mock.patch(self.TARGET) as m:
            out, _ = self.run_cmd("--dry-run")
        m.assert_not_called()
        self.assertIn(f"{SITE}/about/", out)
        self.assertIsNone(IndexNowState.load().last_submitted)

    def test_deploy_script_runs_indexnow_without_failing(self):
        script = open(os.path.join(settings.BASE_DIR, "deploy", "deploy.sh"), encoding="utf-8").read()
        self.assertRegex(script, r"manage\.py indexnow \|\| ")
