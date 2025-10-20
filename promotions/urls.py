from django.urls import path
from . import views

app_name = 'promotions'

urlpatterns = [
    path('', views.promotions_home, name='home'),
    path('promo-codes/', views.promo_codes_list, name='promo_codes_list'),
    path('promo-codes/<int:code_id>/', views.promo_code_details, name='promo_code_details'),
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/create/', views.create_promo_code, name='create_promo_code'),
    path('admin/manage/', views.manage_promo_codes, name='manage_promo_codes'),
    path('admin/edit/<int:code_id>/', views.edit_promo_code, name='edit_promo_code'),
    path('admin/toggle/<int:code_id>/', views.toggle_promo_code_status, name='toggle_promo_code_status'),
    path('admin/delete/<int:code_id>/', views.delete_promo_code, name='delete_promo_code'),
    path('admin/analytics/', views.usage_analytics, name='usage_analytics'),
    path('admin/categories/', views.manage_categories, name='manage_categories'),
    path('admin/categories/create/', views.create_category, name='create_category'),
    path('admin/categories/<int:category_id>/edit/', views.edit_category, name='edit_category'),
    path('admin/categories/<int:category_id>/delete/', views.delete_category, name='delete_category'),
    path('api/validate-promo-code/', views.ValidatePromoCodeView.as_view(), name='validate_promo_code'),
    path('api/apply-promo-code/', views.ApplyPromoCodeView.as_view(), name='apply_promo_code'),
    path('api/available-promo-codes/', views.get_available_promo_codes, name='available_promo_codes'),
]