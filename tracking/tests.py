from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from exercises.models import Exercise
from plans.models import PlanDay, PlanExercise, TrainingPlan

from .forms import SetLogForm
from .models import SetLog, WorkoutSession


class WorkoutLoggingTests(TestCase):
    def setUp(self):
        self.trainer = User.objects.create_user(
            username="trainer",
            password="test-password",
            is_trainer=True,
        )
        self.client_user = User.objects.create_user(
            username="client",
            password="test-password",
        )
        self.plan = TrainingPlan.objects.create(
            name="Strength",
            trainer=self.trainer,
            client=self.client_user.client_profile,
        )
        self.day = PlanDay.objects.create(plan=self.plan, name="Day A")
        self.exercise = Exercise.objects.create(
            name="Bench press",
            category=Exercise.Category.STRENGTH,
            tracking_type=Exercise.TrackingType.SETS_REPS_WEIGHT,
        )
        PlanExercise.objects.create(
            day=self.day,
            exercise=self.exercise,
            target_sets=2,
            target_reps=8,
            target_weight="60.00",
        )
        self.client.force_login(self.client_user)

    def test_client_can_log_a_performed_set(self):
        form_response = self.client.get(
            reverse("workout_log", args=[self.day.pk])
        )
        self.assertContains(form_response, 'name="form-0-duration_seconds"')

        response = self.client.post(
            reverse("workout_log", args=[self.day.pk]),
            {
                "date": "2026-12-07",
                "note": "",
                "form-TOTAL_FORMS": "2",
                "form-INITIAL_FORMS": "0",
                "form-MIN_NUM_FORMS": "0",
                "form-MAX_NUM_FORMS": "1000",
                "form-0-exercise": str(self.exercise.pk),
                "form-0-set_number": "1",
                "form-0-reps": "8",
                "form-0-weight": "62.5",
                "form-0-duration_seconds": "",
                "form-1-exercise": str(self.exercise.pk),
                "form-1-set_number": "2",
                "form-1-reps": "",
                "form-1-weight": "",
                "form-1-duration_seconds": "",
            },
        )

        session = WorkoutSession.objects.get(client=self.client_user.client_profile)
        set_log = SetLog.objects.get(session=session)
        self.assertRedirects(response, reverse("workout_list"))
        self.assertEqual(session.plan_day, self.day)
        self.assertEqual(set_log.exercise, self.exercise)
        self.assertEqual(set_log.set_number, 1)
        self.assertEqual(set_log.reps, 8)
        self.assertEqual(set_log.weight, 62.5)

    def test_time_tracking_exercise_still_requires_duration(self):
        plank = Exercise.objects.create(
            name="Plank",
            category=Exercise.Category.STRENGTH,
            tracking_type=Exercise.TrackingType.TIME,
        )
        form = SetLogForm(
            {
                "exercise": str(plank.pk),
                "set_number": "1",
                "reps": "",
                "weight": "",
                "duration_seconds": "",
            },
            allowed=Exercise.objects.filter(pk=plank.pk),
        )

        self.assertFalse(form.is_valid())
        self.assertIn("duration_seconds", form.errors)

    def test_workout_start_redirects_directly_when_there_is_one_eligible_day(self):
        response = self.client.get(reverse("workout_start"))

        self.assertRedirects(
            response,
            reverse("workout_log", args=[self.day.pk]),
        )

    def test_workout_start_chooses_between_distinct_nonempty_active_days(self):
        PlanExercise.objects.create(
            day=self.day,
            exercise=self.exercise,
            target_sets=1,
            target_reps=10,
        )
        empty_day = PlanDay.objects.create(plan=self.plan, name="Empty day")
        second_day = PlanDay.objects.create(plan=self.plan, name="Day B")
        PlanExercise.objects.create(
            day=second_day,
            exercise=self.exercise,
            target_sets=1,
            target_reps=8,
            target_weight="60.00",
        )

        response = self.client.get(reverse("workout_start"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Day A")
        self.assertContains(response, "Day B")
        self.assertNotContains(response, "Empty day")
        self.assertEqual(len(response.context["days"]), 2)

    def test_workout_start_redirects_when_no_active_day_has_exercises(self):
        self.plan.is_active = False
        self.plan.save()
        empty_plan = TrainingPlan.objects.create(
            name="Empty plan",
            trainer=self.trainer,
            client=self.client_user.client_profile,
        )
        PlanDay.objects.create(plan=empty_plan, name="Empty day")

        response = self.client.get(reverse("workout_start"))

        self.assertRedirects(response, reverse("my_plan"))

    def test_logged_in_home_shows_workout_start_action(self):
        response = self.client.get(reverse("home"))

        self.assertContains(response, reverse("workout_start"))
        self.assertContains(response, "Zapsat trénink")

    def test_client_cannot_submit_an_exercise_not_in_the_plan_day(self):
        other_exercise = Exercise.objects.create(
            name="Run",
            category=Exercise.Category.CARDIO,
            tracking_type=Exercise.TrackingType.TIME,
        )

        response = self.client.post(
            reverse("workout_log", args=[self.day.pk]),
            {
                "date": "2026-12-07",
                "note": "",
                "form-TOTAL_FORMS": "2",
                "form-INITIAL_FORMS": "0",
                "form-MIN_NUM_FORMS": "0",
                "form-MAX_NUM_FORMS": "1000",
                "form-0-exercise": str(other_exercise.pk),
                "form-0-set_number": "1",
                "form-0-reps": "8",
                "form-0-weight": "62.5",
                "form-0-duration_seconds": "",
                "form-1-exercise": str(self.exercise.pk),
                "form-1-set_number": "2",
                "form-1-reps": "",
                "form-1-weight": "",
                "form-1-duration_seconds": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(WorkoutSession.objects.exists())
        self.assertContains(response, "Vyberte platnou možnost")

    def test_client_cannot_open_another_clients_plan_day(self):
        other_client = User.objects.create_user(
            username="other-client",
            password="test-password",
        )
        other_plan = TrainingPlan.objects.create(
            name="Private plan",
            trainer=self.trainer,
            client=other_client.client_profile,
        )
        other_day = PlanDay.objects.create(plan=other_plan, name="Private day")

        response = self.client.get(reverse("workout_log", args=[other_day.pk]))

        self.assertEqual(response.status_code, 404)

    def test_trainer_can_view_only_assigned_client_workouts(self):
        self.client_user.client_profile.trainer = self.trainer
        self.client_user.client_profile.save()
        session = WorkoutSession.objects.create(
            client=self.client_user.client_profile,
            plan_day=self.day,
            date="2026-12-01",
        )
        other_trainer = User.objects.create_user(
            username="other-trainer",
            password="test-password",
            is_trainer=True,
        )

        self.client.force_login(self.trainer)
        response = self.client.get(
            reverse("client_workouts", args=[self.client_user.client_profile.pk])
        )

        self.assertContains(response, f"Tréninky: {self.client_user}")
        self.assertContains(response, "1. 12. 2026")
        self.assertNotContains(response, "Smazat")
        self.client.force_login(other_trainer)
        denied_response = self.client.get(
            reverse("client_workouts", args=[self.client_user.client_profile.pk])
        )
        self.assertEqual(denied_response.status_code, 404)
        self.assertIsNotNone(session.pk)

    def test_client_can_delete_own_workout_with_post_only(self):
        session = WorkoutSession.objects.create(
            client=self.client_user.client_profile,
            plan_day=self.day,
            date="2026-12-01",
        )
        set_log = SetLog.objects.create(
            session=session,
            exercise=self.exercise,
            set_number=1,
            reps=8,
            weight="60.00",
        )

        get_response = self.client.get(reverse("workout_delete", args=[session.pk]))
        self.assertEqual(get_response.status_code, 405)
        self.assertTrue(WorkoutSession.objects.filter(pk=session.pk).exists())

        delete_response = self.client.post(
            reverse("workout_delete", args=[session.pk])
        )

        self.assertRedirects(delete_response, reverse("workout_list"))
        self.assertFalse(WorkoutSession.objects.filter(pk=session.pk).exists())
        self.assertFalse(SetLog.objects.filter(pk=set_log.pk).exists())

    def test_client_list_displays_latest_workout_date(self):
        self.client_user.client_profile.trainer = self.trainer
        self.client_user.client_profile.save()
        WorkoutSession.objects.create(
            client=self.client_user.client_profile,
            plan_day=self.day,
            date="2026-12-01",
        )
        WorkoutSession.objects.create(
            client=self.client_user.client_profile,
            plan_day=self.day,
            date="2026-12-05",
        )

        self.client.force_login(self.trainer)
        response = self.client.get(reverse("clients"))

        self.assertContains(response, "Poslední trénink")
        self.assertContains(response, "5. 12. 2026")
        self.assertNotContains(response, "1. 12. 2026")