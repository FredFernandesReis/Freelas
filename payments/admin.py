from django.contrib import admin, messages
from django.utils import timezone

from .models import Payment, Subscription, WebhookLog
from .services import activate_user_subscription


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "status", "price", "started_at", "expires_at")
    list_filter = ("status",)
    search_fields = ("user__email", "user__first_name")
    actions = ["ativar_30_dias", "marcar_expirada"]

    @admin.action(description="✅ Ativar assinatura (30 dias) — após receber PIX")
    def ativar_30_dias(self, request, queryset):
        for sub in queryset:
            activate_user_subscription(sub.user, days=30)
        self.message_user(request, f"{queryset.count()} assinatura(s) ativada(s).", messages.SUCCESS)

    @admin.action(description="Marcar como expirada")
    def marcar_expirada(self, request, queryset):
        queryset.update(status=Subscription.Status.EXPIRED)
        self.message_user(request, "Assinaturas expiradas.", messages.WARNING)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "amount", "status", "paid_at", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("user__email", "user__first_name")
    readonly_fields = ("raw_payload",)
    actions = ["aprovar_e_ativar"]

    @admin.action(description="✅ Aprovar PIX e ativar conta (30 dias)")
    def aprovar_e_ativar(self, request, queryset):
        count = 0
        for payment in queryset.select_related("user"):
            activate_user_subscription(payment.user, days=30)
            count += 1
        self.message_user(request, f"{count} pagamento(s) aprovado(s) e conta(s) liberada(s).", messages.SUCCESS)


@admin.register(WebhookLog)
class WebhookLogAdmin(admin.ModelAdmin):
    list_display = ("event_type", "mp_id", "processed", "created_at")
    list_filter = ("processed", "event_type")
    readonly_fields = ("payload", "error")
