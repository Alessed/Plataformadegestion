from django.contrib.auth.decorators import user_passes_test
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from functools import wraps

def group_required(*group_names):
    """
    Decorador que requiere que el usuario pertenezca a uno de los grupos especificados
    o sea superusuario para acceder a la vista.
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                # Redirigir a login si no está autenticado
                from django.contrib.auth.views import redirect_to_login
                return redirect_to_login(request.get_full_path())
            
            # Verificar si el usuario está en alguno de los grupos o es superusuario
            if (request.user.groups.filter(name__in=group_names).exists() or 
                request.user.is_superuser):
                return view_func(request, *args, **kwargs)
            else:
                # El usuario no tiene permisos
                raise PermissionDenied  # o raise PermissionDenied
        
        return wrapper
    return decorator
                
