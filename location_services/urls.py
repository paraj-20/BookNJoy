from django.urls import path
from . import views

app_name = 'location_services'

urlpatterns = [
    path('update-location/', views.update_user_location_view, name='update_location'),
    path('user-location/', views.user_location_view, name='user_location'),
    path('nearby-turfs/', views.nearby_turfs_view, name='nearby_turfs'),
    path('cities/', views.cities_list_view, name='cities_list'),
    path('update-distance-preference/', views.update_distance_preference_view, name='update_distance_preference'),
    path('distance-preference/', views.get_distance_preference_view, name='get_distance_preference'),
]
