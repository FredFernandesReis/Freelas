from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import ContratanteProfile, FreelancerProfile, User


@receiver(post_save, sender=User)
def ensure_profile(sender, instance, created, **kwargs):
    if not created:
        return
    if instance.role == User.Role.FREELANCER:
        FreelancerProfile.objects.get_or_create(user=instance)
    elif instance.role == User.Role.CONTRATANTE:
        ContratanteProfile.objects.get_or_create(user=instance)
