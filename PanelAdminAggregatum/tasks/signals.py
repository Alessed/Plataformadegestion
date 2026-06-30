from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.db.models import Sum
from datetime import timedelta
from .models import SubTask, Task


@receiver(post_save, sender=SubTask)
def reopen_task_on_new_subtask(sender, instance, created, **kwargs):
    if created: # Solo cuando se crea una subtask nueva
        task = instance.parent_task
        # Si la tarea está en "Completed" (asumiendo ID 9)
        if task.status_id == 9: 
            # Cambiamos a "In Progress" (asumiendo ID 7, verifica tus IDs)
            task.status_id = 7 
            task.end_date = None # Limpiamos fecha de fin
            task.save(update_fields=['status', 'end_date'])

@receiver(post_save, sender=SubTask)
@receiver(post_delete, sender=SubTask)
def update_parent_task_hours(sender, instance, **kwargs):
    try:
        task = instance.parent_task
        if not task or not task.id:
            return
    except Exception:
        return

    try:
        # Sumamos las horas de las subtareas
        result = task.subtasks.aggregate(total_duration=Sum('real_hours'))
        total_subtasks = result['total_duration'] or timedelta(0)

        # Sumamos base_hours + subtasks
        total_final = (task.base_hours or timedelta(0)) + total_subtasks

        # Guardamos como DurationField (timedelta)
        task.real_hours = total_final
        task.save(update_fields=['real_hours'])

    except Exception as e:
        print(f"Signal error: {e}")


# --- SEÑALES PARA EL PROYECTO ---

@receiver(post_save, sender=Task)
@receiver(post_delete, sender=Task)
def update_project_total_hours(sender, instance, **kwargs):
    """
    Cada vez que una tarea se guarda o elimina, recalculamos los totales
    estimados y reales del proyecto al que pertenece.
    """
    try:
        project = instance.project
        if not project:
            return
    except Exception:
        return

    try:
        # 1. Sumamos las Horas Estimadas de todas las tareas del proyecto
        est_result = project.task_set.aggregate(total_est=Sum('estimated_hours'))
        total_estimated = est_result['total_est'] or timedelta(0)

        # 2. Sumamos las Horas Reales de todas las tareas del proyecto
        real_result = project.task_set.aggregate(total_real=Sum('real_hours'))
        total_real = real_result['total_real'] or timedelta(0)

        # 3. Actualizamos los nuevos campos en el modelo Project
        project.total_estimated_tasks = total_estimated
        project.total_real_hours = total_real
        
        # Guardamos solo los campos necesarios para evitar disparar otras señales
        project.save(update_fields=['total_estimated_tasks', 'total_real_hours'])

    except Exception as e:
        print(f"Error en Project Signal: {e}")