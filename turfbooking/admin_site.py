from django.contrib import admin
from django.contrib.admin import AdminSite
from django.shortcuts import redirect
from django.urls import reverse
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.http import HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.conf import settings


class CustomAdminSite(AdminSite):
    """
    Custom admin site that uses Django's default login template
    but redirects superusers to the custom admin dashboard after login.
    """
    
    site_header = "BookNJoy Admin"
    site_title = "BookNJoy Admin Portal"
    index_title = "Welcome to BookNJoy Administration"
    
    def login(self, request, extra_context=None):
        """
        Override the login method to redirect superusers to custom admin dashboard
        after successful authentication, while using Django's default login template.
        """
        from django.contrib.auth import authenticate, login
        from django.contrib.auth.forms import AuthenticationForm
        from django.contrib import messages
        
        if request.method == 'POST':
            form = AuthenticationForm(request, data=request.POST)
            if form.is_valid():
                user = form.get_user()
                login(request, user)
                
                # Check if user is a superuser and redirect to custom admin dashboard
                if user.is_superuser:
                    messages.success(request, f'Welcome back, {user.username}!')
                    return redirect('booking:admin_home')
                
                # For non-superusers, use default Django admin behavior
                redirect_to = request.POST.get(REDIRECT_FIELD_NAME, request.GET.get(REDIRECT_FIELD_NAME))
                if not url_has_allowed_host_and_scheme(url=redirect_to, allowed_hosts=request.get_host()):
                    redirect_to = reverse('admin:index')
                return HttpResponseRedirect(redirect_to)
        else:
            form = AuthenticationForm(request)
        
        context = {
            'form': form,
            'title': 'Log in',
            'subtitle': None,
            'app_path': request.get_full_path(),
            'username': request.user.get_username(),
            **(extra_context or {}),
        }
        
        # Use Django's default admin login template
        from django.template.response import TemplateResponse
        return TemplateResponse(request, 'admin/login.html', context)
    
    def index(self, request, extra_context=None):
        """
        Override the index method to redirect superusers to custom dashboard
        """
        if request.user.is_superuser and request.user.is_authenticated:
            return redirect('booking:admin_home')
        
        # For non-superusers or unauthenticated users, show default admin
        return super().index(request, extra_context)


# Create custom admin site instance
admin_site = CustomAdminSite(name='custom_admin')

# Register all models with the custom admin site
from django.apps import apps
from django.contrib.admin.sites import site as default_site

# Copy all registrations from default admin site to custom admin site
for model, admin_class in default_site._registry.items():
    admin_site.register(model, admin_class.__class__)
