from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    """Uživatel systému. Dědí z AbstractUser (username, heslo, email, ...).

    Role nejsou vzájemně výlučné: každý uživatel může trénovat (jako klient)
    a zároveň může být trenér (is_trainer=True), který spravuje další klienty.
    """

    is_trainer = models.BooleanField(default=False, verbose_name="Trenér")

    def __str__(self):
        return self.get_full_name() or self.username
class ClientProfile(models.Model):
    """Training profile of a user. Every user has exactly one, because
    every user can train (a trainer can train himself too)."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="client_profile",
    )
    trainer = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="clients",
    )
    birth_date = models.DateField(null=True, blank=True)
    height_cm = models.PositiveSmallIntegerField(null=True, blank=True)
    note = models.TextField(blank=True)

    class Goal(models.TextChoices):
        STRENGTH = "STRENGTH", "Síla"
        MUSCLE = "MUSCLE", "Svalová hmota"
        FAT_LOSS = "FAT_LOSS", "Redukce tuku"
        ENDURANCE = "ENDURANCE", "Vytrvalost"
        HEALTH = "HEALTH", "Zdraví a kondice"

    class Experience(models.TextChoices):
        BEGINNER = "BEGINNER", "Začátečník"
        INTERMEDIATE = "INTERMEDIATE", "Pokročilý"
        ADVANCED = "ADVANCED", "Zkušený"

    weight_kg = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[MinValueValidator(20), MaxValueValidator(400)],
    )
    target_weight_kg = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[MinValueValidator(20), MaxValueValidator(400)],
    )
    goal = models.CharField(max_length=20, choices=Goal.choices, blank=True)
    goal_note = models.TextField(blank=True)
    experience = models.CharField(max_length=20, choices=Experience.choices, blank=True)
    training_days = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(7)],
    )
    limitations = models.TextField(blank=True)

    @property
    def age(self):
        if not self.birth_date:
            return None
        today = timezone.localdate()
        had_birthday = (today.month, today.day) >= (
            self.birth_date.month,
            self.birth_date.day,
        )
        return today.year - self.birth_date.year - (0 if had_birthday else 1)

    def __str__(self):
        return f"Profile of {self.user}"