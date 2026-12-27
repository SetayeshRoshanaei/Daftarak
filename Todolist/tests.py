"""Sprint 1 regression and Sprint 2 functional/invalid-request tests."""
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse

from .forms import TodoForm
from .models import DESCRIPTION_MAX_LENGTH, Todo


class TodoSprintOneRegressionTests(TestCase):
    def test_list_is_public_and_initially_empty(self):
        response = self.client.get(reverse("task_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "افزودن وظیفه جدید")
        self.assertContains(response, "هنوز وظیفه‌ای ثبت نشده است")

    def test_create_title_and_optional_description(self):
        response = self.client.post("/", {"title": "تمرین", "description": "بخش اول"})
        self.assertRedirects(response, "/")
        task = Todo.objects.get()
        self.assertEqual((task.title, task.description), ("تمرین", "بخش اول"))
        self.assertEqual(task.status, "pending")
        self.assertIsNotNone(task.created_at)
        self.assertIsNotNone(task.pk)

    def test_optional_description(self):
        self.client.post("/", {"title": "تکلیف"})
        self.assertEqual(Todo.objects.get().description, "")

    def test_list_has_task_data(self):
        self.client.post("/", {"title": "خرید", "description": "نان"})
        response = self.client.get("/")
        for expected in ("خرید", "نان", "انجام‌نشده", "شناسه:", "زمان ایجاد"):
            self.assertContains(response, expected)

    def test_initial_status_not_accepted_from_new_task_post(self):
        self.client.post("/", {"title": "کار", "status": "done"})
        self.assertEqual(Todo.objects.get().status, "pending")

    def test_bad_create_titles(self):
        for title in ("", "  \n  ", "??? !!!", "x" * 201):
            with self.subTest(title=title):
                response = self.client.post("/", {"title": title})
                self.assertEqual(response.status_code, 200)
                self.assertFalse(Todo.objects.exists())

    def test_create_normalizes_whitespace(self):
        self.client.post("/", {"title": "  تکلیف   ریاضی "})
        self.assertEqual(Todo.objects.get().title, "تکلیف ریاضی")

    def test_escapes_html_in_title(self):
        Todo.objects.create(title="<script>alert(1)</script> تست")
        html = self.client.get("/").content.decode()
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("&lt;script&gt;", html)


class TodoSprintTwoTests(TestCase):
    def setUp(self):
        self.task = Todo.objects.create(title="کار قبلی", description="توضیح قبلی")

    def test_edit_form_populated(self):
        response = self.client.get(reverse("edit_task", args=[self.task.pk]))
        self.assertContains(response, "کار قبلی")
        self.assertContains(response, "توضیح قبلی")

    def test_edit_updates_title_and_description(self):
        response = self.client.post(reverse("edit_task", args=[self.task.pk]), {
            "title": "کار جدید", "description": "توضیح جدید",
        })
        self.assertRedirects(response, "/")
        self.task.refresh_from_db()
        self.assertEqual(self.task.title, "کار جدید")
        self.assertEqual(self.task.description, "توضیح جدید")

    def test_edit_description_can_be_cleared(self):
        self.client.post(reverse("edit_task", args=[self.task.pk]), {
            "title": "کار جدید", "description": "",
        })
        self.task.refresh_from_db()
        self.assertEqual(self.task.description, "")

    def test_edit_normalizes_title(self):
        self.client.post(reverse("edit_task", args=[self.task.pk]), {
            "title": "  متن   جدید  ", "description": "یک توضیح ",
        })
        self.task.refresh_from_db()
        self.assertEqual(self.task.title, "متن جدید")
        self.assertEqual(self.task.description, "یک توضیح")

    def test_edit_rejects_invalid_titles_without_mutation(self):
        url = reverse("edit_task", args=[self.task.pk])
        for value in ("", " \n ", "????", "x" * 201):
            with self.subTest(value=value):
                response = self.client.post(url, {"title": value, "description": "جدید"})
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "error", status_code=200)
                self.task.refresh_from_db()
                self.assertEqual(self.task.title, "کار قبلی")
                self.assertEqual(self.task.description, "توضیح قبلی")

    def test_edit_does_not_change_status_or_created_at(self):
        original_time = self.task.created_at
        self.client.post(reverse("edit_task", args=[self.task.pk]), {
            "title": "عنوان جدید", "description": "توضیحات", "status": "done",
        })
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, "pending")
        self.assertEqual(self.task.created_at, original_time)

    def test_toggle_from_pending_to_done(self):
        response = self.client.post(reverse("toggle_task", args=[self.task.pk]))
        self.assertRedirects(response, "/")
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, "done")
        self.assertContains(self.client.get("/"), "انجام‌شده")

    def test_toggle_back_from_done_to_pending(self):
        url = reverse("toggle_task", args=[self.task.pk])
        self.client.post(url)
        self.client.post(url)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, "pending")

    def test_toggle_get_disallowed(self):
        response = self.client.get(reverse("toggle_task", args=[self.task.pk]))
        self.assertEqual(response.status_code, 405)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, "pending")

    def test_delete_post(self):
        response = self.client.post(reverse("delete_task", args=[self.task.pk]))
        self.assertRedirects(response, "/")
        self.assertFalse(Todo.objects.filter(pk=self.task.pk).exists())

    def test_delete_get_disallowed(self):
        self.assertEqual(self.client.get(reverse("delete_task", args=[self.task.pk])).status_code, 405)
        self.assertTrue(Todo.objects.filter(pk=self.task.pk).exists())

    def test_nonexistent_task_edit_toggle_delete_return_404(self):
        for name in ("edit_task", "toggle_task", "delete_task"):
            with self.subTest(action=name):
                url = reverse(name, args=[999999])
                if name == "edit_task":
                    self.assertEqual(self.client.get(url).status_code, 404)
                    self.assertEqual(self.client.post(url, {"title": "جدید"}).status_code, 404)
                else:
                    self.assertEqual(self.client.post(url).status_code, 404)
        self.assertEqual(Todo.objects.count(), 1)

    def test_persisted_updates_are_read_in_another_query(self):
        self.client.post(reverse("edit_task", args=[self.task.pk]), {
            "title": "ذخیره‌شده", "description": "متن ثبت‌شده",
        })
        self.client.post(reverse("toggle_task", args=[self.task.pk]))
        persisted = Todo.objects.get(pk=self.task.pk)
        self.assertEqual(persisted.title, "ذخیره‌شده")
        self.assertEqual(persisted.description, "متن ثبت‌شده")
        self.assertEqual(persisted.status, "done")

    def test_other_tasks_unchanged(self):
        other = Todo.objects.create(title="کار دیگر")
        self.client.post(reverse("toggle_task", args=[self.task.pk]))
        self.client.post(reverse("delete_task", args=[self.task.pk]))
        other.refresh_from_db()
        self.assertEqual(other.title, "کار دیگر")
        self.assertEqual(other.status, "pending")

    def test_actions_include_csrf_tokens(self):
        response = self.client.get("/")
        self.assertContains(response, "csrfmiddlewaretoken", count=3)

    def test_csrf_is_enforced_on_mutation(self):
        csrf_client = Client(enforce_csrf_checks=True)
        for name in ("toggle_task", "delete_task"):
            with self.subTest(action=name):
                response = csrf_client.post(reverse(name, args=[self.task.pk]))
                self.assertEqual(response.status_code, 403)
        self.assertTrue(Todo.objects.filter(pk=self.task.pk).exists())
        self.assertEqual(Todo.objects.get(pk=self.task.pk).status, "pending")


class DescriptionLengthValidationTests(TestCase):
    """Regression tests for the Sprint 1 feedback, on both create and edit."""

    def test_new_task_accepts_exactly_500_characters(self):
        description = "ت" * DESCRIPTION_MAX_LENGTH
        response = self.client.post("/", {"title": "ثبت معتبر", "description": description})
        self.assertRedirects(response, "/")
        self.assertEqual(Todo.objects.get().description, description)

    def test_new_task_rejects_501_characters(self):
        response = self.client.post("/", {
            "title": "ثبت نامعتبر", "description": "ت" * (DESCRIPTION_MAX_LENGTH + 1),
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "توضیحات نباید بیشتر از ۵۰۰ کاراکتر باشد.")
        self.assertFalse(Todo.objects.exists())

    def test_edit_accepts_exactly_500_characters(self):
        task = Todo.objects.create(title="قبل", description="قدیمی")
        description = "X" * DESCRIPTION_MAX_LENGTH
        response = self.client.post(reverse("edit_task", args=[task.pk]), {
            "title": "بعد", "description": description,
        })
        self.assertRedirects(response, "/")
        task.refresh_from_db()
        self.assertEqual(task.title, "بعد")
        self.assertEqual(task.description, description)

    def test_edit_rejects_501_and_keeps_old_data(self):
        task = Todo.objects.create(title="عنوان قبلی", description="شرح قبلی")
        response = self.client.post(reverse("edit_task", args=[task.pk]), {
            "title": "عنوان جدید", "description": "X" * (DESCRIPTION_MAX_LENGTH + 1),
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "توضیحات نباید بیشتر از ۵۰۰ کاراکتر باشد.")
        task.refresh_from_db()
        self.assertEqual(task.title, "عنوان قبلی")
        self.assertEqual(task.description, "شرح قبلی")

    def test_form_widget_has_html_maxlength_and_backend_maximum(self):
        form = TodoForm()
        self.assertEqual(form.fields["description"].max_length, DESCRIPTION_MAX_LENGTH)
        self.assertEqual(form.fields["description"].widget.attrs["maxlength"], "500")
        self.assertContains(self.client.get("/"), 'maxlength="500"')
        task = Todo.objects.create(title="ویرایش")
        self.assertContains(
            self.client.get(reverse("edit_task", args=[task.pk])), 'maxlength="500"'
        )

    def test_model_full_clean_rejects_overlength_description(self):
        task = Todo(title="عنوان", description="X" * (DESCRIPTION_MAX_LENGTH + 1))
        with self.assertRaises(ValidationError) as err:
            task.full_clean()
        self.assertIn("description", err.exception.message_dict)

    def test_optional_description_still_works(self):
        response = self.client.post("/", {"title": "شرح اختیاری", "description": ""})
        self.assertRedirects(response, "/")
        self.assertEqual(Todo.objects.get().description, "")
