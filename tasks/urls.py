from django.urls import path

from . import views

app_name = "tasks"

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),
    path("board/", views.board_view, name="board"),
    path("tasks/new/", views.task_create_view, name="create"),
    path("tasks/clear-completed/", views.clear_completed_view, name="clear_completed"),
    path("tasks/<int:pk>/", views.task_detail_view, name="detail"),
    path("tasks/<int:pk>/edit/", views.task_update_view, name="edit"),
    path("tasks/<int:pk>/delete/", views.task_delete_view, name="delete"),
    path("tasks/<int:pk>/toggle/", views.task_toggle_view, name="toggle"),
    path("tasks/<int:pk>/status/", views.task_status_view, name="status"),
    path("categories/", views.category_list_view, name="categories"),
    path("categories/<int:pk>/delete/", views.category_delete_view, name="category_delete"),
]
