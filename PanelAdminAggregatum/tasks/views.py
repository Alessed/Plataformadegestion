from django.shortcuts import render
from .models import Task, Status, Priority, User
from projects.models import Project
from teams.models import Team
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from uprofile.decorators import group_required
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.contrib.auth.models import Group
from django.template.loader import render_to_string
from django.core.mail import send_mail, EmailMessage
from django.conf import settings


def get_task_data(tasks, include_members_assigned=False, group_name=None):
        members_assigned = []
        data = []
        status_class = ''
        for t in tasks:
            if include_members_assigned:
                members_assigned = []
                members = t.assigned_to.values_list('username', flat=True)
                members_info = User.objects.filter(username__in=members).values_list('username', 'first_name', 'last_name')
                for username, first_name, last_name in members_info:
                    members_assigned.append({
                        'username': username,
                        'first_name': first_name,
                        'last_name': last_name
                    })

            if t.status.status == 'Not Started':
                status_class = 'not-started'
            elif t.status.status == 'In Progress':
                status_class = 'progress'
            elif t.status.status == 'Testing':
                status_class = 'testing'
            elif t.status.status == 'Completed':
                status_class = 'completed'
                
            task_info = {
                'id': t.id,
                'title': t.title,
                'description': t.description,
                'status': t.status,
                'status_class': status_class,
                'priority': t.priority,
                'start_date': t.start_date,
                'estimated_end_date': t.estimated_end_date,
                'end_date': t.end_date,
                'last_updated': t.last_updated,
                'project': t.project,
                'assigned_to': members_assigned,
            }
            if group_name:
                task_info['group_name'] = group_name
            data.append(task_info)
        return data
    
    
@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', )
def home(request):
    try:
        user = request.user
        task_list = []
        
        # Panel Administrador
        if user.groups.filter(name='Panel Administrator').exists():
            all_tasks = Task.objects.count()
            not_started_tasks = Task.objects.filter(status=6).count()
            in_progress_tasks = Task.objects.filter(status=7).count()
            testing_tasks = Task.objects.filter(status=8).count()
            completed_tasks = Task.objects.filter(status=9).count()

            tasks = Task.objects.select_related('status', 'priority', 'project')\
                        .prefetch_related('assigned_to')\
                        .order_by('-created_at', '-priority')

            task_list = get_task_data(tasks, include_members_assigned=True, group_name='Panel Administrator')
            tasks_count = {
                'all_tasks': all_tasks,
                'not_started': not_started_tasks,
                'in_progress': in_progress_tasks,
                'testing': testing_tasks,
                'completed': completed_tasks,
            }
        
            context = {
                'task_list': task_list,
                'tasks_count': tasks_count,
            }
            
        # Aggregatum Internal
        elif user.groups.filter(name='Aggregatum Internal').exists():
            all_tasks = Task.objects.filter(assigned_to=user).count()
            not_started_tasks = Task.objects.filter(status=6, assigned_to=user).count()
            in_progress_tasks = Task.objects.filter(status=7, assigned_to=user).count()
            testing_tasks = Task.objects.filter(status=8, assigned_to=user).count()
            completed_tasks = Task.objects.filter(status=9, assigned_to=user).count()

            # 'Q' en las consultas nos permite hacer consultas complejas en este caso con un OR
            tasks = Task.objects.select_related('status', 'priority', 'project')\
                    .prefetch_related('assigned_to')\
                    .filter(
                        (Q(assigned_to=user) | Q(assigned_to__isnull=True)) &
                        Q(project__team__members=user)
                    )\
                    .order_by('-created_at', '-priority__id')
                        
            task_list = get_task_data(tasks, include_members_assigned=True, group_name='Aggregatum Internal')

            tasks_count = {
                'all_tasks': all_tasks,
                'not_started': not_started_tasks,
                'in_progress': in_progress_tasks,
                'testing': testing_tasks,
                'completed': completed_tasks,
            }

            context = {
                'task_list': task_list,
                'tasks_count': tasks_count,
            }
        else:
            return render(request, 'home.html')

        return render(request, 'tasks.html', context)
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', )
def get_users_by_team(request):
    project_id = request.GET.get('project_id')
    users = []
    customers = []
    
    if project_id:
        try:
            # Obtener el equipo asociado al proyecto
            project = Project.objects.get(id=project_id)
            team = project.team

            # Obtener los usuarios del equipo
            users = list(User.objects.filter(teams=team).values('id', 'first_name', 'last_name'))
            
            # # Customer principal
            # customers.append({
            #     'id': project.customer.id,
            #     'name': project.customer.name
            # })

            # Sub customers
            for sub in project.sub_customers.all():
                customers.append({
                    'id': sub.id,
                    'name': sub.name
                })

        except Project.DoesNotExist:

            pass
    
    return JsonResponse({
        'users': users,
        'customers': customers
    })

@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', )
def add_task(request):
    try:
        # Variables para obtener los datos desde la base
        actual_user = request.user
        projects_list = []
        status_list = []
        priority_list = []
        teams_list = []
        members_list = []
        
        # Obtener los estatus relacionados con las tareas
        status_list = list(Status.objects.filter(category='task').values('id', 'status'))
            
        # Obtener las prioridades
        priority_list = list(Priority.objects.all().values('id','priority'))
            
        if actual_user.groups.filter(name='Aggregatum Internal').exists():
            # Obtener los proyectos asignados al usuario
            teams_list = Team.objects.filter(members=actual_user).values('name')
            projects_list = list(Project.objects.filter(team__name__in=teams_list, active=True).values('id','name'))
        
        elif actual_user.groups.filter(name='Panel Administrator').exists():
            # Obtener los proyectos activos
            projects_list = list(Project.objects.filter(active=True).values('id','name'))

            
        context = {'projects': projects_list, 'statuses': status_list, 'priorities': priority_list}
        return render(request, 'add_task.html', context)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["POST"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', )
def create_task(request):
    # Obtener los datos del formulario
    title = request.POST.get('title')
    project_id = request.POST.get('project')
    description = request.POST.get('description')
    start_date = request.POST.get('start_date')
    estimated_end_date = request.POST.get('estimated_end_date')
    status_id = request.POST.get('status')
    priority_id = request.POST.get('priority')
    assigned_to = request.POST.getlist('assigned_to')
    notification_users = []
    try:
        # Crear la tarea
        task = Task.objects.create(
            title=title,
            project_id=project_id,
            description=description,
            start_date=start_date,
            estimated_end_date=estimated_end_date,
            status_id=status_id,
            priority_id=priority_id,
        )
        
        # Validar que se creó correctamente
        if task and task.id:
            # Asignar usuarios si los hay
            if assigned_to:
                task.assigned_to.set(assigned_to)
                
                assigned_users = task.assigned_to.all()
                assigned_emails = [u.email for u in assigned_users if u.email]

                # Agregar correos a la lista de notificaciones
                notification_users.extend(assigned_emails)

                
                # Determinar color según prioridad
                priority_color = "#4CAF50"  # Verde por defecto

                if task.priority.priority.lower() == "high":
                    priority_color = "#e53935"  # Rojo
                    priority = "HIGH"
                elif task.priority.priority.lower() == "medium":
                    priority_color = "#fb8c00"  # Naranja
                    priority = "MEDIUM"
                elif task.priority.priority.lower() == "low":
                    priority_color = "#43a047"  # Verde
                    priority = "LOW"
                # Datos de ejemplo que pueden venir de una base de datos o formularios
                data = {
                        'title': title,
                        'project': task.project,
                        'description': task.description,
                        'start_date': start_date,
                        'end_date':estimated_end_date,
                        'status':task.status,
                        'priority':priority,
                        'priority_color': priority_color,
                    }
                # notification_users.append('dsalazar@aggregatum.com')
                # notification_users.append('agarcia@aggregatum.com')
                # Renderizar la plantilla con el contexto (sustituyendo las variables en el HTML)
                subject = f"TAREA #{task.id}"
                message = render_to_string('email_task.html', data)  # Carga la plantilla y la personaliza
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

            return JsonResponse({
                'status': 'success', 
                'message': 'Task created successfully'
            }, status=201)
        else:
            return JsonResponse({
                'status': 'error', 
                'message': 'An error was ocurred while creating the task'
            }, status=400)

    except Exception as e:
        return JsonResponse({
            'status': 'error', 
            'message': f'Error: {str(e)}'
        }, status=500)
        
@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', )
def task_details(request, task_id):
    try:
        actual_user = request.user
        task = get_object_or_404(
            Task.objects.select_related('status', 'priority', 'project')
                        .prefetch_related('assigned_to'),
            id=task_id
        )
        
        context = {
            'id': task.id,
            'title': task.title,
            'description': task.description,
            'last_updated': task.last_updated,
            'start_date': task.start_date,
            'estimated_end_date': task.estimated_end_date,
            'end_date': task.end_date,
            'priority': task.priority,
            'status': task.status,
            'project': task.project,
            'assigned_to': task.assigned_to,
            'doc_link': task.doc_link,
        }    
        return render(request, 'task_details.html', context)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    
    
@require_http_methods(["PUT"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', )
def task_completed(request, task_id):
    try:
        task = get_object_or_404(Task, id=task_id)
        
        # Actualizar el estado de la tarea a "Completed" y la fecha 
        completed_status = Status.objects.get(status='Completed')
        task.status_id = completed_status.id
        
        nowDate = timezone.now().date()
        if(task.start_date > nowDate):
            return JsonResponse({'message': 'The start date can\'t be greather than the actual date. '}, status=400)
        else:
            task.end_date = nowDate
            task.save()
            return JsonResponse({'message': 'This task has been completed successfully!'}, status=200)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', )
def edit_task(request, task_id):
    try:
        # Obtener valores de la tarea a editar
        task = get_object_or_404(
            Task.objects.select_related('status', 'priority', 'project')
                        .prefetch_related('assigned_to'),
            id=task_id
        )
        
        # Variables para obtener los datos desde la base
        actual_user = request.user
        projects_list = []
        status_list = []
        priority_list = []
        teams_list = []
        members_list = []
        
        # Obtener los estatus relacionados con las tareas
        status_list = list(Status.objects.filter(category='task').values('id', 'status'))
            
        # Obtener las prioridades
        priority_list = list(Priority.objects.all().values('id','priority'))
            
        if actual_user.groups.filter(name='Aggregatum Internal').exists():
            # Obtener los proyectos asignados al usuario
            teams_list = Team.objects.filter(members=actual_user).values('name')
            projects_list = list(Project.objects.filter(team__name__in=teams_list, active=True).values('id','name'))
        
        elif actual_user.groups.filter(name='Panel Administrator').exists():
            # Obtener los proyectos activos
            projects_list = list(Project.objects.filter(active=True).values('id','name'))

        context = {
            'id': task.id,
            'title': task.title,
            'description': task.description,
            'last_updated': task.last_updated,
            'start_date': task.start_date,
            'estimated_end_date': task.estimated_end_date,
            'end_date': task.end_date,
            'priority': task.priority,
            'status': task.status,
            'project': task.project,
            'assigned_to': task.assigned_to,
            'projects': projects_list,
            'statuses': status_list,
            'priorities': priority_list,
            'doc_link': task.doc_link,
        }    

        return render(request, 'edit_task.html', context)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    
    
@require_http_methods(["POST"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', )
def update_task(request, task_id):
    try: 
        if(task_id == None or task_id == ''):
            return JsonResponse({'message': 'An error was ocurred while updating the task.'}, status=400)
        
        # Obtener los datos del formulario
        title = request.POST.get('title')
        project_id = request.POST.get('project')
        description = request.POST.get('description')
        start_date = request.POST.get('start_date')
        estimated_end_date = request.POST.get('estimated_end_date')
        status_id = request.POST.get('status')
        priority_id = request.POST.get('priority')
        assigned_to = request.POST.getlist('assigned_to')
        doc_link = request.POST.get('ef_link')
        print(doc_link)
        
        # Obtener objeto de la tarea a editar
        task = get_object_or_404(Task, id=task_id)
        task.title = title
        task.project_id = project_id
        task.description = description
        task.start_date = start_date
        task.estimated_end_date = estimated_end_date
        task.status_id = status_id
        task.priority_id = priority_id
        task.assigned_to.set(assigned_to)
        task.doc_link = doc_link

        if status_id == '9':  # Si el estado es "Completed"
            nowDate = timezone.now().date()
            task.end_date = nowDate
        
        # Guardar los cambios
        task.save()
        return JsonResponse({'message': 'Task updated successfully!'}, status=200)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
        

@require_http_methods(["DELETE"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', )
def delete_task(request, task_id):
    try:
        task = get_object_or_404(Task, id=task_id)
        task.delete()
        return JsonResponse({'message': 'This task has been deleted successfully!'}, status=200)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
        