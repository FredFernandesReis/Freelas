from django.urls import path

from . import views

app_name = "jobs"

urlpatterns = [
    path("", views.job_list, name="list"),
    path("nova/", views.job_create, name="create"),
    path("minhas-candidaturas/", views.my_applications, name="my_applications"),
    path("<int:pk>/", views.job_detail, name="detail"),
    path("<int:pk>/editar/", views.job_edit, name="edit"),
    path("<int:pk>/encerrar/", views.job_close, name="close"),
    path("<int:pk>/apagar/", views.job_delete, name="delete"),
    path("<int:pk>/candidatar/", views.apply, name="apply"),
    path("<int:pk>/favoritar/", views.toggle_favorite, name="favorite"),
    path("<int:pk>/candidatos/", views.job_candidates, name="candidates"),
]