from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from uprofile.decorators import group_required
from .models import Ticket, User, Priority, Status, Project
from teams.models import Team
from django.http import JsonResponse
from django.shortcuts import get_object_or_404

# Create your views here.
@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies',)
def home(request):
    user = request.user
    tickets_list = []
    context = {}
    
    def get_data_members(members_info):
        members_assigned = []
        for username, first_name, last_name in members_info:
                    members_assigned.append({
                        'username': username,
                        'first_name': first_name,
                        'last_name': last_name,
                        'full_name': first_name + ' ' + last_name
                    })
        return members_assigned
                    
    def get_ticket_data(tickets, include_members_assigned=False):
        data = []
        type_ticket = ''
        for t in tickets:
            if include_members_assigned:
                members = t.assigned_to.values_list('username', flat=True)
                members_info = User.objects.filter(username__in=members).values_list('username', 'first_name', 'last_name')
                members_assigned = get_data_members(members_info)
                
            # Procesar el status
            status = t.status.status.lower() if t.status.status != 'Waiting for Customer' else 'waiting'
            
            match t.type_ticket:
                case 'feature':
                    type_ticket = 'Feature'
                case 'bug':
                    type_ticket = 'Bug'
                case 'support':
                    type_ticket = 'Support Request'
                case 'access':
                    type_ticket = 'Access Request'
                
            user_created_by = User.objects.get(username=t.created_by)
            created_by = {
                'username': user_created_by.username,
                'first_name': user_created_by.first_name,
                'last_name': user_created_by.last_name,
                'full_name': user_created_by.first_name + ' ' + user_created_by.last_name
            }
            
            ticket_info = {
                'id': t.id,
                'priority': t.priority.priority,
                'title': t.title,
                'description' : t.description,
                'type' : type_ticket,
                'created_at': t.created_at,
                'status': status,
                'created_by': created_by,
                'end_datetime': t.end_datetime,
                'assigned_to': members_assigned,
                'project' : t.project.name,
                'last_updated': t.last_updated,
            }
            
            data.append(ticket_info)
        return data
    
    if user.groups.filter(name='Panel Administrator').exists():
        all_tickets = Ticket.objects.count()
        open_tickets = Ticket.objects.filter(status=10).count()
        assigned_tickets = Ticket.objects.filter(status=11).count()
        resolved_tickets = Ticket.objects.filter(status=12).count()
        waiting_tickets = Ticket.objects.filter(status=13).count()
        closed_tickets = Ticket.objects.filter(status=14).count()
         
        tickets = Ticket.objects.select_related('priority', 'status', 'project', 'created_by')\
                    .prefetch_related('assigned_to')\
                        .order_by('status__id', '-created_at', '-priority__id')
                                
        tickets_list = get_ticket_data(tickets, include_members_assigned=True)
        
        tickets_count = {
            'all_tickets': all_tickets,
            'open_tickets': open_tickets,
            'assigned_tickets': assigned_tickets,
            'resolved_tickets': resolved_tickets,
            'waiting_tickets': waiting_tickets,
            'closed_tickets': closed_tickets,
        }
        
        context = {
            'ticket_list': tickets_list,
            'tickets_count': tickets_count,
            'group_name': 'Panel Administrator'
        }
        
    if user.groups.filter(name='Aggregatum Internal').exists():
        projects = {}
        user_team = Team.objects.filter(members=user).prefetch_related('members')
        projects_related = Project.objects.filter(team__in=user_team).select_related('team')
        tickets_per_project = Ticket.objects.filter(project__in=projects_related).select_related('project')
        
        all_tickets = tickets_per_project.count()
        open_tickets = tickets_per_project.filter(status=10).count()
        assigned_tickets = tickets_per_project.filter(status=11).count()
        resolved_tickets = tickets_per_project.filter(status=12).count()
        waiting_tickets = tickets_per_project.filter(status=13).count()
        closed_tickets = tickets_per_project.filter(status=14).count()    
       
        tickets_count = {
            'all_tickets': all_tickets,
            'open_tickets': open_tickets,
            'assigned_tickets': assigned_tickets,
            'resolved_tickets': resolved_tickets,
            'waiting_tickets': waiting_tickets,
            'closed_tickets': closed_tickets,
        }
        
        tickets_list = get_ticket_data(tickets_per_project, include_members_assigned=True)
        
        context = {
            'ticket_list': tickets_list,
            'tickets_count': tickets_count,
            'group_name': 'Aggregatum Internal'
        }
        
    if user.groups.filter(name='Other Companies').exists():
        projects_related = Project.objects.filter(external_users=user).prefetch_related('external_users')
        tickets_per_project = Ticket.objects.filter(project__in=projects_related).select_related('project')
        
        all_tickets = tickets_per_project.count()
        open_tickets = tickets_per_project.filter(status=10).count()
        assigned_tickets = tickets_per_project.filter(status=11).count()
        resolved_tickets = tickets_per_project.filter(status=12).count()
        waiting_tickets = tickets_per_project.filter(status=13).count()
        closed_tickets = tickets_per_project.filter(status=14).count()    
       
        tickets_count = {
            'all_tickets': all_tickets,
            'open_tickets': open_tickets,
            'assigned_tickets': assigned_tickets,
            'resolved_tickets': resolved_tickets,
            'waiting_tickets': waiting_tickets,
            'closed_tickets': closed_tickets,
        }
        
        tickets_list = get_ticket_data(tickets_per_project, include_members_assigned=True)
        
        context = {
            'ticket_list': tickets_list,
            'tickets_count': tickets_count,
            'group_name': 'Other Companies'
        }

    return render(request, 'tickets.html', context)

@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies')
def get_ticket_details(request, ticket_id):
    user = request.user
    
    try:
        ticket = Ticket.objects.select_related('priority', 'status', 'project', 'created_by')\
                      .prefetch_related('assigned_to')\
                      .get(id=ticket_id)
        
        if not user.groups.filter(name__in=['Panel Administrator', 'Aggregatum Internal', 'Other Companies']).exists():
            return JsonResponse({'error': 'No tienes permiso para ver este ticket'}, status=403)
        
        # Obtener usuarios asignados
        members = ticket.assigned_to.values_list('username', flat=True)
        members_info = User.objects.filter(username__in=members).values_list('username', 'first_name', 'last_name')
        
        members_assigned = []
        for username, first_name, last_name in members_info:
            members_assigned.append({
                'username': username,
                'first_name': first_name,
                'last_name': last_name,
                'full_name': first_name + ' ' + last_name
            })
        
        # Procesar el status
        status = ticket.status.status.lower() if ticket.status.status != 'Waiting for Customer' else 'waiting'
        
        # Obtener datos del usuario creador
        user_created_by = User.objects.get(username=ticket.created_by)
        created_by = {
            'username': user_created_by.username,
            'first_name': user_created_by.first_name,
            'last_name': user_created_by.last_name,
            'full_name': user_created_by.first_name + ' ' + user_created_by.last_name
        }
        
        # Construir respuesta JSON
        ticket_data = {
            'id': ticket.id,
            'priority': ticket.priority.priority,
            'title': ticket.title,
            'description': ticket.description,
            'type': ticket.type_ticket,
            'created_at': ticket.created_at.strftime('%B %d, %Y, %I:%M %p').replace('AM', 'a.m.').replace('PM', 'p.m.'),
            'last_updated': ticket.last_updated.strftime('%B %d, %Y, %I:%M %p').replace('AM', 'a.m.').replace('PM', 'p.m.'),
            'status': status,
            'created_by': created_by,
            'end_datetime': ticket.end_datetime.strftime('%B %d, %Y, %I:%M %p').replace('AM', 'a.m.').replace('PM', 'p.m.') if ticket.end_datetime else None,
            'assigned_to': members_assigned,
            'project': ticket.project.name
        }
        
        return JsonResponse(ticket_data)
        
    except Ticket.DoesNotExist:
        return JsonResponse({'error': 'Ticket not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies')
def get_users_by_team(request):
    project_id = request.GET.get('project_id')
    users = []
    
    if project_id:
        try:
            # Obtener el equipo asociado al proyecto
            project = Project.objects.get(id=project_id)
            team = project.team
            
            # Obtener los usuarios del equipo
            users = list(User.objects.filter(teams=team).values('id', 'first_name', 'last_name'))
        except Project.DoesNotExist:
            pass
    
    return JsonResponse({'users': users})

@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies')
def add_ticket(request):
    try:
        actual_user = request.user
        context = {}
        
        # Enviar todos los datos si el usuario es del grupo 'Panel Administrator'
        if actual_user.groups.filter(name='Panel Administrator').exists():
            projects = Project.objects.all().select_related('team')
            priorities = Priority.objects.all()
            statuses = Status.objects.filter(category='ticket').order_by('id')
            
            context = {
                'projects': projects,
                'priorities': priorities,
                'statuses': statuses,
                'group_name': 'Panel Administrator'
            }
            
        elif actual_user.groups.filter(name='Aggregatum Internal').exists():
            # Obtener equipos del usuario
            teams = actual_user.teams.all()
            # Obtener proyectos de acuerdo a sus equipos
            projects = Project.objects.filter(team__in=teams).select_related('team')
            priorities = Priority.objects.all()
            statuses = Status.objects.filter(category='ticket').order_by('id')
            
            context = {
                'projects': projects,
                'priorities': priorities,
                'statuses': statuses,
                'group_name': 'Aggregatum Internal'
            }
            
        elif actual_user.groups.filter(name='Other Companies').exists():
            projects = Project.objects.filter(external_users=actual_user)
            priorities = Priority.objects.all()
            statuses = Status.objects.filter(category='ticket').order_by('id')
            
            context = {
                'projects': projects,
                'priorities': priorities,
                'statuses': statuses,
                'group_name': 'Other Companies'
            }
            
        return render(request, 'add_ticket.html', context)
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies')
def create_ticket(request):
    try:
        actual_user = request.user
        context = {}
        # Obtenemos los datos del formulario
        title = request.POST.get('title')
        project_id = request.POST.get('project')
        description = request.POST.get('description')
        type_ticket = request.POST.get('type_ticket')
        priority_id = request.POST.get('priority')
        status_id = request.POST.get('status')
        end_datetime = request.POST.get('end_datetime')
        assigned_to = request.POST.getlist('assigned_to')
        
        # Obtener instancias de proyecto y status
        project = Project.objects.get(id=project_id)
        status = Status.objects.get(id=status_id)
        priority = Priority.objects.get(id=priority_id)
        
        if(end_datetime == ''):
            end_datetime = None
        
        ticket = Ticket.objects.create(
            title=title,
            project=project,
            description=description,
            type_ticket=type_ticket,
            priority=priority,
            status=status,
            end_datetime=end_datetime,
            created_by=actual_user,
        )
        
        if ticket:
            # Asignar usuarios al ticket
            if assigned_to:
                ticket.assigned_to.set(assigned_to)
            return JsonResponse({'message': 'Ticket created successfully', 'status': 200})
        else:
            return JsonResponse({'message': 'Error creating ticket', 'status': 500})
    except Exception as e:
        print(e)
        return JsonResponse({'error': str(e)}, status=500)
    