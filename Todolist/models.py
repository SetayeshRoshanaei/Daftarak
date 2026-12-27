"""Task model shared by Sprints 1 and 2."""
from django.core.validators import MaxLengthValidator
from django.db import models


DESCRIPTION_MAX_LENGTH = 500


class Todo(models.Model):
    title = models.CharField(max_length=200, verbose_name="عنوان")
    description = models.TextField(
        max_length=DESCRIPTION_MAX_LENGTH, blank=True, default="", verbose_name="توضیحات",
        validators=[MaxLengthValidator(
            DESCRIPTION_MAX_LENGTH, message="توضیحات نباید بیشتر از ۵۰۰ کاراکتر باشد."
        )]
    )
    status = models.CharField(
        max_length=12,
        choices=[("pending", "انجام‌نشده"), ("done", "انجام‌شده")],
        default="pending",
        editable=False,
        verbose_name="وضعیت",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="زمان ایجاد")

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.title
