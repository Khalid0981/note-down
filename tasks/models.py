from django.conf import settings
from django.db import models
from django.db.models.functions import Lower
from django.urls import reverse
from django.utils import timezone


class Category(models.Model):
    COLOR_CHOICES = [
        ("#4f46e5", "Indigo"),
        ("#0d9488", "Teal"),
        ("#2563eb", "Blue"),
        ("#16a34a", "Green"),
        ("#d97706", "Amber"),
        ("#dc2626", "Rose"),
        ("#7c3aed", "Violet"),
        ("#475569", "Slate"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="categories",
    )
    name = models.CharField(max_length=50)
    color = models.CharField(max_length=7, choices=COLOR_CHOICES, default="#4f46e5")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                "user",
                name="unique_user_category_name_ci",
            )
        ]

    def __str__(self) -> str:
        return self.name


class Task(models.Model):
    class Status(models.TextChoices):
        TODO = "TODO", "To Do"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETED = "COMPLETED", "Completed"

    class Priority(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        URGENT = "URGENT", "Urgent"

    PRIORITY_WEIGHT_MAP = {
        Priority.URGENT: 4,
        Priority.HIGH: 3,
        Priority.MEDIUM: 2,
        Priority.LOW: 1,
    }

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tasks",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tasks",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, max_length=10000)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.TODO,
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )
    due_date = models.DateField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"], name="task_user_status_idx"),
            models.Index(fields=["user", "due_date"], name="task_user_due_idx"),
            models.Index(fields=["user", "-created_at"], name="task_user_created_idx"),
        ]

    def __str__(self) -> str:
        return self.title

    def save(self, *args, **kwargs):
        if self.status == self.Status.COMPLETED and self.completed_at is None:
            self.completed_at = timezone.now()
        elif self.status != self.Status.COMPLETED and self.completed_at is not None:
            self.completed_at = None
        super().save(*args, **kwargs)

    def get_absolute_url(self) -> str:
        return reverse("tasks:detail", kwargs={"pk": self.pk})

    @property
    def is_completed(self) -> bool:
        return self.status == self.Status.COMPLETED

    @property
    def is_overdue(self) -> bool:
        return (
            self.due_date is not None
            and not self.is_completed
            and self.due_date < timezone.localdate()
        )

    @property
    def is_due_today(self) -> bool:
        return (
            self.due_date is not None
            and not self.is_completed
            and self.due_date == timezone.localdate()
        )

    @property
    def priority_css(self) -> str:
        return {
            self.Priority.URGENT: "urgent",
            self.Priority.HIGH: "high",
            self.Priority.MEDIUM: "medium",
            self.Priority.LOW: "low",
        }.get(self.priority, "medium")

    @property
    def status_badge_class(self) -> str:
        return {
            self.Status.TODO: "text-bg-secondary",
            self.Status.IN_PROGRESS: "text-bg-primary",
            self.Status.COMPLETED: "text-bg-success",
        }.get(self.status, "text-bg-secondary")
