import json
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from jobs.models import Application, Job
from payments.models import Payment, Subscription
from payments.services import activate_user_subscription


class DecimalEncoder(DjangoJSONEncoder):
    def default(self, o):
        if isinstance(o, Decimal):
            return float(o)
        return super().default(o)


@login_required
def home(request):
    user = request.user
    if user.is_freelancer:
        return freelancer_dashboard(request)
    return contratante_dashboard(request)


def freelancer_dashboard(request):
    user = request.user
    open_jobs = Job.objects.filter(status=Job.Status.ABERTA).count()
    ctx = {
        "open_jobs": open_jobs,
    }
    return render(request, "dashboard/freelancer.html", ctx)


def contratante_dashboard(request):
    user = request.user
    jobs = Job.objects.filter(employer=user).annotate(apps=Count("applications"))
    total_apps = Application.objects.filter(job__employer=user).count()
    open_count = jobs.filter(status=Job.Status.ABERTA).count()
    ctx = {
        "jobs": jobs[:20],
        "total_jobs": jobs.count(),
        "open_count": open_count,
        "total_apps": total_apps,
    }
    return render(request, "dashboard/contratante.html", ctx)


@login_required
def admin_stats(request):
    """Painel de estatísticas para staff."""
    if not request.user.is_staff:
        from django.http import HttpResponseForbidden

        return HttpResponseForbidden()

    from accounts.models import User

    now = timezone.now()
    year_start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)

    monthly = (
        Payment.objects.filter(status=Payment.Status.APPROVED, paid_at__gte=year_start)
        .annotate(month=TruncMonth("paid_at"))
        .values("month")
        .annotate(total=Sum("amount"), count=Count("id"))
        .order_by("month")
    )
    revenue_year = (
        Payment.objects.filter(status=Payment.Status.APPROVED, paid_at__gte=year_start).aggregate(
            t=Sum("amount")
        )["t"]
        or 0
    )
    revenue_month = (
        Payment.objects.filter(
            status=Payment.Status.APPROVED,
            paid_at__year=now.year,
            paid_at__month=now.month,
        ).aggregate(t=Sum("amount"))["t"]
        or 0
    )

    monthly_list = [
        {"month": (m["month"].strftime("%Y-%m") if m["month"] else ""), "total": float(m["total"] or 0)}
        for m in monthly
    ]

    active_ids = Subscription.objects.filter(
        status=Subscription.Status.ACTIVE,
        expires_at__gte=now,
    ).values_list("user_id", flat=True)
    pending_users = (
        User.objects.filter(is_active=True, is_staff=False, is_superuser=False)
        .exclude(id__in=active_ids)
        .order_by("-date_joined")[:40]
    )
    pending_payments = (
        Payment.objects.filter(status=Payment.Status.PENDING)
        .select_related("user")
        .order_by("-created_at")[:30]
    )

    ctx = {
        "users_active": User.objects.filter(is_active=True, is_blocked=False).count(),
        "freelancers": User.objects.filter(role=User.Role.FREELANCER).count(),
        "contratantes": User.objects.filter(role=User.Role.CONTRATANTE).count(),
        "subs_active": Subscription.objects.filter(status=Subscription.Status.ACTIVE).count(),
        "jobs_open": Job.objects.filter(status=Job.Status.ABERTA).count(),
        "jobs_total": Job.objects.count(),
        "revenue_month": revenue_month,
        "revenue_year": revenue_year,
        "monthly_json": json.dumps(monthly_list, cls=DecimalEncoder),
        "payments_recent": Payment.objects.select_related("user").order_by("-created_at")[:15],
        "pending_users": pending_users,
        "pending_payments": pending_payments,
    }
    return render(request, "dashboard/admin_stats.html", ctx)


@login_required
@require_POST
def approve_payment(request, user_id):
    """Admin libera assinatura após confirmar o PIX."""
    if not request.user.is_staff:
        from django.http import HttpResponseForbidden

        return HttpResponseForbidden()

    from accounts.models import User

    user = get_object_or_404(User, pk=user_id)
    activate_user_subscription(user, days=30)
    messages.success(
        request,
        f"Pagamento confirmado: {user.first_name or user.email} liberado por 30 dias.",
    )
    return redirect("dashboard:admin_stats")
