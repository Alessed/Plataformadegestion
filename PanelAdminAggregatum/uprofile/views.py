from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods, require_POST
from django.http import JsonResponse
import json
from django.contrib.auth.models import User
# Create your views here.
def home(request):
    user_teams = request.user.teams.all()
    
    context = {
        'teams': user_teams,
    }
    return render(request, 'profile.html', context)

@require_http_methods(["POST"])
@login_required
def profile(request):
    if request.method == "POST":
        user = request.user
        user.first_name = request.POST.get("first_name")
        user.last_name = request.POST.get("last_name")
        user.username = request.POST.get("username")
        user.email = request.POST.get("email")
        user.save()

        return redirect("profile") 

    return render(request, "profile.html")

@require_POST
def update_profile(request):
    data = json.loads(request.body)

    user = request.user

    user.username = data.get("username", user.username)
    user.email = data.get("email", user.email)
    user.first_name = data.get("first_name", user.first_name)
    user.last_name = data.get("last_name", user.last_name)

    # if data.get("password"):
    #     user.set_password(data["password"])

    user.save()

    return JsonResponse({"status": "ok"})
