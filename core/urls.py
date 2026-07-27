from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("planos/", views.plans, name="plans"),
    path("faq/", views.faq, name="faq"),
    path("privacidade/", views.privacy, name="privacy"),
    path("termos/", views.terms, name="terms"),
]
