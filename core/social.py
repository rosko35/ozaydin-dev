"""Dış profiller ve herkese açık e-posta: tek kaynak settings.SOCIAL_LINKS.

Alt bilgi, İletişim sayfası, JSON-LD sameAs, /llms.txt ve sohbet asistanı buradan okur.
Adresi boş olan profil hiçbir yerde görünmez.
"""
from django.conf import settings

# İletişim sayfasında görünen adres (formun gittiği adres DJANGO_CONTACT_TO ile ayrıca ayarlanabilir).
EMAIL = "emreozaydn60@gmail.com"


def profiles():
    """[{'key': 'github', 'label': 'GitHub', 'url': '...'}, ...], sadece adresi dolu olanlar, sırasıyla."""
    return [dict(p) for p in getattr(settings, "SOCIAL_LINKS", []) if (p.get("url") or "").strip()]


def urls():
    return [p["url"] for p in profiles()]
