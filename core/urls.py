from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.index, name='index'),
    path('about/', views.about, name='about'),
    path('blog/', views.blog, name='blog'),
    path('service/', views.service, name='service'),
    path('contact/', views.contact, name='contact'),
    path('turfs/', views.turfs, name='turfs'),
    # ====================================================================
    # ARENA-SPECIFIC URL PATTERNS
    # ====================================================================
    # RULE: When creating a new arena page, follow this URL pattern:
    #   - URL format: 'turfs/<arena-name>/'
    #   - Use lowercase and hyphens for multi-word names
    #   - Examples:
    #     * 'turfs/box-cricket/' (current)
    #     * 'turfs/360-ground/' (for 360 degree Ground)
    #     * 'turfs/cricket-coaching-classes/' (for Cricket Coaching Classes)
    #     * 'turfs/football-ground/' (for future Football arena)
    #   - View function name should match: <arena_name> (e.g., box_cricket, ground_360, cricket_coaching_classes)
    #   - URL name should match: '<arena-name>' (e.g., 'box-cricket', '360-ground', 'cricket-coaching-classes')
    # ====================================================================
    path('turfs/box-cricket/', views.box_cricket, name='box-cricket'),
    path('turfs/box-cricket/slots/<int:owner_id>/', views.box_cricket_slots, name='box-cricket-slots'),
    path('turfs/box-cricket/units/<int:owner_id>/', views.box_cricket_units, name='box-cricket-units'),
    # TODO: Add future arena URLs here following the pattern above:
    # path('turfs/360-ground/', views.ground_360, name='360-ground'),
    # path('turfs/cricket-coaching-classes/', views.cricket_coaching_classes, name='cricket-coaching-classes'),
    path('owner-forms/', views.owner_forms, name='owner-forms'),
    path('sign-in/', views.login_signup, name='sign-in'),
    path('sign-up/', views.signup, name='sign-up'),
    # HTMX partial endpoints
    path('partial/home/', views.home_partial, name='home_partial'),
    path('partial/about/', views.about_partial, name='about_partial'),
    path('partial/services/', views.services_partial, name='services_partial'),
    path('partial/contact/', views.contact_partial, name='contact_partial'),
    path('partial/blog/', views.blog_partial, name='blog_partial'),
    path('partial/turfs/', views.turfs_partial, name='turfs_partial'),
]

