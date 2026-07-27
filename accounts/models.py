from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    class Role(models.TextChoices):
        FREELANCER = "freelancer", "Freelancer"
        CONTRATANTE = "contratante", "Contratante"

    role = models.CharField(max_length=20, choices=Role.choices)
    phone = models.CharField("Telefone", max_length=20, blank=True)
    city = models.CharField("Cidade", max_length=100, blank=True)
    state = models.CharField("Estado", max_length=2, blank=True)
    email_confirmed = models.BooleanField(default=False)
    is_blocked = models.BooleanField("Bloqueado", default=False)
    lgpd_accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Usuário"
        verbose_name_plural = "Usuários"
        ordering = ["-date_joined"]

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    @property
    def is_freelancer(self):
        return self.role == self.Role.FREELANCER

    @property
    def is_contratante(self):
        return self.role == self.Role.CONTRATANTE

    @property
    def has_active_subscription(self):
        sub = getattr(self, "subscription", None)
        if not sub:
            return False
        return sub.is_active

    def accept_lgpd(self):
        self.lgpd_accepted_at = timezone.now()
        self.save(update_fields=["lgpd_accepted_at"])


class FreelancerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="freelancer_profile")
    photo = models.ImageField("Foto", upload_to="profiles/", blank=True, null=True)
    bio = models.TextField("Sobre mim", blank=True)
    resume = models.FileField("Currículo", upload_to="resumes/", blank=True, null=True)
    portfolio_url = models.URLField("Portfólio", blank=True)
    github = models.URLField("GitHub", blank=True)
    linkedin = models.URLField("LinkedIn", blank=True)
    whatsapp = models.CharField("WhatsApp", max_length=20, blank=True)
    skills = models.TextField("Habilidades", blank=True, help_text="Separe por vírgula")
    experience = models.TextField("Experiência", blank=True)
    is_available = models.BooleanField("Disponível", default=True)

    class Meta:
        verbose_name = "Perfil Freelancer"
        verbose_name_plural = "Perfis Freelancer"

    def __str__(self):
        return f"Perfil de {self.user}"

    def skills_list(self):
        return [s.strip() for s in self.skills.split(",") if s.strip()]


class ContratanteProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="contratante_profile")
    company_name = models.CharField("Empresa", max_length=200, blank=True)
    photo = models.ImageField("Logo/Foto", upload_to="profiles/", blank=True, null=True)
    about = models.TextField("Sobre", blank=True)
    website = models.URLField(blank=True)
    whatsapp = models.CharField("WhatsApp", max_length=20, blank=True)

    class Meta:
        verbose_name = "Perfil Contratante"
        verbose_name_plural = "Perfis Contratante"

    def __str__(self):
        return f"Perfil de {self.user}"


class AccessLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="access_logs")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    path = models.CharField(max_length=500)
    method = models.CharField(max_length=10)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Log de acesso"
        verbose_name_plural = "Logs de acesso"
        ordering = ["-created_at"]

    def __str__(self):
        who = self.user or "anônimo"
        return f"{who} — {self.method} {self.path}"
