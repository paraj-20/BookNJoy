from django.urls import path, include
from . import views
from . import admin_views_enhanced
from . import owner_views_enhanced
from . import views_support
from . import views_offline
from . import views_reviews
from django.conf import settings
from django.conf.urls.static import static
app_name = 'booking'

urlpatterns = [
    # Public / User
    path('', views.landing, name='landing'),  # put this ABOVE the existing '' home route if you want it to override
    
    path('browse/', views.home, name='home'),
    path('coming-soon/', views.coming_soon, name='coming_soon'),
    # Public content pages
    path('about/', views.page_about, name='page_about'),
    path('contact/', views.page_contact, name='page_contact'),
    path('terms/', views.page_terms, name='page_terms'),
    path('privacy/', views.page_privacy, name='page_privacy'),
    path('signup/', views.signup, name='signup'),
    path('signup/verify/', views.signup_verify, name='signup_verify'),
    path('signup/resend-otp/', views.resend_otp, name='resend_otp'),
    
    # API endpoints for real-time validation
    path('api/check-username/', views.check_username_availability, name='check_username'),
    path('api/check-email/', views.check_email_availability, name='check_email'),
    path('api/store-selected-slots/', views.store_selected_slots, name='store_selected_slots'),
    
    # Admin role management
    path('dashboard/admin/role-management/', views.admin_role_management, name='admin_role_management'),
    path('dashboard/admin/change-role/<int:user_id>/', views.admin_change_role, name='admin_change_role'),
    path('owner/signup/', views.owner_signup, name='owner_signup'),
    path('owner/signup/verify/', views.owner_signup_verify, name='owner_signup_verify'),
    
    # Login with OTP
    path('login/otp/', views.login_with_otp, name='login_with_otp'),
    path('login/otp/verify/', views.login_otp_verify, name='login_otp_verify'),
    
    # Forgot Password
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('verify-otp/<str:email>/', views.verify_otp, name='verify_otp'),
    
    path('slot/<int:slot_id>/book/', views.book_slot, name='book_slot'),
    path('payment/<int:booking_id>/', views.payment_page, name='payment'),
    path('payment/<int:booking_id>/simulate-success/', views.process_demo_payment, name='payment_sim_success'),
    path('payment/timer/', views.payment_with_timer, name='payment_with_timer'),
    # Removed conflicting admin/owner URLs that conflict with Django admin
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('profile/', views.profile_update, name='profile_update'),
    path('profile/forgot-password/', views.profile_forgot_password, name='profile_forgot_password'),
    path('seed/', views.seed_data, name='seed_data'),
    path("turf/<int:turf_id>/info/", views.turf_info, name="turf_info"),
    path("turf/<int:turf_id>/gallery/", views.turf_gallery, name="turf_gallery"),
    path("turf/<int:turf_id>/", views.turf_detail, name="turf_detail"),
    path("turf/<int:turf_id>/unit/<int:unit_id>/", views.unit_detail, name="unit_detail"),
    path("unit/<int:unit_id>/slots/", views.unit_slots, name="unit_slots"),
    path("turf/<int:turf_id>/units/", views.manage_units, name="manage_units"),
    path("turf/<int:turf_id>/units/<int:unit_id>/delete/", views.delete_unit, name="delete_unit"),
    
    # Review System URLs
    path("turf/<int:turf_id>/reviews/", views_reviews.turf_reviews, name="turf_reviews"),
    path("turf/<int:turf_id>/review/submit/", views_reviews.submit_review, name="submit_review"),
    path("review/<int:review_id>/edit/", views_reviews.edit_review, name="edit_review"),
    path("review/<int:review_id>/delete/", views_reviews.delete_review, name="delete_review"),
    path("review/<int:review_id>/vote-helpful/", views_reviews.vote_helpful, name="vote_helpful"),
    path("turf/<int:turf_id>/reviews/stats/", views_reviews.review_stats, name="review_stats"),
    path("my-reviews/", views_reviews.my_reviews, name="my_reviews"),
    path("reviews/recent/", views_reviews.recent_reviews, name="recent_reviews"),
    path("turfs/top-rated/", views_reviews.top_rated_turfs, name="top_rated_turfs"),

    path("browse/", views.home, name="browse"),                 # /browse/ also works
    path("category/<slug:cat_slug>/", views.home, name="home_by_cat"),  # /category/cricket/
    

    path('logout/', views.user_logout, name='logout'),

    # PhonePe Payment System
    path('payment/phonepe/realistic/', views.phonepe_realistic_payment, name='phonepe_realistic_payment'),
    path('api/complete-phonepe-payment/', views.complete_phonepe_payment_api, name='complete_phonepe_payment_api'),
    path('payment/phonepe/callback/', views.phonepe_callback, name='phonepe_callback'),
    path('payment/phonepe/webhook/', views.phonepe_webhook, name='phonepe_webhook'),
    path('payment/<int:payment_id>/status/', views.payment_status_check, name='payment_status_check'),
    path('payment/<int:payment_id>/cancel/', views.cancel_payment, name='cancel_payment'),

    # Admin UI
    path('dashboard/admin/', views.admin_home, name='admin_home'),
    path('dashboard/admin/turfs/', views.admin_turf_list, name='admin_turf_list'),
    path('dashboard/admin/turfs/create/', views.admin_turf_create, name='admin_turf_create'),
    path('dashboard/admin/turfs/<int:pk>/edit/', views.admin_turf_edit, name='admin_turf_edit'),
    path('dashboard/admin/turfs/<int:pk>/delete/', views.admin_turf_delete, name='admin_turf_delete'),
    path('api/admin/turf/<int:pk>/bookings/', views.admin_turf_bookings_check, name='admin_turf_bookings_check'),
    path('dashboard/admin/slots/bulk/', views.admin_bulk_slots, name='admin_bulk_slots'),
    path('dashboard/admin/units/', views.admin_units_overview, name='admin_units_overview'),
    path('dashboard/admin/units/<int:turf_id>/', views.admin_manage_turf_units, name='admin_manage_turf_units'),
    path('dashboard/admin/units/<int:turf_id>/pricing/', views.admin_manage_turf_pricing, name='admin_manage_turf_pricing'),
    path('dashboard/admin/pricing/', views.admin_pricing_matrix, name='admin_pricing_matrix'),
    path('dashboard/admin/pricing/add/', views.admin_pricing_add, name='admin_pricing_add'),
    path('dashboard/admin/pricing/update-price/', views.admin_pricing_update_price, name='admin_pricing_update_price'),
    path('dashboard/admin/pricing/get-units/<int:turf_id>/', views.admin_get_units_for_turf, name='admin_get_units_for_turf'),
    path('dashboard/admin/pricing/edit/<int:pricing_id>/', views.admin_pricing_edit, name='admin_pricing_edit'),
    path('dashboard/admin/pricing/delete/<int:pricing_id>/', views.admin_pricing_delete, name='admin_pricing_delete'),
    path('dashboard/admin/bookings/', views.admin_booking_list, name='admin_booking_list'),
    path('dashboard/admin/bookings/receipts/', views.admin_booking_receipts, name='admin_booking_receipts'),
    path('dashboard/admin/owner-requests/', views.admin_owner_requests, name='admin_owner_requests'),
    path('dashboard/admin/owner-requests/<int:request_id>/approve/', views.admin_approve_owner, name='admin_approve_owner'),
    path('dashboard/admin/owner-requests/<int:request_id>/reject/', views.admin_reject_owner, name='admin_reject_owner'),

    # Admin Analytics API
    path('api/admin/analytics/', views.admin_analytics_api, name='admin_analytics_api'),
    path('api/admin/turf/<int:turf_id>/analytics/', views.turf_analytics_api, name='turf_analytics_api'),
    path('api/admin/turf/<int:turf_id>/unit/<int:unit_id>/bookers/', views.admin_unit_bookers_api, name='admin_unit_bookers_api'),
    
    # Admin Slots and Pricing Management (for all turfs)
    path('dashboard/admin/slots/', views.admin_slots_management, name='admin_slots_management'),
    path('dashboard/admin/slots/by-date/', views.admin_slots_by_date, name='admin_slots_by_date'),
    path('dashboard/admin/slots/bulk-operations/', views.admin_slots_bulk_operations, name='admin_slots_bulk_operations'),
    path('dashboard/admin/slots/clear-turf-slots/', views.admin_clear_turf_slots, name='admin_clear_turf_slots'),
    path('dashboard/admin/slots/<int:slot_id>/edit/', views.admin_slot_edit, name='admin_slot_edit'),
    path('dashboard/admin/slots/<int:slot_id>/delete/', views.admin_slot_delete, name='admin_slot_delete'),
    path('dashboard/admin/pricing/', views.admin_pricing_management, name='admin_pricing_management'),
    path('dashboard/admin/units/', views.admin_manage_all_turf_units, name='admin_manage_all_turf_units'),
    path('dashboard/admin/pricing/all/', views.admin_manage_all_turf_pricing, name='admin_manage_all_turf_pricing'),
    path('dashboard/admin/pricing/add/', admin_views_enhanced.admin_pricing_entry_form, name='admin_pricing_entry_form'),
    path('dashboard/admin/analytics/', admin_views_enhanced.admin_analytics, name='admin_analytics'),
    
    # Enhanced Admin URLs
    path('dashboard/enhanced/', admin_views_enhanced.admin_dashboard_enhanced, name='admin_dashboard_enhanced'),
    path('analytics/turf/<int:turf_id>/', admin_views_enhanced.admin_turf_analytics, name='admin_turf_analytics'),
    path('crud/turfs/', admin_views_enhanced.admin_crud_turf, name='admin_crud_turf'),
    path('crud/bookings/', admin_views_enhanced.admin_crud_booking, name='admin_crud_booking'),
    path('crud/users/', admin_views_enhanced.admin_crud_user, name='admin_crud_user'),
    path('crud/users/<int:user_id>/edit/', admin_views_enhanced.admin_edit_user, name='admin_edit_user'),
    path('crud/users/<int:user_id>/delete/', admin_views_enhanced.admin_delete_user, name='admin_delete_user'),
    path('bulk-operations/', admin_views_enhanced.admin_bulk_operations, name='admin_bulk_operations'),
    path('export/', admin_views_enhanced.admin_export_data, name='admin_export_data'),
    path('settings/', admin_views_enhanced.admin_system_settings, name='admin_system_settings'),

    # Owner UI
    path('dashboard/owner/', views.owner_home, name='owner_home'),
    path('owner/dashboard/', views.owner_home, name='owner_dashboard'),  # Alias for templates
    
    # Enhanced Owner URLs
    path('owner/dashboard/enhanced/', owner_views_enhanced.owner_dashboard_enhanced, name='owner_dashboard_enhanced'),
    path('owner/turfs/', views.owner_turf_management, name='owner_turf_management'),
    path('owner/slots/', views.owner_slots_management, name='owner_slots_management'),
    path('owner/slots/<int:slot_id>/edit/', views.owner_slot_edit, name='owner_slot_edit'),
    path('owner/slots/<int:slot_id>/delete/', views.owner_slot_delete, name='owner_slot_delete'),
    path('owner/slots/<int:slot_id>/toggle-block/', views.owner_slot_toggle_block, name='owner_slot_toggle_block'),
    path('owner/slots/bulk-delete/', views.owner_bulk_slot_delete, name='owner_bulk_slot_delete'),
    path('owner/bookings/', views.owner_booking_management, name='owner_booking_management'),
    path('owner/bookings/<int:booking_id>/details/', views.owner_booking_details, name='owner_booking_details'),
    path('owner/bookings/<int:booking_id>/receipt/', views.owner_booking_receipt, name='owner_booking_receipt'),
    path('owner/units/', views.owner_unit_management, name='owner_unit_management'),
    
    # Owner Offline Bookings
    path('owner/offline-bookings/', views_offline.owner_offline_bookings, name='owner_offline_bookings'),
    path('owner/offline-bookings/create/', views_offline.owner_offline_booking_creation, name='owner_offline_booking_create'),
    path('owner/offline-bookings/<int:booking_id>/', views_offline.offline_booking_detail, name='owner_offline_booking_detail'),
    path('owner/offline-bookings/<int:booking_id>/confirm/', views_offline.confirm_offline_booking, name='owner_offline_booking_confirm'),
    path('owner/offline-bookings/<int:booking_id>/cancel/', views_offline.cancel_offline_booking, name='owner_offline_booking_cancel'),
    
    # Owner Booking Receipts
    path('owner/bookings/receipts/', owner_views_enhanced.owner_booking_receipts, name='owner_booking_receipts'),
    
    # Owner Analytics
    path('owner/analytics/', views.owner_analytics, name='owner_analytics'),
    path('owner/offline-analytics/', views.owner_offline_analytics, name='owner_offline_analytics'),
    
    # Owner Reports
    path('owner/reports/', views.owner_reports, name='owner_reports'),
    
    # Owner Profile & Settings
    path('owner/profile/', views.owner_profile, name='owner_profile'),
    path('owner/settings/', views.owner_settings, name='owner_settings'),
    
    # Back-compat alias for templates expecting this name
    path('owner/turfs/create/', views.owner_turf_form, name='owner_turf_create'),
    path('owner/turfs/<int:turf_id>/edit/', views.owner_turf_edit, name='owner_turf_edit'),
    path('owner/turfs/<int:turf_id>/delete/', owner_views_enhanced.owner_turf_delete, name='owner_turf_delete'),
    path('owner/turfs/<int:turf_id>/analytics/', views.owner_turf_analytics, name='owner_turf_analytics'),
    
    # Owner Pricing Management
    path('owner/pricing/', views.owner_pricing_management, name='owner_pricing_management'),
    path('owner/slots/bulk/', views.owner_bulk_slots, name='owner_bulk_slots'),
    path('owner/export/', views.owner_export_data, name='owner_export_data'),
       
       # Pricing Management URLs
       path('owner/pricing/add/', views.pricing_entry_form, name='pricing_entry_form'),
       path('owner/pricing/<int:pricing_id>/edit/', views.pricing_edit_form, name='pricing_edit_form'),
       path('owner/pricing/<int:pricing_id>/delete/', views.delete_pricing_entry, name='delete_pricing_entry'),
       path('owner/pricing/bulk-setup/', views.bulk_pricing_setup, name='bulk_pricing_setup'),
       path('owner/pricing/get-units/', views.get_units_for_turf, name='get_units_for_turf'),
       
       # Unit Management URLs
       path('owner/units/<int:turf_id>/', views.unit_management, name='unit_management'),
       path('owner/units/<int:turf_id>/add/', views.unit_add, name='unit_add'),
       path('owner/units/<int:unit_id>/edit/', views.unit_edit, name='unit_edit'),
       path('owner/units/<int:unit_id>/delete/', views.unit_delete, name='unit_delete'),
       path('owner/units/bulk-add/', views.unit_bulk_add, name='unit_bulk_add'),
       path('owner/units/<int:unit_id>/toggle-status/', views.unit_toggle_status, name='unit_toggle_status'),
       path('owner/units/<int:turf_id>/reorder/', views.unit_reorder, name='unit_reorder'),
    path('dashboard/owner/turf/create/', views.owner_turf_form, name='owner_turf_form'),  # Create new turf
    path('dashboard/owner/bookings/', views.owner_booking_list, name='owner_booking_list'),
    path('dashboard/owner/units/', views.owner_units_overview, name='owner_units_overview'),
    path('dashboard/owner/units/<int:turf_id>/', views.owner_manage_turf_units, name='owner_manage_turf_units'),
    path('dashboard/owner/units/<int:turf_id>/pricing/', views.owner_manage_turf_pricing, name='owner_manage_turf_pricing'),
    path('dashboard/owner/pricing/', views.owner_pricing_matrix, name='owner_pricing_matrix'),
    path('dashboard/owner/pricing/add/', views.owner_pricing_add, name='owner_pricing_add'),
    path('dashboard/owner/pricing/edit/<int:pricing_id>/', views.owner_pricing_edit, name='owner_pricing_edit'),
    path('dashboard/owner/slots/bulk/', views.owner_bulk_slots, name='owner_bulk_slots'),

    # Owner Analytics API
    path('api/owner/analytics/', views.owner_analytics_api, name='owner_analytics_api'),
    path('api/owner/turf/<int:turf_id>/unit/<int:unit_id>/bookers/', views.owner_unit_bookers_api, name='owner_unit_bookers_api'),

    # New Multi-Unit System API Endpoints
    path('api/turf/<int:turf_id>/details/', views.TurfDetailsAPIView.as_view(), name='api_turf_details'),
    path('api/turf/<int:turf_id>/units/', views.TurfUnitsAPIView.as_view(), name='api_turf_units'),
    path('api/turf/units/create/', views.CreateTurfUnitAPIView.as_view(), name='api_create_turf_unit'),
    path('api/bulk-slots/create/', views.BulkSlotsCreateAPIView.as_view(), name='api_bulk_slots_create'),
    path('api/owner/bulk-pricing-update/<int:turf_id>/', views.BulkPricingUpdateAPIView.as_view(), name='api_bulk_pricing_update'),

    path('dashboard/admin/categories/', views.admin_category_list, name='admin_category_list'),
    path('dashboard/admin/categories/<int:pk>/delete/', views.admin_category_delete, name='admin_category_delete'),

    path('dashboard/admin/media-queue/', views.admin_media_queue, name='admin_media_queue'),
    path('dashboard/admin/media/<int:pk>/approve/', views.admin_media_approve, name='admin_media_approve'),
    path('dashboard/admin/media/<int:pk>/reject/', views.admin_media_reject, name='admin_media_reject'),
    
    # Advance Payment Percentage Management
    path('dashboard/admin/advance-payment-percentages/', views.admin_advance_payment_percentages, name='admin_advance_payment_percentages'),
    path('dashboard/admin/advance-payment-percentages/<int:turf_id>/set/', views.admin_advance_payment_set, name='admin_advance_payment_set'),
    
    # Progress Tracking API
    path('api/progress/<str:operation_id>/', views.progress_status, name='progress_status'),
    path('api/progress/<str:operation_id>/cleanup/', views.progress_cleanup, name='progress_cleanup'),
    path('api/bulk-slots/create-async/', views.bulk_slots_create_async, name='bulk_slots_create_async'),
    path('api/bulk-pricing/create-async/', views.bulk_pricing_create_async, name='bulk_pricing_create_async'),
    path('dashboard/admin/advance-payment-percentages/<int:turf_id>/delete/', views.admin_advance_payment_delete, name='admin_advance_payment_delete'),
    path('dashboard/admin/advance-payment-percentages/bulk-set/', views.admin_advance_payment_bulk_set, name='admin_advance_payment_bulk_set'),
    
    # Gallery Management URLs
    path('dashboard/admin/gallery/', views.admin_gallery_management, name='admin_gallery_management'),
    path('dashboard/admin/gallery/<int:turf_id>/edit/', views.admin_gallery_edit, name='admin_gallery_edit'),
    path('dashboard/owner/gallery/', views.owner_gallery_management, name='owner_gallery_management'),
    path('dashboard/owner/gallery/<int:turf_id>/edit/', views.owner_gallery_edit, name='owner_gallery_edit'),

    path('turf/<int:turf_id>/upload-media/', views.media_upload, name='media_upload'),

    # ...
    path("cart/add/<int:slot_id>/", views.cart_add, name="cart_add"),
    path("cart/add-multiple/", views.cart_add_multiple, name="cart_add_multiple"),
    path("cart/remove/<int:slot_id>/", views.cart_remove, name="cart_remove"),
    path("cart/", views.cart_view, name="cart_view"),
    path("checkout/", views.checkout, name="checkout"),
    path("checkout/success/<str:ref>/", views.checkout_success, name="checkout_success"),
    path("booking/<int:booking_id>/receipt/", views.booking_receipt, name="booking_receipt"),
    path("booking/<int:booking_id>/corporate-receipt/", views.corporate_booking_receipt, name="corporate_booking_receipt"),
    path("offline-booking/<int:booking_id>/corporate-receipt/", views.corporate_offline_receipt, name="corporate_offline_receipt"),
    path("book-multiple/<int:turf_id>/", views.book_multiple_slots, name="book_multiple_slots"),
    path('advertisement/', views.get_active_advertisement, name='get_advertisement'),

    # Pending Payment System
    path('api/pending-payment/create/', views.create_pending_payment, name='create_pending_payment'),
    path('api/pending-payment/<int:pending_payment_id>/complete/', views.complete_pending_payment, name='complete_pending_payment'),
    path('api/pending-payment/<int:pending_payment_id>/cancel/', views.cancel_pending_payment, name='cancel_pending_payment'),
    path('api/pending-payment/<int:pending_payment_id>/expire/', views.expire_pending_payment, name='expire_pending_payment'),
    path('api/pending-payments/', views.get_pending_payments, name='get_pending_payments'),
    
    # Search API
    path('api/search/suggestions/', views.search_suggestions, name='search_suggestions'),
    path('api/search/turfs/', views.search_turfs, name='search_turfs'),
    
    # Customer Support URLs
    path('contact-us/', views_support.contact_us, name='contact_us'),
    
    # Admin Support URLs
    path('admin/support/', views_support.admin_support_dashboard, name='admin_support_dashboard'),
    path('admin/support/<int:ticket_id>/', views_support.admin_support_detail, name='admin_support_detail'),
    path('admin/support/<int:ticket_id>/assign/', views_support.admin_support_assign, name='admin_support_assign'),
    path('admin/support/<int:ticket_id>/resolve/', views_support.admin_support_resolve, name='admin_support_resolve'),
    path('admin/support/stats/', views_support.admin_support_stats, name='admin_support_stats'),
    
    # Admin Contact Requests URLs
    path('dashboard/admin/contact-requests/', views_support.admin_contact_requests, name='admin_contact_requests'),
    path('dashboard/admin/contact-requests/<int:query_id>/', views_support.admin_contact_detail, name='admin_contact_detail'),
    path('dashboard/admin/contact-requests/<int:query_id>/mark-viewed/', views_support.admin_contact_mark_viewed, name='admin_contact_mark_viewed'),
    path('dashboard/admin/contact-requests/<int:query_id>/mark-closed/', views_support.admin_contact_mark_closed, name='admin_contact_mark_closed'),
    
    # Offline Booking URLs
    path('offline-booking/create/<int:slot_id>/', views_offline.create_offline_booking, name='create_offline_booking'),
    path('offline-booking/create-multiple/', views_offline.create_multiple_offline_booking, name='create_multiple_offline_booking'),
    path('offline-booking/<int:booking_id>/', views_offline.offline_booking_detail, name='offline_booking_detail'),
    path('offline-booking/<int:booking_id>/receipt/', views_offline.offline_booking_receipt, name='offline_booking_receipt'),
    path('owner/offline-booking-creation/', views_offline.owner_offline_booking_creation, name='owner_offline_booking_creation'),
    path('offline-booking/<int:booking_id>/confirm/', views_offline.confirm_offline_booking, name='confirm_offline_booking'),
    path('offline-booking/<int:booking_id>/cancel/', views_offline.cancel_offline_booking, name='cancel_offline_booking'),
    
    # Owner Offline Bookings
    path('dashboard/owner/offline-bookings/', views_offline.owner_offline_bookings, name='owner_offline_bookings'),
    path('dashboard/owner/offline-analytics/', views_offline.owner_offline_analytics, name='owner_offline_analytics'),
    
    # Admin Offline Bookings
    path('dashboard/admin/offline-bookings/', views_offline.admin_offline_bookings, name='admin_offline_bookings'),
    path('dashboard/admin/offline-analytics/', views_offline.admin_offline_analytics, name='admin_offline_analytics'),
    
    # Admin Promo Codes
    path('dashboard/admin/promo-codes/', views.admin_promo_codes, name='admin_promo_codes'),
    
    # Admin Advance Payment Management
    path('dashboard/admin/advance-payment/', views.admin_advance_payment, name='admin_advance_payment'),
    path('dashboard/admin/advance-payment/create/', views.admin_advance_payment_create, name='admin_advance_payment_create'),
    
    # Customer Offline Bookings
    path('my-offline-bookings/', views_offline.customer_offline_bookings, name='customer_offline_bookings'),
    
    # Test views
    path('test/promo-codes/', views.test_promo_codes, name='test_promo_codes'),
    
    # Owner URLs
    path('owner/', include('booking.owner_urls_enhanced')),


]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
