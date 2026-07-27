from django.urls import path

from . import views

app_name = "chat"

urlpatterns = [
    path("", views.inbox, name="inbox"),
    path("<int:pk>/", views.room, name="room"),
    path("<int:pk>/anexo/", views.upload_attachment, name="upload"),
    path("iniciar/<int:user_id>/", views.start_chat, name="start"),
]
