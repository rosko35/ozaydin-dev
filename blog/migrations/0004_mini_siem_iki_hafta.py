"""Kısa yazı: mini-siem'in kendi sunucumda iki haftalık çalışmasından çıkan sayılar (yayında)."""
import datetime

from django.db import migrations

TAGS = {"guvenlik": ("güvenlik", "security"), "sunucu": ("sunucu", "server")}

POST = {
    "slug": "mini-siem-iki-hafta",
    "project": "mini-siem",
    "title_tr": "mini-siem ile iki hafta",
    "title_en": "Two weeks with mini-siem",
    "summary_tr": "mini-siem'i kendi sunucumda iki hafta çalıştırdım. 8.398 SSH giriş denemesi ve 10.648 şüpheli HTTP isteği 793 alarma indi.",
    "summary_en": "I ran mini-siem on my own server for two weeks. 8,398 SSH login attempts and 10,648 suspicious HTTP requests came down to 793 alerts.",
    "body_tr": """\
mini-siem'i 19 Kasım ile 2 Aralık 2026 arasında, sitemin çalıştığı sunucuda iki hafta çalıştırdım. Bu sürede 1.656 farklı IP adresinden şüpheli trafik geldi.

## SSH tarafı

Sunucuya 8.398 SSH giriş denemesi yapıldı, günde ortalama 647. Denenen 873 farklı kullanıcı adı var ama dağılım çok dengesiz. root tek başına 3.591 denemeyle hepsinin %43'ü. İlk beş ad (root, admin, user, ubuntu, debian) denemelerin %77'sini oluşturuyor; kalan 868 ad geri kalanı paylaşıyor. Denemelerin büyük kısmı az sayıda adresten geliyor: SSH'ta en yoğun adreslerin her biri 380 ile 432 deneme arasında kalmış.

Bu 8.398 deneme yalnızca 35 SSH alarmına dönüştü. Alarmlar kaynağa göre gruplanıp toplu gönderildiği için her deneme ayrı bir bildirim olmuyor.

## Web tarafı

Web tarafı SSH'tan daha hareketliydi: aynı sürede 10.648 şüpheli HTTP isteği geldi. İki taraftan toplam 793 alarm çıktı; bunların 418'i kendini user-agent'ta açıkça belli eden bilinen tarama araçlarından, 236'sı hassas dosyaları yoklayan isteklerden geliyor. En çok HTTP isteği gönderen adresler SSH'a hiç dokunmadı.
""",
    "body_en": """\
I ran mini-siem on the server my site runs on for two weeks, from 19 November to 2 December 2026. In that time, suspicious traffic came from 1,656 different IP addresses.

## The SSH side

The server got 8,398 SSH login attempts, 647 a day on average. 873 different usernames were tried, but the spread is very uneven. root alone is 3,591 attempts, 43% of all of them. The top five names (root, admin, user, ubuntu, debian) make up 77% of the attempts; the other 868 names share the rest. Most attempts come from a small number of addresses: the busiest SSH sources each stopped somewhere between 380 and 432 attempts.

These 8,398 attempts turned into only 35 SSH alerts. Alerts are grouped by source and sent in batches, so each attempt does not become its own notification.

## The web side

The web side was busier than SSH: 10,648 suspicious HTTP requests in the same period. The two sides raised 793 alerts in total; 418 of them came from known scanners that openly announce themselves in the user-agent, and 236 from requests probing for sensitive files. The addresses that sent the most HTTP requests never touched SSH.
""",
}

PUBLISHED_AT = datetime.datetime(2026, 12, 3, 18, 0, tzinfo=datetime.timezone.utc)


def seed(apps, schema_editor):
    from blog.markdown import render  # geçmiş modellerde save() yok; HTML'i burada üret

    Tag = apps.get_model("blog", "Tag")
    Post = apps.get_model("blog", "Post")
    Project = apps.get_model("projects", "Project")
    if Post.objects.filter(slug=POST["slug"]).exists():
        return
    tags = [Tag.objects.get_or_create(slug=s, defaults={"name_tr": tr, "name_en": en})[0] for s, (tr, en) in TAGS.items()]
    post = Post.objects.create(
        slug=POST["slug"],
        title_tr=POST["title_tr"],
        title_en=POST["title_en"],
        summary_tr=POST["summary_tr"],
        summary_en=POST["summary_en"],
        body_tr=POST["body_tr"],
        body_en=POST["body_en"],
        body_html_tr=render(POST["body_tr"]),
        body_html_en=render(POST["body_en"]),
        status="published",
        published_at=PUBLISHED_AT,
        related_project=Project.objects.filter(slug=POST["project"]).first(),
    )
    post.tags.set(tags)


def unseed(apps, schema_editor):
    # Etiketler önceki migration'lardan gelir; silinmez.
    apps.get_model("blog", "Post").objects.filter(slug=POST["slug"]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("blog", "0003_proje_yazilari"),
        ("projects", "0006_mini_siem_sonuclar"),
    ]
    operations = [migrations.RunPython(seed, unseed)]
