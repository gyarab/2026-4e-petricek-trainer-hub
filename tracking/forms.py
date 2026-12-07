from django import forms
from django.utils import timezone

from .models import SetLog, WorkoutSession


class WorkoutSessionForm(forms.ModelForm):
    class Meta:
        model = WorkoutSession
        fields = ("date", "note")
        labels = {"date": "Datum tréninku", "note": "Poznámka k tréninku"}
        widgets = {
            "date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "note": forms.Textarea(attrs={"rows": 2}),
        }

    def clean_date(self):
        date = self.cleaned_data["date"]
        if date > timezone.localdate():
            raise forms.ValidationError("Trénink nemůže být v budoucnosti.")
        return date


class SetLogForm(forms.ModelForm):
    class Meta:
        model = SetLog
        fields = ("exercise", "set_number", "reps", "weight", "duration_seconds")
        labels = {
            "reps": "Opakování",
            "weight": "Hmotnost (kg)",
            "duration_seconds": "Čas (s)",
        }
        widgets = {
            "exercise": forms.HiddenInput(),
            "set_number": forms.HiddenInput(),
        }

    def __init__(self, *args, allowed, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["exercise"].queryset = allowed

    def clean(self):
        cleaned = super().clean()
        exercise = cleaned.get("exercise")
        if exercise is None:
            return cleaned

        required_by_type = {
            "SETS_REPS_WEIGHT": ("reps", "weight"),
            "REPS_OPT_WEIGHT": ("reps",),
            "SETS_REPS": ("reps",),
            "TIME": ("duration_seconds",),
            "DISTANCE_TIME": ("duration_seconds",),
        }
        for field in required_by_type.get(exercise.tracking_type, ()):
            if cleaned.get(field) in (None, ""):
                self.add_error(field, "Vyplňte hodnotu.")
        return cleaned