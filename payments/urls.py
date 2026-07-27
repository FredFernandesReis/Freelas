from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("checkout/", views.checkout, name="checkout"),
    path("renovar/", views.renew, name="renew"),
    path("comprovante/", views.comprovante, name="comprovante"),
    path("sucesso/", views.success, name="success"),
    path("pendente/", views.pending, name="pending"),
    path("falha/", views.failure, name="failure"),
    path("webhook/", views.webhook, name="webhook"),
]
