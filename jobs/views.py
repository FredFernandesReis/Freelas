from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from notifications.services import notify_user

from .forms import ApplicationForm, JobForm, JobSearchForm
from .models import Application, FavoriteJob, Job


def job_list(request):
    form = JobSearchForm(request.GET or None)
    qs = Job.objects.filter(status=Job.Status.ABERTA).select_related(
        "category", "employer", "employer__contratante_profile"
    )

    if form.is_valid():
        data = form.cleaned_data
        if data.get("q"):
            qs = qs.filter(Q(title__icontains=data["q"]) | Q(description__icontains=data["q"]))
        if data.get("category"):
            qs = qs.filter(category=data["category"])
        if data.get("modality"):
            qs = qs.filter(modality=data["modality"])

    return render(request, "jobs/list.html", {"jobs": qs[:50], "form": form})


def job_detail(request, pk):
    job = get_object_or_404(
        Job.objects.select_related("category", "employer", "employer__contratante_profile"),
        pk=pk,
    )
    already_applied = False
    if request.user.is_authenticated:
        already_applied = Application.objects.filter(job=job, freelancer=request.user).exists()

    # WhatsApp do contratante (contato principal para quem quer o freela)
    employer = job.employer
    raw_wa = ""
    if hasattr(employer, "contratante_profile") and employer.contratante_profile:
        raw_wa = employer.contratante_profile.whatsapp or ""
    if not raw_wa:
        raw_wa = employer.phone or ""
    wa_digits = "".join(c for c in raw_wa if c.isdigit())
    if wa_digits and not wa_digits.startswith("55") and len(wa_digits) <= 11:
        wa_digits = "55" + wa_digits

    from urllib.parse import quote

    wa_msg = quote(
        f"Olá! Vi o projeto “{job.title}” no FreelaPro e tenho interesse em fazer esse freela."
    )
    employer_whatsapp_link = f"https://wa.me/{wa_digits}?text={wa_msg}" if wa_digits else ""

    return render(
        request,
        "jobs/detail.html",
        {
            "job": job,
            "already_applied": already_applied,
            "employer_whatsapp_link": employer_whatsapp_link,
            "employer_name": employer.first_name or employer.email,
        },
    )


@login_required
def job_create(request):
    if not request.user.is_contratante:
        return HttpResponseForbidden("Apenas contratantes podem publicar projetos.")
    if request.method == "POST":
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.employer = request.user
            job.save()
            messages.success(request, "Serviço publicado!")
            return redirect(job.get_absolute_url())
    else:
        form = JobForm()
    return render(request, "jobs/form.html", {"form": form, "title": "Publicar serviço"})


@login_required
def job_edit(request, pk):
    job = get_object_or_404(Job, pk=pk, employer=request.user)
    if request.method == "POST":
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            form.save()
            messages.success(request, "Serviço atualizado.")
            return redirect(job.get_absolute_url())
    else:
        form = JobForm(instance=job)
    return render(request, "jobs/form.html", {"form": form, "title": "Editar serviço", "job": job})


@login_required
@require_POST
def job_close(request, pk):
    job = get_object_or_404(Job, pk=pk, employer=request.user)
    job.status = Job.Status.ENCERRADA
    job.save(update_fields=["status", "updated_at"])
    messages.info(request, "Serviço encerrado.")
    return redirect("dashboard:home")


@login_required
@require_POST
def job_delete(request, pk):
    job = get_object_or_404(Job, pk=pk, employer=request.user)
    job.delete()
    messages.success(request, "Serviço apagado.")
    return redirect("dashboard:home")


@login_required
@require_POST
def apply(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if not request.user.is_freelancer:
        return HttpResponseForbidden("Apenas freelancers podem se candidatar.")
    if not job.is_open:
        messages.error(request, "Este projeto não está mais aberto.")
        return redirect(job.get_absolute_url())
    form = ApplicationForm(request.POST)
    if form.is_valid():
        app, created = Application.objects.get_or_create(
            job=job,
            freelancer=request.user,
            defaults={"cover_letter": form.cleaned_data["cover_letter"]},
        )
        if created:
            notify_user(
                job.employer,
                title="Nova proposta",
                message=f"{request.user.first_name} enviou proposta para “{job.title}”.",
                ntype="application",
                link=f"/vagas/{job.pk}/candidatos/",
            )
            messages.success(request, "Proposta enviada!")
        else:
            messages.info(request, "Você já enviou proposta para este projeto.")
    return redirect(job.get_absolute_url())


@login_required
@require_POST
def toggle_favorite(request, pk):
    job = get_object_or_404(Job, pk=pk)
    fav, created = FavoriteJob.objects.get_or_create(user=request.user, job=job)
    if not created:
        fav.delete()
        messages.info(request, "Removido dos favoritos.")
    else:
        messages.success(request, "Adicionado aos favoritos.")
    next_url = request.POST.get("next") or job.get_absolute_url()
    return redirect(next_url)


@login_required
def my_applications(request):
    apps = Application.objects.filter(freelancer=request.user).select_related("job", "job__category")
    return render(request, "jobs/my_applications.html", {"applications": apps})


@login_required
def job_candidates(request, pk):
    job = get_object_or_404(Job, pk=pk, employer=request.user)
    apps = job.applications.select_related("freelancer", "freelancer__freelancer_profile")
    apps.filter(status=Application.Status.ENVIADA).update(status=Application.Status.VISUALIZADA)
    return render(request, "jobs/candidates.html", {"job": job, "applications": apps})
