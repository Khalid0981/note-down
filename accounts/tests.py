from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from tasks.models import Category

User = get_user_model()


class AccountsFlowTests(TestCase):
    def test_register_creates_user_and_default_categories(self):
        res = self.client.post(
            reverse("accounts:register"),
            {
                "full_name": "Alex Morgan",
                "email": "Alex@Example.com",
                "password1": "Str0ngPass!99",
                "password2": "Str0ngPass!99",
            },
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        user = User.objects.get(email="alex@example.com")
        self.assertEqual(user.first_name, "Alex")
        self.assertEqual(user.last_name, "Morgan")
        self.assertEqual(Category.objects.filter(user=user).count(), 3)
        self.assertTrue(res.context["user"].is_authenticated)

    def test_register_rejects_duplicate_email_case_insensitively(self):
        User.objects.create_user(username="existing", email="dup@example.com", password="Password123!")
        res = self.client.post(
            reverse("accounts:register"),
            {
                "full_name": "Second Person",
                "email": "DUP@example.com",
                "password1": "Str0ngPass!99",
                "password2": "Str0ngPass!99",
            },
        )
        self.assertEqual(res.status_code, 200)
        self.assertFormError(res.context["form"], "email", "An account with this email address already exists.")

    def test_login_with_email_case_insensitive_and_logout_post_only(self):
        User.objects.create_user(username="alice", email="alice@example.com", password="StrongPassword!1")
        res = self.client.post(
            reverse("accounts:login"),
            {"username": "ALICE@EXAMPLE.COM", "password": "StrongPassword!1", "remember_me": True},
        )
        self.assertRedirects(res, reverse("tasks:dashboard"))

        # GET logout must be rejected (405 Method Not Allowed)
        get_logout = self.client.get(reverse("accounts:logout"))
        self.assertEqual(get_logout.status_code, 405)

        post_logout = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(post_logout, reverse("accounts:login"))

    def test_login_blocks_open_redirect(self):
        User.objects.create_user(username="bob", email="bob@example.com", password="StrongPassword!1")
        res = self.client.post(
            reverse("accounts:login"),
            {
                "username": "bob@example.com",
                "password": "StrongPassword!1",
                "next": "https://evil.example/phish",
            },
        )
        self.assertRedirects(res, reverse("tasks:dashboard"))

    def test_profile_update_and_password_change(self):
        user = User.objects.create_user(
            username="sam", email="sam@example.com", password="OldPassword!1", first_name="Sam"
        )
        self.client.force_login(user)

        res = self.client.post(
            reverse("accounts:profile"),
            {"action": "update_profile", "full_name": "Samantha Lee", "email": "samantha@example.com"},
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        user.refresh_from_db()
        self.assertEqual(user.first_name, "Samantha")
        self.assertEqual(user.last_name, "Lee")
        self.assertEqual(user.email, "samantha@example.com")

        pw_res = self.client.post(
            reverse("accounts:profile"),
            {
                "action": "change_password",
                "old_password": "OldPassword!1",
                "new_password1": "NewStr0ngPass!9",
                "new_password2": "NewStr0ngPass!9",
            },
            follow=True,
        )
        self.assertEqual(pw_res.status_code, 200)
        self.assertTrue(pw_res.context["user"].is_authenticated)
        user.refresh_from_db()
        self.assertTrue(user.check_password("NewStr0ngPass!9"))
