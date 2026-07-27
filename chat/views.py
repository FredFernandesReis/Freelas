from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import User
from jobs.models import Job

from .models import Conversation, Message


@login_required
def inbox(request):
    conversations = (
        Conversation.objects.filter(participants=request.user)
        .prefetch_related("participants", "messages")
        .distinct()
    )
    items = []
    for c in conversations:
        items.append(
            {
                "conv": c,
                "other": c.other_participant(request.user),
                "last": c.last_message(),
            }
        )
    return render(request, "chat/inbox.html", {"items": items})


@login_required
def room(request, pk):
    conv = get_object_or_404(Conversation, pk=pk, participants=request.user)
    Message.objects.filter(conversation=conv).exclude(sender=request.user).filter(is_read=False).update(
        is_read=True
    )
    messages = conv.messages.select_related("sender")
    other = conv.other_participant(request.user)
    presence = getattr(other, "presence", None) if other else None
    return render(
        request,
        "chat/room.html",
        {
            "conversation": conv,
            "messages": messages,
            "other": other,
            "is_online": presence.is_online if presence else False,
        },
    )


@login_required
@require_POST
def start_chat(request, user_id):
    other = get_object_or_404(User, pk=user_id)
    if other.pk == request.user.pk:
        return HttpResponseForbidden()
    job_id = request.POST.get("job_id")
    job = Job.objects.filter(pk=job_id).first() if job_id else None
    conv, _ = Conversation.get_or_create_between(request.user, other, job=job)
    return redirect("chat:room", pk=conv.pk)


@login_required
@require_POST
def upload_attachment(request, pk):
    """Upload de imagem/PDF via HTTP; o texto vai pelo WebSocket."""
    conv = get_object_or_404(Conversation, pk=pk, participants=request.user)
    file = request.FILES.get("file")
    if not file:
        return JsonResponse({"error": "Arquivo obrigatório"}, status=400)

    name = file.name.lower()
    if name.endswith((".png", ".jpg", ".jpeg", ".gif", ".webp")):
        msg_type = Message.MsgType.IMAGE
    elif name.endswith(".pdf"):
        msg_type = Message.MsgType.PDF
    else:
        return JsonResponse({"error": "Formato não suportado. Use imagem ou PDF."}, status=400)

    if file.size > 5 * 1024 * 1024:
        return JsonResponse({"error": "Arquivo maior que 5 MB."}, status=400)

    msg = Message.objects.create(
        conversation=conv,
        sender=request.user,
        content=file.name,
        msg_type=msg_type,
        attachment=file,
    )
    return JsonResponse(
        {
            "id": msg.pk,
            "content": msg.content,
            "msg_type": msg.msg_type,
            "url": msg.attachment.url,
            "sender_id": request.user.id,
            "created_at": msg.created_at.strftime("%d/%m %H:%M"),
        }
    )
