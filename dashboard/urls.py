from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.home, name="home"),
    path("estatisticas/", views.admin_stats, name="admin_stats"),
    path("liberar-pagamento/<int:user_id>/", views.approve_payment, name="approve_payment"),
]
