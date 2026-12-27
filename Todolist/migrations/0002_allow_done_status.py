"""Expand the two possible task statuses; preserve Sprint 1 records."""
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("Todolist", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="todo",
            name="status",
            field=models.CharField(
                choices=[("pending", "انجام‌نشده"), ("done", "انجام‌شده")],
                default="pending", editable=False,
                max_length=12, verbose_name="وضعیت",
            ),
        ),
    ]
