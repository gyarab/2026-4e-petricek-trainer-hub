from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.forms import modelformset_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import trainer_required
from accounts.models import ClientProfile
from exercises.models import Exercise
from plans.models import PlanDay

from .forms import SetLogForm, WorkoutSessionForm
from .models import SetLog, WorkoutSession

VISIBLE_FIELDS = {
    "SETS_REPS_WEIGHT": ("reps", "weight", "duration_seconds"),
    "REPS_OPT_WEIGHT": ("reps", "weight", "duration_seconds"),
    "SETS_REPS": ("reps", "duration_seconds"),
    "TIME": ("duration_seconds",),
    "DISTANCE_TIME": ("duration_seconds",),
}


def _plain(number):
    """Decimal('60.00') -> '60', Decimal('62.50') -> '62.5'"""
    text = f"{number:f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


@login_required
def workout_log(request, day_pk):
    profile, _ = ClientProfile.objects.get_or_create(user=request.user)
    day = get_object_or_404(
        PlanDay.objects.select_related("plan").prefetch_related("items__exercise"),
        pk=day_pk,
        plan__client=profile,
        plan__is_active=True,
    )
    items = list(day.items.all())
    if not items:
        messages.info(request, "Tento den zatím nemá žádné cviky.")
        return redirect("my_plan")

    initial = []
    meta = []
    for item in items:
        for n in range(1, (item.target_sets or 1) + 1):
            initial.append({"exercise": item.exercise_id, "set_number": n})
            meta.append((item, n))

    allowed = Exercise.objects.filter(pk__in={item.exercise_id for item in items})
    SetFormSet = modelformset_factory(
        SetLog,
        form=SetLogForm,
        fields=SetLogForm.Meta.fields,
        extra=len(initial),
    )
    formset_kwargs = {
        "queryset": SetLog.objects.none(),
        "initial": initial,
        "form_kwargs": {"allowed": allowed},
    }

    error = None
    if request.method == "POST":
        session_form = WorkoutSessionForm(request.POST)
        formset = SetFormSet(request.POST, **formset_kwargs)
        if session_form.is_valid() and formset.is_valid():
            if formset.has_changed():
                with transaction.atomic():
                    session = session_form.save(commit=False)
                    session.client = profile
                    session.plan_day = day
                    session.save()
                    for set_log in formset.save(commit=False):
                        set_log.session = session
                        set_log.save()
                messages.success(request, "Trénink byl uložen.")
                return redirect("workout_list")
            error = "Vyplňte alespoň jednu sérii."
    else:
        session_form = WorkoutSessionForm()
        formset = SetFormSet(**formset_kwargs)

    rows = []
    for form, (item, n) in zip(formset.forms, meta):
        if item.target_reps is not None:
            form.fields["reps"].widget.attrs["placeholder"] = item.target_reps
        if item.target_weight is not None:
            form.fields["weight"].widget.attrs["placeholder"] = _plain(item.target_weight)
        if item.target_seconds is not None:
            form.fields["duration_seconds"].widget.attrs["placeholder"] = item.target_seconds
        names = VISIBLE_FIELDS.get(item.exercise.tracking_type, ("reps",))
        rows.append(
            {"form": form, "item": item, "n": n, "fields": [form[name] for name in names]}
        )

    return render(
        request,
        "tracking/workout_form.html",
        {
            "day": day,
            "session_form": session_form,
            "formset": formset,
            "rows": rows,
            "error": error,
        },
    )


def _sessions_of(profile):
    return profile.sessions.select_related("plan_day__plan").prefetch_related(
        "sets__exercise"
    )


@login_required
def workout_list(request):
    profile, _ = ClientProfile.objects.get_or_create(user=request.user)
    return render(
        request,
        "tracking/workout_list.html",
        {"sessions": _sessions_of(profile), "owner": None},
    )


@trainer_required
def client_workouts(request, pk):
    profile = get_object_or_404(
        ClientProfile.objects.select_related("user"),
        pk=pk,
        trainer=request.user,
    )
    return render(
        request,
        "tracking/workout_list.html",
        {"sessions": _sessions_of(profile), "owner": profile},
    )


@login_required
@require_POST
def workout_delete(request, pk):
    session = get_object_or_404(WorkoutSession, pk=pk, client__user=request.user)
    session.delete()
    messages.success(request, "Trénink byl smazán.")
    return redirect("workout_list")


@login_required
def workout_start(request):
    profile, _ = ClientProfile.objects.get_or_create(user=request.user)
    days = list(
        PlanDay.objects.filter(
            plan__client=profile,
            plan__is_active=True,
            items__isnull=False,
        )
        .select_related("plan")
        .distinct()
        .order_by("plan_id", "order")
    )

    if not days:
        messages.info(request, "Zatím nemáte žádný aktivní plán s cviky.")
        return redirect("my_plan")
    if len(days) == 1:
        return redirect("workout_log", day_pk=days[0].pk)
    return render(request, "tracking/choose_day.html", {"days": days})