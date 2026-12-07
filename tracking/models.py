from django.db import models
from django.utils import timezone

from accounts.models import ClientProfile
from exercises.models import Exercise
from plans.models import PlanDay


class WorkoutSession(models.Model):
	"""One workout of one client on one day."""

	client = models.ForeignKey(
		ClientProfile, on_delete=models.CASCADE, related_name="sessions"
	)
	plan_day = models.ForeignKey(
		PlanDay, null=True, blank=True, on_delete=models.SET_NULL, related_name="sessions"
	)
	date = models.DateField(default=timezone.localdate)
	note = models.TextField(blank=True)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ["-date", "-id"]

	def __str__(self):
		return f"{self.client.user} {self.date}"


class SetLog(models.Model):
	"""One set that the client really performed."""

	session = models.ForeignKey(
		WorkoutSession, on_delete=models.CASCADE, related_name="sets"
	)
	exercise = models.ForeignKey(
		Exercise, on_delete=models.PROTECT, related_name="set_logs"
	)
	set_number = models.PositiveSmallIntegerField(default=1)
	reps = models.PositiveSmallIntegerField(null=True, blank=True)
	weight = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
	duration_seconds = models.PositiveIntegerField(null=True, blank=True)

	class Meta:
		ordering = ["id"]

	def __str__(self):
		return f"{self.exercise} set {self.set_number}"
from django.db import models  # noqa: F401
