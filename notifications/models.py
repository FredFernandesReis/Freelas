from django.conf import settings
from django.db import models


class Notification(models.Model):
    class NType(models.TextChoices):
        JOB = "job", "Nova vaga"
        APPLICATION = "application", "Candidatura"
        MESSAGE = "message", "Mensagem"
        PAYMENT = "payment", "Pagamento"
        SUBSCRIPTION = "subscription", "Assinatura"
        SYSTEM = "system", "Sistema"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=200)
    message = models.TextField()
    ntype = models.CharField(max_length=20, choices=NType.choices, default=NType.SYSTEM)
    link = models.CharField(max_length=500, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Notificação"
        verbose_name_plural = "Notificações"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user}: {self.title}"
