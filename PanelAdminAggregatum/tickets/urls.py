from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='tickets_home'),
    path('details/<int:ticket_id>/', views.get_ticket_details, name='get_ticket_details'),
    path('add/', views.add_ticket, name='add_ticket'),
    path('edit_ticket/<int:ticket_id>/', views.edit_ticket, name='edit_ticket'),
    path('update/<int:ticket_id>/', views.update_ticket, name='update_ticket'),
    path('get-users-by-team/', views.get_users_by_team, name='get_users_by_team'),
    path('create_ticket/', views.create_ticket, name='create_ticket'),
    path('delete_ticket/<int:ticket_id>/', views.delete_ticket, name='delete_ticket'),
    path('close_ticket/<int:ticket_id>/', views.close_ticket, name='close_ticket'),
]
