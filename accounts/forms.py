from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import ClientProfile, User


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "first_name", "last_name")


class PersonalInfoForm(forms.ModelForm):
    class Meta:
        model = ClientProfile
        fields = (
            "birth_date",
            "height_cm",
            "weight_kg",
            "target_weight_kg",
            "goal",
            "goal_note",
            "experience",
            "training_days",
            "limitations",
        )
        labels = {
            "birth_date": "Datum narození",
            "height_cm": "Výška (cm)",
            "weight_kg": "Hmotnost (kg)",
            "target_weight_kg": "Cílová hmotnost (kg)",
            "goal": "Hlavní cíl",
            "goal_note": "Cíl vlastními slovy",
            "experience": "Zkušenosti s cvičením",
            "training_days": "Kolikrát týdně můžu trénovat",
            "limitations": "Zranění nebo omezení",
        }
        widgets = {
            "birth_date": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"type": "date"},
            ),
            "goal_note": forms.Textarea(attrs={"rows": 3}),
            "limitations": forms.Textarea(attrs={"rows": 3}),
        }


class AddClientForm(forms.Form):
    username = forms.CharField(max_length=150, label="Uživatelské jméno klienta")

    def __init__(self, *args, trainer, **kwargs):
        super().__init__(*args, **kwargs)
        self.trainer = trainer
        self.profile = None

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            raise forms.ValidationError("Uživatel s tímto jménem neexistuje.")

        profile, _ = ClientProfile.objects.get_or_create(user=user)
        if profile.trainer_id == self.trainer.id:
            raise forms.ValidationError("Tento klient už je ve vašem seznamu.")
        if profile.trainer_id is not None:
            raise forms.ValidationError("Tento uživatel už má jiného trenéra.")

        self.profile = profile
        return username