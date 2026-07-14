from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from .models import Team
from django.contrib.auth.models import User
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from uprofile.decorators import group_required

# Create your views here.
@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies', 'Project Manager')
def home(request):
    try:
        user = request.user

        # Obtener los grupos del usuario una sola vez
        groups = set(user.groups.values_list('name', flat=True))

        # Si es administrador o Project Manager puede ver todos los equipos
        is_admin = 'Panel Administrator' in groups
        is_pm = 'Project Manager' in groups

        if is_admin or is_pm:
            teams = Team.objects.all()
        else:
            teams = user.teams.all()

        if is_admin:
            group_name = 'Panel Administrator'
        elif is_pm:
            group_name = 'Project Manager'
        elif 'Aggregatum Internal' in groups:
            group_name = 'Aggregatum Internal'
        else:
            group_name = 'Other Companies'

        context = {
            'teams': teams,
            'group_name': group_name,
        }

        return render(request, 'teams.html', context)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    

@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Project Manager')
# Mostrar formulario para agregar un nuevo proyecto
def add_team(request):
    try:
        user = request.user
        groups = set(user.groups.values_list('name', flat=True))

        if request.method != 'GET':
            return render(request, 'teams.html')

        if 'Panel Administrator' in groups or 'Project Manager' in groups:
            context = {
                'teams': Team.objects.all(),
                'all_users': User.objects.all(),
            }

            return render(request, 'add_team.html', context)

        return HttpResponseForbidden("No tienes permisos para acceder a esta página.")

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    
@require_http_methods(["POST"])
@login_required
@group_required('Panel Administrator', 'Project Manager')
def create_team(request):
    try:
        # Obtener datos del formulario
        name = request.POST.get('name')
        description = request.POST.get('description')
        member_ids = request.POST.getlist('members') 

        team = Team.objects.create(
            name=name,
            description=description,
        )        
        # Asignar miembros si existen
        if member_ids:
            team.members.set(member_ids)
        
        return JsonResponse({'status': 'success',
                                 'message': 'Team created successfully'
                                 }, status=201) 
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    


@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Project Manager')
def edit_team(request, team_id):
    try:
        context = {}
        # Obtenemos el grupo del usuario actual
        user_group = request.user.groups.all()
        # Obtener el proyecto por ID
        team  = get_object_or_404(Team, id=team_id)
        
        context = {
            'id': team.id,
            'name': team.name,
            'description': team.description,
            'members': team.members.all(),
            'groups': user_group,
            "all_users": User.objects.all(),
        }
        return render(request, 'edit_team.html', context)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["POST"])
@login_required
@group_required('Panel Administrator', 'Project Manager')
def update_team(request, team_id):
    try:
        team = get_object_or_404(Team, id=team_id)
        name = request.POST.get("name")
        description = request.POST.get("description")

        # members[] puede venir vacío
        member_ids = request.POST.getlist("members")

        # Actualizar datos del Team
        team.name = name
        team.description = description
        team.save()

        # Actualizar miembros
        # Sobreescribe todos los miembros actuales
        team.members.set(member_ids)

        return JsonResponse({
                "status": "success",
                "message": "Team updated successfully"
            }, status=200)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["POST"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Project Manager')
def leave_team(request, team_id):
    try:
        print("Entra a team_leave")
        # Obtener el team por ID
        team = get_object_or_404(Team, id=team_id)
        # Quitar al usuario del team
        team.members.remove(request.user)
        
        return JsonResponse({
            'status': 'success',
            'message': 'You have left the team successfully.'
        }, status=200)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    
@require_http_methods(["DELETE"])
@login_required
@group_required('Panel Administrator', 'Project Manager')
def delete_team(request, team_id):
    try:
        # Obtener el proyecto por ID
        team = get_object_or_404(Team, id=team_id)
        print(team)
        team.delete()
        
        return JsonResponse({'status': 'success', 'message': 'Team deleted successfully'}, status=200)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)