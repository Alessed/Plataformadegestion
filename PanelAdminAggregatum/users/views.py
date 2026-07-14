from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User, Group
from django.contrib import messages

def user_list(request):
    users = User.objects.all().prefetch_related('groups')
    total_users = users.count()
    internal_users = users.filter(groups__name='AGGREGATUM INTERNAL').count()
    external_users = users.filter(groups__name='OTHER COMPANIES (EXTERNO)').count()
    
    context = {
        'users': users,
        'total_users': total_users,
        'internal_users': internal_users,
        'external_users': external_users,
    }
    # Actualizado a 'users/users.html'
    return render(request, 'users.html', context)

def add_user(request):
    groups = Group.objects.all()
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        group_id = request.POST.get('group')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'El nombre de usuario ya existe.')
            return redirect('add_user')

        user = User.objects.create_user(username=username, email=email, password='TemporalPassword123!')
        user.first_name = first_name
        user.last_name = last_name
        user.save()

        if group_id:
            group = Group.objects.get(id=group_id)
            user.groups.add(group)

        messages.success(request, 'Usuario creado exitosamente.')
        return redirect('user_list')
        
    # Actualizado a 'users/add_user.html'
    return render(request, 'add_user.html', {'groups': groups})

def edit_user(request, user_id):
    user_obj = get_object_or_404(User, id=user_id)
    groups = Group.objects.all()
    
    if request.method == 'POST':
        user_obj.username = request.POST.get('username')
        user_obj.email = request.POST.get('email')
        user_obj.first_name = request.POST.get('first_name')
        user_obj.last_name = request.POST.get('last_name')
        user_obj.save()

        group_id = request.POST.get('group')
        if group_id:
            user_obj.groups.clear()
            group = Group.objects.get(id=group_id)
            user_obj.groups.add(group)

        messages.success(request, 'Usuario actualizado correctamente.')
        return redirect('user_list')
        
    # Actualizado a 'users/edit_user.html'
    return render(request, 'edit_user.html', {'user_obj': user_obj, 'groups': groups})

def delete_user(request, user_id):
    if request.method == 'POST':
        user = get_object_or_404(User, id=user_id)
        if user == request.user:
            messages.error(request, 'No puedes eliminar tu propia cuenta en sesión.')
        else:
            user.delete()
            messages.success(request, 'Usuario eliminado correctamente.')
    return redirect('user_list')