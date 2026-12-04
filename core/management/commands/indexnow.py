"""
IndexNow: değişen adresleri arama motorlarına (Bing, Yandex vb.) bildirir.

    manage.py indexnow            # son başarılı gönderimden beri değişen adresler (ilk seferde hepsi)
    manage.py indexnow --all      # sitemap'teki bütün adresler
    manage.py indexnow --dry-run  # sadece listeler, göndermez

Adres listesi /sitemap.xml ile aynı kaynaktan gelir (core.sitemaps), iki dil birden. DJANGO_INDEXNOW_KEY
yoksa sessizce çıkar. Ağ ya da sunucu hatasında uyarı yazar ama hata koduyla çıkmaz: deploy düşmez.
Son gönderim zamanı veritabanında (core.IndexNowState) tutulur.
"""
import json
import urllib.error
import urllib.request
from datetime import date, datetime, time, timezone as dt_timezone
from urllib.parse import urlsplit

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import IndexNowState
from core.sitemaps import SITEMAPS

ENDPOINT = "https://api.indexnow.org/indexnow"
TIMEOUT = 15
MAX_URLS = 10000  # IndexNow'un tek istekte kabul ettiği en fazla adres


def _aware(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if timezone.is_aware(value) else timezone.make_aware(value, dt_timezone.utc)
    if isinstance(value, date):
        return datetime.combine(value, time.min, tzinfo=dt_timezone.utc)
    return None


def sitemap_entries():
    """[(adres, son değişiklik ya da None), ...] sitemap'teki sırayla, tekrarsız."""
    seen, out = set(), []
    for cls in SITEMAPS.values():
        for url in cls().get_urls(page=1):
            loc = url["location"]
            if loc not in seen:
                seen.add(loc)
                out.append((loc, _aware(url.get("lastmod"))))
    return out


def changed_urls(since, everything=False):
    entries = sitemap_entries()
    if everything or since is None:
        return [loc for loc, _ in entries]
    return [loc for loc, mod in entries if mod is not None and mod > since]


def submit(urls, key):
    """IndexNow'a gönderir. (başarılı mı, açıklama)."""
    site = settings.SITE_URL.rstrip("/")
    body = json.dumps({
        "host": urlsplit(site).netloc,
        "key": key,
        "keyLocation": f"{site}/{key}.txt",
        "urlList": urls,
    }).encode()
    req = urllib.request.Request(ENDPOINT, data=body, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            status = resp.status
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}"
    except Exception as e:  # ağ hatası, zaman aşımı, DNS…
        return False, f"{type(e).__name__}: {e}"
    return status in (200, 202), f"HTTP {status}"


class Command(BaseCommand):
    help = "Değişen adresleri IndexNow ile arama motorlarına bildirir (DJANGO_INDEXNOW_KEY gerekir)."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true", help="Sitemap'teki bütün adresleri gönder.")
        parser.add_argument("--dry-run", action="store_true", help="Göndermeden listele.")

    def handle(self, *args, **opts):
        key = (getattr(settings, "INDEXNOW_KEY", "") or "").strip()
        if not key:
            return  # anahtar yok: kapalı
        host = urlsplit(settings.SITE_URL).hostname or ""
        if host in ("localhost", "127.0.0.1", "") and not opts["dry_run"]:
            self.stdout.write("IndexNow: site adresi yerel, gönderilmedi.")
            return

        try:
            state = IndexNowState.load()
            started = timezone.now()
            urls = changed_urls(state.last_submitted, everything=opts["all"])
        except Exception as e:  # veritabanı hazır değil vb.: deploy düşmesin
            self.stderr.write(f"UYARI: IndexNow adres listesi çıkarılamadı ({type(e).__name__}: {e})")
            return

        if not urls:
            self.stdout.write("IndexNow: değişen adres yok.")
            return
        if opts["dry_run"]:
            self.stdout.write("\n".join(urls))
            self.stdout.write(f"IndexNow: {len(urls)} adres (gönderilmedi, --dry-run).")
            return

        ok_all, notes = True, []
        for i in range(0, len(urls), MAX_URLS):
            ok, note = submit(urls[i:i + MAX_URLS], key)
            ok_all, notes = ok_all and ok, notes + [note]
        if ok_all:
            state.last_submitted = started
            state.save(update_fields=["last_submitted"])
            self.stdout.write(f"IndexNow: {len(urls)} adres gönderildi ({', '.join(notes)}).")
        else:
            # Zaman damgası güncellenmez: bir sonraki deploy aynı adresleri yeniden dener.
            self.stderr.write(f"UYARI: IndexNow gönderimi başarısız ({', '.join(notes)}); deploy etkilenmedi.")
