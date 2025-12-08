from django.shortcuts import render
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.utils.translation import gettext as _

# Create your views here.

@login_required
def home(request):
    return render(request, 'home.html')
