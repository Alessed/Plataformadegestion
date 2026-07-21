from django.shortcuts import render
# 1. Importas los modelos que SÍ pertenecen a la app de tareas
from .models import Task, Status, Priority, User, SubTask
from projects.models import Project, Customer, Project
from teams.models import Team
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from uprofile.decorators import group_required
from django.db import transaction
from django.db.models import Q
from django.db.models.signals import post_save, post_delete
from .signals import update_parent_task_hours
from django.shortcuts import get_object_or_404, render,redirect
from django.utils import timezone
from django.contrib.auth.models import Group
from django.template.loader import render_to_string
from django.core.mail import send_mail, EmailMessage
from django.conf import settings
from datetime import timedelta, datetime
from collections import defaultdict
import json


def get_user_roles(user):
    groups = set(user.groups.values_list('name', flat=True))

    return {
        'is_admin': 'Panel Administrator' in groups,
        'is_pm': 'Project Manager' in groups,
        'is_internal': 'Aggregatum Internal' in groups,
        'is_external': 'Other Companies' in groups,
        'groups': groups,
    }

def get_task_data(tasks, include_members_assigned=False, group_name=None):
        members_assigned = []
        data = []
        status_class = ''
        tasks = tasks.select_related('project__customer') 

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
                'task_number': t.task_number,
                'identifier': t.identifier,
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
                'customer_name': t.project.customer.name if t.project.customer else "No Client",
                'display_customer': t.customer.name if t.customer else t.project.customer.name,
                'assigned_to': members_assigned,
            }
            if group_name:
                task_info['group_name'] = group_name
            data.append(task_info)
        return data
    
 
@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal','Project Manager')
def home(request):
    try:
        user = request.user
        show_history = request.GET.get('show_history') == 'true'
        
        # Parámetros de navegación jerárquica
        cp_id = request.GET.get('cp_id')
        sub_id = request.GET.get('sub_id')
        
        # Evaluar grupo del usuario
        is_admin = user.groups.filter(name='Panel Administrator').exists()
        is_internal = user.groups.filter(name='Aggregatum Internal').exists()
        is_pm = user.groups.filter(name='Project Manager').exists()
        group_name = 'Panel Administrator' if is_admin else ('Aggregatum Internal' if is_internal else 'Project Manager' if is_pm else 'Unknown')

        # ==========================================
        # PASO 1: SELECCIONAR CLIENTE PRINCIPAL
        # ==========================================
        if not cp_id:
            if is_admin or is_pm:
                main_customers = Customer.objects.filter(customer_type='MAIN').order_by('name')
            elif is_internal:
                # Solo ve CPs de los que tiene proyectos asignados
                main_customers = Customer.objects.filter(customer_type='MAIN', projects__team__members=user).distinct().order_by('name')
            else:
                main_customers = []

            context = {
                'selection_step': 1,
                'main_customers': main_customers,
                'group_name': group_name
            }
            return render(request, 'tasks.html', context)

        # ==========================================
        # PASO 2: SELECCIONAR SUBCLIENTE
        # ==========================================
        selected_cp = get_object_or_404(Customer, id=cp_id, customer_type='MAIN')

        if not sub_id:
            sub_customers = Customer.objects.filter(customer_type='SUB', parent=selected_cp).order_by('name')
            print(sub_customers, "SUB CUSTOMERS")
            # --- NUEVA LÓGICA DE SALTO ---
            count = sub_customers.count()
            if count == 0:
                # Si no hay subclientes, ver todo el Cliente Principal
                return redirect(f"{request.path}?cp_id={cp_id}&sub_id=all")
            elif count == 1:
                # Si solo hay uno, ir directo a las tareas de ese subcliente
                only_sub = sub_customers.first()
                return redirect(f"{request.path}?cp_id={cp_id}&sub_id={only_sub.id}")
            # -----------------------------

            context = {
                'selection_step': 2,
                'selected_cp': selected_cp,
                'sub_customers': sub_customers,
                'group_name': group_name
            }
            return render(request, 'tasks.html', context)
        
        # if not sub_id:
        #     # Buscar subclientes que pertenezcan a este Cliente Principal
        #     sub_customers = Customer.objects.filter(customer_type='SUB', parent=selected_cp).order_by('name')
            
        #     context = {
        #         'selection_step': 2,
        #         'selected_cp': selected_cp,
        #         'sub_customers': sub_customers,
        #         'group_name': group_name
        #     }
        #     return render(request, 'tasks.html', context)

        # ==========================================
        # PASO 3: VER TAREAS FILTRADAS
        # ==========================================
        selected_sub = None
        if sub_id != 'all':
            selected_sub = get_object_or_404(Customer, id=sub_id, customer_type='SUB')

        # Construir la query base según los permisos (tu código original)
        if is_admin or is_pm:
            tasks_query = Task.objects.select_related('status', 'priority', 'project__customer')\
                                      .prefetch_related('assigned_to')
        elif is_internal:
            tasks_query = Task.objects.select_related('status', 'priority', 'project__customer')\
                                      .prefetch_related('assigned_to')\
                                      .filter(
                                          (Q(assigned_to=user) | Q(assigned_to__isnull=True)) &
                                          Q(project__team__members=user)
                                      )
        else:
            return render(request, 'home.html')

        # --- APLICAR FILTROS DE LA JERARQUÍA ---
        # 1. Filtrar siempre por el Cliente Principal (a través del proyecto)
        tasks_query = tasks_query.filter(project__customer=selected_cp)
        
        # 2. Filtrar por Subcliente (si no eligió "Ver Todo")
        if selected_sub:
            tasks_query = tasks_query.filter(customer=selected_sub)

        # --- LÓGICA DE FILTRADO PARA EL HISTORIAL ---
        if show_history:
            tasks_query = tasks_query.filter(project__active=False)
        else:
            tasks_query = tasks_query.filter(project__active=True)

        tasks_query = tasks_query.order_by('project__name', 'task_number')

        tasks_count = {
            'all_tasks': tasks_query.count(),
            'not_started': tasks_query.filter(status=6).count(),
            'in_progress': tasks_query.filter(status=7).count(),
            'testing': tasks_query.filter(status=8).count(),
            'completed': tasks_query.filter(status=9).count(),
        }
        
        # NOTA: Asegúrate de tener la función get_task_data definida en tu archivo
        raw_task_list = get_task_data(tasks_query, include_members_assigned=True, group_name=group_name)

        grouped_tasks = defaultdict(list)
        for task in raw_task_list:
            project_key = task['project'] 
            grouped_tasks[project_key].append(task)

        sub_count = Customer.objects.filter(customer_type='SUB', parent=selected_cp).count()
        context = {
            'selection_step': 3,
            'selected_cp': selected_cp,
            'selected_sub': selected_sub,
            'has_multiple_subs': sub_count > 1,
            'grouped_tasks': dict(grouped_tasks), 
            'tasks_count': tasks_count,
            'show_history': show_history, 
            'group_name': group_name,
        }
        return render(request, 'tasks.html', context)
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    


@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Project Manager')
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
@group_required('Panel Administrator', 'Aggregatum Internal', 'Project Manager' )
def add_task(request):
    try:
        # Variables para obtener los datos desde la base
        actual_user = request.user
        cp_id = request.GET.get('cp_id')
        sub_id = request.GET.get('sub_id')
        projects_list = []
        status_list = []
        priority_list = []
        teams_list = []
        members_list = []
            
        # Filtrado de proyectos por permisos
        if actual_user.groups.filter(name__in=['Panel Administrator', 'Project Manager']).exists():
            projects_qs = Project.objects.filter(active=True)
        else:
            projects_qs = Project.objects.filter(team__members=actual_user, active=True)
        
        if cp_id:
            projects_qs = projects_qs.filter(customer_id=cp_id)

        projects_list = list(projects_qs.values('id', 'name'))
        
        status_list = list(Status.objects.filter(category='task').exclude(status__iexact='Completed').values('id', 'status'))
        priority_list = list(Priority.objects.all().values('id','priority'))
            
        context = {
            'projects': projects_list, 
            'statuses': status_list, 
            'priorities': priority_list,
            'preselected_sub': sub_id  # Enviamos el ID del subcliente para el JS
        }
        
        return render(request, 'add_task.html', context)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Project Manager')
def create_task(request):
    # Obtener los datos del formulario
    title = request.POST.get('title')
    project_id = request.POST.get('project')
    customer_id = request.POST.get('customer')
    description = request.POST.get('description')
    start_date = request.POST.get('start_date')
    estimated_end_date = request.POST.get('estimated_end_date')
    estimated_hours = request.POST.get('estimated_hours') 
    estimated_hours_obj = None
    
    start_date_str = request.POST.get('start_date')
    estimated_end_date_str = request.POST.get('estimated_end_date')

    try:
        # El formato de datetime-local es 'YYYY-MM-DDTHH:MM'
        start_date = datetime.strptime(start_date_str, '%Y-%m-%dT%H:%M') if start_date_str else None
        estimated_end_date = datetime.strptime(estimated_end_date_str, '%Y-%m-%dT%H:%M') if estimated_end_date_str else None
    except ValueError:
        return JsonResponse({'status': 'error', 'message': 'Invalid date format'}, status=400)
    
    estimated_hours = request.POST.get('estimated_hours') 
    estimated_hours_obj = None

    if estimated_hours and ':' in estimated_hours:
        try:
            h, m, s = map(int, estimated_hours.split(':'))
            estimated_hours_obj = timedelta(hours=h, minutes=m)
        except ValueError:
            estimated_hours_obj = None

    status_id = request.POST.get('status')
    priority_id = request.POST.get('priority')
    assigned_to = request.POST.getlist('assigned_to')
    notification_users = []

    try:
        # Crear la tarea con el objeto timedelta
        task = Task.objects.create(
            title=title,
            project_id=project_id,
            customer_id=customer_id,
            description=description,
            start_date=start_date,
            estimated_end_date=estimated_end_date,
            estimated_hours=estimated_hours_obj, # Pasamos el objeto, no el string
            status_id=status_id,
            priority_id=priority_id,
            created_by=request.user
        )
        
        # Validar que se creó correctamente
        if task and task.id:
            # Asignar usuarios si los hay
            if assigned_to:
                task.assigned_to.set(assigned_to)
            try:
                assigned_users = task.assigned_to.all()
                assigned_emails = [u.email for u in assigned_users if u.email]

                # Agregar correos a la lista de notificaciones
                notification_users.extend(assigned_emails)
                notification_users.append('recepcion@aggregatum.com')

                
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
                elif task.priority.priority.lower() == "urgent":
                    priority_color = "#e74c3c"  # Rojo
                    priority = "URGENT"
                # Datos de ejemplo que pueden venir de una base de datos o formularios
                data = {
                        'title': title,
                        'project': task.project,
                        'customer': task.customer,
                        'description': task.description,
                        'start_date': start_date,
                        'end_date':estimated_end_date,
                        'estimated_hours': estimated_hours,
                        'status':task.status,
                        'priority':priority,
                        'priority_color': priority_color,
                        'id': task.id,
                    }
                
                # notification_users.append('dsalazar@aggregatum.com')
                # notification_users.append('agarcia@aggregatum.com')
                # Renderizar la plantilla con el contexto (sustituyendo las variables en el HTML)
                subject = f"TAREA {task.identifier} - {task.title}"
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
            except Exception as e:
                print(f"Error enviando correo: {e}")
            return JsonResponse({   
                'status': 'success', 
                'message': f'Task created successfully' #Mensaje personalizado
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
@group_required('Panel Administrator', 'Aggregatum Internal', 'Project Manager')
def task_details(request, task_id):
    try:
        task = get_object_or_404(
            Task.objects.select_related('status', 'priority', 'project', 'project__customer', 'customer') #project__customer para traer el nombre del cliente
                        .prefetch_related('assigned_to', 'subtasks'),
            id=task_id
        )
        
        # Formatear la duración de horas estimadas para el HTML (HH:MM:SS)
        formatted_duration = "00:00"
        if task.estimated_hours:
            total_seconds = int(task.estimated_hours.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60
            formatted_duration = f"{hours:02d}:{minutes:02d}:{seconds:02d} hrs"



        # Formatear Horas Reales (Solo si existen) ---
        formatted_real = None
        if task.real_hours:
            total_seconds = int(task.real_hours.total_seconds())
            h = total_seconds // 3600
            m = (total_seconds % 3600) // 60
            s = total_seconds % 60
            formatted_real = f"{h:02d}:{m:02d}:{s:02d}"

        task_number_formatted = f"{task.task_number:02d}" if task.task_number else "00" #Para mostrar el id formateado a dos cifras ej. 01

        base_seconds = 0
        if task.base_hours:
            base_seconds = int(task.base_hours.total_seconds())
        
        context = {
            'task': task, 
            'task_number': task_number_formatted,
            'id': task.id,
            'title': task.title,
            'parent_customer': task.project.customer.name,
            'sub_customer': task.customer.name if task.customer else None, 
            'project_name': task.project.name,
            'description': task.description,
            'adjustment_comments': task.adjustment_comments,
            'last_updated': task.last_updated,
            'start_date': task.start_date,
            'estimated_end_date': task.estimated_end_date,
            'end_date': task.end_date,
            'priority': task.priority,
            'status': task.status,
            'project_id': task.project.id,
            'assigned_to': task.assigned_to.all(), 
            'doc_link': task.doc_link,
            'estimated_hours': formatted_duration, 
            'real_hours': formatted_real,
            'base_seconds': base_seconds,
            'display_customer': task.customer.name if task.customer else task.project.customer.name,
            'identifier': task.identifier,
        }    
        return render(request, 'task_details.html', context)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    

#FUNCION PARA COMENTARIOS
@require_http_methods(["POST"])
@login_required
def update_task_comments(request, task_id):
    try:
        task = get_object_or_404(Task, id=task_id)
        data = json.loads(request.body)
        
        # Obtenemos el comentario, si no viene, asignamos string vacío
        new_comments = data.get('adjustment_comments', '')
        
        task.adjustment_comments = new_comments
        # Usamos update_fields para optimizar y no re-guardar toda la tarea
        task.save(update_fields=['adjustment_comments', 'last_updated'])
        
        return JsonResponse({'message': 'Comments updated successfully', 'comments': task.adjustment_comments})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)



@require_http_methods(["PUT"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Project Manager')
def task_completed(request, task_id):
    try:
        task = get_object_or_404(Task, id=task_id)

        # Cargar datos del cuerpo de la petición (JSON)
        data = json.loads(request.body)
        real_hours_raw = data.get('real_hours')
        doc_link = data.get('doc_link')
        # Procesar la duración real (HH:MM:SS -> timedelta)
        if real_hours_raw:
            try:
                h, m, s = map(int, real_hours_raw.split(':'))
                task.base_hours = timedelta(hours=h, minutes=m, seconds=s)
                task.real_hours = task.base_hours 
            except (ValueError, IndexError):
                return JsonResponse({'error': 'Invalid format for real hours.'}, status=400)
        if doc_link:
            task.doc_link = doc_link
        # Obtener el estado "Completed"
        try:
            # Usamos iexact para evitar problemas de mayúsculas/minúsculas
            completed_status = Status.objects.get(status__iexact='Completed', category='task')
        except Status.DoesNotExist:
            return JsonResponse({'error': 'Status "Completed" not found in database.'}, status=404)

        task.status = completed_status
        
        # Manejo de fechas (comparación correcta)
        now_datetime = timezone.now()
        now_date = now_datetime.date()

        # Extraemos solo la fecha para comparar
        start_date_val = task.start_date.date() if task.start_date else None

        if start_date_val > now_date:
            return JsonResponse({
                'error': f'The start date ({start_date_val}) can\'t be greater than the actual date ({now_date}).'
            }, status=400)
        
        # Actualizar fecha de fin y guardar
        task.end_date = now_date
        task.save()
        
        return JsonResponse({'message': 'This task has been completed successfully!'}, status=200)
    
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON body.'}, status=400)
    except Exception as e:
        # Devolvemos el error real al frontend 
        return JsonResponse({
            'error': 'Internal Server Error',
            'details': str(e) # Solo usa 'details' en desarrollo
        }, status=500)



@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Project Manager' )
def edit_task(request, task_id):
    try:
        # Obtener valores de la tarea a editar
        task = get_object_or_404(
            Task.objects.select_related('status', 'priority', 'project')
                        .prefetch_related('assigned_to'),
            id=task_id
        )
        curr_hours = 0
        curr_mins = 0
        if task.estimated_hours:
            total_seconds = int(task.estimated_hours.total_seconds())
            curr_hours = total_seconds // 3600
            curr_mins = (total_seconds % 3600) // 60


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
            'start_date_iso': task.start_date.strftime('%Y-%m-%dT%H:%M') if task.start_date else "",
            'estimated_end_date_iso': task.estimated_end_date.strftime('%Y-%m-%dT%H:%M') if task.estimated_end_date else "",
            'end_date': task.end_date,
            'estimated_hours_h': curr_hours, # Enviamos horas por separado
            'estimated_hours_m': curr_mins,  # Enviamos minutos por separado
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
@group_required('Panel Administrator', 'Aggregatum Internal', 'Project Manager')
def update_task(request, task_id):
    try: 
        if not task_id:
            return JsonResponse({'message': 'An error occurred while updating the task.'}, status=400)
        
        # 1. Obtener la tarea primero
        task = get_object_or_404(Task, id=task_id)
        
        # 2. Capturar datos del formulario
        title = request.POST.get('title')
        project_id = request.POST.get('project')
        description = request.POST.get('description')
        start_date = request.POST.get('start_date')
        estimated_end_date = request.POST.get('estimated_end_date')
        status_id = request.POST.get('status')
        priority_id = request.POST.get('priority')
        assigned_to = request.POST.getlist('assigned_to')
        doc_link = request.POST.get('ef_link')
        
        # 3. Procesar Duración
        duration_raw = request.POST.get('estimated_hours')
        print(f"VALORES RECIBIDOS: Título={title}, Duración={duration_raw}")
        if duration_raw and ':' in duration_raw:
            try:
                h, m, s = map(int, duration_raw.split(':'))
                # ASIGNACIÓN DIRECTA AL CAMPO DEL MODELO
                task.estimated_hours = timedelta(hours=h, minutes=m, seconds=s)
                print(f"DEBUG: Objeto timedelta creado: {task.estimated_hours}")
            except (ValueError, IndexError):
                print("DEBUG: Error en formato, se mantiene el valor que ya tenía la DB")
        else:
            print("DEBUG: No se recibió duración o formato inválido, no se toca el campo")

        # 4. Actualizar el resto de campos
        task.title = title
        task.project_id = project_id
        task.description = description
        task.start_date = start_date
        task.estimated_end_date = estimated_end_date
        task.status_id = status_id
        task.priority_id = priority_id
        task.doc_link = doc_link
        
        if assigned_to:
            task.assigned_to.set(assigned_to)
    
        if status_id == '9' and (not task.real_hours or task.real_hours == timedelta(0)):
            return JsonResponse({
                'error': 'The task cannot be completed without real time records.'
            }, status=400)
        
        if status_id == '9':
            task.end_date = timezone.now().date()
        else:
            # Si cambian de "Completed" a otro estado, limpiamos la fecha de fin
            task.end_date = None
        # 5. Guardar
        task.save()
        return JsonResponse({'message': 'Task updated successfully!'}, status=200)

    except Exception as e:
        print(f"ERROR CRÍTICO: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)
    
@require_http_methods(["DELETE"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Project Manager')
def delete_task(request, task_id):
    try:
        task = get_object_or_404(Task, id=task_id)
        try:
            # 2. Ejecutamos el borrado
            task.delete()
            status = 200
            response_data = {'status': 'success', 'message': 'Task deleted successfully'}
        finally:
            # 3. SIEMPRE volvemos a conectar la señal, pase lo que pase
            post_delete.connect(update_parent_task_hours, sender=SubTask)
            post_save.connect(update_parent_task_hours, sender=SubTask)

        return JsonResponse(response_data, status=status)

    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'details': f"Error crítico al eliminar: {str(e)}"
        }, status=500)


#SUBTAREAS
# En tasks/views.py

@require_http_methods(["POST"])
@login_required
def create_subtask(request):
    try:
        title = request.POST.get('title')
        parent_id = request.POST.get('parent_task')
        description = request.POST.get('description')
        
        # Capturamos los valores, si no vienen los tratamos como None para la validación
        h_raw = request.POST.get('hours')
        m_raw = request.POST.get('minutes')

        # VALIDACIÓN DE CAMPOS REQUERIDOS
        if not h_raw or not m_raw or (int(h_raw) == 0 and int(m_raw) == 0):
            return JsonResponse({
                'status': 'error',
                'message': 'Validación fallida',
                'details': 'Debes ingresar una duración válida (horas y minutos).'
            }, status=400)

        hours = int(h_raw)
        minutes = int(m_raw)
        parent_task = get_object_or_404(Task, id=parent_id)

        # Lógica de re-apertura automática
        if parent_task.status.status.lower() == "completed":
            in_progress_status = Status.objects.get(status__iexact="In Progress")
            parent_task.status = in_progress_status
            parent_task.end_date = None
            parent_task.save(update_fields=['status', 'end_date'])

        duration = timedelta(hours=hours, minutes=minutes)

        SubTask.objects.create(
            parent_task=parent_task,
            title=title,
            description=description,
            real_hours=duration
        )
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': 'Error interno al crear subtarea',
            'details': str(e)
        }, status=500)



@require_http_methods(["POST"])
@login_required
def subtask_completed(request, subtask_id):
    try:
        subtask = get_object_or_404(SubTask, id=subtask_id)
        data = json.loads(request.body)
        
        subtask.is_completed = data.get('is_completed', False)
        subtask.save()

        parent = subtask.parent_task
        parent.refresh_from_db()

        # Calculamos progreso
        total = parent.subtasks.count()
        completed = parent.subtasks.filter(is_completed=True).count()
        progress_val = (completed / total * 100) if total > 0 else 0

        # Enviamos las horas como número (float) para el JS
        # Si parent.real_hours es timedelta, usamos total_seconds()
        # Si ya es decimal/float, lo enviamos directo
        h_val = parent.real_hours
        if isinstance(h_val, timedelta):
            h_val = h_val.total_seconds() / 3600

        return JsonResponse({
            'status': 'success',
            'progress': progress_val,
            'real_hours': float(h_val)
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    

    
@require_http_methods(["POST"])
@login_required
def update_subtask(request, subtask_id):
    try:
        subtask = get_object_or_404(SubTask, id=subtask_id)
        
        subtask.title = request.POST.get('title')
        subtask.description = request.POST.get('description')
        
        h_raw = request.POST.get('hours')
        m_raw = request.POST.get('minutes')

        if h_raw and m_raw:
            subtask.real_hours = timedelta(hours=int(h_raw), minutes=int(m_raw))

        subtask.save()
        # La señal post_save actualizará las horas del padre automáticamente
        
        return JsonResponse({'status': 'success', 'message': 'Subtask updated successfully'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@require_http_methods(["DELETE"])
@login_required
def delete_subtask(request, subtask_id):
    try:
        subtask = get_object_or_404(SubTask, id=subtask_id)
        subtask.delete()
        # La señal post_delete actualizará las horas del padre automáticamente
        
        return JsonResponse({'status': 'success', 'message': 'Subtask deleted successfully'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)