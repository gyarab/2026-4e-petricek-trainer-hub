from django.contrib import admin

from .models import SetLog, WorkoutSession


class SetLogInline(admin.TabularInline):
    model = SetLog
    extra = 0


@admin.register(WorkoutSession)
class WorkoutSessionAdmin(admin.ModelAdmin):
    list_display = ("client", "date", "plan_day")
    inlines = [SetLogInline]