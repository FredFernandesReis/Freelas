from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import AccessLog, ContratanteProfile, FreelancerProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("email", "first_name", "role", "city", "state", "is_blocked", "is_active", "date_joined")
    list_filter = ("role", "is_blocked", "is_active", "state")
    search_fields = ("email", "first_name", "phone", "city")
    ordering = ("-date_joined",)
    actions = ["block_users", "unblock_users"]

    fieldsets = BaseUserAdmin.fieldsets + (
        ("FreelaPro", {"fields": ("role", "phone", "city", "state", "email_confirmed", "is_blocked", "lgpd_accepted_at")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        (None, {"fields": ("role", "email", "phone", "city", "state")}),
    )

    @admin.action(description="Bloquear usuários selecionados")
    def block_users(self, request, queryset):
        queryset.update(is_blocked=True)

    @admin.action(description="Desbloquear usuários selecionados")
    def unblock_users(self, request, queryset):
        queryset.update(is_blocked=False)


@admin.register(FreelancerProfile)
class FreelancerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "is_available", "whatsapp")
    search_fields = ("user__email", "user__first_name", "skills")


@admin.register(ContratanteProfile)
class ContratanteProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "company_name", "whatsapp")
    search_fields = ("user__email", "company_name")


@admin.register(AccessLog)
class AccessLogAdmin(admin.ModelAdmin):
    list_display = ("user", "method", "path", "ip_address", "created_at")
    list_filter = ("method", "created_at")
    search_fields = ("user__email", "path", "ip_address")
    readonly_fields = ("user", "ip_address", "path", "method", "user_agent", "created_at")
