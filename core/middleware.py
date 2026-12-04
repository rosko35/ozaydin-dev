from django.conf import settings
from django.http import HttpResponsePermanentRedirect
from django.urls import is_valid_path
from django.utils import translation
from django.utils.encoding import escape_uri_path

from .routes import lang_of_path

# Türkçe kökteyken kullanılan ve yeni İngilizce adreslerle çakışmayan yollar: /tr/ altına taşındı.
# (/, /blog/, /blog/<yazı>/, /blog/rss/ çakışır; onlar artık İngilizce içerik gösterir, yönlendirilmez.)
LEGACY_TR = ("/projeler", "/hakkimda", "/iletisim", "/blog/etiket")


def _is_admin(path):
    return path.startswith("/" + settings.ADMIN_URL.lstrip("/"))


def legacy_target(path, urlconf=None):
    """Eski adresin yeni yeri (tek atlamada son adres) ya da None.

    /en, /en/... → aynı yol /en olmadan; eski Türkçe yollar → /tr/...; sondaki / eksikse ve
    öyle bir adres yoksa eklenir (CommonMiddleware'in ikinci bir yönlendirmesi olmasın).
    """
    new = path
    if new == "/en" or new.startswith("/en/"):
        new = new[3:] or "/"
    if any(new == p or new.startswith(p + "/") for p in LEGACY_TR):
        new = "/tr" + new
    if new == path:
        return None
    if not new.endswith("/") and not is_valid_path(new, urlconf) and is_valid_path(new + "/", urlconf):
        new += "/"
    return new


class LegacyRedirects:
    """Ana dil İngilizce olmadan önceki adresleri kalıcı olarak yeni yerlerine yönlendirir (301).
    GET/HEAD dışındaki isteklerde 308: form gönderimi yöntemini ve gövdesini kaybetmesin."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info
        if not _is_admin(path):
            target = legacy_target(path, getattr(request, "urlconf", None))
            if target:
                prefix = request.path[: len(request.path) - len(path)] if request.path.endswith(path) else ""
                url = escape_uri_path(prefix + target)
                query = request.META.get("QUERY_STRING", "")
                if query:
                    url += "?" + query
                response = HttpResponsePermanentRedirect(url)
                if request.method not in ("GET", "HEAD"):
                    response.status_code = 308
                return response
        return self.get_response(request)


class LanguageFromPath:
    """/tr ile başlayan adresler Türkçe, diğerleri İngilizce (ana dil). Tarayıcı diline bakılmaz;
    adres belirler. Yönetim paneli her zaman Türkçe."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info
        lang = "tr" if _is_admin(path) else lang_of_path(path)
        translation.activate(lang)
        request.LANGUAGE_CODE = lang
        response = self.get_response(request)
        response.headers.setdefault("Content-Language", lang)
        return response
