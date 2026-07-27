from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.contrib.sites.shortcuts import get_current_site
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse_lazy
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.http import require_http_methods
from django_ratelimit.decorators import ratelimit

from .forms import (
    ContratanteProfileForm,
    FreelancerProfileForm,
    LoginForm,
    RegisterForm,
    UserUpdateForm,
)
from .models import User


@ratelimit(key="ip", rate="10/m", method="POST", block=True)
@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            _send_confirmation_email(request, user)
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            return redirect("payments:checkout")
    else:
        form = RegisterForm()
    return render(request, "accounts/register.html", {"form": form})


def _send_confirmation_email(request, user):
    token = default_token_generator.make_token(user)
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    domain = get_current_site(request).domain
    link = f"http://{domain}/conta/ativar/{uid}/{token}/"
    message = render_to_string(
        "accounts/email_confirm.txt",
        {"user": user, "link": link},
    )
    send_mail(
        "Confirme seu e-mail — FreelaPro",
        message,
        None,
        [user.email],
        fail_silently=True,
    )


def activate(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None
    if user and default_token_generator.check_token(user, token):
        user.email_confirmed = True
        user.save(update_fields=["email_confirmed"])
        return render(request, "accounts/activate_done.html")
    return render(request, "accounts/activate_invalid.html")


class UserLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        user = form.get_user()
        if not user.is_staff and not user.has_active_subscription:
            login(self.request, user, backend="django.contrib.auth.backends.ModelBackend")
            return redirect("payments:renew")
        return super().form_valid(form)


class UserLogoutView(LogoutView):
    next_page = reverse_lazy("core:home")
    http_method_names = ["get", "post", "options", "head"]

    def get(self, request, *args, **kwargs):
        # Permite sair pelo link da navbar (GET)
        return self.post(request, *args, **kwargs)


class UserPasswordResetView(PasswordResetView):
    template_name = "accounts/password_reset.html"
    email_template_name = "accounts/password_reset_email.txt"
    subject_template_name = "accounts/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password_reset_done")


class UserPasswordResetDoneView(PasswordResetDoneView):
    template_name = "accounts/password_reset_done.html"


class UserPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")


class UserPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "accounts/password_reset_complete.html"


@login_required
def profile(request):
    user = request.user
    user_form = UserUpdateForm(instance=user)
    if user.is_freelancer:
        profile_form = FreelancerProfileForm(instance=user.freelancer_profile)
    else:
        profile_form = ContratanteProfileForm(instance=user.contratante_profile)

    if request.method == "POST":
        user_form = UserUpdateForm(request.POST, instance=user)
        if user.is_freelancer:
            profile_form = FreelancerProfileForm(
                request.POST, request.FILES, instance=user.freelancer_profile
            )
        else:
            profile_form = ContratanteProfileForm(
                request.POST, request.FILES, instance=user.contratante_profile
            )
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            return redirect("accounts:profile")

    return render(
        request,
        "accounts/profile.html",
        {"user_form": user_form, "profile_form": profile_form},
    )
