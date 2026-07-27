from django.core.management.base import BaseCommand
from django.utils.text import slugify

from jobs.models import Category


CATEGORIES = [
    ("Desenvolvimento", "bi-code-slash"),
    ("Design", "bi-palette"),
    ("Marketing", "bi-megaphone"),
    ("Redação", "bi-pencil"),
    ("Dados", "bi-bar-chart"),
    ("Mobile", "bi-phone"),
    ("DevOps", "bi-hdd-network"),
    ("Produto", "bi-kanban"),
    ("Atendimento", "bi-headset"),
    ("Outros", "bi-grid"),
]


class Command(BaseCommand):
    help = "Cria categorias iniciais de vagas"

    def handle(self, *args, **options):
        for name, icon in CATEGORIES:
            Category.objects.get_or_create(
                slug=slugify(name),
                defaults={"name": name, "icon": icon},
            )
        self.stdout.write(self.style.SUCCESS(f"{len(CATEGORIES)} categorias OK"))
