from django.conf import settings

from . import seo, social
from .routes import LANGS, alternates
from .translate import lang


def site(request):
    """Her şablonda: dil, diğer dildeki adres, site adresi."""
    match = getattr(request, "resolver_match", None)
    alt = {}
    if match and match.namespace in LANGS:
        try:
            alt = alternates(match.url_name, **match.kwargs)
        except Exception:
            alt = {}
    return {
        "lang": lang(),
        "other_lang": "tr" if lang() == "en" else "en",
        "alt_urls": alt,
        "site_url": settings.SITE_URL.rstrip("/"),
        "chat_enabled": bool(settings.CHAT_API_KEY),
        "google_verification": settings.GOOGLE_SITE_VERIFICATION,
        "bing_verification": settings.BING_SITE_VERIFICATION,
        "yandex_verification": settings.YANDEX_SITE_VERIFICATION,
        "social_links": social.profiles(),
        **seo.context(request),  # og_image, canonical_url
    }
