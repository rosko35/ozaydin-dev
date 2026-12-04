"""Mini SIEM: iki haftalık gerçek çalışmanın sonuçları, kapak ve galeri görselleri.

Görsellerin kaynağı depoda: projects/seed/mini-siem/ (media/ git'te değil). Geçmiş modellerde save()
çalışmadığı için modelin yaptığı iş burada elle yapılır: core.images.to_webp ile büyük hâl (2000 px)
ve küçük hâl (800 px), genişlik/yükseklik, kapak (2000 px) ve proje dizini için kart görseli (640 px).
İkinci kez çalışınca kopya üretmez; projede zaten kapak varsa ona dokunmaz.
"""
from pathlib import Path

from django.core.files import File
from django.db import migrations

from core.images import to_webp

SLUG = "mini-siem"
SEED = Path(__file__).resolve().parent.parent / "seed" / "mini-siem"

OLD_RESULT_TR = "Sitenin yanında salt okunur çalışıyor: hiçbir ayara dokunmuyor, dışarıya port açmıyor. Sunucu olmadan denemek için sahte trafik üreten bir demo modu da var."
OLD_RESULT_EN = "It runs next to the site as a read-only guest: it doesn't touch any settings and opens no public ports. There's also a demo mode that generates fake traffic, so it can be tried without a server."

RESULT_TR = (
    "Kendi sunucumda iki hafta çalıştırdığımda 8.398 SSH giriş denemesi ve 10.648 şüpheli HTTP isteği kaydetti, "
    "bunlardan 793 alarm çıktı. SSH denemelerinin %43'ü root kullanıcı adıyla yapıldı. "
    "Sitenin yanında salt okunur çalışıyor ve dışarıya port açmıyor."
)
RESULT_EN = (
    "In two weeks on my own server it recorded 8,398 SSH login attempts and 10,648 suspicious HTTP requests, "
    "which turned into 793 alerts. 43% of the SSH attempts used the username root. "
    "It runs next to the site as a read-only guest and opens no public ports."
)

COVER = "mini-siem-dashboard.webp"
DATES_TR = "19 Kasım ile 2 Aralık 2026 arası"
DATES_EN = "19 November to 2 December 2026"
# İlk iki grafik aynı boyda: galerinin (iki sütun) ilk satırı düz hizalanır.
GALLERY = [
    ("mini-siem-chart-usernames.webp", f"En çok denenen SSH kullanıcı adları, {DATES_TR}", f"Most-tried SSH usernames, {DATES_EN}"),
    ("mini-siem-chart-countries.webp", f"Şüpheli olayların ülkelere göre payı, {DATES_TR}", f"Share of suspicious events by country, {DATES_EN}"),
    ("mini-siem-chart-alerts.webp", f"Kurala göre alarmlar, {DATES_TR}", f"Alerts by rule, {DATES_EN}"),
    ("mini-siem-dashboard.webp", "Dashboard, demo verisiyle (gerçek sayılar değil)", "The dashboard with demo data (not the real numbers)"),
]
CARD_WIDTH = 640  # Project.CARD_WIDTH


def _webp(name, max_side, **kw):
    path = SEED / name
    with open(path, "rb") as fh:
        return to_webp(File(fh, name=str(path)), max_side, **kw)


def _gallery_prefix(name):
    return f"projects/gallery/{Path(name).stem}"


def _cover_prefix():
    return f"projects/covers/{Path(COVER).stem}"


def _ensure_card_thumb(Project, ProjectImage, p):
    """Project.ensure_card_thumb'ın aynısı (geçmiş modelde metot yok). Deploy'daki kart_gorselleri ve
    sitenin kendisi de eksik/eskimiş kopyayı üretir; burada yapılması ilk açılışı beklemeden hazır olsun diye."""
    src = p.cover or p.video_poster or None
    if not src:
        im = ProjectImage.objects.filter(project=p).order_by("order", "id").first()
        src = im.image if im and im.image else None
    if not src:
        return
    thumb = p.card_thumb
    if thumb and p.card_thumb_src == src.name and thumb.storage.exists(thumb.name):
        return
    try:
        content, (w, h) = to_webp(src, CARD_WIDTH, quality=80, width=CARD_WIDTH)
    except (OSError, ValueError, SyntaxError):
        return  # site ilk ihtiyaçta yeniden dener
    old = thumb.name if thumb else ""
    field = Project._meta.get_field("card_thumb")
    name = thumb.storage.save(field.generate_filename(p, f"{p.slug}-{content.name}"), content)
    Project.objects.filter(pk=p.pk).update(card_thumb=name, card_thumb_src=src.name, card_w=w, card_h=h)
    if old and old != name:
        thumb.storage.delete(old)


def forward(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    ProjectImage = apps.get_model("projects", "ProjectImage")
    p = Project.objects.filter(slug=SLUG).first()
    if not p:
        return

    p.result_tr, p.result_en = RESULT_TR, RESULT_EN
    if not p.cover:
        content, _ = _webp(COVER, 2000)
        p.cover.save(content.name, content, save=False)
    p.save()

    seeded = [_gallery_prefix(g[0]) for g in GALLERY]
    others = ProjectImage.objects.filter(project=p).exclude(image__regex=r"^(" + "|".join(seeded) + r")")
    base = max((im.order for im in others), default=-1) + 1
    for i, (name, cap_tr, cap_en) in enumerate(GALLERY):
        if ProjectImage.objects.filter(project=p, image__startswith=_gallery_prefix(name)).exists():
            continue
        full, (w, h) = _webp(name, 2000)
        small, _ = _webp(name, 800)
        im = ProjectImage(project=p, caption_tr=cap_tr, caption_en=cap_en, order=base + i, width=w, height=h)
        im.image.save(full.name, full, save=False)
        im.thumb.save(small.name, small, save=False)
        im.save()

    _ensure_card_thumb(Project, ProjectImage, Project.objects.get(pk=p.pk))


def backward(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    ProjectImage = apps.get_model("projects", "ProjectImage")
    p = Project.objects.filter(slug=SLUG).first()
    if not p:
        return
    removed = set()
    for name, _, _ in GALLERY:
        for im in ProjectImage.objects.filter(project=p, image__startswith=_gallery_prefix(name)):
            for f in (im.image, im.thumb):
                if f:
                    removed.add(f.name)
                    f.storage.delete(f.name)
            im.delete()
    if p.cover and p.cover.name.startswith(_cover_prefix()):
        removed.add(p.cover.name)
        p.cover.storage.delete(p.cover.name)
        p.cover = ""
    if p.card_thumb_src in removed:
        if p.card_thumb:
            p.card_thumb.storage.delete(p.card_thumb.name)
        p.card_thumb, p.card_thumb_src, p.card_w, p.card_h = "", "", 0, 0
    p.result_tr, p.result_en = OLD_RESULT_TR, OLD_RESULT_EN
    p.save()


class Migration(migrations.Migration):
    dependencies = [("projects", "0005_yeni_projeler")]
    operations = [migrations.RunPython(forward, backward)]
