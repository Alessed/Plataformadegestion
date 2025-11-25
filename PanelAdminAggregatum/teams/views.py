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
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies')
def home(request):
    try:
        user = request.user
        print("USER", user)
        team_list = []

        def get_team_data():
             data = []
             if user.groups.filter(name='Panel Administrator').exists():
                data = Team.objects.all()
             else:
                print("ENTRA A ELSE") 
                data = user.teams.all()
                print(data)
             
             print("DATA ",data)
             return data
            

        if user.groups.filter(name='Panel Administrator').exists():
                teams_list = Team.objects.all()
                context = {
                    'teams': teams_list,
                    'group_name': 'Panel Administrator',
                }

        else:
                groups = user.groups.values_list('name', flat=True)
                teams_list = user.teams.all()
                #print(groups)
                context = {
                    'teams': teams_list,
                    'group_name': 'Aggregatum Internal' if 'Aggregatum Internal' in groups else 'Other Companies',
                }
            
        return render(request, 'teams.html',context)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    
@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator')
# Mostrar formulario para agregar un nuevo proyecto
def add_team(request):
    try:
        context = {}
        # Verificar que el usuario es del grupo 'Panel Administrator' para crear proyectos
        if request.method != 'GET':
            return render(request, 'teams.html')
        else:
            actual_user = request.user
            if actual_user.groups.filter(name='Panel Administrator').exists():
                teams = Team.objects.all()
                users = User.objects.all()
                # users = User.objects.filter(groups__name='Aggregatum Internal')
                print(users)
                context = {
                    'teams': teams,
                    'all_users': users,
                }
                
                return render(request, 'add_team.html', context)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    
@require_http_methods(["POST"])
@login_required
@group_required('Panel Administrator')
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
@group_required('Panel Administrator')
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
@group_required('Panel Administrator')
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
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies')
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
@group_required('Panel Administrator')
def delete_team(request, team_id):
    try:
        # Obtener el proyecto por ID
        team = get_object_or_404(Team, id=team_id)
        print(team)
        team.delete()
        
        return JsonResponse({'status': 'success', 'message': 'Team deleted successfully'}, status=200)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)