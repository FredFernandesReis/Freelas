import json
import logging
from urllib.parse import quote

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .models import Payment, WebhookLog
from .services import (
    activate_payment,
    activate_user_subscription,
    find_user_from_mp_payment,
    get_or_create_subscription,
    get_sdk,
)

logger = logging.getLogger(__name__)


def _pix_context(user, payment=None):
    price = settings.MP_PLAN_PRICE
    wa = "".join(c for c in (settings.WHATSAPP_NUMBER or "") if c.isdigit())
    pix_key = settings.PIX_KEY or "31982435468"
    if pix_key.lower() in {"sua-chave-pix-aqui", "sua chave pix"}:
        pix_key = "31982435468"
    pix_owner = settings.PIX_OWNER_NAME or "Frederico Fernandes"
    if pix_owner.lower() in {"seu nome", "freelapro"}:
        pix_owner = "Frederico Fernandes"
    msg = (
        f"Olá! Acabei de pagar o PIX da assinatura FreelaPro (R$ {price:.2f}).\n"
        f"Nome: {user.first_name}\n"
        f"E-mail: {user.email}\n"
        f"Segue o comprovante."
    )
    wa_link = f"https://wa.me/{wa}?text={quote(msg)}" if wa else ""
    return {
        "payment": payment,
        "price": price,
        "pix_key": pix_key,
        "pix_key_type": settings.PIX_KEY_TYPE or "telefone",
        "pix_owner": pix_owner,
        "whatsapp": wa,
        "whatsapp_link": wa_link,
        "user_email": user.email,
    }


@login_required
def checkout(request):
    if request.user.has_active_subscription:
        return redirect("dashboard:home")

    sub = get_or_create_subscription(request.user)
    payment = (
        Payment.objects.filter(user=request.user, status=Payment.Status.PENDING)
        .order_by("-created_at")
        .first()
    )
    if not payment:
        from decimal import Decimal

        payment = Payment.objects.create(
            user=request.user,
            subscription=sub,
            amount=Decimal(str(settings.MP_PLAN_PRICE)),
            currency=settings.MP_PLAN_CURRENCY,
        )

    return render(request, "payments/pix.html", _pix_context(request.user, payment))


@login_required
def renew(request):
    return redirect("payments:checkout")


@login_required
@require_POST
def comprovante(request):
    """Usuário confirma que enviará/enviou o comprovante no WhatsApp."""
    get_or_create_subscription(request.user)
    return render(request, "payments/comprovante.html", _pix_context(request.user))


@login_required
@require_GET
def success(request):
    payment_id = request.GET.get("external_reference") or request.GET.get("payment_id")

    if settings.DEBUG and request.GET.get("dev") == "1" and payment_id:
        payment = get_object_or_404(Payment, pk=payment_id, user=request.user)
        if payment.status != Payment.Status.APPROVED:
            activate_payment(payment)
        return render(request, "payments/success.html", {"payment": payment})

    if request.user.has_active_subscription:
        payment = Payment.objects.filter(user=request.user, status=Payment.Status.APPROVED).first()
        return render(request, "payments/success.html", {"payment": payment})

    return redirect("payments:checkout")


@login_required
def pending(request):
    return render(request, "payments/comprovante.html", _pix_context(request.user))


@login_required
def failure(request):
    return redirect("payments:checkout")


def _process_mp_payment(mp_payment: dict) -> bool:
    status = mp_payment.get("status")
    if status != "approved":
        return False
    user, payment = find_user_from_mp_payment(mp_payment)
    if not user:
        logger.warning("Webhook MP: usuário não encontrado para payment %s", mp_payment.get("id"))
        return False
    if payment and payment.status == Payment.Status.APPROVED and user.has_active_subscription:
        return True
    activate_user_subscription(user, mp_data=mp_payment)
    return True


@csrf_exempt
@require_http_methods(["GET", "POST"])
def webhook(request):
    """Mantido para uso futuro com Mercado Pago automático."""
    try:
        body = json.loads(request.body.decode("utf-8") or "{}") if request.body else {}
    except json.JSONDecodeError:
        body = {}

    topic = (
        request.GET.get("topic")
        or request.GET.get("type")
        or body.get("type")
        or body.get("action", "")
    )
    data_id = (
        request.GET.get("id")
        or request.GET.get("data.id")
        or (body.get("data") or {}).get("id")
        or body.get("id")
    )
    topic_l = str(topic).lower()
    topic_norm = "payment" if "payment" in topic_l else topic_l

    log = WebhookLog.objects.create(
        event_type=str(topic)[:100],
        mp_id=str(data_id or "")[:100],
        payload={"query": dict(request.GET), "body": body},
    )

    try:
        sdk = get_sdk()
        if topic_norm == "payment" and data_id and sdk:
            result = sdk.payment().get(data_id)
            mp_payment = result.get("response", {}) or {}
            if mp_payment:
                _process_mp_payment(mp_payment)
        log.processed = True
        log.save(update_fields=["processed"])
    except Exception as exc:
        logger.exception("Webhook MP error")
        log.error = str(exc)
        log.save(update_fields=["error"])
        return JsonResponse({"ok": False}, status=500)

    return HttpResponse(status=200)
