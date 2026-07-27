from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from .models import Notification


def notify_user(user, title, message, ntype="system", link=""):
    """Cria notificação e envia via Channels em tempo real."""
    n = Notification.objects.create(
        user=user,
        title=title,
        message=message,
        ntype=ntype,
        link=link,
    )
    channel_layer = get_channel_layer()
    if channel_layer:
        try:
            async_to_sync(channel_layer.group_send)(
                f"notifications_{user.pk}",
                {
                    "type": "notify",
                    "notification": {
                        "id": n.pk,
                        "title": n.title,
                        "message": n.message,
                        "ntype": n.ntype,
                        "link": n.link,
                        "created_at": n.created_at.strftime("%d/%m %H:%M"),
                    },
                },
            )
        except Exception:
            pass
    return n
