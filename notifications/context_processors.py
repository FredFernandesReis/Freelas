def unread_notifications(request):
    from .models import Notification

    if request.user.is_authenticated:
        return {
            "unread_notifications_count": Notification.objects.filter(
                user=request.user, is_read=False
            ).count()
        }
    return {"unread_notifications_count": 0}
