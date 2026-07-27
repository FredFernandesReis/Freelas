from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("cadastro/", views.register, name="register"),
    path("login/", views.UserLoginView.as_view(), name="login"),
    path("logout/", views.UserLogoutView.as_view(), name="logout"),
    path("perfil/", views.profile, name="profile"),
    path("ativar/<uidb64>/<token>/", views.activate, name="activate"),
    path("senha/recuperar/", views.UserPasswordResetView.as_view(), name="password_reset"),
    path("senha/enviada/", views.UserPasswordResetDoneView.as_view(), name="password_reset_done"),
    path(
        "senha/redefinir/<uidb64>/<token>/",
        views.UserPasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "senha/concluida/",
        views.UserPasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),
]
