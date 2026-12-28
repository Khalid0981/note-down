from django.contrib import admin

from .models import Category, Task


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "color", "user", "created_at")
    list_filter = ("color", "created_at")
    search_fields = ("name", "user__email", "user__username")


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "status", "priority", "category", "due_date", "created_at")
    list_filter = ("status", "priority", "due_date", "created_at")
    search_fields = ("title", "description", "user__email", "user__username")
    autocomplete_fields = ("user",)
    readonly_fields = ("completed_at", "created_at", "updated_at")
    date_hierarchy = "created_at"
