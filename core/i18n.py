"""
Arayüz metinleri: (Türkçe, İngilizce).

Şablonda {% ui "anahtar" %} ile kullanılır. Yeni metin eklerken iki dili birlikte yaz.
Uzun içerik (Hakkımda, proje ve blog metinleri) burada değil, şablonlarda ve admin'de.
"""

STRINGS = {
    # Menü
    "nav.home": ("Ana", "Home"),
    "nav.home_long": ("Ana sayfa", "Home"),
    "nav.projects": ("Projeler", "Projects"),
    "nav.blog": ("Yazılar", "Writing"),
    "nav.about": ("Hakkımda", "About"),
    "nav.contact": ("İletişim", "Contact"),
    "nav.pages": ("Sayfalar", "Pages"),
    "nav.footer": ("Alt menü", "Footer"),
    "lang.switch": ("Dil", "Language"),
    "nav.menu": ("Menü", "Menu"),
    "nav.close": ("Kapat", "Close"),
    "status.open": ("Uzun dönem staja açık", "Open to long-term internships"),
    # Genel
    "site.title": ("Emre Özaydın · ozaydin.dev", "Emre Özaydın · ozaydin.dev"),
    "site.description": (
        "Emre Özaydın — bilişim öğrencisi. Python ile güvenlik araçları, Django ile web geliştiriyor.",
        "Emre Özaydın — information systems student building security tools with Python and web apps with Django.",
    ),
    "clock.city": ("İstanbul", "Istanbul"),
    "clock.label": ("İstanbul saati", "Istanbul time"),
    "copyright": ("© 2026 Emre Özaydın", "© 2026 Emre Özaydın"),
    # Ana sayfa
    "home.eyebrow": ("Bilişim öğrencisi · Doğu Akdeniz Üniversitesi", "IT student · Eastern Mediterranean University"),
    "home.lead": (
        "Sıfırlardan ve birlerden, <b>çalışan sistemlere</b>. Python ile güvenlik araçları, Django ile web geliştiriyorum.",
        "From zeros and ones to <b>working systems</b>. I build security tools with Python and web apps with Django.",
    ),
    "home.cta_projects": ("Projeleri gör", "See projects"),
    "home.slogan_1": ("Sıfırlardan ve birlerden,", "From zeros and ones"),
    "home.slogan_2": ("çalışan sistemlere.", "to working systems."),
    "home.who_1": ("Bilişim öğrencisi", "IT student"),
    "home.who_2": ("Doğu Akdeniz Üniversitesi.", "Eastern Mediterranean University."),
    "home.who_3": ("Python ile güvenlik, Django ile web.", "Security with Python, web with Django."),
    "home.cta_contact": ("İletişime geç", "Get in touch"),
    "home.principle": ("İlke", "Principle"),
    "home.manifesto": (
        "Her şey iki durumla başlar: 0 ve 1. Gerisi, onları doğru sıraya dizmek.",
        "Everything starts with two states: 0 and 1. The rest is putting them in the right order.",
    ),
    "home.projects": ("Projeler", "Projects"),
    "home.see_all": ("Tümünü gör", "See all"),
    "home.writing": ("Yazılar", "Writing"),
    "home.all_posts": ("Tüm yazılar", "All posts"),
    "home.what": ("Ne yapıyorum", "What I do"),
    "cap.security": ("Güvenlik", "Security"),
    "cap.security_p": (
        "Sunucuları sıkılaştırır, log'ları izler, ağda ne olup bittiğini gösteren araçlar yazarım.",
        "I harden servers, watch logs and write tools that show what is happening on a network.",
    ),
    "cap.backend": ("Backend", "Backend"),
    "cap.backend_p": (
        "Veri modelinden login sistemine kadar bir web uygulamasının backend'ini kurarım.",
        "I build the backend of a web app, from the data model to the login system.",
    ),
    "cap.game": ("Game development", "Game development"),
    "cap.game_p": (
        "Kuralları olan, oyuncuyu karar vermeye zorlayan oyunlar tasarlar ve kodlarım.",
        "I design and code games with clear rules that make the player decide.",
    ),
    "cap.frontend": ("Frontend", "Frontend"),
    "cap.frontend_p": (
        "Tasarımları her ekrana uyan responsive sayfalara çeviririm.",
        "I turn designs into responsive pages that fit every screen.",
    ),
    "cap.video": ("Video ve motion graphics", "Video and motion graphics"),
    "cap.video_p": (
        "Kurgu ve motion graphics ile bir projeyi anlatılır hâle getiririm.",
        "I use editing and motion graphics to make a project easy to explain.",
    ),
    "home.closing": ("Birlikte bir şey kuralım.", "Let's build something together."),
    # Projeler
    "projects.title": ("Projeler", "Projects"),
    "projects.count": ("{n} proje", "{n} projects"),
    "projects.filter": ("Alana göre filtrele", "Filter by area"),
    "projects.mask": ("Maske", "Mask"),
    "projects.empty": ("Bu maskeye uyan proje yok.", "No project matches this mask."),
    "projects.none": ("Henüz proje eklenmedi.", "No projects yet."),
    "project.back": ("Projeler", "Projects"),
    "project.year": ("Yıl", "Year"),
    "project.role": ("Rol", "Role"),
    "project.duration": ("Süre", "Duration"),
    "project.stack": ("Araçlar", "Tools"),
    "project.code": ("Kod", "Code"),
    "project.live": ("Canlı", "Live"),
    "project.problem": ("Sorun", "Problem"),
    "project.did": ("Ne yaptım", "What I did"),
    "project.flow": ("Akış", "Flow"),
    "project.result": ("Sonuç", "Result"),
    "project.gallery": ("Görseller", "Gallery"),
    "project.demo": ("Demo", "Demo"),
    "project.video_fallback": ("Tarayıcın videoyu oynatamıyor. ", "Your browser can't play this video. "),
    "project.video_download": ("Videoyu indir", "Download the video"),
    "project.next": ("Sıradaki proje", "Next project"),
    "project.tape": ("UTF-8 · {n} bayt · her sütun bir bayt", "UTF-8 · {n} bytes · one column per byte"),
    "gallery.close": ("Kapat", "Close"),
    "gallery.prev": ("Önceki", "Previous"),
    "gallery.next": ("Sonraki", "Next"),
    "gallery.open": ("Büyüt", "Enlarge"),
    # İletişim
    "contact.title": ("İletişim", "Contact"),
    "contact.state": ("Bağlantı", "Link"),
    "contact.lead": (
        "Uzun dönem staj, proje ya da sadece bir merhaba. Genelde <b>bir gün içinde</b> dönerim.",
        "Long-term internship, a project or just a hello. I usually reply <b>within a day</b>.",
    ),
    "contact.copy": ("Adresi kopyala", "Copy address"),
    "contact.copied": ("Kopyalandı", "Copied"),
    "contact.selected": ("Seçildi, Ctrl+C", "Selected, Ctrl+C"),
    "contact.name": ("Adın", "Your name"),
    "contact.email": ("E-posta adresin", "Your email"),
    "contact.message": ("Mesajın", "Your message"),
    "contact.send": ("Gönder", "Send"),
    "contact.sending": ("Gönderiliyor…", "Sending…"),
    "contact.note": ("Mesajın doğrudan bana ulaşır.", "Your message comes straight to me."),
    "contact.profiles": ("Profiller", "Profiles"),
    "contact.hp": ("Bu alanı boş bırak", "Leave this field empty"),
    # Hakkımda
    "about.title": ("Hakkımda", "About"),
    "about.eyebrow": ("Hakkımda · Bilişim öğrencisi", "About · IT student"),
    "about.intro": (
        "Emre Özaydın, Doğu Akdeniz Üniversitesi'nde (DAÜ) <b>bilişim sistemleri ve teknolojileri</b> öğrencisi. "
        "Python ile güvenlik araçları yazıyor, Django ile web uygulamaları geliştiriyor.",
        "Emre Özaydın is an <b>information systems and technologies</b> student at Eastern Mediterranean University (EMU). "
        "He writes security tools in Python and builds web apps with Django.",
    ),
    # Blog
    "blog.title": ("Yazılar", "Writing"),
    # 404
    "404.title": ("Bu adreste bir şey yok", "Nothing at this address"),
    "404.lead": ("Aradığın sayfa taşınmış ya da hiç var olmamış olabilir.", "The page may have moved or never existed."),
    "404.home": ("Ana sayfaya dön", "Back to home"),
    # Blog
    "blog.description": (
        "Emre Özaydın'ın yazıları: güvenlik, sunucular, Django ve öğrenirken not aldıklarım.",
        "Posts by Emre Özaydın: security, servers, Django and notes from learning along the way.",
    ),
    "blog.tag_description": ("Emre Özaydın'ın “{tag}” etiketli yazıları.", "Posts by Emre Özaydın tagged “{tag}”."),
    "blog.count": ("{n} yazı", "{n} posts"),
    "blog.empty": ("Henüz yazı yok.", "No posts yet."),
    "blog.empty_p": ("İlk yazı hazırlanıyor. Yayımlanınca burada ve RSS'te görünecek.", "The first post is on its way. It will show up here and in the RSS feed."),
    "blog.tag_empty": ("Bu etikette henüz yazı yok.", "No posts with this tag yet."),
    "blog.back": ("Yazılar", "Writing"),
    "blog.minutes": ("{n} dk okuma", "{n} min read"),
    "blog.tags": ("Etiketler", "Tags"),
    "blog.all": ("Tümü", "All"),
    "blog.related": ("İlgili proje", "Related project"),
    "blog.prev": ("Önceki yazı", "Previous post"),
    "blog.next": ("Sonraki yazı", "Next post"),
    "blog.posts_nav": ("Diğer yazılar", "More posts"),
    "blog.draft": ("Taslak önizleme", "Draft preview"),
    "blog.draft_p": ("Bu yazı yayında değil; sadece sen görüyorsun.", "This post is not published; only you can see it."),
    "blog.only_tr": ("Bu yazı şimdilik sadece Türkçe.", "This post is only in Turkish for now."),
    "blog.only_tr_short": ("TR", "TR"),
    "blog.rss": ("RSS", "RSS"),
    "blog.rss_title": ("Emre Özaydın · Blog", "Emre Özaydın · Blog"),
    "blog.pages": ("Sayfalar", "Pages"),
    "blog.page": ("Sayfa {n} / {total}", "Page {n} of {total}"),
    "blog.newer": ("Daha yeni", "Newer"),
    "blog.older": ("Daha eski", "Older"),
    # İletişim formu
    "contact.ok": (
        "Mesajın ulaştı, teşekkürler! Genelde bir gün içinde dönerim.",
        "Your message arrived, thank you! I usually reply within a day.",
    ),
    "contact.fix": ("Formda düzeltilmesi gereken yerler var.", "Some fields need fixing."),
    "contact.too_many": (
        "Çok fazla mesaj gönderdin, biraz sonra tekrar dene.",
        "You've sent too many messages, please try again later.",
    ),
    "contact.err.name_required": ("Adını yazar mısın?", "Please enter your name."),
    "contact.err.name_long": ("Ad en fazla {n} karakter olabilir.", "Name can be at most {n} characters."),
    "contact.err.email_required": ("E-posta adresini yazar mısın?", "Please enter your email."),
    "contact.err.email_invalid": ("Bu e-posta adresi geçerli görünmüyor.", "This email address doesn't look valid."),
    "contact.err.email_long": ("E-posta en fazla {n} karakter olabilir.", "Email can be at most {n} characters."),
    "contact.err.message_required": ("Mesajını yazar mısın?", "Please write your message."),
    "contact.err.message_short": ("Mesaj en az {n} karakter olmalı.", "Message must be at least {n} characters."),
    "contact.err.message_long": ("Mesaj en fazla {n} karakter olabilir.", "Message can be at most {n} characters."),
}

# --- SEO: paylaşım görselleri (OG kartları) ---
STRINGS.update({
    "og.home": ("Sıfırlardan ve birlerden, çalışan sistemlere.", "From zeros and ones to working systems."),
    "og.kind_project": ("PROJE", "PROJECT"),
    "og.kind_post": ("YAZI", "POST"),
})

# Sohbet asistanı
STRINGS.update({
    "chat.open": ("Emre hakkında sor", "Ask about Emre"),
    "chat.button": ("Sor", "Ask"),
    "chat.title": ("Emre hakkında sor", "Ask about Emre"),
    "chat.note": ("Yapay zekâ yanıtlıyor; hata yapabilir. Kişisel bilgi paylaşma.", "Answered by AI; it can make mistakes. Don't share personal info."),
    "chat.close": ("Kapat", "Close"),
    "chat.placeholder": ("Bir soru yaz…", "Type a question…"),
    "chat.send": ("Gönder", "Send"),
    "chat.hello": ("Merhaba! Emre'nin eğitimi, projeleri ya da yetenekleri hakkında ne merak ediyorsun?", "Hi! What would you like to know about Emre's education, projects or skills?"),
    "chat.s1": ("Hangi projeleri yaptı?", "What has he built?"),
    "chat.s2": ("Hangi teknolojileri biliyor?", "Which technologies does he know?"),
    "chat.s3": ("Staja açık mı?", "Is he open to an internship?"),
    "chat.thinking": ("Düşünüyor", "Thinking"),
    "chat.off": ("Asistan şu an kapalı.", "The assistant is off right now."),
    "chat.empty": ("Önce bir soru yaz.", "Type a question first."),
    "chat.limit": ("Çok fazla soru sordun, biraz sonra tekrar dene. Acil bir şeyse iletişim formunu kullanabilirsin.", "You've asked a lot; please try again later. For anything urgent, use the contact form."),
    "chat.busy": ("Asistan bugünlük çok yoğun. İletişim formundan Emre'ye doğrudan yazabilirsin.", "The assistant is busy for today. You can write to Emre directly via the contact form."),
    "chat.error": ("Şu an cevap veremedim, birazdan tekrar dener misin?", "I couldn't answer just now; could you try again in a moment?"),
})


# İstatistik
STRINGS.update({
    "stats.note": (
        "Ziyaretçi sayısı çerezsiz ve kişisel veri tutmadan, sadece sayfa bazında sayılır. “Takip edilmeyi reddet” (DNT) ayarın açıksa hiç sayılmazsın.",
        "Visits are counted without cookies or personal data, per page only. If your Do Not Track setting is on, you are not counted at all.",
    ),
})


# Arama motorları: sayfa başlıkları, açıklamalar (meta description), yapılandırılmış veri.
# Açıklamalar 140–160 karakter, isim geçen doğal cümleler (core/tests.py uzunluğu denetler).
STRINGS.update({
    "seo.title.home": ("Emre Özaydın — Bilişim öğrencisi · Python ve Django", "Emre Özaydın — IT student · Python and Django"),
    "seo.title.about": ("Emre Özaydın · Hakkımda", "Emre Özaydın · About"),
    "seo.desc.home": (
        "Emre Özaydın, Doğu Akdeniz Üniversitesi'nde bilişim sistemleri ve teknolojileri öğrencisi. "
        "Python ile güvenlik araçları, Django ile web uygulamaları yazıyor.",
        "Emre Özaydın is an IT student at Eastern Mediterranean University in North Cyprus. "
        "He writes security tools in Python and builds web apps with Django.",
    ),
    "seo.desc.about": (
        "Emre Özaydın hakkında: Doğu Akdeniz Üniversitesi'ndeki eğitimi, staj ve iş deneyimi, kullandığı araçlar "
        "ve konuştuğu diller. Uzun dönem staja açık.",
        "About Emre Özaydın: his studies at Eastern Mediterranean University, past work, the tools he uses "
        "and the languages he speaks. Open to a long-term internship.",
    ),
    "seo.desc.projects": (
        "Emre Özaydın'ın projeleri: Python ile yazdığı güvenlik araçları, Django ile kurduğu web uygulamaları ve "
        "diğer işleri; her birinde sorun, yöntem ve sonuç.",
        "Projects by Emre Özaydın: security tools in Python, web apps in Django and other things he has built, "
        "each with the problem, the approach and the result.",
    ),
    "seo.desc.blog": (
        "Emre Özaydın'ın yazıları: Python, Django, Linux sunucular ve güvenlik üzerine, kendi projelerinden ve "
        "denemelerinden çıkan notlar ve sonuçlar.",
        "Writing by Emre Özaydın on Python, Django, Linux servers and security: notes and results from his own "
        "projects, experiments and the servers he runs.",
    ),
    "seo.desc.contact": (
        "Emre Özaydın'a e-postayla ya da bu sayfadaki formla ulaşabilirsin. Doğu Akdeniz Üniversitesi'nde "
        "bilişim sistemleri öğrencisi ve uzun dönem staja açık.",
        "Contact Emre Özaydın by email or with the form on this page. He is an IT student at Eastern "
        "Mediterranean University and open to a long-term internship.",
    ),
    # Proje ve yazı açıklamasının (kendi özeti) sonuna, 160 karaktere sığarsa eklenir.
    "seo.by.project": ("Emre Özaydın'ın projesi.", "A project by Emre Özaydın."),
    "seo.by.post": ("Emre Özaydın'ın yazısı.", "A post by Emre Özaydın."),
    "seo.job_title": ("Bilişim Sistemleri ve Teknolojileri Öğrencisi", "Information Systems and Technologies Student"),
})
