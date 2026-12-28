import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, Task

User = get_user_model()


class TaskManagerTests(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(
            username="user_a", email="a@example.com", password="Password123!"
        )
        self.user_b = User.objects.create_user(
            username="user_b", email="b@example.com", password="Password123!"
        )
        self.cat_work = Category.objects.create(user=self.user_a, name="Work", color="#4f46e5")
        self.cat_other = Category.objects.create(user=self.user_b, name="Private", color="#dc2626")
        self.task_a = Task.objects.create(
            user=self.user_a,
            category=self.cat_work,
            title="Ship NoteDown v1",
            description="Deploy Django + PostgreSQL app",
            status=Task.Status.TODO,
            priority=Task.Priority.HIGH,
            due_date=timezone.localdate() - timedelta(days=1),
        )
        self.task_b = Task.objects.create(
            user=self.user_b,
            category=self.cat_other,
            title="User B secret task",
            status=Task.Status.TODO,
        )

    def test_health_check_endpoint(self):
        res = self.client.get(reverse("health"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "ok"})

    def test_anonymous_user_redirected_to_login(self):
        for name in ("tasks:dashboard", "tasks:board", "tasks:create", "tasks:categories"):
            res = self.client.get(reverse(name))
            self.assertRedirects(res, f"{reverse('accounts:login')}?next={reverse(name)}")

    def test_user_cannot_access_another_users_task_or_category(self):
        self.client.force_login(self.user_a)
        self.assertEqual(self.client.get(reverse("tasks:detail", args=[self.task_b.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("tasks:edit", args=[self.task_b.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("tasks:delete", args=[self.task_b.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("tasks:toggle", args=[self.task_b.pk])).status_code, 404)
        self.assertEqual(
            self.client.post(
                reverse("tasks:status", args=[self.task_b.pk]),
                {"status": Task.Status.COMPLETED},
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse("tasks:category_delete", args=[self.cat_other.pk])).status_code,
            404,
        )

    def test_task_crud_and_overdue_stats(self):
        self.client.force_login(self.user_a)
        res = self.client.get(reverse("tasks:dashboard"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Ship NoteDown v1")
        self.assertNotContains(res, "User B secret task")
        self.assertEqual(res.context["stats"]["overdue"], 1)

        # Create
        create_res = self.client.post(
            reverse("tasks:create"),
            {
                "title": "Write documentation",
                "description": "Add screenshots and setup guide",
                "status": Task.Status.IN_PROGRESS,
                "priority": Task.Priority.MEDIUM,
                "due_date": (timezone.localdate() + timedelta(days=2)).isoformat(),
                "category": self.cat_work.pk,
            },
        )
        self.assertRedirects(create_res, reverse("tasks:dashboard"))
        created = Task.objects.get(title="Write documentation", user=self.user_a)

        # Update
        edit_res = self.client.post(
            reverse("tasks:edit", args=[created.pk]),
            {
                "title": "Write README documentation",
                "description": "Updated notes",
                "status": Task.Status.COMPLETED,
                "priority": Task.Priority.URGENT,
                "due_date": "",
                "category": self.cat_work.pk,
            },
        )
        self.assertRedirects(edit_res, reverse("tasks:detail", args=[created.pk]))
        created.refresh_from_db()
        self.assertEqual(created.status, Task.Status.COMPLETED)
        self.assertIsNotNone(created.completed_at)

        # Delete
        del_res = self.client.post(reverse("tasks:delete", args=[created.pk]))
        self.assertRedirects(del_res, reverse("tasks:dashboard"))
        self.assertFalse(Task.objects.filter(pk=created.pk).exists())

    def test_ajax_toggle_and_kanban_status_update(self):
        self.client.force_login(self.user_a)
        toggle_res = self.client.post(
            reverse("tasks:toggle", args=[self.task_a.pk]),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(toggle_res.status_code, 200)
        data = toggle_res.json()
        self.assertTrue(data["ok"])
        self.assertTrue(data["is_completed"])
        self.assertEqual(data["stats"]["completed"], 1)
        self.assertEqual(data["stats"]["overdue"], 0)

        self.task_a.refresh_from_db()
        self.assertIsNotNone(self.task_a.completed_at)

        # Move via JSON status update (Kanban drag-and-drop)
        status_res = self.client.post(
            reverse("tasks:status", args=[self.task_a.pk]),
            data=json.dumps({"status": Task.Status.IN_PROGRESS}),
            content_type="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(status_res.status_code, 200)
        self.assertEqual(status_res.json()["status"], Task.Status.IN_PROGRESS)
        self.task_a.refresh_from_db()
        self.assertIsNone(self.task_a.completed_at)

        # Invalid status returns 400
        bad_res = self.client.post(
            reverse("tasks:status", args=[self.task_a.pk]),
            data=json.dumps({"status": "BOGUS"}),
            content_type="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(bad_res.status_code, 400)

    def test_search_filter_sort_and_clear_completed(self):
        self.client.force_login(self.user_a)
        Task.objects.create(
            user=self.user_a,
            title="Done task",
            status=Task.Status.COMPLETED,
            priority=Task.Priority.LOW,
        )
        # Search
        res = self.client.get(reverse("tasks:dashboard"), {"q": "Ship"})
        self.assertContains(res, "Ship NoteDown v1")
        self.assertNotContains(res, "Done task")

        # Overdue filter
        res_overdue = self.client.get(reverse("tasks:dashboard"), {"due": "overdue"})
        self.assertContains(res_overdue, "Ship NoteDown v1")
        self.assertNotContains(res_overdue, "Done task")

        # Board renders cleanly
        board_res = self.client.get(reverse("tasks:board"))
        self.assertEqual(board_res.status_code, 200)
        self.assertContains(board_res, "Ship NoteDown v1")

        # Clear completed deletes only completed tasks of user_a
        self.client.post(reverse("tasks:clear_completed"))
        self.assertFalse(Task.objects.filter(user=self.user_a, title="Done task").exists())
        self.assertTrue(Task.objects.filter(pk=self.task_a.pk).exists())
        self.assertTrue(Task.objects.filter(pk=self.task_b.pk).exists())

    def test_category_case_insensitive_uniqueness_and_safe_delete(self):
        self.client.force_login(self.user_a)
        dup_res = self.client.post(
            reverse("tasks:categories"),
            {"name": "work", "color": "#0d9488"},
        )
        self.assertEqual(dup_res.status_code, 200)
        self.assertFormError(dup_res.context["form"], "name", "You already have a category with this name.")

        # Deleting category preserves task with category=None
        self.client.post(reverse("tasks:category_delete", args=[self.cat_work.pk]))
        self.task_a.refresh_from_db()
        self.assertIsNone(self.task_a.category)
