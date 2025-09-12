# tournaments/urls.py
from django.urls import path
from . import views            # public views (detail/register/success/list for a turf)
from . import views as mv   # staff manage views

app_name = "tournaments"

urlpatterns = [
    path("tournaments/browse/", views.tournaments_browse, name="browse"),  # ← ADD
    # ---------- PUBLIC ----------
    path("turf/<int:turf_id>/tournaments/", views.tournament_list_for_turf, name="tournament_list_for_turf"),
    path("tournament/<slug:slug>/", views.tournament_detail, name="tournament_detail"),
    path("tournament/<slug:slug>/register/", views.tournament_register, name="tournament_register"),
    path("tournament/<slug:slug>/payment/<str:ref>/", views.tournament_payment, name="tournament_payment"),
    path("tournament/<slug:slug>/payment/<str:ref>/process/", views.tournament_payment_process, name="tournament_payment_process"),
    path("tournament/<slug:slug>/success/<str:ref>/", views.tournament_payment_success, name="tournament_payment_success"),

    # ---------- MANAGE (staff/admin UI) ----------
    path("tournaments/", mv.manage_tournament_list, name="tournament_list"),
    path("tournaments/new/", mv.manage_tournament_create, name="tournament_create"),
    path("tournaments/<int:pk>/edit/", mv.manage_tournament_edit, name="tournament_edit"),
    path("tournaments/<int:pk>/delete/", mv.manage_tournament_delete, name="tournament_delete"),
    path("tournaments/<int:pk>/registrations/", mv.manage_tournament_registrations, name="tournament_regs"),

    path("units/", mv.manage_units_list, name="units_list"),
    path("units/new/", mv.manage_units_create, name="unit_create"),
    path("units/<int:pk>/edit/", mv.manage_units_edit, name="unit_edit"),
    path("units/<int:pk>/delete/", mv.manage_units_delete, name="unit_delete"),
    
]
