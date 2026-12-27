from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="Todo",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200, verbose_name="عنوان")),
                ("description", models.TextField(blank=True, default="", verbose_name="توضیحات")),
                ("status", models.CharField(
                    choices=[("pending", "انجام‌نشده")],
                    default="pending", editable=False,
                    max_length=12, verbose_name="وضعیت",
                )),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="زمان ایجاد")),
            ],
            options={"ordering": ["-created_at", "-id"]},
        ),
    ]
