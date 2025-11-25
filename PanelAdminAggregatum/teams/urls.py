from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='teams_home'),
    path('add/', views.add_team, name='add_team'),
    path('create_team/', views.create_team, name='create_team'),
    path('edit/<int:team_id>/', views.edit_team, name='edit_team'),
    path('update/<int:team_id>/', views.update_team, name='update_team'),
    path('leave/<int:team_id>/', views.leave_team, name='team_leave'),
    path('delete/<int:team_id>/', views.delete_team, name='delete_team'),
    
]
