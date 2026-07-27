from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Category(models.Model):
    name = models.CharField("Nome", max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    icon = models.CharField(max_length=50, blank=True, help_text="Classe Bootstrap Icons, ex: bi-code")

    class Meta:
        verbose_name = "Categoria"
        verbose_name_plural = "Categorias"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Job(models.Model):
    class Modality(models.TextChoices):
        REMOTO = "remoto", "Remoto"
        PRESENCIAL = "presencial", "Presencial"
        HIBRIDO = "hibrido", "Híbrido"

    class JobType(models.TextChoices):
        FREELA = "freela", "Freela"
        CLT = "clt", "CLT"
        PJ = "pj", "PJ"
        ESTAGIO = "estagio", "Estágio"

    class Experience(models.TextChoices):
        JUNIOR = "junior", "Júnior"
        PLENO = "pleno", "Pleno"
        SENIOR = "senior", "Sênior"
        ESPECIALISTA = "especialista", "Especialista"

    class Status(models.TextChoices):
        RASCUNHO = "rascunho", "Rascunho"
        ABERTA = "aberta", "Aberta"
        ENCERRADA = "encerrada", "Encerrada"

    employer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="jobs"
    )
    title = models.CharField("Título", max_length=200)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="jobs")
    description = models.TextField("Descrição")
    city = models.CharField("Cidade", max_length=100, blank=True)
    state = models.CharField("Estado", max_length=2, blank=True)
    modality = models.CharField(max_length=20, choices=Modality.choices, default=Modality.REMOTO)
    salary_min = models.DecimalField("Salário mín.", max_digits=12, decimal_places=2, null=True, blank=True)
    salary_max = models.DecimalField("Salário máx.", max_digits=12, decimal_places=2, null=True, blank=True)
    job_type = models.CharField("Tipo", max_length=20, choices=JobType.choices, default=JobType.FREELA)
    experience = models.CharField(max_length=20, choices=Experience.choices, default=Experience.PLENO)
    benefits = models.TextField("Benefícios", blank=True)
    deadline = models.DateField("Data limite", null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ABERTA)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Serviço / Freela"
        verbose_name_plural = "Serviços / Freelas"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("jobs:detail", kwargs={"pk": self.pk})

    @property
    def is_open(self):
        if self.status != self.Status.ABERTA:
            return False
        if self.deadline and self.deadline < timezone.localdate():
            return False
        return True

    def salary_display(self):
        if self.salary_min:
            valor = f"{self.salary_min:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
            return f"R$ {valor} / diária"
        return "Diária a combinar"

class Application(models.Model):
    class Status(models.TextChoices):
        ENVIADA = "enviada", "Enviada"
        VISUALIZADA = "visualizada", "Visualizada"
        ACEITA = "aceita", "Aceita"
        RECUSADA = "recusada", "Recusada"

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    freelancer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="applications"
    )
    cover_letter = models.TextField("Carta de apresentação", blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ENVIADA)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Candidatura"
        verbose_name_plural = "Candidaturas"
        unique_together = ("job", "freelancer")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.freelancer} → {self.job}"


class FavoriteJob(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Vaga favorita"
        verbose_name_plural = "Vagas favoritas"
        unique_together = ("user", "job")

    def __str__(self):
        return f"{self.user} ♥ {self.job}"
