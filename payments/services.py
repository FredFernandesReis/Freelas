"""Integração Mercado Pago — Assinatura recorrente + webhook."""
from decimal import Decimal

import mercadopago
from django.conf import settings
from django.contrib.auth import get_user_model

from .models import Payment, Subscription

User = get_user_model()


def get_sdk():
    token = settings.MP_ACCESS_TOKEN
    if not token:
        return None
    return mercadopago.SDK(token)


def get_or_create_subscription(user):
    sub, _ = Subscription.objects.get_or_create(
        user=user,
        defaults={"price": Decimal(str(settings.MP_PLAN_PRICE))},
    )
    return sub


def start_subscription_checkout(user):
    """
    Prepara pagamento local e devolve a URL do link de assinatura recorrente.
    O link fixo (mpago.la) cobra R$ 7,99/mês automaticamente.
    """
    sub = get_or_create_subscription(user)
    amount = Decimal(str(settings.MP_PLAN_PRICE))
    payment = Payment.objects.create(
        user=user,
        subscription=sub,
        amount=amount,
        currency=settings.MP_PLAN_CURRENCY,
    )

    link = getattr(settings, "MP_SUBSCRIPTION_LINK", "") or ""
    if link:
        return payment, link

    # Fallback: modo desenvolvimento sem link configurado
    if settings.DEBUG:
        return payment, f"{settings.SITE_URL}/pagamentos/sucesso/?payment_id={payment.pk}&dev=1"

    return payment, None


# Alias usado pelas views antigas
create_checkout_preference = start_subscription_checkout


def activate_user_subscription(user, mp_data: dict | None = None, days: int = 32):
    """Ativa assinatura do usuário e registra/atualiza pagamento."""
    from django.utils import timezone

    from notifications.services import notify_user

    sub = get_or_create_subscription(user)
    amount = Decimal(str(settings.MP_PLAN_PRICE))

    payment = (
        Payment.objects.filter(user=user, status=Payment.Status.PENDING)
        .order_by("-created_at")
        .first()
    )
    if not payment:
        payment = Payment.objects.create(
            user=user,
            subscription=sub,
            amount=amount,
            currency=settings.MP_PLAN_CURRENCY,
        )

    payment.status = Payment.Status.APPROVED
    payment.paid_at = timezone.now()
    payment.subscription = sub
    if mp_data:
        payment.mp_payment_id = str(mp_data.get("id", payment.mp_payment_id or ""))
        payment.mp_status_detail = mp_data.get("status_detail", "") or payment.mp_status_detail
        payment.raw_payload = mp_data
        # Guarda id da assinatura MP se vier no payload
        preapproval = (
            mp_data.get("preapproval_id")
            or (mp_data.get("metadata") or {}).get("preapproval_id")
            or ""
        )
        if preapproval:
            sub.mp_preapproval_id = str(preapproval)
    payment.save()

    sub.activate(days=days)
    if mp_data and mp_data.get("payer"):
        payer_id = (mp_data.get("payer") or {}).get("id")
        if payer_id:
            sub.mp_payer_id = str(payer_id)
            sub.save(update_fields=["mp_payer_id", "updated_at"])

    notify_user(
        user,
        title="Pagamento aprovado",
        message="Sua assinatura FreelaPro está ativa. Bom trabalho!",
        ntype="payment",
        link="/painel/",
    )
    return payment


def activate_payment(payment: Payment, mp_data: dict | None = None):
    """Compatível com o fluxo antigo (payment local já existente)."""
    return activate_user_subscription(payment.user, mp_data=mp_data)


def find_user_from_mp_payment(mp_payment: dict):
    """Resolve usuário pelo e-mail do pagador ou external_reference."""
    external_ref = mp_payment.get("external_reference")
    if external_ref:
        payment = Payment.objects.filter(pk=external_ref).select_related("user").first()
        if payment:
            return payment.user, payment

    payer = mp_payment.get("payer") or {}
    email = (payer.get("email") or "").strip().lower()
    if not email:
        # alguns payloads trazem em additional_info
        email = (
            ((mp_payment.get("additional_info") or {}).get("payer") or {}).get("email") or ""
        ).strip().lower()

    if email:
        user = User.objects.filter(email__iexact=email).first()
        if user:
            return user, None

    return None, None
