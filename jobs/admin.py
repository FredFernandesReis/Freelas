from django.contrib import admin

from .models import Application, Category, FavoriteJob, Job


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("title", "employer", "category", "modality", "city", "state", "status", "created_at")
    list_filter = ("status", "modality", "job_type", "category", "state")
    search_fields = ("title", "description", "employer__email", "city")


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("job", "freelancer", "status", "created_at")
    list_filter = ("status",)


@admin.register(FavoriteJob)
class FavoriteJobAdmin(admin.ModelAdmin):
    list_display = ("user", "job", "created_at")
