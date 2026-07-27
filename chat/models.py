from django.conf import settings
from django.db import models


class Conversation(models.Model):
    participants = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="conversations")
    job = models.ForeignKey(
        "jobs.Job", on_delete=models.SET_NULL, null=True, blank=True, related_name="conversations"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Conversa"
        verbose_name_plural = "Conversas"
        ordering = ["-updated_at"]

    def __str__(self):
        names = ", ".join(u.first_name or u.email for u in self.participants.all()[:3])
        return f"Conversa: {names}"

    def other_participant(self, user):
        return self.participants.exclude(pk=user.pk).first()

    def last_message(self):
        return self.messages.order_by("-created_at").first()

    @classmethod
    def get_or_create_between(cls, user_a, user_b, job=None):
        qs = cls.objects.filter(participants=user_a).filter(participants=user_b)
        if job:
            qs = qs.filter(job=job)
        conv = qs.first()
        if conv:
            return conv, False
        conv = cls.objects.create(job=job)
        conv.participants.add(user_a, user_b)
        return conv, True


class Message(models.Model):
    class MsgType(models.TextChoices):
        TEXT = "text", "Texto"
        IMAGE = "image", "Imagem"
        PDF = "pdf", "PDF"

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="messages_sent")
    content = models.TextField(blank=True)
    msg_type = models.CharField(max_length=10, choices=MsgType.choices, default=MsgType.TEXT)
    attachment = models.FileField(upload_to="chat/", blank=True, null=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Mensagem"
        verbose_name_plural = "Mensagens"
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.sender}: {self.content[:40]}"


class UserPresence(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="presence")
    is_online = models.BooleanField(default=False)
    last_seen = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user} — {'online' if self.is_online else 'offline'}"
