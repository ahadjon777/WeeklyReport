from decimal import Decimal

from django import forms

from .models import PlanItem, WorkEntry


class WorkEntryForm(forms.ModelForm):
    class Meta:
        model = WorkEntry
        fields = ["description", "project", "hours", "status"]
        widgets = {
            "status": forms.RadioSelect,
            "description": forms.Textarea(
                attrs={"rows": 4, "placeholder": "Masalan: mijozlar arizalari ko'rib chiqildi"}
            ),
            "project": forms.TextInput(
                attrs={"list": "projects", "maxlength": "80", "placeholder": "ixtiyoriy, masalan: Mijozlar bilan ishlash", "autocomplete": "off"}
            ),
            "hours": forms.NumberInput(attrs={"step": "0.5", "min": "0.5", "max": "16", "placeholder": "masalan, 2"}),
        }

    def clean_hours(self):
        h = self.cleaned_data["hours"]
        if h is None:
            return None
        if h <= Decimal("0") or h > Decimal("16"):
            raise forms.ValidationError("Soat 0 dan katta va 16 dan oshmasligi kerak.")
        return h

    def clean_description(self):
        d = self.cleaned_data["description"].strip()
        if len(d) < 3:
            raise forms.ValidationError("Bajarilgan ishni yozing.")
        return d


class PlanItemForm(forms.ModelForm):
    class Meta:
        model = PlanItem
        fields = ["text", "project"]
        widgets = {
            "text": forms.TextInput(
                attrs={"placeholder": "Nima qilmoqchisiz? Masalan: shartnoma loyihasini tayyorlash", "maxlength": "300", "autofocus": True}
            ),
            "project": forms.TextInput(
                attrs={"list": "projects", "maxlength": "80", "placeholder": "loyiha (ixtiyoriy)", "autocomplete": "off"}
            ),
        }

    def clean_text(self):
        t = self.cleaned_data["text"].strip()
        if len(t) < 3:
            raise forms.ValidationError("Rejani yozing.")
        return t


class ProfileForm(forms.Form):
    last_name = forms.CharField(label="Familiya", max_length=150, required=False)
    first_name = forms.CharField(label="Ism", max_length=150, required=False)
    remind = forms.BooleanField(label="Eslatmalarni yoqish", required=False)
