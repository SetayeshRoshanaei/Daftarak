
"""Phase 3: Automated tests for the Task Priority feature."""

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from .forms import TodoForm
from .models import Todo


class TaskPriorityTests(TestCase):

    def test_01_priority_has_three_choices(self):
        """Priority must support Low, Medium and High."""
        field = Todo._meta.get_field("priority")
        choices = [value for value, label in field.choices]

        self.assertEqual(
            set(choices),
            {"low", "medium", "high"}
        )

    def test_02_default_priority_is_medium(self):
        """A new task must have Medium as its default."""
        task = Todo.objects.create(title="Default priority")

        self.assertEqual(task.priority, "medium")

    def test_03_priority_is_in_the_form(self):
        """The create/edit form must contain priority."""
        form = TodoForm()

        self.assertIn("priority", form.fields)

    def test_04_create_task_with_low_priority(self):
        """A task can be created with Low priority."""
        response = self.client.post(
            reverse("task_list"),
            {
                "title": "Low priority task",
                "description": "Test description",
                "priority": "low",
            }
        )

        self.assertRedirects(response, reverse("task_list"))

        task = Todo.objects.get(title="Low priority task")
        self.assertEqual(task.priority, "low")

    def test_05_create_task_with_high_priority(self):
        """A task can be created with High priority."""
        response = self.client.post(
            reverse("task_list"),
            {
                "title": "High priority task",
                "description": "",
                "priority": "high",
            }
        )

        self.assertRedirects(response, reverse("task_list"))

        task = Todo.objects.get(title="High priority task")
        self.assertEqual(task.priority, "high")

    def test_06_create_without_priority_uses_medium(self):
        """Older requests without priority must still work."""
        response = self.client.post(
            reverse("task_list"),
            {
                "title": "Old style request",
                "description": "",
            }
        )

        self.assertRedirects(response, reverse("task_list"))

        task = Todo.objects.get(title="Old style request")
        self.assertEqual(task.priority, "medium")

    def test_07_edit_task_priority(self):
        """The user must be able to change task priority."""
        task = Todo.objects.create(
            title="Editable task",
            priority="low"
        )

        response = self.client.post(
            reverse("edit_task", args=[task.pk]),
            {
                "title": "Editable task",
                "description": "",
                "priority": "high",
            }
        )

        self.assertRedirects(response, reverse("task_list"))

        task.refresh_from_db()
        self.assertEqual(task.priority, "high")

    def test_08_invalid_priority_is_rejected(self):
        """Invalid priority values must not be saved."""
        response = self.client.post(
            reverse("task_list"),
            {
                "title": "Invalid priority",
                "description": "",
                "priority": "urgent",
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Todo.objects.exists())

    def test_09_priority_is_visible_in_task_list(self):
        """The task list must display the saved priority."""
        task = Todo.objects.create(
            title="Visible priority",
            priority="high"
        )

        response = self.client.get(reverse("task_list"))

        self.assertContains(response, "Visible priority")
        self.assertContains(response, "اولویت")
        self.assertContains(response, task.get_priority_display())

    def test_10_priority_is_saved_in_database(self):
        """Priority must survive a fresh database query."""
        task = Todo.objects.create(
            title="Persistent priority",
            priority="high"
        )

        saved_task = Todo.objects.get(pk=task.pk)

        self.assertEqual(saved_task.priority, "high")

    def test_11_toggle_does_not_change_priority(self):
        """Changing task status must preserve priority."""
        task = Todo.objects.create(
            title="Toggle test",
            priority="high"
        )

        self.client.post(
            reverse("toggle_task", args=[task.pk])
        )

        task.refresh_from_db()

        self.assertEqual(task.status, "done")
        self.assertEqual(task.priority, "high")

    def test_12_priority_inputs_are_visible(self):
        """Both create and edit pages need a priority input."""
        task = Todo.objects.create(title="Form test")

        create_response = self.client.get(
            reverse("task_list")
        )
        edit_response = self.client.get(
            reverse("edit_task", args=[task.pk])
        )

        self.assertContains(
            create_response,
            'name="priority"'
        )
        self.assertContains(
            edit_response,
            'name="priority"'
        )


class PriorityMigrationTests(TransactionTestCase):
    """Check that existing tasks survive the priority migration."""

    def test_13_existing_tasks_get_medium_priority(self):
        executor = MigrationExecutor(connection)

        old_target = [
            ("Todolist", "0003_limit_description_to_500")
        ]
        new_target = executor.loader.graph.leaf_nodes(
            "Todolist"
        )

        self.assertNotEqual(
            old_target,
            new_target,
            "The priority migration has not been created yet."
        )

        executor.migrate(old_target)

        try:
            old_apps = executor.loader.project_state(
                old_target
            ).apps
            OldTodo = old_apps.get_model("Todolist", "Todo")

            old_task = OldTodo.objects.create(
                title="Existing task",
                description="Important old data"
            )
            old_task_id = old_task.pk

            executor = MigrationExecutor(connection)
            executor.migrate(new_target)

            new_apps = executor.loader.project_state(
                new_target
            ).apps
            NewTodo = new_apps.get_model("Todolist", "Todo")

            migrated_task = NewTodo.objects.get(
                pk=old_task_id
            )

            self.assertEqual(
                migrated_task.title,
                "Existing task"
            )
            self.assertEqual(
                migrated_task.description,
                "Important old data"
            )
            self.assertEqual(
                migrated_task.priority,
                "medium"
            )

        finally:
            # Restore the latest database schema.
            MigrationExecutor(connection).migrate(new_target)
