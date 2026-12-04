from django.db import models


class IndexNowState(models.Model):
    """`manage.py indexnow`'un son başarılı gönderim zamanı (tek satır). Herkese açık media/ yerine
    veritabanında durur."""

    last_submitted = models.DateTimeField("son gönderim", null=True, blank=True)

    class Meta:
        verbose_name = "IndexNow durumu"
        verbose_name_plural = "IndexNow durumu"

    def __str__(self):
        return f"IndexNow · {self.last_submitted or '-'}"

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]
