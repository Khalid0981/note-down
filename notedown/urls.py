from django.contrib import admin
from django.db import connection
from django.http import JsonResponse
from django.urls import include, path


def health_check(request):
    """Lightweight readiness probe verifying database connectivity."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return JsonResponse({"status": "ok"})
    except Exception:
        return JsonResponse({"status": "error", "message": "Database unavailable"}, status=503)


admin.site.site_header = "NoteDown Administration"
admin.site.site_title = "NoteDown Admin"
admin.site.index_title = "Manage Users, Categories & Tasks"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health_check, name="health"),
    path("accounts/", include("accounts.urls")),
    path("", include("tasks.urls")),
]
