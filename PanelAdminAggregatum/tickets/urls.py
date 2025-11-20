from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='tickets_home'),
    path('details/<int:ticket_id>/', views.get_ticket_details, name='get_ticket_details'),
    path('add/', views.add_ticket, name='add_ticket'),
    path('get-users-by-team/', views.get_users_by_team, name='get_users_by_team'),
    path('create_ticket/', views.create_ticket, name='create_ticket'),
]
