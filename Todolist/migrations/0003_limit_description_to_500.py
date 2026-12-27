"""Validate at most 500 characters for description, retaining existing task data."""
from django.core.validators import MaxLengthValidator
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("Todolist", "0002_allow_done_status")]

    operations = [
        migrations.AlterField(
            model_name="todo",
            name="description",
            field=models.TextField(
                max_length=500, blank=True, default="", verbose_name="توضیحات",
                validators=[MaxLengthValidator(500, message="توضیحات نباید بیشتر از ۵۰۰ کاراکتر باشد.")]
            ),
        ),
    ]
