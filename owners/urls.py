from django.urls import path
from . import views

app_name = 'owners'

urlpatterns = [
    path('', views.owner_page, name='owner_page'),
    path('home/', views.owner_index, name='owner_index'),
    path('about/', views.owner_about, name='owner_about'),
    path('blog/', views.owner_blog, name='owner_blog'),
    path('service/', views.owner_service, name='owner_service'),
    path('contact/', views.owner_contact, name='owner_contact'),
    path('turfs/', views.owner_turfs, name='owner_turfs'),
    path('control-panel/', views.owner_control_panel, name='owner_control_panel'),
    path('users-owners/', views.owner_users_owners, name='owner_users_owners'),
    path('owner-request/', views.owner_owner_request, name='owner_owner_request'),
    path('testing/', views.owner_testing, name='owner_testing'),
    path('api/approve-owner-request/<int:request_id>/', views.owner_approve_owner_request, name='owner_approve_owner_request'),
    path('api/reject-owner-request/<int:request_id>/', views.owner_reject_owner_request, name='owner_reject_owner_request'),
    path('api/users-owners-data/', views.owner_users_owners_data, name='owner_users_owners_data'),
    path('api/delete-user/<int:user_id>/', views.owner_delete_user, name='owner_delete_user'),
    path('api/test-owner-email/', views.owner_test_owner_email, name='owner_test_owner_email'),
    path('logout/', views.owner_logout, name='owner_logout'),
    # HTMX partial endpoints
    path('partial/home/', views.owner_home_partial, name='owner_home_partial'),
    path('partial/about/', views.owner_about_partial, name='owner_about_partial'),
    path('partial/services/', views.owner_services_partial, name='owner_services_partial'),
    path('partial/contact/', views.owner_contact_partial, name='owner_contact_partial'),
    path('partial/blog/', views.owner_blog_partial, name='owner_blog_partial'),
    path('partial/turfs/', views.owner_turfs_partial, name='owner_turfs_partial'),
]

