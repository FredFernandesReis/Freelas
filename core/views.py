from django.conf import settings
from django.shortcuts import render

from jobs.models import Job
from payments.models import Payment


def home(request):
    stats = {
        "jobs": Job.objects.filter(status=Job.Status.ABERTA).count(),
        "freelancers": 0,
        "contratantes": 0,
    }
    try:
        from accounts.models import User

        stats["freelancers"] = User.objects.filter(role=User.Role.FREELANCER, is_active=True).count()
        stats["contratantes"] = User.objects.filter(role=User.Role.CONTRATANTE, is_active=True).count()
    except Exception:
        pass
    return render(request, "core/home.html", {"stats": stats, "price": settings.MP_PLAN_PRICE})


def plans(request):
    return render(request, "core/plans.html", {"price": settings.MP_PLAN_PRICE})


def faq(request):
    return render(request, "core/faq.html")


def privacy(request):
    return render(request, "core/privacy.html")


def terms(request):
    return render(request, "core/terms.html")
