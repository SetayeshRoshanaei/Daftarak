"""Only title and optional description are accepted from the visitor."""
import re
import unicodedata

from django import forms

from .models import DESCRIPTION_MAX_LENGTH, Todo


class TodoForm(forms.ModelForm):
    class Meta:
        model = Todo
        fields = ("title", "description")
        widgets = {
            "title": forms.TextInput(attrs={
                "placeholder": "مثلاً: انجام تکلیف مهندسی نرم‌افزار",
                "maxlength": "200",
                "required": "required",
            }),
            "description": forms.Textarea(attrs={
                "placeholder": "در صورت نیاز، توضیح بنویسید",
                "rows": 3,
                "maxlength": str(DESCRIPTION_MAX_LENGTH),
            }),
        }
        error_messages = {
            "description": {
                "max_length": "توضیحات نباید بیشتر از ۵۰۰ کاراکتر باشد.",
            },
        }

    def clean_title(self):
        title = unicodedata.normalize("NFKC", self.cleaned_data.get("title", ""))
        title = re.sub(r"\s+", " ", title).strip()
        if not title or not any(character.isalnum() for character in title):
            raise forms.ValidationError("عنوان باید شامل حداقل یک حرف یا عدد باشد.")
        if len(title) > 200:
            raise forms.ValidationError("عنوان نباید بیشتر از ۲۰۰ کاراکتر باشد.")
        return title

    def clean_description(self):
        return self.cleaned_data.get("description", "").strip()
