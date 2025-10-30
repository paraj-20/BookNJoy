from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static
from booking import views
from .admin_site import admin_site
from booking.whatsapp_webhook import whatsapp_webhook

class CustomLoginView(auth_views.LoginView):
    """Custom login view that redirects based on user role"""
    template_name = 'booking/login.html'
    
    def get_success_url(self):
        """Override to redirect based on user role"""
        user = self.request.user
        try:
            profile = user.profile
            if profile.role == 'admin':
                return '/dashboard/admin/'
            elif profile.role == 'owner':
                return '/owner/dashboard/enhanced/'
        except Exception:
            pass
        return '/browse/'

urlpatterns = [
    path('admin/', admin_site.urls),  # Custom admin dashboard
    path('dhruv/', admin.site.urls),  # Standard Django admin panel
    path('accounts/login/', CustomLoginView.as_view(), name='login'),                                                    
    path('', include('booking.urls', namespace='booking')),
    path('', include('booking.urls_analytics', namespace='analytics')),  # Add analytics URLs
    path('', include('tournaments.urls',namespace="tournaments")),
    path('location/', include('location_services.urls')),
    path('promotions/', include('promotions.urls', namespace='promotions')),    
    path('webhook/whatsapp/', whatsapp_webhook, name='whatsapp_webhook'),       
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)