from django.test import TestCase
from django.urls import reverse

from .models import ClientProfile, User


class AccountFlowTests(TestCase):
    def test_registration_creates_profile_and_logs_user_in(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "newclient",
                "email": "client@example.com",
                "first_name": "New",
                "last_name": "Client",
                "password1": "A-very-long-test-password-928!",
                "password2": "A-very-long-test-password-928!",
            },
        )

        user = User.objects.get(username="newclient")
        self.assertRedirects(response, reverse("home"))
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))
        self.assertTrue(ClientProfile.objects.filter(user=user).exists())

    def test_login_redirects_to_home(self):
        User.objects.create_user(username="client", password="test-password")

        response = self.client.post(
            reverse("login"),
            {"username": "client", "password": "test-password"},
        )

        self.assertRedirects(response, reverse("home"))
        self.assertIn("_auth_user_id", self.client.session)

    def test_anonymous_visitor_sees_public_homepage(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Trénuj chytře.")
        self.assertContains(response, "Sleduj progres.")
        self.assertContains(response, reverse("register"))
        self.assertContains(response, reverse("login"))

    def test_clients_page_requires_trainer(self):
        user = User.objects.create_user(username="client", password="test-password")
        self.client.force_login(user)

        response = self.client.get(reverse("clients"))

        self.assertEqual(response.status_code, 403)

    def test_trainer_sees_assigned_clients(self):
        trainer = User.objects.create_user(
            username="trainer", password="test-password", is_trainer=True
        )
        client = User.objects.create_user(username="client", password="test-password")
        ClientProfile.objects.filter(user=client).update(trainer=trainer)
        self.client.force_login(trainer)

        response = self.client.get(reverse("clients"))

        self.assertContains(response, "client")

    def test_trainer_home_shows_exercises_and_clients_buttons(self):
        trainer = User.objects.create_user(
            username="trainer", password="test-password", is_trainer=True
        )
        self.client.force_login(trainer)

        response = self.client.get(reverse("home"))

        self.assertContains(response, reverse("exercise_list"))
        self.assertContains(response, reverse("clients"))
        self.assertContains(response, "Cviky")
        self.assertContains(response, "Klienti")

    def test_client_home_shows_exercises_and_plan_buttons(self):
        client = User.objects.create_user(username="client", password="test-password")
        self.client.force_login(client)

        response = self.client.get(reverse("home"))

        self.assertContains(response, reverse("exercise_list"))
        self.assertContains(response, reverse("my_plan"))
        self.assertContains(response, "Můj plán")

    def test_trainer_can_add_unassigned_client(self):
        trainer = User.objects.create_user(
            username="trainer", password="test-password", is_trainer=True
        )
        User.objects.create_user(username="client", password="test-password")
        self.client.force_login(trainer)

        response = self.client.post(reverse("client_add"), {"username": "client"})

        self.assertRedirects(response, reverse("clients"))
        self.assertEqual(User.objects.get(username="client").client_profile.trainer, trainer)

    def test_trainer_cannot_add_client_assigned_to_another_trainer(self):
        trainer = User.objects.create_user(
            username="trainer", password="test-password", is_trainer=True
        )
        other_trainer = User.objects.create_user(
            username="other", password="test-password", is_trainer=True
        )
        client = User.objects.create_user(username="client", password="test-password")
        ClientProfile.objects.filter(user=client).update(trainer=other_trainer)
        self.client.force_login(trainer)

        response = self.client.post(reverse("client_add"), {"username": "client"})

        self.assertContains(response, "Tento uživatel už má jiného trenéra.")
        self.assertEqual(ClientProfile.objects.get(user=client).trainer, other_trainer)

    def test_trainer_can_remove_own_client_with_post(self):
        trainer = User.objects.create_user(
            username="trainer", password="test-password", is_trainer=True
        )
        client = User.objects.create_user(username="client", password="test-password")
        profile = client.client_profile
        profile.trainer = trainer
        profile.save()
        self.client.force_login(trainer)

        response = self.client.post(reverse("client_remove", args=[profile.pk]))

        self.assertRedirects(response, reverse("clients"))
        profile.refresh_from_db()
        self.assertIsNone(profile.trainer)

    def test_trainer_cannot_remove_another_trainers_client(self):
        trainer = User.objects.create_user(
            username="trainer", password="test-password", is_trainer=True
        )
        other_trainer = User.objects.create_user(
            username="other", password="test-password", is_trainer=True
        )
        client = User.objects.create_user(username="client", password="test-password")
        profile = client.client_profile
        profile.trainer = other_trainer
        profile.save()
        self.client.force_login(trainer)

        response = self.client.post(reverse("client_remove", args=[profile.pk]))

        self.assertEqual(response.status_code, 404)
        profile.refresh_from_db()
        self.assertEqual(profile.trainer, other_trainer)

    def test_logout_requires_post(self):
        user = User.objects.create_user(username="client", password="test-password")
        self.client.force_login(user)

        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        response = self.client.post(reverse("logout"))

        self.assertRedirects(response, reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)


class PersonalInfoTests(TestCase):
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
        self.profile = self.client_user.client_profile
        self.profile.trainer = self.trainer
        self.profile.save()

    def test_personal_info_saves_own_fields_without_changing_trainer(self):
        self.client.force_login(self.client_user)

        response = self.client.post(
            reverse("personal_info"),
            {
                "birth_date": "1995-04-12",
                "height_cm": "175",
                "weight_kg": "82.5",
                "target_weight_kg": "78.0",
                "goal": ClientProfile.Goal.STRENGTH,
                "goal_note": "Zlepšit dřep",
                "experience": ClientProfile.Experience.INTERMEDIATE,
                "training_days": "4",
                "limitations": "Citlivé koleno",
                "trainer": "",
            },
        )

        self.assertRedirects(response, reverse("personal_info"))
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.trainer, self.trainer)
        self.assertEqual(str(self.profile.weight_kg), "82.5")
        self.assertEqual(self.profile.training_days, 4)
        self.assertEqual(self.profile.limitations, "Citlivé koleno")

    def test_personal_info_rejects_out_of_range_values(self):
        self.client.force_login(self.client_user)

        response = self.client.post(
            reverse("personal_info"),
            {"weight_kg": "401", "training_days": "8"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("weight_kg", response.context["form"].errors)
        self.assertIn("training_days", response.context["form"].errors)
        self.profile.refresh_from_db()
        self.assertIsNone(self.profile.weight_kg)
        self.assertIsNone(self.profile.training_days)

    def test_client_detail_is_limited_to_assigned_trainer(self):
        self.client.force_login(self.trainer)
        response = self.client.get(reverse("client_detail", args=[self.profile.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.client_user.username)

        other_trainer = User.objects.create_user(
            username="other-trainer",
            password="test-password",
            is_trainer=True,
        )
        self.client.force_login(other_trainer)
        response = self.client.get(reverse("client_detail", args=[self.profile.pk]))

        self.assertEqual(response.status_code, 404)