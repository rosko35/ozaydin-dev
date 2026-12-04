"""
/sitemap.xml: her sayfanın İngilizce (kök) ve Türkçe (/tr/) hâli ayrı <url>, ikisi de xhtml:link ile birbirine bağlı.

Django'nun i18n sitemap'i her öğeyi her dilde, o dil etkinken location() ile üretir; bizim lreverse
etkin dili kullandığı için ayrı bir şey gerekmez. Alan adı ve protokol isteğe göre değil, SITE_URL'den
gelir (Sites uygulaması kullanılmıyor).

Görsel girişleri (image:image): proje ve yazı kapakları (core/templates/core/sitemap.xml).
Sadece dizine girecek sayfalar burada: etiket sayfaları ve 2. sayfadan sonrası (noindex) yok.
"""
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.db.models import Max

from projects.models import Project

from .routes import DEFAULT_LANG, LANGS, lreverse
from .seo import media_url, page_updated, post_model


class BaseSitemap(Sitemap):
    i18n = True
    alternates = True
    languages = list(LANGS)  # ["en", "tr"]

    def get_urls(self, page=1, site=None, protocol=None):
        parts = urlsplit(settings.SITE_URL)
        urls = self._urls(page, parts.scheme or "https", parts.netloc)
        for url in urls:
            # x-default: İngilizce hâli (ana dil, kökteki adresler)
            en = next((a["location"] for a in url["alternates"] if a["lang_code"] == DEFAULT_LANG), None)
            if en:
                url["alternates"].append({"location": en, "lang_code": "x-default"})
            item = url["item"]  # i18n: (öğe, dil)
            url["images"] = self.images(item[0] if isinstance(item, tuple) else item)
        return urls

    def images(self, item):
        """Bu sayfadaki görsellerin mutlak adresleri (sitemap image:image)."""
        return []


def _latest_project():
    return Project.objects.filter(is_published=True).aggregate(m=Max("updated"))["m"]


def _latest_post():
    Post = post_model()
    if Post is None:
        return None
    return Post.objects.published().aggregate(m=Max("updated"))["m"]


class StaticSitemap(BaseSitemap):
    def items(self):
        return ["home", "projects", "blog", "about", "contact"]

    def location(self, item):
        return lreverse(item)

    def lastmod(self, item):
        if item == "projects":
            return _latest_project()
        if item == "blog":
            return _latest_post()
        if item == "home":
            return max(filter(None, [_latest_project(), _latest_post()]), default=None)
        return page_updated(item)  # about, contact: şablon dosyalarının tarihi


class ProjectSitemap(BaseSitemap):
    def items(self):
        return Project.objects.filter(is_published=True).prefetch_related("images").order_by("number")

    def location(self, item):
        return lreverse("project", slug=item.slug)

    def lastmod(self, item):
        return item.updated

    def images(self, item):
        # Kapak (ya da video kapağı) ve sayfadaki galeri görselleri
        found = [media_url(item.cover), media_url(item.video_poster)] + [media_url(im.image) for im in item.images.all()]
        return list(dict.fromkeys(u for u in found if u))


class PostSitemap(BaseSitemap):
    def items(self):
        Post = post_model()
        return Post.objects.published() if Post else []

    def location(self, item):
        return lreverse("post", slug=item.slug)

    def lastmod(self, item):
        return getattr(item, "updated", None) or getattr(item, "published_at", None)

    def images(self, item):
        url = media_url(getattr(item, "cover", None))
        return [url] if url else []


SITEMAPS = {"pages": StaticSitemap, "projects": ProjectSitemap, "posts": PostSitemap}
