from django.urls import path

from . import views

urlpatterns = [
    path("", views.workout_list, name="workout_list"),
    path("log/", views.workout_start, name="workout_start"),
    path("log/<int:day_pk>/", views.workout_log, name="workout_log"),
    path("<int:pk>/delete/", views.workout_delete, name="workout_delete"),
    path("client/<int:pk>/", views.client_workouts, name="client_workouts"),
]