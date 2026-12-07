from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Max
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .decorators import trainer_required
from .forms import AddClientForm, PersonalInfoForm, RegisterForm
from .models import ClientProfile


def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("home")
    else:
        form = RegisterForm()
    return render(request, "registration/register.html", {"form": form})


def home(request):
    return render(request, "home.html")


@trainer_required
def clients_list(request):
    clients = request.user.clients.select_related("user").annotate(
        last_workout=Max("sessions__date")
    )
    return render(request, "accounts/clients.html", {"clients": clients})


@login_required
def personal_info(request):
    profile, _ = ClientProfile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        form = PersonalInfoForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Údaje byly uloženy.")
            return redirect("personal_info")
    else:
        form = PersonalInfoForm(instance=profile)
    return render(request, "accounts/personal_info.html", {"form": form})


@trainer_required
def client_detail(request, pk):
    profile = get_object_or_404(
        ClientProfile.objects.select_related("user"),
        pk=pk,
        trainer=request.user,
    )
    plans = profile.plans.filter(trainer=request.user)
    return render(
        request,
        "accounts/client_detail.html",
        {"profile": profile, "plans": plans},
    )


@trainer_required
def client_add(request):
    if request.method == "POST":
        form = AddClientForm(request.POST, trainer=request.user)
        if form.is_valid():
            profile = form.profile
            profile.trainer = request.user
            profile.save()
            return redirect("clients")
    else:
        form = AddClientForm(trainer=request.user)
    return render(request, "accounts/client_add.html", {"form": form})


@trainer_required
@require_POST
def client_remove(request, pk):
    profile = get_object_or_404(ClientProfile, pk=pk, trainer=request.user)
    profile.trainer = None
    profile.save()
    return redirect("clients")