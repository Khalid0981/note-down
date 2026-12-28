from django.db.models import Count, Q
from django.utils import timezone

from .models import Category, Task

DEFAULT_CATEGORIES = [
    ("Work", "#4f46e5"),
    ("Personal", "#0d9488"),
    ("Errands", "#d97706"),
]


def get_task_stats(user) -> dict:
    """Compute summary counts for a user in a single aggregated PostgreSQL query."""
    today = timezone.localdate()
    agg = Task.objects.filter(user=user).aggregate(
        total=Count("id"),
        todo=Count("id", filter=Q(status=Task.Status.TODO)),
        in_progress=Count("id", filter=Q(status=Task.Status.IN_PROGRESS)),
        completed=Count("id", filter=Q(status=Task.Status.COMPLETED)),
        overdue=Count(
            "id",
            filter=Q(due_date__lt=today) & ~Q(status=Task.Status.COMPLETED),
        ),
        due_today=Count(
            "id",
            filter=Q(due_date=today) & ~Q(status=Task.Status.COMPLETED),
        ),
    )
    total = agg["total"] or 0
    completed = agg["completed"] or 0
    agg["completion_rate"] = round((completed / total) * 100) if total else 0
    return agg


def ensure_default_categories(user) -> None:
    """Seed friendly starter categories when a brand-new user registers."""
    if Category.objects.filter(user=user).exists():
        return
    Category.objects.bulk_create(
        [Category(user=user, name=name, color=color) for name, color in DEFAULT_CATEGORIES]
    )
