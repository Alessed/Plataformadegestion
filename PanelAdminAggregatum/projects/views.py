from django.shortcuts import render,redirect
from .models import Project, Status, Customer
from teams.models import Team
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from uprofile.decorators import group_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from django.http import JsonResponse, HttpResponse
from .excel import export_project_tasks_to_excel
from django.utils import timezone
from django.template.loader import render_to_string
from django.core.mail import send_mail, EmailMessage
from django.conf import settings
from django.http import Http404
from django.db.models import Q, Max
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
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies', 'Project Manager')
def home(request):
    try:
        user = request.user
        # 1. Obtenemos el ID del cliente de la URL (si existe)
        customer_id = request.GET.get('customer_id')
        selection_mode = not bool(customer_id) # Si no hay ID, estamos en modo "Seleccionar Cliente"

        # Funciones helper 
        def get_progress(project_id):
            try:
                project = Project.objects.get(id=project_id)
                status = project.status.status
                if(status == 'Planning'): return 20
                elif(status == 'Execution'): return 50
                elif(status == 'Monitoring'): return 80
                elif(status == 'Closed' or status == 'Archived'): return 100
                else: return 0
            except Project.DoesNotExist:
                return None
            
        def get_status_dict(projects):
            status_ids = projects.values_list('status', flat=True)
            return {s.id: s.status for s in Status.objects.filter(id__in=status_ids)}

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
                    'id': p['id'], 'name': p['name'], 'customer': customer,
                    'team': team_id, 'status': status_dict.get(p['status']),
                    'start_date': p['start_date'], 'progress': progress,
                }
                if include_members: project_info['members'] = list(members)
                if group_name: project_info['group_name'] = group_name
                data.append(project_info)
            return data

        # Evaluar permisos del usuario
        groups = user.groups.values_list('name', flat=True)
        is_admin = 'Panel Administrator' in groups
        is_internal = 'Aggregatum Internal' in groups
        is_external = 'Other Companies' in groups
        is_pm = 'Project Manager' in groups

        context = {}

        # ==========================================
        # PASO 1: INTERFAZ DE SELECCIÓN DE CLIENTE
        # ==========================================
        if selection_mode:
            if is_admin or is_pm:
                main_customers = Customer.objects.filter(customer_type='MAIN').order_by('name')
            elif is_internal:
                teams = Team.objects.filter(members=user)
                # Solo ve CPs de los que tiene proyectos en sus equipos
                main_customers = Customer.objects.filter(customer_type='MAIN', projects__team__in=teams, projects__active=True).distinct().order_by('name')
            elif is_external:
                # Solo ve CPs de los proyectos a los que fue invitado
                main_customers = Customer.objects.filter(customer_type='MAIN', projects__external_users=user, projects__active=True).distinct().order_by('name')
            else:
                main_customers = []
            
            if is_admin:
                group_name = 'Panel Administrator'
            elif is_pm:
                group_name = 'Project Manager'
            elif is_internal:
                group_name = 'Aggregatum Internal'
            else:
                group_name = 'Other Companies'
            context = {
                'selection_step': 1,
                'selection_mode': True,
                'main_customers': main_customers,
                'group_name': group_name,
                
            }
            return render(request, 'projects.html', context)

        # ==========================================
        # PASO 2: INTERFAZ DE PROYECTOS DEL CLIENTE
        # ==========================================
        else:
            selected_customer = get_object_or_404(Customer, id=customer_id, customer_type='MAIN')
            project_list = []

            if is_admin or is_pm:
                # Filtramos los proyectos SOLO de este cliente
                projects_qs = Project.objects.filter(customer=selected_customer)
                
                projects_count = {
                    'all_projects': projects_qs.count(),
                    'planning_projects': projects_qs.filter(status=1).count(),
                    'execution_projects': projects_qs.filter(status=2).count(),
                    'monitoring_projects': projects_qs.filter(status=3).count(),
                    'closed_projects': projects_qs.filter(status=4).count(),
                }

                projects = projects_qs.select_related('status', 'team').values(
                            'id', 'name', 'customer__name', 'team', 'status', 'start_date'
                        ).order_by('status_id')
                project_list = get_project_data(
                    projects,
                    include_members=True,
                    group_name='Panel Administrator' if is_admin else 'Project Manager'
                )
                context['projects_count'] = projects_count
                context['group_name'] = 'Panel Administrator' if is_admin else 'Project Manager'
            elif is_internal:
                teams = Team.objects.filter(members=user)
                projects = Project.objects.filter(customer=selected_customer, team__in=teams, active=True).values(
                    'id', 'name', 'customer__name', 'team', 'status', 'start_date'
                ).order_by('status_id')
                project_list = get_project_data(projects, include_members=True, group_name='Aggregatum Internal')
                context['group_name'] = 'Aggregatum Internal'

            elif is_external:
                projects = Project.objects.filter(customer=selected_customer, external_users=user, active=True).values(
                    'id', 'name', 'customer__name', 'team', 'status', 'start_date'
                ).order_by('status_id')
                project_list = get_project_data(projects, include_members=True, group_name='Other Companies')
                context['group_name'] = 'Other Companies'

            context['selection_mode'] = False
            context['selection_step'] = 2
            context['selected_customer'] = selected_customer
            context['projects'] = project_list
            
            return render(request, 'projects.html', context)
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    

@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Project Manager')
def add_project(request):
    try:
        # Capturamos si viene un cliente preseleccionado en la URL
        preselected_customer_id = request.GET.get('customer_id')

        # Clientes
        main_customers = Customer.objects.filter(customer_type='MAIN').order_by('name')
        sub_customers = Customer.objects.filter(customer_type='SUB').order_by('name')
        print(sub_customers)
        print(main_customers)
        context = {
            'teams': Team.objects.all(),
            'main_customers': main_customers,
            'sub_customers': sub_customers,
            'preselected_customer_id': int(preselected_customer_id) if preselected_customer_id else None,
            'statuses': Status.objects.filter(category='project').order_by('id'),
            'external_users': User.objects.filter(
                groups__name='Other Companies',
                is_active=True
            ).values(
                'id', 'first_name', 'last_name'
            ).order_by('id'),
            'project_types': Project._meta.get_field('project_type').choices,
        }

        return render(request, 'add_project.html', context)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
 
        
    
@require_http_methods(["POST"])
@login_required
@group_required('Panel Administrator', 'Project Manager')
def create_project(request):
    try:
        # Obtener datos del formulario
        # name = request.POST.get('name')
        title = request.POST.get('title')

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
            # title=title,
            name="",
            description=description,
            project_type=project_type,
            customer=customer,
            estimated_hours=estimated_duration,
            start_date=start_date,
            end_date=end_date,
            team=assigned_team,
            status=status,
            active=active,
            created_by=request.user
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
@group_required('Panel Administrator', 'Aggregatum Internal', 'Other Companies', 'Project Manager')
def project_details(request, project_id):

    user = request.user

    # Si es administrador, puede ver todo
    try:
        groups = set(user.groups.values_list('name', flat=True))

        if 'Panel Administrator' in groups or 'Project Manager' in groups:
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
        'sub_customers': project.sub_customers.all(),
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
        'created_by': project.created_by,
    }

    return render(request, 'project_details.html', context)
    

#GENERAR EXCEL
@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Project Manager')
def export_project_tasks(request, project_id):
    try:
        project = get_object_or_404(Project, id=project_id)
        
        # 1. Llamamos a nuestro servicio para generar el Excel
        excel_file = export_project_tasks_to_excel(project)
        
        # 2. Preparamos el nombre del archivo dinámico
        # Ej. OTG_07_FULLTIME COPAMEX_Tasks.xlsx
        filename = f"{project.name}_Tasks.xlsx" 
        
        # 3. Configuramos los headers para que el navegador lo descargue
        response = HttpResponse(
            excel_file.read(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response
        
    except Exception as e:
        messages.error(request, f"Error generating Excel: {str(e)}")
        return redirect('project_details', project_id=project_id)

@require_http_methods(["DELETE"])
@login_required
@group_required('Panel Administrator', 'Project Manager')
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
@group_required('Panel Administrator', 'Project Manager')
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
@group_required('Panel Administrator', 'Project Manager')
def edit_project(request, project_id):
    try:
        context = {}
        # Obtener el proyecto por ID
        project  = get_object_or_404(Project, id=project_id)
        # 1. Obtener el cliente principal del proyecto
        main_customer = project.customer

        # 2. Filtrar SOLO subclientes que pertenecen a este cliente principal
        all_eligible_subs = Customer.objects.filter(
            customer_type='SUB', 
            parent=main_customer
        ).order_by('name')

        # 3. Identificar los ya seleccionados
        selected_subcustomers = project.sub_customers.all()

        # 4. Los disponibles son los del mismo padre que NO están en el proyecto todavía
        available_sub_customers = all_eligible_subs.exclude(
            id__in=selected_subcustomers.values_list('id', flat=True)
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
            'available_customers': available_sub_customers,          # lista limpia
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
@group_required('Panel Administrator', 'Project Manager')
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
@group_required('Panel Administrator', 'Project Manager')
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
  


# ==========================================
# MÓDULO: GESTIÓN DE CLIENTES Y SUBCLIENTES
# ==========================================

@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Aggregatum Internal', 'Project Manager')
def customer_list(request):
    """Lista de clientes con cálculos para las tarjetas de resumen"""
    try:
        # Obtenemos todos los clientes
        customers = Customer.objects.all().order_by('-id')
        
        # Cálculos para el Dashboard (Summary)
        total_customers = customers.count()
        main_customers = customers.filter(customer_type='MAIN').count()
        sub_customers = customers.filter(customer_type='SUB').count()
        
        context = {
            'customers': customers,
            'summary': {
                'total': total_customers,
                'main': main_customers,
                'sub': sub_customers,
            }
        }
        return render(request, 'customers.html', context)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Project Manager')
def add_customer(request):
    """Muestra el formulario de creación"""
    try:
        main_customers = Customer.objects.filter(customer_type='MAIN').order_by('name')
        
        # FILTRO: Solo traer subclientes que NO tengan un cliente principal asignado
        sub_customers = Customer.objects.filter(customer_type='SUB', parent__isnull=True).order_by('name')
        
        context = {
            'main_customers': main_customers,
            'sub_customers': sub_customers,
            'customer_types': Customer.CUSTOMER_TYPES,
        }
        return render(request, 'add_customer.html', context)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
@login_required
@group_required('Panel Administrator', 'Project Manager')
def create_customer(request):
    """Procesa el guardado de un nuevo cliente con secuencia estricta de códigos"""
    try:
        name = request.POST.get('name', '').strip()
        customer_type = request.POST.get('customer_type') 
        parent_id = request.POST.get('parent')

        if not name or not customer_type:
            return JsonResponse({'status': 'error', 'message': 'Faltan campos requeridos o el nombre está vacío.'}, status=400)

        if Customer.objects.filter(name__iexact=name).exists():
            return JsonResponse({
                'status': 'error', 
                'message': f'Ya existe un cliente registrado con el nombre "{name}". Elija un nombre único.'
            }, status=400)

        parent = None
        if customer_type == 'SUB':
            if not parent_id:
                return JsonResponse({'status': 'error', 'message': 'Seleccione un cliente principal.'}, status=400)
            parent = get_object_or_404(Customer, id=parent_id)

        if customer_type == 'MAIN':
            sub_customer_ids = request.POST.getlist('sub_customers')
            if sub_customer_ids:
                already_taken = Customer.objects.filter(id__in=sub_customer_ids, parent__isnull=False)
                if already_taken.exists():
                    names = ", ".join([c.name for c in already_taken])
                    return JsonResponse({
                        'status': 'error', 
                        'message': f'Operación rechazada. Los siguientes subclientes ya pertenecen a otro cliente: {names}'
                    }, status=400)

        # Buscamos el valor más alto en el campo 'code' actual de la base de datos
        max_code = Customer.objects.aggregate(Max('code'))['code__max']
        
        # Si hay registros, sumamos 1. Si la base de datos está vacía, empezamos en 1.
        next_code = (max_code + 1) if max_code is not None else 1
        # =====================================================================

        # Creamos el cliente pasando el 'code' calculado manualmente
        customer = Customer.objects.create(
            name=name, 
            customer_type=customer_type, 
            parent=parent,
            code=next_code # Asignamos la secuencia correcta
        )

        if customer_type == 'MAIN' and sub_customer_ids:
            Customer.objects.filter(id__in=sub_customer_ids).update(parent=customer)

        if customer.id:
            return JsonResponse({'status': 'success', 'message': 'Cliente registrado exitosamente.'}, status=201)
        return JsonResponse({'status': 'error', 'message': 'Error al guardar el registro.'}, status=400)
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["GET"])
@login_required
@group_required('Panel Administrator', 'Project Manager')
def edit_customer(request, customer_id):
    """Muestra el formulario de edición con los datos cargados"""
    try:
        customer = get_object_or_404(Customer, id=customer_id)
        main_customers = Customer.objects.filter(customer_type='MAIN').exclude(id=customer.id).order_by('name')
        
        # FILTRO: Subclientes que no tengan dueño OR que ya sean de este cliente actual
        sub_customers = Customer.objects.filter(
            customer_type='SUB'
        ).filter(
            Q(parent__isnull=True) | Q(parent=customer)
        ).order_by('name')
        
        context = {
            'customer': customer,
            'main_customers': main_customers,
            'sub_customers': sub_customers,
            'customer_types': Customer.CUSTOMER_TYPES,
        }
        return render(request, 'edit_customer.html', context)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["POST", "PUT"])
@login_required
@group_required('Panel Administrator', 'Project Manager')
def update_customer(request, customer_id):
    """Procesa la actualización de datos con validaciones de redundancia y cruces"""
    try:
        customer = get_object_or_404(Customer, id=customer_id)
        
        # Validación 1: Limpieza del nombre enviado
        name = request.POST.get('name', '').strip()
        if not name:
            return JsonResponse({'status': 'error', 'message': 'El nombre del cliente no puede quedar vacío.'}, status=400)
            
        # Validación 2: Evitar duplicados excluyendo al registro que se está editando
        if Customer.objects.filter(name__iexact=name).exclude(id=customer.id).exists():
            return JsonResponse({
                'status': 'error', 
                'message': f'No se pueden guardar los cambios. Ya existe otro cliente con el nombre "{name}".'
            }, status=400)

        customer.name = name
        customer.customer_type = request.POST.get('customer_type', customer.customer_type)
        
        parent_id = request.POST.get('parent')
        if customer.customer_type == 'SUB':
            if parent_id:
                # Validación 3: Evitar que sea su propio padre
                if str(parent_id) == str(customer.id):
                    return JsonResponse({'status': 'error', 'message': 'Un subcliente no puede ser asignado a sí mismo como empresa principal.'}, status=400)
                
                customer.parent = get_object_or_404(Customer, id=parent_id)
            
            # Si este cliente baja a rango SUB, liberamos los subclientes que dependían de él para evitar bucles circulares
            Customer.objects.filter(parent=customer).update(parent=None)
        else:
            customer.parent = None 
            
        customer.save()

        # Tratamiento de subclientes cuando actúa como MAIN
        if customer.customer_type == 'MAIN':
            sub_customer_ids = request.POST.getlist('sub_customers')
            
            if sub_customer_ids:
                # Validación 4: Comprobar que no hayan sido robados por otro proceso simultáneo
                already_taken = Customer.objects.filter(id__in=sub_customer_ids, parent__isnull=False).exclude(parent=customer)
                if already_taken.exists():
                    names = ", ".join([c.name for c in already_taken])
                    return JsonResponse({
                        'status': 'error', 
                        'message': f'Conflicto: Los siguientes subclientes fueron asignados a otra entidad: {names}'
                    }, status=400)
            
            # Remover vinculación de los subclientes que fueron desmarcados en la interfaz
            Customer.objects.filter(parent=customer).exclude(id__in=sub_customer_ids).update(parent=None)
            
            # Consolidar asignación de los elementos seleccionados
            if sub_customer_ids:
                Customer.objects.filter(id__in=sub_customer_ids).update(parent=customer)

        return JsonResponse({'status': 'success', 'message': 'Cliente actualizado correctamente.'}, status=200)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    
    
@require_http_methods(["DELETE", "POST"])
@login_required
@group_required('Panel Administrator', 'Project Manager')
def delete_customer(request, customer_id):
    """Elimina un cliente o subcliente resguardando las dependencias jerárquicas"""
    try:
        customer = get_object_or_404(Customer, id=customer_id)
        
        # SOLUCIÓN DE CASCADA: Si el cliente es un Principal (MAIN), desvinculamos pacíficamente a sus hijos
        if customer.customer_type == 'MAIN':
            # Seteamos el parent a None (ORPHAN REALM) en lugar de borrarlos
            Customer.objects.filter(parent=customer).update(parent=None)
            
        customer.delete()
        return JsonResponse({
            'status': 'success', 
            'message': 'El cliente seleccionado ha sido removido del sistema.'
        }, status=200)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)