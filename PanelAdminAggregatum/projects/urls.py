from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='projects_home'),
    path('add/', views.add_project, name='add_project'),
    path('create_project/', views.create_project, name='create_project'),
    path('details/<int:project_id>/', views.project_details, name='project_details'),
    path('delete_project/<int:project_id>/', views.delete_project, name='delete_project'),
    path('change_activity/<int:project_id>/', views.change_activity, name='change_activity'),
    path('edit/<int:project_id>/', views.edit_project, name='edit_project'),
    path('update/<int:project_id>/', views.update_project, name='update_project'),
    path('complete/<int:project_id>/', views.complete_project, name='complete_project'),
]
