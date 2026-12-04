"""Yeni alan (Otomasyon) ve yeni proje: ozaydin.dev için günlük kısa video üreten hat. Depo özel, kod linki yok."""
from django.db import migrations

CATEGORY = ("otomasyon", "Otomasyon", "Automation", 8)

PROJECT = {
    "number": 10, "title": "Video Pipeline", "slug": "ozaydin-reels", "year": 2026, "cats": ["backend", "otomasyon"],
    "featured": False, "repo_url": "", "live_url": "https://www.youtube.com/@ozaydindev",
    "stack": "Python · Remotion · GitHub Actions · Gemini TTS",
    "role_tr": "Tasarım ve geliştirme", "role_en": "Design and development",
    "summary_tr": "ozaydin.dev için her gün kısa video üreten otomatik bir hat. Bir senaryo dosyasından dikey, Türkçe bir video çıkarıp YouTube Shorts ve Instagram Reels'te yayınlıyor.",
    "summary_en": "An automated pipeline that makes short videos for ozaydin.dev every day. It turns a script file into a vertical video in Turkish and publishes it on YouTube Shorts and Instagram Reels.",
    "problem_tr": "Her gün elle video kurgulamadan düzenli yayın yapabilmek istedim. Bunun için hazır bir senaryodan yayına kadar her adımın kendiliğinden çalışması gerekiyordu.",
    "problem_en": "I wanted to post regularly without editing a video by hand every day. For that, every step from a finished script to publishing had to run on its own.",
    "did_tr": "Senaryodaki metinden yapay zekâ sesiyle anlatım üreten ve her cümlenin seste ne zaman söylendiğini çıkaran bir adım yazdım.\n"
              "Sahneleri ve sese senkron altyazıyı Remotion ile render eden bir video projesi kurdum.\n"
              "Videoyu belirlenen saatte iki platformda yayınlayan zamanlanmış işler ekledim; ayrı bir iş günde birkaç kez izlenme verisini toplayıp rapor yazıyor.",
    "did_en": "Wrote a step that turns the script text into narration with an AI voice and finds when each sentence is spoken.\n"
              "Set up a Remotion project that renders the scenes and the subtitles in sync with the voice.\n"
              "Added scheduled jobs that publish the video on both platforms at a set time; a separate job collects view data a few times a day and writes a report.",
    "result_tr": "Videolar Türkçe ve anlatım yapay zekâ sesiyle yapılıyor, bu yüzden iki platformda da “yapay zekâ ile üretildi” etiketi her videoda açık. "
                 "Her yayın kayda geçtiği için bir iş yeniden çalışsa bile aynı video bir platforma ikinci kez gitmiyor.",
    "result_en": "The videos are in Turkish and narrated by an AI voice, so the “made with AI” label is on for every video on both platforms. "
                 "Every upload is recorded, so even if a job runs again, the same video never goes to a platform twice.",
    "flow_tr": "Senaryo dosyası\nYapay zekâ sesi · cümle zamanları\nRemotion render\nZamanlanmış yayın\nİzlenme verisi",
    "flow_en": "Script file\nAI voice · sentence timings\nRemotion render\nScheduled publishing\nView data",
}


def seed(apps, schema_editor):
    Category = apps.get_model("projects", "Category")
    Project = apps.get_model("projects", "Project")
    slug, tr, en, order = CATEGORY
    Category.objects.get_or_create(slug=slug, defaults={"name_tr": tr, "name_en": en, "order": order})
    if Project.objects.filter(slug=PROJECT["slug"]).exists():
        return
    data = dict(PROJECT)
    cats = data.pop("cats")
    p = Project.objects.create(**data)
    p.categories.set(Category.objects.filter(slug__in=cats))


def unseed(apps, schema_editor):
    Category = apps.get_model("projects", "Category")
    apps.get_model("projects", "Project").objects.filter(slug=PROJECT["slug"]).delete()
    Category.objects.filter(slug=CATEGORY[0], projects__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("projects", "0006_mini_siem_sonuclar")]
    operations = [migrations.RunPython(seed, unseed)]
