from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils import timezone

from .models import ContratanteProfile, FreelancerProfile, User

# FreelaPro focado em Belo Horizonte / MG
DEFAULT_CITY = "Belo Horizonte"
DEFAULT_STATE = "MG"
BH_CITY_CHOICES = [
    ("Belo Horizonte", "Belo Horizonte"),
]
BH_STATE_CHOICES = [
    ("MG", "Minas Gerais"),
]


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(label="Nome", max_length=150)
    email = forms.EmailField(label="E-mail")
    phone = forms.CharField(label="Telefone / WhatsApp", max_length=20)
    city = forms.ChoiceField(label="Cidade", choices=BH_CITY_CHOICES, initial=DEFAULT_CITY)
    state = forms.ChoiceField(label="Estado", choices=BH_STATE_CHOICES, initial=DEFAULT_STATE)
    role = forms.ChoiceField(
        label="Eu sou",
        choices=User.Role.choices,
        widget=forms.RadioSelect,
    )
    lgpd = forms.BooleanField(
        label="Li e aceito a Política de Privacidade (LGPD)",
        required=True,
    )

    class Meta:
        model = User
        fields = ("first_name", "email", "phone", "city", "state", "role", "password1", "password2")

    def clean_email(self):
        email = self.cleaned_data["email"].lower().strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Já existe uma conta com este e-mail.")
        return email

    def clean_city(self):
        return DEFAULT_CITY

    def clean_state(self):
        return DEFAULT_STATE

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["email"].lower()
        user.email = self.cleaned_data["email"].lower()
        user.first_name = self.cleaned_data["first_name"]
        user.phone = self.cleaned_data["phone"]
        user.city = DEFAULT_CITY
        user.state = DEFAULT_STATE
        user.role = self.cleaned_data["role"]
        user.lgpd_accepted_at = timezone.now()
        if commit:
            user.save()
            if user.is_freelancer and hasattr(user, "freelancer_profile"):
                user.freelancer_profile.whatsapp = user.phone
                user.freelancer_profile.save(update_fields=["whatsapp"])
            elif user.is_contratante and hasattr(user, "contratante_profile"):
                user.contratante_profile.whatsapp = user.phone
                user.contratante_profile.save(update_fields=["whatsapp"])
        return user


class LoginForm(AuthenticationForm):
    username = forms.EmailField(label="E-mail", widget=forms.EmailInput(attrs={"autofocus": True}))

    error_messages = {
        "invalid_login": "E-mail ou senha incorretos.",
        "inactive": "Esta conta está inativa.",
    }

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.is_blocked:
            raise forms.ValidationError(
                "Sua conta foi bloqueada. Entre em contato com o suporte.", code="blocked"
            )


class FreelancerProfileForm(forms.ModelForm):
    class Meta:
        model = FreelancerProfile
        fields = (
            "photo",
            "bio",
            "resume",
            "portfolio_url",
            "github",
            "linkedin",
            "whatsapp",
            "skills",
            "experience",
            "is_available",
        )


class ContratanteProfileForm(forms.ModelForm):
    class Meta:
        model = ContratanteProfile
        fields = ("company_name", "photo", "about", "website", "whatsapp")


class UserUpdateForm(forms.ModelForm):
    city = forms.ChoiceField(label="Cidade", choices=BH_CITY_CHOICES)
    state = forms.ChoiceField(label="Estado", choices=BH_STATE_CHOICES)

    class Meta:
        model = User
        fields = ("first_name", "phone", "city", "state")

    def clean_city(self):
        return DEFAULT_CITY

    def clean_state(self):
        return DEFAULT_STATE
