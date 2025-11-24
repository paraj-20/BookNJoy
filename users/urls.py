from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    path('', views.user_page, name='user_page'),
    path('logout/', views.user_logout, name='logout'),
    path('session-debug/', views.session_debug, name='session_debug'),
]

