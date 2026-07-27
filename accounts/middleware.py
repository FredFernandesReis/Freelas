from django.conf import settings
from django.shortcuts import redirect
from django.urls import Resolver404, resolve
from django.utils.deprecation import MiddlewareMixin

from .models import AccessLog


class SubscriptionRequiredMiddleware(MiddlewareMixin):
    """Bloqueia acesso ao sistema sem assinatura ativa."""

    def process_view(self, request, view_func, view_args, view_kwargs):
        if not request.user.is_authenticated:
            return None
        if request.user.is_staff or request.user.is_superuser:
            return None
        if request.user.is_blocked:
            from django.contrib.auth import logout

            logout(request)
            return redirect("accounts:login")

        try:
            match = resolve(request.path_info)
            url_name = f"{match.namespace}:{match.url_name}" if match.namespace else match.url_name
        except Resolver404:
            return None

        exempt = getattr(settings, "SUBSCRIPTION_EXEMPT_URL_NAMES", set())
        if url_name in exempt or request.path.startswith("/admin/"):
            return None

        if not request.user.has_active_subscription:
            return redirect("payments:renew")
        return None


class AccessLogMiddleware(MiddlewareMixin):
    """Registra acessos autenticados (LGPD / auditoria)."""

    SKIP_PREFIXES = ("/static/", "/media/", "/admin/jsi18n/")

    def process_request(self, request):
        if any(request.path.startswith(p) for p in self.SKIP_PREFIXES):
            return None
        if not request.user.is_authenticated:
            return None
        # Evita spam em polling/websocket upgrades
        if request.headers.get("X-Requested-With") == "XMLHttpRequest" and request.method == "GET":
            return None
        ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get("REMOTE_ADDR")
        AccessLog.objects.create(
            user=request.user if request.user.is_authenticated else None,
            ip_address=ip or None,
            path=request.path[:500],
            method=request.method,
            user_agent=request.META.get("HTTP_USER_AGENT", "")[:1000],
        )
        return None
