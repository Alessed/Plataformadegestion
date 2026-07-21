from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='tasks_home'),
    path('add/', views.add_task, name='add_task'),
    path('get-users-by-team/', views.get_users_by_team, name='get_users_by_team'),
    path('create_task/', views.create_task, name='create_task'),
    path('details/<int:task_id>/', views.task_details, name='task_details'),
    path('task_completed/<int:task_id>/', views.task_completed, name='task_completed'),
    path('edit/<int:task_id>/', views.edit_task, name='edit_task'),
    path('update_task/<int:task_id>/', views.update_task, name='update_task'),
    path('delete_task/<int:task_id>/', views.delete_task, name='delete_task'),
    path('update-comments/<int:task_id>/', views.update_task_comments, name='update_task_comments'),
    #SUBTASKS
    path('subtask/create/', views.create_subtask, name='create_subtask'),
    path('subtask/completed/<int:subtask_id>/', views.subtask_completed, name='subtask_completed'),
    path('subtask/update/<int:subtask_id>/', views.update_subtask, name='update_subtask'),
    path('subtask/delete/<int:subtask_id>/', views.delete_subtask, name='delete_subtask'),
]
