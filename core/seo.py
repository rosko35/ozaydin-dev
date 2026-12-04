"""
SEO yardımcıları: kanonik adres, paylaşım görseli (OG kartı) adresi, yapılandırılmış veri (JSON-LD).

- context(request): her şablona `og_image` (bu sayfanın kartının mutlak adresi) ve `canonical_url` koyar.
  core.context.site içinden çağrılır.
- head(context): core/_meta.html'in kullandığı bütün değerler ({% seo_head as seo %}).

Blog uygulaması henüz yazılmamış olabilir: blog modeline her erişim post_model() üzerinden, korumalı.
"""
import json
from urllib.parse import urlencode

from django.apps import apps
from django.conf import settings
from django.urls import reverse
from django.utils.html import strip_tags
from django.utils.safestring import mark_safe
from django.utils.text import Truncator

from .routes import LANGS, lreverse
from .translate import lang as current_lang
from .translate import tfield, ui

PAGE_KEYS = ("projects", "blog", "about", "contact")
OG_LOCALE = {"en": "en_US", "tr": "tr_TR"}

SITE_NAME = "Emre Özaydın"

# Kişinin değişmeyen bilgileri. Dile bağlı olanlar (jobTitle, description) ve dış profiller (sameAs,
# core.social) person() içinde eklenir.
PERSON = {
    "name": "Emre Özaydın",
    "alternateName": ["Emre Ozaydin"],
    "givenName": "Emre",
    "familyName": "Özaydın",
    "alumniOf": {"@type": "CollegeOrUniversity", "name": "Yaşar University"},
    "affiliation": {
        "@type": "CollegeOrUniversity",
        "name": "Eastern Mediterranean University",
        "alternateName": ["EMU", "Doğu Akdeniz Üniversitesi"],
        "url": "https://www.emu.edu.tr",
        "sameAs": "https://www.emu.edu.tr",
    },
    "knowsLanguage": ["tr", "en", "es", "de"],
    "knowsAbout": ["Python", "Django", "Linux", "Network security", "Ansible", "Docker", "C#", "SQL", "JavaScript", "Unity"],
}

# Sayfa açıklaması (meta description) kendi metnini i18n'den alan sayfalar: seo.desc.<anahtar>
DESC_KEYS = ("home", "about", "projects", "blog", "contact")

# Sitemap ve JSON-LD'deki "son güncelleme" tarihi şablon dosyalarından gelen sayfalar.
PAGE_TEMPLATES = {
    "about": ("core/about.html", "core/about/en.html", "core/about/tr.html"),
    "contact": ("contact/contact.html",),
}


def site_url():
    return settings.SITE_URL.rstrip("/")


def absolute(path):
    return site_url() + path


def post_model():
    """blog.models.Post, yayımlanmış yazıları veren `published()` ile birlikte hazırsa; değilse None."""
    if not apps.is_installed("blog"):
        return None
    try:
        from blog.models import Post
    except ImportError:
        return None
    if not hasattr(Post, "objects") or not hasattr(Post.objects, "published"):
        return None
    return Post


def route_of(request):
    """(adres adı, parametreler) — sadece dile bağlı sayfalarda (en:/tr:), diğerlerinde None."""
    match = getattr(request, "resolver_match", None)
    if match and match.namespace in LANGS:
        return match.url_name, match.kwargs
    return None


def og_path(name, kwargs, lang):
    """Bir sayfanın OG kartının yolu: /og/project/safe-city-tr.png gibi."""
    slug = (kwargs or {}).get("slug")
    if name == "project" and slug:
        return reverse("og_project", kwargs={"slug": slug, "lang": lang})
    if name == "post" and slug:
        return reverse("og_post", kwargs={"slug": slug, "lang": lang})
    if name == "blog_tag":
        name = "blog"
    if name in PAGE_KEYS:
        return reverse("og_page", kwargs={"key": name, "lang": lang})
    return reverse("og_home", kwargs={"lang": lang})


def og_image_url(request, obj=None):
    """Bu sayfanın kartının mutlak adresi. obj verilirse ?v=<güncelleme zamanı> eklenir:
    içerik değişince paylaşım sitelerinin önbelleği de yenilenir."""
    route = route_of(request)
    name, kwargs = route if route else ("home", {})
    url = absolute(og_path(name, kwargs, current_lang()))
    # ?v=: kartın tasarım sürümü (ve varsa içeriğin güncellenme zamanı). Değişince paylaşım sitelerinin
    # önbelleği de yenilenir.
    from .og.render import VERSION

    url += f"?v={VERSION}"
    updated = getattr(obj, "updated", None)
    if updated:
        url += "-" + str(int(updated.timestamp()))
    return url


def canonical_url(request):
    """site adresi + yol. Sorgu parametreleri atılır; sadece ?page=N (N>1) korunur."""
    url = absolute(request.path)
    page = request.GET.get("page", "")
    if page.isdigit() and int(page) > 1:
        url += "?" + urlencode({"page": int(page)})
    return url


def context(request):
    return {"og_image": og_image_url(request), "canonical_url": canonical_url(request)}


def page_updated(key):
    """Hakkımda / İletişim gibi içeriği şablonda duran sayfaların son değişme zamanı: şablon dosyalarının
    en yenisi. (Sunucuda git pull sadece değişen dosyaların tarihini yeniler.) Bilinmiyorsa None."""
    import os
    from datetime import datetime, timezone

    from django.template.loader import get_template

    times = []
    for name in PAGE_TEMPLATES.get(key, ()):
        try:
            times.append(os.path.getmtime(get_template(name).origin.name))
        except Exception:
            continue
    return datetime.fromtimestamp(max(times), tz=timezone.utc).replace(microsecond=0) if times else None


def page_number(request):
    """Liste sayfasının numarası (?page=N ya da eski ?sayfa=N); yoksa 1."""
    if request is None:
        return 1
    raw = request.GET.get("page") or request.GET.get("sayfa") or ""
    return int(raw) if raw.isdigit() and int(raw) > 0 else 1


def page_title(ctx):
    """<title>, og:title ve twitter:title için tek kaynak.

    Ana sayfa ve Hakkımda isimle başlar; diğerleri "<Sayfa> · Emre Özaydın"."""
    key = ctx.get("page_key", "")
    if key == "home":
        return ui("seo.title.home")
    if key == "about":
        return ui("seo.title.about")
    if ctx.get("page_title"):
        return f"{ctx['page_title']} · {SITE_NAME}"
    return ui("site.title")


def clean(text, limit=160):
    text = " ".join(strip_tags(str(text or "")).split())
    return Truncator(text).chars(limit) if text else ""


def page_description(ctx):
    """Meta description: ana sayfa ve dört ana sayfa i18n'den; proje ve yazı kendi özetinden;
    etiket sayfası görünümün verdiği metinden. Hiçbiri yoksa site açıklaması."""
    key = ctx.get("page_key", "")
    if key in DESC_KEYS and not ctx.get("tag"):
        desc = ui(f"seo.desc.{key}")
    else:
        desc = clean(ctx.get("page_description")) or ui("seo.desc.home")
        # Özet kısaysa ve isim geçmiyorsa kime ait olduğunu söyleyen kısa bir cümle
        by = {"project": "seo.by.project", "post": "seo.by.post"}.get(key)
        if by and SITE_NAME not in desc and len(desc) + 1 + len(ui(by)) <= 160:
            desc = f"{desc} {ui(by)}"
    page = ctx.get("page_obj")
    if key == "blog" and getattr(page, "number", 1) > 1 and hasattr(page, "paginator"):
        # 2. sayfa ve sonrası: açıklama 1. sayfanınkiyle aynı olmasın
        desc = clean(f"{ui('blog.page', n=page.number, total=page.paginator.num_pages)} · {desc}")
    return desc


# --- JSON-LD ---------------------------------------------------------------------------------------

def person_ref():
    return {"@id": site_url() + "/#person"}


def website_ref():
    return {"@id": site_url() + "/#website"}


def person():
    from . import social

    data = {
        "@type": "Person",
        "@id": site_url() + "/#person",
        "url": site_url() + "/",
        **PERSON,
        "description": ui("seo.desc.home"),
        "jobTitle": ui("seo.job_title"),
        "email": "mailto:" + social.EMAIL,
    }
    links = social.urls()
    if links:
        data["sameAs"] = links
    return data


def website(lang):
    return {
        "@type": "WebSite",
        "@id": site_url() + "/#website",
        "url": site_url() + "/",
        "name": SITE_NAME,
        "alternateName": "ozaydin.dev",
        "description": ui("seo.desc.home"),
        "inLanguage": lang,
        "author": person_ref(),
        "publisher": person_ref(),
    }


def breadcrumbs(items, url=None):
    """items: [(ad, mutlak adres), ...]"""
    data = {"@type": "BreadcrumbList"}
    if url:
        data["@id"] = url + "#breadcrumb"
    data["itemListElement"] = [
        {"@type": "ListItem", "position": i, "name": name, "item": href}
        for i, (name, href) in enumerate(items, start=1)
    ]
    return data


def web_page(kind, url, name, description, lang, crumbs=True, **extra):
    data = {
        "@type": kind,
        "@id": url + "#webpage",
        "url": url,
        "name": name,
        "description": description,
        "inLanguage": lang,
        "isPartOf": website_ref(),
        "about": person_ref(),
    }
    if crumbs:
        data["breadcrumb"] = {"@id": url + "#breadcrumb"}
    data.update(extra)
    return data


def item_list(items, start=1):
    """items: [(ad, mutlak adres), ...] → ItemList."""
    return {
        "@type": "ItemList",
        "numberOfItems": len(items),
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "url": href}
            for i, (name, href) in enumerate(items, start=start)
        ],
    }


def media_url(field):
    """Yüklenen dosyanın mutlak adresi (yoksa boş)."""
    try:
        return absolute(field.url) if field else ""
    except (ValueError, AttributeError):
        return ""


def creative_work(project, url, image, lang):
    data = {
        "@type": "SoftwareSourceCode" if project.repo_url else "CreativeWork",
        "@id": url + "#work",
        "name": project.title,
        "description": tfield(project, "summary"),
        "url": url,
        "image": image,
        "inLanguage": lang,
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "author": person_ref(),
        "isPartOf": website_ref(),
    }
    if project.repo_url:
        data["codeRepository"] = project.repo_url
    if getattr(project, "live_url", ""):
        data["sameAs"] = project.live_url
    if project.year:
        data["dateCreated"] = str(project.year)
    if getattr(project, "updated", None):
        data["dateModified"] = project.updated.isoformat()
    if project.stack:
        data["keywords"] = ", ".join(s.strip() for s in project.stack.split("·") if s.strip())
    return data


def blog_posting(post, url, image, description, lang):
    images = [u for u in (media_url(getattr(post, "cover", None)), image) if u]
    body_lang = getattr(post, "body_lang", None)
    data = {
        "@type": "BlogPosting",
        "@id": url + "#article",
        "headline": Truncator(tfield(post, "title")).chars(110),
        "description": description,
        "url": url,
        "image": images,
        "inLanguage": body_lang if isinstance(body_lang, str) else lang,  # İngilizce sayfada Türkçe metin olabilir
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "author": {"@type": "Person", "@id": site_url() + "/#person", "name": PERSON["name"],
                   "url": absolute(lreverse("about"))},
        "publisher": person_ref(),
        "isPartOf": website_ref(),
    }
    published = getattr(post, "published_at", None)
    updated = getattr(post, "updated", None)
    if published:
        data["datePublished"] = published.isoformat()
    if updated or published:
        data["dateModified"] = (updated or published).isoformat()
    return data


def jsonld(data):
    """<script type="application/ld+json"> içine güvenle konabilen JSON (</script> kapanamaz)."""
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    text = text.replace("<", "\\u003C").replace(">", "\\u003E").replace("&", "\\u0026")
    return mark_safe(text)


# --- <head> için hepsi bir arada --------------------------------------------------------------------

def robots(ctx, request):
    """robots meta değeri: 404 ve taslak önizleme "noindex"; etiket sayfaları ve 2. sayfadan sonrası
    "noindex, follow" (bağlantıları izlensin ama arama sonuçlarına girmesin). Diğerleri boş."""
    key = ctx.get("page_key", "")
    if ctx.get("noindex") or key == "404" or ctx.get("preview"):
        return "noindex"
    if key == "blog" and (ctx.get("tag") or page_number(request) > 1):
        return "noindex, follow"
    return ""


def graph_for(ctx, lang, title, desc, canonical, image):
    key = ctx.get("page_key", "")
    home = (ui("nav.home_long"), absolute(lreverse("home")))
    graph = [website(lang), person()]
    if not canonical:
        return graph
    if key == "home":
        graph.append(web_page("WebPage", canonical, title, desc, lang, crumbs=False))
    elif key == "about":
        updated = page_updated("about")
        extra = {"mainEntity": person_ref()}
        if updated:
            extra["dateModified"] = updated.isoformat()
        graph.append(web_page("ProfilePage", canonical, title, desc, lang, **extra))
        graph.append(breadcrumbs([home, (ui("nav.about"), canonical)], canonical))
    elif key == "contact":
        updated = page_updated("contact")
        extra = {"dateModified": updated.isoformat()} if updated else {}
        graph.append(web_page("ContactPage", canonical, title, desc, lang, **extra))
        graph.append(breadcrumbs([home, (ui("nav.contact"), canonical)], canonical))
    elif key == "projects":
        items = [(p.title, absolute(lreverse("project", slug=p.slug))) for p in ctx.get("projects") or []]
        graph.append(web_page("CollectionPage", canonical, title, desc, lang, mainEntity=item_list(items)))
        graph.append(breadcrumbs([home, (ui("nav.projects"), canonical)], canonical))
    elif key == "blog":
        posts = list(ctx.get("posts") or [])
        page = ctx.get("page_obj")
        start = page.start_index() if page is not None and hasattr(page, "start_index") and posts else 1
        items = [(tfield(p, "title"), absolute(lreverse("post", slug=p.slug))) for p in posts]
        graph.append(web_page("CollectionPage", canonical, title, desc, lang, mainEntity=item_list(items, start)))
        crumbs = [home, (ui("nav.blog"), absolute(lreverse("blog")))]
        tag = ctx.get("tag")
        if tag is not None:
            crumbs.append((f"#{tfield(tag, 'name')}", canonical))
        graph.append(breadcrumbs(crumbs, canonical))
    elif key == "project" and ctx.get("project") is not None:
        project = ctx["project"]
        graph.append(creative_work(project, canonical, image, lang))
        graph.append(breadcrumbs([home, (ui("nav.projects"), absolute(lreverse("projects"))), (project.title, canonical)],
                                 canonical))
    elif ctx.get("article") is not None:
        article = ctx["article"]
        graph.append(blog_posting(article, canonical, image, desc, lang))
        graph.append(breadcrumbs([home, (ui("nav.blog"), absolute(lreverse("blog"))), (tfield(article, "title"), canonical)],
                                 canonical))
    return graph


def head(ctx):
    request = ctx.get("request")
    lang = current_lang()
    page_key = ctx.get("page_key", "")
    article = ctx.get("article")
    project = ctx.get("project") if page_key == "project" else None
    robots_value = robots(ctx, request)
    noindex = bool(robots_value)

    title = page_title(ctx)
    desc = page_description(ctx)

    obj = article or project
    image = og_image_url(request, obj) if request else ""
    canonical = canonical_url(request) if request and not noindex else ""
    shown = tfield(article, "title") if article else (project.title if project else (ctx.get("page_title") or ""))
    image_alt = f"{shown} · {SITE_NAME}" if shown else f"{SITE_NAME} · ozaydin.dev"

    # JSON-LD sayfa düğümleri: dizine giren sayfalarda kanonik adres; "noindex, follow" sayfalarında
    # (etiket, 2. sayfa ve sonrası) kendi adresi. 404 ve taslak önizlemede sadece site ve kişi.
    ld_url = canonical or (canonical_url(request) if request and robots_value == "noindex, follow" else "")
    graph = graph_for(ctx, lang, title, desc, ld_url, image)

    published = getattr(article, "published_at", None) if article else None
    modified = (getattr(article, "updated", None) or published) if article else None
    return {
        "title": title,
        "description": desc,
        "canonical": canonical,
        "noindex": noindex,
        "robots": robots_value,
        "og_type": "article" if article else "website",
        "image": image,
        "image_alt": image_alt,
        "locale": OG_LOCALE[lang],
        "locale_alt": OG_LOCALE["tr" if lang == "en" else "en"],
        "published": published.isoformat() if published else "",
        "modified": modified.isoformat() if modified else "",
        "jsonld": jsonld({"@context": "https://schema.org", "@graph": graph}),
    }
