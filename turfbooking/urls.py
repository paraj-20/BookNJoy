from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static
from booking import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/login/', auth_views.LoginView.as_view(template_name='booking/login.html'), name='login'),
    path('', include('booking.urls', namespace='booking')),
    path('', include('tournaments.urls',namespace="tournaments")),
    path('location/', include('location_services.urls')),
    path('promotions/', include('promotions.urls', namespace='promotions')),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
