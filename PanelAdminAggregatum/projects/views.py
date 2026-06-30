from django.shortcuts import render,redirect
from .models import Project, Status, Customer
from teams.models import Team
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from uprofile.decorators import group_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.utils import timezone
from django.template.loader import render_to_string
from django.core.mail import send_mail, EmailMessage
from django.conf import settings
from django.http import Http404
from django.db.models import Q
from django.contrib import messages
from datetime import timedelta, datetime


def parse_duration(value):
    """
    Convierte 'HH:MM:SS' a timedelta
    """
    if not value:
        return timedelta()

    try:
        h, m, s = map(int, value.split(':'))
        return timedelta(hours=h, minutes=m, seconds=s)
    except ValueError:
        return None
    
@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies')
def home(request):
    try:
        user = request.user
        project_list = []
        

        def get_progress(project_id):
            try:
                project = Project.objects.get(id=project_id)
                status = project.status.status
                if(status == 'Planning'):
                    return 20
                elif(status == 'Execution'):
                    return 50
                elif(status == 'Monitoring'):
                    return 80
                elif(status == 'Closed' or status == 'Archived'):
                    return 100
                else:
                    return 0
            except Project.DoesNotExist:
                return None
            
        # Obtener diccionario de estados
        def get_status_dict(projects):
            status_ids = projects.values_list('status', flat=True)
            return {s.id: s.status for s in Status.objects.filter(id__in=status_ids)}

        # Obtener datos de los proyectos
        def get_project_data(projects, include_members=False, group_name=None):
            status_dict = get_status_dict(projects)
            data = []
            for p in projects:
                team_id = p['team']
                customer =  p['customer__name']
                progress = get_progress(p['id'])
                members = []

                if include_members:
                    members = Team.objects.filter(id=team_id).values_list('members__username', 'members__first_name', 'members__last_name')
                
                project_info = {
                    'id': p['id'],
                    'name': p['name'],
                    'customer': customer,
                    'team': team_id,
                    'status': status_dict.get(p['status']),
                    'start_date': p['start_date'],
                    'progress': progress,
                }

                if include_members:
                    project_info['members'] = list(members)
                if group_name:
                    project_info['group_name'] = group_name

                data.append(project_info)
            return data

        # Grupo Panel Administrator
        if user.groups.filter(name='Panel Administrator').exists():
            all_projects = Project.objects.count()
            planning_projects = Project.objects.filter(status=1).count()
            execution_projects = Project.objects.filter(status=2).count()
            monitoring_projects = Project.objects.filter(status=3).count()
            closure_projects = Project.objects.filter(status=4).count()

            projects = Project.objects.select_related('status', 'team').values(
                        'id', 'name', 'customer__name', 'team', 'status', 'start_date'
                    ).order_by('status_id')
            project_list = get_project_data(projects, include_members=True, group_name='Panel Administrator')
            projects_count = {
                'all_projects': all_projects,
                'planning_projects': planning_projects,
                'execution_projects': execution_projects,
                'monitoring_projects': monitoring_projects,
                'closed_projects': closure_projects,
            }

            context = {
                'projects': project_list,
                'projects_count': projects_count,
                'group_name': 'Panel Administrator',
            }

        else:
            # Evaluar otros grupos del usuario
            groups = user.groups.values_list('name', flat=True)

            if 'Aggregatum Internal' in groups:
                teams = Team.objects.filter(members=user)
                if teams.exists():
                    projects = Project.objects.filter(team__in=teams, active=True).values(
                        'id', 'name', 'customer__name', 'team', 'status', 'start_date'
                    ).order_by('status_id')
                    print(projects)
                    project_list = get_project_data(projects, include_members=True, group_name='Aggregatum Internal')

            elif 'Other Companies' in groups:
                projects = Project.objects.filter(external_users=user, active=True).values(
                    'id', 'name', 'customer__name', 'team', 'status', 'start_date'
                ).order_by('status_id')
                if projects.exists():
                    project_list = get_project_data(projects, include_members=True, group_name='Other Companies')

            context = {
                'projects': project_list,
                'group_name': 'Aggregatum Internal' if 'Aggregatum Internal' in groups else 'Other Companies',
            }

        return render(request, 'projects.html', context)
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator')
# Mostrar formulario para agregar un nuevo proyecto
def add_project(request):
    try:
        context = {}
        # Verificar que el usuario es del grupo 'Panel Administrator' para crear proyectos
        if request.method != 'GET':
            return render(request, 'projects.html')
        else:
            actual_user = request.user
            if actual_user.groups.filter(name='Panel Administrator').exists():
                customer = Customer.objects.all()
                teams = Team.objects.all()
                project_types = Project._meta.get_field('project_type').choices
                print(project_types)
                statuses = Status.objects.filter(category='project').order_by('id')
                external_users = User.objects.filter(groups__name='Other Companies', is_active=True).values('id', 'first_name', 'last_name').order_by('id')
                context = {
                    'teams': teams,
                    'customers': customer,
                    'statuses': statuses,
                    'external_users': external_users,
                    'project_types':project_types,
                }
                
                return render(request, 'add_project.html', context)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    
@require_http_methods(["POST"])
@login_required
@group_required('Panel Administrator')
def create_project(request):
    try:
        # Obtener datos del formulario
        # name = request.POST.get('name')
        customer_id = request.POST.get('customer')
        print(customer_id)
        customer = get_object_or_404(Customer, id=customer_id)
        print(customer)
        subcustomers = request.POST.getlist('subcustomers')
        print(subcustomers)

        description = request.POST.get('description')
        start_date_str = request.POST.get('start_date')
        start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        estimated_duration = request.POST.get("estimated_duration")
        print(estimated_duration)
        if estimated_duration:
            estimated_duration = parse_duration(estimated_duration)
        else:
            estimated_duration = None
        project_type = request.POST.get('project_type')
        print(project_type)

        # Validar fecha de fin
        end_date = request.POST.get('end_date')
        if(end_date == ''):
            end_date = None
            
        team_id = request.POST.get('team')
        status_id = request.POST.get('status')
        active = request.POST.get('active', 'on') == 'on'
        external_users = request.POST.getlist('external_users')
        
        # Obtener instancias de equipo y estado si existen
        assigned_team = get_object_or_404(Team, id=team_id) if team_id else None
        status = get_object_or_404(Status, id=status_id) if status_id else None
        print("Antes del project create")
        project = Project.objects.create(
            name="",
            description=description,
            project_type=project_type,
            customer=customer,
            estimated_hours=estimated_duration,
            start_date=start_date,
            end_date=end_date,
            team=assigned_team,
            status=status,
            active=active
        )        
    
        print("Despues del project create")
        if project and project.id:
            if external_users:
                project.external_users.set(external_users)
            if subcustomers:
                project.sub_customers.set(subcustomers)
            
            notification_users = []
            
            if assigned_team:
                team_members = assigned_team.members.all()  # <-- Aquí vienen los usuarios
                team_emails = [u.email for u in team_members if u.email]
                notification_users.extend(team_emails)
                print(notification_users)
            # notification_users.append('agarcia@aggregatum.com')
            # Datos de ejemplo que pueden venir de una base de datos o formularios
            data = {
                    'name': project.name,
                    'description': description,
                    'customer': customer,
                    'start_date': start_date,
                    'end_date':end_date,
                    'team': assigned_team,
                    'status':status,
                    'active':active,
                    'id':project.id,
                }

            # Renderizar la plantilla con el contexto (sustituyendo las variables en el HTML)
            subject = f"PROYECTO {project.name}"
            message = render_to_string('email_project.html', data)  # Carga la plantilla y la personaliza
                # Crear el mensaje de correo electrónico
            email = EmailMessage(
                    subject,   # Asunto
                    message,   # Cuerpo del correo
                    settings.EMAIL_HOST_USER,      # Remitente
                    notification_users,    # Destinatario(s)
                )

                # Enviar el correo
            email.content_subtype = "html"  # Esto le indica a Django que el contenido es HTML
            email.send(fail_silently=False)  # Envía el correo

            return JsonResponse({'status': 'success',
                                 'message': 'Project created successfully'
                                 }, status=201) 
        else:
            return JsonResponse({
                'status': 'error', 
                'message': 'An error was ocurred while creating the project'
            }, status=400)
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
        
@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies')
def project_details(request, project_id):

    user = request.user

    # Si es administrador, puede ver todo
    try:
        if user.groups.filter(name='Panel Administrator').exists():
            project = Project.objects.get(id=project_id)
        else:
            project = Project.objects.get(
                Q(team__members=user) |
                Q(external_users=user),
                id=project_id
            )

    except Project.DoesNotExist:
        messages.warning(
            request,
            "No tienes permiso para ver ese proyecto o no existe."
        )
        return redirect('projects_home')  # o 'home'
    print(project.customer)
    context = {
        'id': project.id,
        'name': project.name,
        'customer': project.customer,
        'status': project.status.status,
        'active': project.active,
        'start_date': project.start_date,
        'end_date': project.end_date,
        'created_at': project.created_at,
        'description': project.description,
        'team': project.team.name,
        'external_users': project.external_users.all(),
        'groups': user.groups.all(),
        'doc_link': project.doc_link,
        'estimated_hours':project.estimated_hours_hms(),
        'total_estimated_tasks': project.total_estimated_tasks_hms(), # Suma de tareas
        'total_real_hours': project.total_real_hms(), # Tiempo real acumulado
    }

    return render(request, 'project_details.html', context)
    
@require_http_methods(["DELETE"])
@login_required
@group_required('Panel Administrator')
def delete_project(request, project_id):
    try:
        # Obtener el proyecto por ID
        project = get_object_or_404(Project, id=project_id)
        project.delete()
        
        return JsonResponse({'status': 'success', 'message': 'Project deleted successfully'}, status=200)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    
@require_http_methods(["UPDATE", "PUT"]) # UPDATE suele mapear a PUT en fetch
@login_required
@group_required('Panel Administrator')
def change_activity(request, project_id):
    try:
        project = get_object_or_404(Project, id=project_id)

        # Si el status es 'closed', impedimos cualquier cambio de actividad manual
        if project.status.status.lower() == 'closed':
            return JsonResponse({
                'error': 'No puedes activar/inactivar un proyecto que ya ha sido finalizado.'
            }, status=400)
        
        # Si no está completado, permitimos el toggle normal
        project.active = not project.active 
        project.save()
        
        return JsonResponse({'status': 'success', 'message': 'Project visibility modified'}, status=200)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    
@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator')
def edit_project(request, project_id):
    try:
        context = {}
        # Obtener el proyecto por ID
        project  = get_object_or_404(Project, id=project_id)
        # Subcustomers ya asignados
        selected_subcustomers = project.sub_customers.all()

        # Customers disponibles (excluye customer principal y subcustomers ya asignados)
        available_customers = Customer.objects.exclude(
            Q(id=project.customer.id) 
            # Q(id__in=selected_subcustomers.values_list('id', flat=True))
        )
        # Obtener equipos, estados y usuarios externos
        teams = Team.objects.all()
        statuses = Status.objects.filter(category='project').order_by('id')
        external_users = User.objects.filter(groups__name='Other Companies', is_active=True).values('id', 'first_name', 'last_name').order_by('id')

        context = {
            'id': project.id,
            'name': project.name,
            'customer': project.customer,
            'sub_customers': selected_subcustomers,              # seleccionados
            'available_customers': available_customers,          # lista limpia
            'status': project.status,
            'active': project.active,
            'start_date': project.start_date,
            'end_date': project.end_date,
            'created_at': project.created_at,
            'description': project.description,
            'team': project.team,
            'external_users': project.external_users.all(),
            'teams': teams,
            'statuses': statuses,
            'users': external_users,
            'doc_link': project.doc_link,
            'project_type': project.project_type,              # valor actual
            'project_types': project.PROJECT_CHOICES,             # choices
        }
            
        return render(request, 'edit_project.html', context)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["POST"])
@login_required
@group_required('Panel Administrator')
def update_project(request, project_id):
    try:
        # Obtener el proyecto por ID
        if(project_id == None or project_id == ''):
            return JsonResponse({'message': 'An error was ocurred while updating the task.'}, status=400)
        
        # Obtener el proyecto por ID
        project = get_object_or_404(Project, id=project_id)
        
        # Obtener datos del formulario
        name = request.POST.get('name')
        customer = request.POST.get('customer')
        # customer_id = request.POST.get('customer')
        # customer = get_object_or_404(Customer, id=customer_id) if customer_id else None

        description = request.POST.get('description')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        status_id = request.POST.get('status')
        team_id = request.POST.get('team')
        active = request.POST.get('active')
        external_users = request.POST.getlist('external_users')
        doc_link = request.POST.get('ef_link')
        sub_customers_ids = request.POST.getlist('sub_customers')
        
        # Actualizar los campos del proyecto
        project.name = name
        # project.customer = customer
        project.description = description
        project.start_date = start_date
        project.end_date = end_date if end_date else None
        project.status = get_object_or_404(Status, id=status_id) if status_id else None
        project.team = get_object_or_404(Team, id=team_id) if team_id else None
        project.active = active
        project.external_users.set(external_users)
        project.doc_link = doc_link
        project.sub_customers.set(sub_customers_ids)
        
        if((status_id == '4' and not end_date) or (status_id == '5' and not end_date)): # Closed or Archived
            print("Si entre xd")
            date_now = timezone.now().date()
            project.end_date = date_now
        
        project.save()
        return JsonResponse({'message': 'Project updated successfully!'}, status=200)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    

#Completar Project    
@require_http_methods(["PUT"])
@login_required
@group_required('Panel Administrator')
def complete_project(request, project_id):
    try:
        project = get_object_or_404(Project, id=project_id)
        
        # 1. Verificar tareas pendientes (se mantiene igual, buscando 'Completed' en tareas)
        pending_tasks = project.task_set.exclude(status__status__iexact='Completed').count()
        
        if pending_tasks > 0:
            return JsonResponse({
                'error': f'No se puede cerrar el proyecto. Aún quedan {pending_tasks} tareas pendientes.'
            }, status=400)

        # 2. CAMBIO: Obtener el estado "Closed" para Proyectos
        try:
            # Buscamos 'Closed' que es el estado que ya tienes definido
            closed_status = Status.objects.get(status__iexact='Closed', category='project')
        except Status.DoesNotExist:
            return JsonResponse({'error': 'El estado "Closed" para proyectos no existe.'}, status=404)

        # 3. Marcar como cerrado e inactivar
        project.status = closed_status
        project.active = False
        project.save()

        return JsonResponse({'message': '¡Proyecto cerrado y archivado con éxito!'}, status=200)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)