import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Case, Count, IntegerField, Q, Value, When
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import CategoryForm, TaskForm
from .models import Category, Task
from .services import get_task_stats


def _safe_next_url(request, fallback: str) -> str:
    next_url = request.POST.get("next", "").strip()
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return fallback


def _is_ajax(request) -> bool:
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in request.headers.get("Accept", "")
    )


def _priority_order_annotation():
    return Case(
        When(priority=Task.Priority.URGENT, then=Value(4)),
        When(priority=Task.Priority.HIGH, then=Value(3)),
        When(priority=Task.Priority.MEDIUM, then=Value(2)),
        When(priority=Task.Priority.LOW, then=Value(1)),
        default=Value(0),
        output_field=IntegerField(),
    )


@login_required
def dashboard_view(request):
    tasks_qs = Task.objects.filter(user=request.user).select_related("category")
    categories = Category.objects.filter(user=request.user).annotate(
        task_count=Count("tasks")
    )

    # Read filter/sort parameters cleanly
    search_query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()
    priority_filter = request.GET.get("priority", "").strip()
    category_filter = request.GET.get("category", "").strip()
    due_filter = request.GET.get("due", "").strip()
    sort_by = request.GET.get("sort", "newest").strip()

    today = timezone.localdate()

    if search_query:
        tasks_qs = tasks_qs.filter(
            Q(title__icontains=search_query) | Q(description__icontains=search_query)
        )

    if status_filter in Task.Status.values:
        tasks_qs = tasks_qs.filter(status=status_filter)

    if priority_filter in Task.Priority.values:
        tasks_qs = tasks_qs.filter(priority=priority_filter)

    if category_filter == "none":
        tasks_qs = tasks_qs.filter(category__isnull=True)
    elif category_filter.isdigit():
        tasks_qs = tasks_qs.filter(category_id=int(category_filter))

    if due_filter == "overdue":
        tasks_qs = tasks_qs.filter(due_date__lt=today).exclude(
            status=Task.Status.COMPLETED
        )
    elif due_filter == "today":
        tasks_qs = tasks_qs.filter(due_date=today).exclude(
            status=Task.Status.COMPLETED
        )
    elif due_filter == "upcoming":
        tasks_qs = tasks_qs.filter(due_date__gt=today).exclude(
            status=Task.Status.COMPLETED
        )

    if sort_by == "due_soon":
        tasks_qs = tasks_qs.order_by(
            Case(
                When(due_date__isnull=True, then=Value(1)),
                default=Value(0),
                output_field=IntegerField(),
            ),
            "due_date",
            "-created_at",
        )
    elif sort_by == "priority":
        tasks_qs = tasks_qs.annotate(p_weight=_priority_order_annotation()).order_by(
            "-p_weight", "due_date", "-created_at"
        )
    elif sort_by == "updated":
        tasks_qs = tasks_qs.order_by("-updated_at")
    elif sort_by == "title":
        tasks_qs = tasks_qs.order_by("title")
    else:
        sort_by = "newest"
        tasks_qs = tasks_qs.order_by("-created_at")

    has_active_filters = any(
        [search_query, status_filter, priority_filter, category_filter, due_filter]
    )

    paginator = Paginator(tasks_qs, 9)
    page_obj = paginator.get_page(request.GET.get("page"))

    stats = get_task_stats(request.user)

    return render(
        request,
        "tasks/dashboard.html",
        {
            "page_obj": page_obj,
            "tasks": page_obj.object_list,
            "stats": stats,
            "categories": categories,
            "search_query": search_query,
            "status_filter": status_filter,
            "priority_filter": priority_filter,
            "category_filter": category_filter,
            "due_filter": due_filter,
            "sort_by": sort_by,
            "has_active_filters": has_active_filters,
            "status_choices": Task.Status.choices,
            "priority_choices": Task.Priority.choices,
        },
    )


@login_required
def board_view(request):
    """Responsive 3-column Kanban board view grouped by task status."""
    tasks_qs = (
        Task.objects.filter(user=request.user)
        .select_related("category")
        .annotate(p_weight=_priority_order_annotation())
    )

    search_query = request.GET.get("q", "").strip()
    priority_filter = request.GET.get("priority", "").strip()
    category_filter = request.GET.get("category", "").strip()

    if search_query:
        tasks_qs = tasks_qs.filter(
            Q(title__icontains=search_query) | Q(description__icontains=search_query)
        )
    if priority_filter in Task.Priority.values:
        tasks_qs = tasks_qs.filter(priority=priority_filter)
    if category_filter.isdigit():
        tasks_qs = tasks_qs.filter(category_id=int(category_filter))

    tasks_list = list(tasks_qs.order_by("-p_weight", "due_date", "-created_at"))
    columns = [
        {
            "status": Task.Status.TODO,
            "label": "To Do",
            "icon": "bi-circle",
            "accent": "secondary",
            "tasks": [t for t in tasks_list if t.status == Task.Status.TODO],
        },
        {
            "status": Task.Status.IN_PROGRESS,
            "label": "In Progress",
            "icon": "bi-hourglass-split",
            "accent": "primary",
            "tasks": [t for t in tasks_list if t.status == Task.Status.IN_PROGRESS],
        },
        {
            "status": Task.Status.COMPLETED,
            "label": "Completed",
            "icon": "bi-check-circle-fill",
            "accent": "success",
            "tasks": [t for t in tasks_list if t.status == Task.Status.COMPLETED],
        },
    ]

    return render(
        request,
        "tasks/board.html",
        {
            "columns": columns,
            "stats": get_task_stats(request.user),
            "categories": Category.objects.filter(user=request.user),
            "search_query": search_query,
            "priority_filter": priority_filter,
            "category_filter": category_filter,
            "priority_choices": Task.Priority.choices,
        },
    )


@login_required
def task_detail_view(request, pk: int):
    task = get_object_or_404(
        Task.objects.select_related("category"),
        pk=pk,
        user=request.user,
    )
    return render(
        request,
        "tasks/task_detail.html",
        {
            "task": task,
            "status_choices": Task.Status.choices,
        },
    )


@login_required
def task_create_view(request):
    initial = {}
    preset_status = request.GET.get("status", "").strip()
    if preset_status in Task.Status.values:
        initial["status"] = preset_status
    preset_category = request.GET.get("category", "").strip()
    if preset_category.isdigit():
        if Category.objects.filter(user=request.user, pk=int(preset_category)).exists():
            initial["category"] = int(preset_category)

    if request.method == "POST":
        form = TaskForm(request.POST, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.user = request.user
            task.save()
            messages.success(request, f'Task "{task.title}" created successfully.')
            if request.POST.get("next") == "board":
                return redirect("tasks:board")
            return redirect("tasks:dashboard")
    else:
        form = TaskForm(user=request.user, initial=initial)

    return render(
        request,
        "tasks/task_form.html",
        {
            "form": form,
            "is_edit": False,
            "next_target": request.GET.get("next", ""),
        },
    )


@login_required
def task_update_view(request, pk: int):
    task = get_object_or_404(Task, pk=pk, user=request.user)

    if request.method == "POST":
        form = TaskForm(request.POST, instance=task, user=request.user)
        if form.is_valid():
            task = form.save()
            messages.success(request, f'Task "{task.title}" updated successfully.')
            return redirect("tasks:detail", pk=task.pk)
    else:
        form = TaskForm(instance=task, user=request.user)

    return render(
        request,
        "tasks/task_form.html",
        {
            "form": form,
            "task": task,
            "is_edit": True,
        },
    )


@require_POST
@login_required
def task_delete_view(request, pk: int):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    title = task.title
    task.delete()
    messages.success(request, f'Task "{title}" has been deleted.')
    if request.POST.get("next") == "board":
        return redirect("tasks:board")
    return redirect("tasks:dashboard")


@require_POST
@login_required
def task_toggle_view(request, pk: int):
    """Toggle a task between Completed and To Do (AJAX JSON + HTML fallback)."""
    task = get_object_or_404(Task, pk=pk, user=request.user)
    if task.status == Task.Status.COMPLETED:
        task.status = Task.Status.TODO
    else:
        task.status = Task.Status.COMPLETED
    task.save(update_fields=["status", "completed_at", "updated_at"])

    if _is_ajax(request):
        return JsonResponse(
            {
                "ok": True,
                "task_id": task.pk,
                "status": task.status,
                "status_label": task.get_status_display(),
                "status_badge_class": task.status_badge_class,
                "is_completed": task.is_completed,
                "is_overdue": task.is_overdue,
                "stats": get_task_stats(request.user),
            }
        )

    messages.success(
        request,
        f'Marked "{task.title}" as {task.get_status_display()}.',
    )
    return redirect(_safe_next_url(request, "tasks:dashboard"))


@require_POST
@login_required
def task_status_view(request, pk: int):
    """Set an explicit status on a task (used by Kanban drag-and-drop and detail actions)."""
    task = get_object_or_404(Task, pk=pk, user=request.user)

    new_status = request.POST.get("status", "").strip()
    if not new_status and request.content_type == "application/json":
        try:
            payload = json.loads(request.body.decode("utf-8"))
            new_status = str(payload.get("status", "")).strip()
        except (ValueError, UnicodeDecodeError):
            new_status = ""

    if new_status not in Task.Status.values:
        if _is_ajax(request):
            return JsonResponse({"ok": False, "error": "Invalid status."}, status=400)
        messages.error(request, "Invalid status selected.")
        return redirect("tasks:detail", pk=task.pk)

    task.status = new_status
    task.save(update_fields=["status", "completed_at", "updated_at"])

    if _is_ajax(request):
        return JsonResponse(
            {
                "ok": True,
                "task_id": task.pk,
                "status": task.status,
                "status_label": task.get_status_display(),
                "is_completed": task.is_completed,
                "is_overdue": task.is_overdue,
                "stats": get_task_stats(request.user),
            }
        )

    messages.success(
        request,
        f'Moved "{task.title}" to {task.get_status_display()}.',
    )
    next_url = request.POST.get("next", "").strip()
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect("tasks:detail", pk=task.pk)


@require_POST
@login_required
def clear_completed_view(request):
    deleted_count, _ = Task.objects.filter(
        user=request.user, status=Task.Status.COMPLETED
    ).delete()
    if deleted_count:
        label = "task" if deleted_count == 1 else "tasks"
        messages.success(request, f"Cleared {deleted_count} completed {label}.")
    else:
        messages.info(request, "There are no completed tasks to clear.")
    return redirect("tasks:dashboard")


@login_required
def category_list_view(request):
    if request.method == "POST":
        form = CategoryForm(request.POST, user=request.user)
        if form.is_valid():
            category = form.save(commit=False)
            category.user = request.user
            category.save()
            messages.success(request, f'Category "{category.name}" created.')
            return redirect("tasks:categories")
    else:
        form = CategoryForm(user=request.user)

    categories = Category.objects.filter(user=request.user).annotate(
        task_count=Count("tasks"),
        open_count=Count("tasks", filter=~Q(tasks__status=Task.Status.COMPLETED)),
    )

    return render(
        request,
        "tasks/category_list.html",
        {
            "form": form,
            "categories": categories,
        },
    )


@require_POST
@login_required
def category_delete_view(request, pk: int):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    name = category.name
    category.delete()
    messages.success(
        request,
        f'Category "{name}" deleted. Any tasks using it were kept without a category.',
    )
    return redirect("tasks:categories")
