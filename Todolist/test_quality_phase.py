"""Phase 2: auditable acceptance cases TC01–TC28; run with `python manage.py test`.

Tests use Django's isolated SQLite test database; no real user data is modified.
The test-case IDs correspond one-to-one to rows in the submitted test-case report.
"""
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse

from .models import Todo


class PhaseTwoAcceptanceCases(TestCase):
    def add(self, title="تکلیف", description=""):
        return self.client.post(reverse("task_list"), {"title": title, "description": description})

    def edit(self, task, title="ویرایش‌شده", description=""):
        return self.client.post(reverse("edit_task", args=[task.pk]), {
            "title": title, "description": description,
        })

    def test_TC01_create_valid_title_description_EP_positive(self):
        response = self.add("تمرین", "بخش اول")
        self.assertRedirects(response, "/")
        item = Todo.objects.get()
        self.assertEqual((item.title, item.description, item.status), ("تمرین", "بخش اول", "pending"))

    def test_TC02_create_without_optional_description_EP_positive(self):
        self.add("کتاب")
        self.assertEqual(Todo.objects.get().description, "")

    def test_TC03_list_shows_saved_tasks_positive(self):
        Todo.objects.create(title="الف", description="اول")
        Todo.objects.create(title="ب", description="دوم")
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        for value in ("الف", "ب", "اول", "دوم"):
            self.assertContains(response, value)

    def test_TC04_empty_list_positive(self):
        self.assertContains(self.client.get("/"), "هنوز وظیفه‌ای ثبت نشده است")

    def test_TC05_edit_title_description_positive(self):
        task = Todo.objects.create(title="قدیم", description="قبلی")
        self.assertRedirects(self.edit(task, "جدید", "به‌روز"), "/")
        task.refresh_from_db()
        self.assertEqual((task.title, task.description), ("جدید", "به‌روز"))

    def test_TC06_edit_can_clear_description_positive(self):
        task = Todo.objects.create(title="کار", description="شرح")
        self.edit(task, "کار", "")
        task.refresh_from_db()
        self.assertEqual(task.description, "")

    def test_TC07_toggle_pending_to_done_positive(self):
        task = Todo.objects.create(title="کار")
        self.assertRedirects(self.client.post(reverse("toggle_task", args=[task.pk])), "/")
        task.refresh_from_db()
        self.assertEqual(task.status, "done")

    def test_TC08_toggle_done_to_pending_positive(self):
        task = Todo.objects.create(title="کار", status="done")
        self.client.post(reverse("toggle_task", args=[task.pk]))
        task.refresh_from_db()
        self.assertEqual(task.status, "pending")

    def test_TC09_delete_existing_task_positive(self):
        task = Todo.objects.create(title="کار")
        self.assertRedirects(self.client.post(reverse("delete_task", args=[task.pk])), "/")
        self.assertFalse(Todo.objects.filter(pk=task.pk).exists())

    def test_TC10_create_blank_title_EP_negative(self):
        response = self.add("  \n ", "شرح")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Todo.objects.count(), 0)
        self.assertContains(response, 'class="error"')

    def test_TC11_create_only_symbols_EP_negative(self):
        response = self.add("!!!???", "شرح")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Todo.objects.count(), 0)

    def test_TC12_edit_invalid_title_EP_negative(self):
        task = Todo.objects.create(title="معتبر", description="قدیم")
        response = self.edit(task, "???", "جدید")
        self.assertEqual(response.status_code, 200)
        task.refresh_from_db()
        self.assertEqual((task.title, task.description), ("معتبر", "قدیم"))

    def test_TC13_title_exactly_200_BVA_positive(self):
        self.assertRedirects(self.add("A" * 200), "/")
        self.assertEqual(len(Todo.objects.get().title), 200)

    def test_TC14_title_201_BVA_negative(self):
        response = self.add("A" * 201)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Todo.objects.exists())

    def test_TC15_description_500_BVA_positive(self):
        self.assertRedirects(self.add("کار", "D" * 500), "/")
        self.assertEqual(len(Todo.objects.get().description), 500)

    def test_TC16_description_501_BVA_negative(self):
        response = self.add("کار", "D" * 501)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "توضیحات نباید بیشتر از ۵۰۰ کاراکتر باشد.")
        self.assertFalse(Todo.objects.exists())

    def test_TC17_edit_description_500_BVA_positive(self):
        task = Todo.objects.create(title="کار", description="قبل")
        self.assertRedirects(self.edit(task, "کار جدید", "D" * 500), "/")
        task.refresh_from_db()
        self.assertEqual(len(task.description), 500)

    def test_TC18_edit_description_501_BVA_negative_atomic(self):
        task = Todo.objects.create(title="کار", description="قبل")
        response = self.edit(task, "عنوان دیگری", "D" * 501)
        self.assertEqual(response.status_code, 200)
        task.refresh_from_db()
        self.assertEqual((task.title, task.description), ("کار", "قبل"))

    def test_TC19_edit_unknown_task_negative_404(self):
        response = self.client.post(reverse("edit_task", args=[999999]), {"title": "عنوان"})
        self.assertEqual(response.status_code, 404)

    def test_TC20_toggle_unknown_task_negative_404(self):
        self.assertEqual(self.client.post(reverse("toggle_task", args=[999999])).status_code, 404)

    def test_TC21_delete_unknown_task_negative_404(self):
        self.assertEqual(self.client.post(reverse("delete_task", args=[999999])).status_code, 404)

    def test_TC22_get_disallowed_on_delete_and_toggle_negative_405(self):
        task = Todo.objects.create(title="کار")
        for name in ("delete_task", "toggle_task"):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name, args=[task.pk])).status_code, 405)
        task.refresh_from_db()
        self.assertEqual(task.status, "pending")

    def test_TC23_csrf_missing_on_write_negative_403(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post("/", {"title": "کار"})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Todo.objects.exists())

    def test_TC24_csrf_protected_write_with_token_positive(self):
        client = Client(enforce_csrf_checks=True)
        page = client.get("/")
        self.assertEqual(page.status_code, 200)
        token = client.cookies["csrftoken"].value
        response = client.post("/", {"title": "کار", "csrfmiddlewaretoken": token})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Todo.objects.count(), 1)

    def test_TC25_html_in_title_is_escaped_security_positive(self):
        Todo.objects.create(title='<script>alert("x")</script> کار')
        content = self.client.get("/").content.decode()
        self.assertNotIn('<script>alert("x")</script>', content)
        self.assertIn("&lt;script&gt;", content)

    def test_TC26_unique_id_timestamp_initial_status_positive(self):
        self.add("اول")
        self.add("دوم")
        items = list(Todo.objects.all())
        self.assertEqual(len({t.pk for t in items}), 2)
        self.assertTrue(all(t.created_at is not None and t.status == "pending" for t in items))

    def test_TC27_unsupported_put_create_negative_405_bugfix(self):
        response = self.client.put("/", data="bad", content_type="text/plain")
        self.assertEqual(response.status_code, 405)
        self.assertFalse(Todo.objects.exists())

    def test_TC28_unsupported_put_edit_negative_405_bugfix(self):
        task = Todo.objects.create(title="کار", description="شرح")
        response = self.client.put(reverse("edit_task", args=[task.pk]), data="bad", content_type="text/plain")
        self.assertEqual(response.status_code, 405)
        task.refresh_from_db()
        self.assertEqual((task.title, task.description), ("کار", "شرح"))
