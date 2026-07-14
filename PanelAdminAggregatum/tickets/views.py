from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from uprofile.decorators import group_required
from .models import Ticket, User, Priority, Status, Project
from teams.models import Team
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.core.mail import send_mail, EmailMessage
from django.conf import settings
from collections import defaultdict


# Create your views here.
def home(request):
    user = request.user
    tickets_query = None
    group_name = ""
    
    
    def get_data_members(members_info):
        members_assigned = []
        for username, first_name, last_name in members_info:
            members_assigned.append({
                'username': username,
                'first_name': first_name,
                'last_name': last_name,
                'full_name': f"{first_name} {last_name}"
            })
        return members_assigned
                    
    def get_ticket_data(tickets, include_members_assigned=False):
        data = []
        for t in tickets:
            members_assigned = []
            if include_members_assigned:
                members = t.assigned_to.values_list('username', flat=True)
                members_info = User.objects.filter(username__in=members).values_list('username', 'first_name', 'last_name')
                members_assigned = get_data_members(members_info)
                
            status = t.status.status.lower() if t.status.status != 'Waiting for Customer' else 'waiting'
            
            # Mapeo de tipos de ticket para visualización
            type_map = {
                'feature': 'Feature',
                'bug': 'Bug',
                'support': 'Support Request',
                'access': 'Access Request'
            }
            type_ticket_display = type_map.get(t.type_ticket, 'Support Request')
            
            # El objeto 't.created_by' ya viene optimizado por select_related
            ticket_info = {
                'id': t.id,
                'ticket_number': t.ticket_number, 
                'priority': t.priority.priority,
                'title': t.title,
                'description': t.description,
                'type': type_ticket_display,
                'created_at': t.created_at,
                'status': status,
                'created_by': {
                    'username': t.created_by.username,
                    'full_name': f"{t.created_by.first_name} {t.created_by.last_name}"
                },
                'end_datetime': t.end_datetime,
                'assigned_to': members_assigned,
                'project': t.project.name,
                'last_updated': t.last_updated,
                'doc_link': t.doc_link,
            }
            data.append(ticket_info)
        return data

    # --- 1. DEFINICIÓN DE CONSULTAS POR GRUPO ---
    # Ordenamos por nombre de proyecto y número de ticket para el agrupamiento
    if user.groups.filter(name='Panel Administrator').exists() or user.groups.filter(name='Project Manager').exists() :
        tickets_query = Ticket.objects.select_related('priority', 'status', 'project', 'created_by')\
                                     .prefetch_related('assigned_to')\
                                     .order_by('project__name', 'ticket_number')
        group_name = 'Panel Administrator'
        
    elif user.groups.filter(name='Aggregatum Internal').exists():
        user_team = Team.objects.filter(members=user)
        projects_related = Project.objects.filter(team__in=user_team)
        tickets_query = Ticket.objects.filter(project__in=projects_related)\
                                     .select_related('priority', 'status', 'project', 'created_by')\
                                     .prefetch_related('assigned_to')\
                                     .order_by('project__name', 'ticket_number')
        group_name = 'Aggregatum Internal'
        
    elif user.groups.filter(name='Other Companies').exists():
        projects_related = Project.objects.filter(external_users=user)
        tickets_query = Ticket.objects.filter(project__in=projects_related)\
                                     .select_related('priority', 'status', 'project', 'created_by')\
                                     .prefetch_related('assigned_to')\
                                     .order_by('project__name', 'ticket_number')
        group_name = 'Other Companies'
    else:
        return render(request, 'home.html')

    # --- 2. CONTEO DE TICKETS ---
    tickets_count = {
        'all_tickets': tickets_query.count(),
        'open_tickets': tickets_query.filter(status=10).count(),
        'assigned_tickets': tickets_query.filter(status=11).count(),
        'resolved_tickets': tickets_query.filter(status=12).count(),
        'waiting_tickets': tickets_query.filter(status=13).count(),
        'closed_tickets': tickets_query.filter(status=14).count(),
    }

    # --- 3. PROCESAMIENTO Y AGRUPAMIENTO ---
    # Obtenemos la lista plana procesada
    tickets_list_flat = get_ticket_data(tickets_query, include_members_assigned=True)
    
    # Agrupamos los tickets por el nombre del proyecto en un diccionario
    grouped_tickets = defaultdict(list)
    for ticket in tickets_list_flat:
        grouped_tickets[ticket['project']].append(ticket)

    context = {
        'grouped_tickets': dict(grouped_tickets), # Diccionario para los separadores en el HTML
        'ticket_list': tickets_list_flat,         # Lista plana para compatibilidad con el JS
        'tickets_count': tickets_count,
        'group_name': group_name
    }

    return render(request, 'tickets.html', context)

@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies', 'Project Manager')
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
            'ticket_number': ticket.ticket_number,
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
            'project': ticket.project.name,
            'doc_link': ticket.doc_link,
        }
        
        return JsonResponse(ticket_data)
        
    except Ticket.DoesNotExist:
        return JsonResponse({'error': 'Ticket not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies', 'Project Manager')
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
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies', 'Project Manager')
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
            
        elif actual_user.groups.filter(name='Aggregatum Internal').exists() or actual_user.groups.filter(name='Project Manager').exists() :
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
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies', 'Project Manager')
def create_ticket(request):
    try:
        actual_user = request.user
        notification_users = []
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
                # Formateamos el número secuencial recién generado
                formatted_number = str(ticket.ticket_number).zfill(2)

                assigned_users = ticket.assigned_to.all()
                assigned_emails = [u.email for u in assigned_users if u.email]

                # Agregar correos a la lista de notificaciones
                # notification_users.append('agarcia@aggregatum.com')
                notification_users.extend(assigned_emails)

                # Determinar color según prioridad
                priority_color = "#4CAF50"  # Verde por defecto

                if priority.priority.lower() == "high":
                    priority_color = "#e53935"  # Rojo
                    priority = "HIGH"
                elif priority.priority.lower() == "medium":
                    priority_color = "#fb8c00"  # Naranja
                    priority = "MEDIUM"
                elif priority.priority.lower() == "low":
                    priority_color = "#43a047"  # Verde
                    priority = "LOW"
               
                # Determinar color según status
                status_color = "#1e88e5"  # Azul por defecto

                if status.status.lower() == "open":
                    status_color = "#1e88e5"  # Azul
                    status = "OPEN"
                elif status.status.lower() == "assigned":
                    status_color = "#fb8c00"  # Naranja
                    status = "ASSIGNED"
                elif status.status.lower() == "resolved":
                    status_color = "#43a047"  # Verde
                    status = "RESOLVED"
                # Datos de ejemplo que pueden venir de una base de datos o formularios
                data = {
                        'ticket_number': formatted_number,
                        'title': title,
                        'project': project,
                        'description': description,
                        'type_ticket': type_ticket,
                        'priority':priority,
                        'priority_color': priority_color,
                        'status': status,
                        'status_color': status_color,
                        'end_datetime': end_datetime,
                        'user':actual_user,
                    }
                
                # Renderizar la plantilla con el contexto (sustituyendo las variables en el HTML)
                
                subject = f"TICKET #{formatted_number} Cliente {ticket.project.customer}"
                print(subject)
                message = render_to_string('email_ticket.html', data)  # Carga la plantilla y la personaliza
                print(message)
                    # Crear el mensaje de correo electrónico
                email = EmailMessage(
                        subject,   # Asunto
                        message,   # Cuerpo del correo
                        settings.EMAIL_HOST_USER,      # Remitente
                        notification_users,    # Destinatario(s)
                    )
                print(email)

                    # Enviar el correo
                email.content_subtype = "html"  # Esto le indica a Django que el contenido es HTML
                email.send(fail_silently=False)  # Envía el correo
            
            return JsonResponse({'message': 'Ticket created successfully', 'status': 200})
        else:
            return JsonResponse({'message': 'Error creating ticket', 'status': 500})
    except Exception as e:
        print(e)
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["DELETE"])
@login_required
@group_required('Panel Administrator','Aggregatum Internal')
def delete_ticket(request, ticket_id):
    try:
        # Obtener el proyecto por ID
        ticket = get_object_or_404(Ticket, id=ticket_id)
        print(ticket)
        ticket.delete()
        
        return JsonResponse({'status': 'success', 'message': 'Team deleted successfully'}, status=200)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    
@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator','Aggregatum Internal', 'Project Manager')
def edit_ticket(request, ticket_id):
    try:
        context = {}
        # Obtener el proyecto por ID
        ticket  = get_object_or_404(Ticket, id=ticket_id)
        context = {
            'ticket': ticket,
            'doc_link': ticket.doc_link,
            "projects": Project.objects.all(),
            "priorities": Priority.objects.all(),
            "statuses": Status.objects.all(),
            "users": User.objects.all(),
        }
        return render(request, 'edit_ticket.html', context)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    

@require_http_methods(["POST"])
@login_required
@group_required('Panel Administrator','Aggregatum Internal', 'Project Manager')
def update_ticket(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    try:
        ticket.title = request.POST.get("title")
        ticket.description = request.POST.get("description")
        ticket.doc_link = request.POST.get('ef_link')

        # Project (FK)
        project_id = request.POST.get("project")
        if project_id:
            ticket.project = get_object_or_404(Project, id=project_id)

        # Type
        ticket.type_ticket = request.POST.get("type_ticket")

        # Priority (FK)
        priority_id = request.POST.get("priority")
        if priority_id:
            ticket.priority = get_object_or_404(Priority, id=priority_id)

        # Status (FK)
        status_id = request.POST.get("status")
        if status_id:
            ticket.status = get_object_or_404(Status, id=status_id)

        # Optional date
        ticket.end_datetime = request.POST.get("end_datetime") or None

        ticket.save()

        # Assigned users (ManyToMany)
        assigned_users_ids = request.POST.getlist("assigned_users[]")
        ticket.assigned_to.set(assigned_users_ids)



        return JsonResponse({
                "status": "success",
                "message": "Team updated successfully"
            }, status=200)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    

@require_http_methods(["POST"])
@login_required
@group_required('Panel Administrator','Aggregatum Internal', 'Project Manager')
def close_ticket(request, ticket_id):
    try:
        # Obtener el proyecto por ID
        ticket = get_object_or_404(Ticket, id=ticket_id)
        if not ticket.doc_link:
            return JsonResponse({
                'error': 'You must attach a document before closing the ticket.'
            }, status=400)
        closed_status = Status.objects.get(status='Closed', category='ticket')
        ticket.status = closed_status
        #ticket.end_datetime = timezone.now()  # opcional 
        ticket.save() 
        
        return JsonResponse({
            'status': 'success',
            'message': 'Ticket closed successfully'
        }, status=200)

    except Status.DoesNotExist:
        return JsonResponse({
            'error': 'Status Closed for category Ticket does not exist'
        }, status=404)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)