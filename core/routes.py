"""
Sitenin bütün dile bağlı adresleri tek yerde.

Her satır: (ad, Türkçe yol, İngilizce yol, görünüm). Ana dil İngilizce: İngilizce adresler kökte
(/projects/), Türkçeler /tr/ altında (/tr/projeler/). Ad, şablonlarda {% lurl "ad" %} ile kullanılır.

Eski adresler (Türkçe kökteyken, İngilizce /en/ altındayken) core.middleware.LegacyRedirects ile
kalıcı (301) olarak yeni yerlerine yönlendirilir.
"""
from django.urls import path, reverse
from django.utils.translation import get_language

from blog import views as blog_views
from contact import views as contact_views
from core import views as core_views
from projects import views as project_views

DEFAULT_LANG = "en"
LANGS = ("en", "tr")  # sıra önemli: ana dil önce
PREFIX = {"en": "", "tr": "tr/"}  # adres öneki (kökten sonra)

ROUTES = [
    ("home", "", "", core_views.home),
    ("projects", "projeler/", "projects/", project_views.project_list),
    ("project", "projeler/<slug:slug>/", "projects/<slug:slug>/", project_views.project_detail),
    ("blog", "blog/", "blog/", blog_views.post_list),
    ("blog_tag", "blog/etiket/<slug:slug>/", "blog/tag/<slug:slug>/", blog_views.tag_detail),
    ("blog_feed", "blog/rss/", "blog/rss/", blog_views.feed),
    ("post", "blog/<slug:slug>/", "blog/<slug:slug>/", blog_views.post_detail),
    ("about", "hakkimda/", "about/", core_views.about),
    ("contact", "iletisim/", "contact/", contact_views.contact),
]


def urlpatterns_for(lang):
    i = 1 if lang == "tr" else 2
    return [path(r[i], r[3], name=r[0]) for r in ROUTES]


def lang_of_path(path):
    """Adresin dili: /tr ile başlayanlar Türkçe, gerisi İngilizce."""
    return "tr" if path == "/tr" or path.startswith("/tr/") else DEFAULT_LANG


def lreverse(name, lang=None, **kwargs):
    """Adı, verilen (ya da şu anki) dildeki adrese çevirir."""
    lang = lang or get_language() or DEFAULT_LANG
    if lang not in LANGS:
        lang = DEFAULT_LANG
    return reverse(f"{lang}:{name}", kwargs=kwargs or None)


def alternates(name, **kwargs):
    """Aynı sayfanın iki dildeki adresi: {'en': '/projects/', 'tr': '/tr/projeler/'}."""
    return {lang: lreverse(name, lang, **kwargs) for lang in LANGS}
