from django.urls import path
from . import views

app_name = 'admins'

urlpatterns = [
    path('', views.admin_page, name='admin_page'),
    path('home/', views.admin_index, name='admin_index'),
    path('about/', views.admin_about, name='admin_about'),
    path('blog/', views.admin_blog, name='admin_blog'),
    path('service/', views.admin_service, name='admin_service'),
    path('contact/', views.admin_contact, name='admin_contact'),
    path('turfs/', views.admin_turfs, name='admin_turfs'),
    path('control-panel/', views.admin_control_panel, name='admin_control_panel'),
    path('users-owners/', views.admin_users_owners, name='admin_users_owners'),
    path('owner-request/', views.admin_owner_request, name='admin_owner_request'),
    path('testing/', views.admin_testing, name='admin_testing'),
    path('api/approve-owner-request/<int:request_id>/', views.admin_approve_owner_request, name='admin_approve_owner_request'),
    path('api/reject-owner-request/<int:request_id>/', views.admin_reject_owner_request, name='admin_reject_owner_request'),
    path('api/users-owners-data/', views.admin_users_owners_data, name='admin_users_owners_data'),
    path('api/delete-user/<int:user_id>/', views.admin_delete_user, name='admin_delete_user'),
    path('api/test-owner-email/', views.admin_test_owner_email, name='admin_test_owner_email'),
    path('logout/', views.admin_logout, name='admin_logout'),
    # HTMX partial endpoints
    path('partial/home/', views.admin_home_partial, name='admin_home_partial'),
    path('partial/about/', views.admin_about_partial, name='admin_about_partial'),
    path('partial/services/', views.admin_services_partial, name='admin_services_partial'),
    path('partial/contact/', views.admin_contact_partial, name='admin_contact_partial'),
    path('partial/blog/', views.admin_blog_partial, name='admin_blog_partial'),
    path('partial/turfs/', views.admin_turfs_partial, name='admin_turfs_partial'),
]

