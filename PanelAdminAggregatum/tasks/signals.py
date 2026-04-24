from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.db.models import Sum
from datetime import timedelta
from .models import SubTask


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