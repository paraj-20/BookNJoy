from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db import transaction, IntegrityError
from django.utils import timezone

from .models import Tournament, TournamentRegistration, Payment
from .auth import require_admin, is_admin
from .forms import TournamentRegistrationForm
from booking.models import Turf  # your existing app's Turf
# ---------- Public browse (cards) ----------
def tournaments_browse(request):
    # Only show tournaments users should see
    qs = Tournament.objects.filter(status__in=['published']).order_by('start_date')
    return render(request, 'tournaments/public_entrypoint.html', {'tournaments': qs})


def tournament_list_for_turf(request, turf_id):
    turf = get_object_or_404(Turf, id=turf_id)

    # Show only user-facing tournaments for this turf
    tournaments = (
        turf.tournaments
        .filter(status__in=['published'])               # only published for users
        .order_by('start_date')
    )

    return render(
        request,
        'tournaments/public_list_for_turf.html',        # <-- NEW public template
        {
            'turf': turf,
            'tournaments': tournaments
        }
    )

def tournament_detail(request, slug):
    t = get_object_or_404(Tournament, slug=slug, status__in=['published','closed','completed','draft'])
    regs_count = t.registrations.filter(payment__status='success').count()
    
    # Check if user has already registered for this tournament
    user_registration = None
    if request.user.is_authenticated:
        # Check by email first, then by username if email is not available
        user_registration = TournamentRegistration.objects.filter(
            tournament=t,
            email=request.user.email
        ).first()
        
        # If no registration found by email, check by captain name (username)
        if not user_registration:
            user_registration = TournamentRegistration.objects.filter(
                tournament=t,
                captain_name=request.user.username
            ).first()
    
    return render(request, 'tournaments/tournament_detail.html', {
        'tournament': t, 
        'regs_count': regs_count,
        'user_registration': user_registration
    })

def tournament_register(request, slug):
    t = get_object_or_404(Tournament, slug=slug, status__in=['published', 'draft'])

    if not t.registration_open:
        messages.error(request, "Registration is closed for this tournament.")
        return redirect('tournaments:tournament_detail', slug=slug)
    
    # Check if user already has a registration for this tournament
    existing_registration = None
    if request.user.is_authenticated:
        # Check by email first, then by username if email is not available
        existing_registration = TournamentRegistration.objects.filter(
            tournament=t,
            email=request.user.email
        ).first()
        
        # If no registration found by email, check by captain name (username)
        if not existing_registration:
            existing_registration = TournamentRegistration.objects.filter(
                tournament=t,
                captain_name=request.user.username
            ).first()

    if request.method == 'POST':
        form = TournamentRegistrationForm(request.POST, tournament=t)
        if form.is_valid():
            # Get form data
            team_name = form.cleaned_data['team_name']
            captain_name = form.cleaned_data['captain_name']
            captain_phone = form.cleaned_data['captain_phone']
            email = form.cleaned_data.get('email', '')
            
            # Build players data
            players_data = []
            
            # Player 1 (Captain) - always required
            players_data.append({
                'name': form.cleaned_data['player_1_name'],
                'phone': form.cleaned_data['player_1_phone'],
                'is_captain': True
            })
            
            # Get additional players
            for i in range(2, t.team_size_max + 1):
                name_field = f'player_{i}_name'
                phone_field = f'player_{i}_phone'
                
                if name_field in form.cleaned_data and phone_field in form.cleaned_data:
                    player_name = form.cleaned_data[name_field]
                    player_phone = form.cleaned_data[phone_field]
                    
                    if player_name and player_phone:  # Only add if both fields are filled
                        players_data.append({
                            'name': player_name,
                            'phone': player_phone,
                            'is_captain': False
                        })

            # Pre-check duplicate team name (case-insensitive) - allow editing existing registration
            existing_team = TournamentRegistration.objects.filter(
                tournament=t, team_name__iexact=team_name
            ).first()
            
            if existing_team and existing_team != existing_registration:
                messages.error(
                    request,
                    "This team name is already registered for the tournament. Please choose a different name."
                )
                return render(request, 'tournaments/tournament_register.html', {
                    'tournament': t,
                    'existing_registration': existing_registration,
                    'form': form
                })

            # Pre-check capacity
            if t.spots_left <= 0:
                messages.error(request, "No spots left.")
                return redirect('tournaments:tournament_detail', slug=slug)

            # Create or update registration atomically
            try:
                with transaction.atomic():
                    # Re-check inside transaction to avoid race conditions
                    existing_team = TournamentRegistration.objects.filter(
                        tournament=t, team_name__iexact=team_name
                    ).first()
                    
                    if existing_team and existing_team != existing_registration:
                        raise IntegrityError("Duplicate team name in concurrent request.")

                    if t.spots_left <= 0:
                        messages.error(request, "No spots left.")
                        return redirect('tournaments:tournament_detail', slug=slug)

                    if existing_registration:
                        # Update existing registration
                        existing_registration.team_name = team_name
                        existing_registration.captain_name = captain_name
                        existing_registration.phone = captain_phone
                        existing_registration.email = email
                        existing_registration.players = str(players_data)
                        existing_registration.save()
                        
                        registration = existing_registration
                        payment = existing_registration.payment
                        
                        messages.success(request, "Team registration updated successfully!")
                    else:
                        # Create new registration
                        payment = Payment.objects.create(
                            provider='pending',
                            amount=t.entry_fee,
                            currency='INR',
                            status='pending',
                            reference=f"TR-{timezone.now().strftime('%Y%m%d%H%M%S')}"
                        )

                        registration = TournamentRegistration.objects.create(
                            tournament=t,
                            team_name=team_name,
                            captain_name=captain_name,
                            phone=captain_phone,
                            email=email,
                            players=str(players_data),
                            notes='',
                            payment=payment,
                        )
                        
                        messages.success(request, "Team registration successful! Please complete payment to confirm your spot.")

                    # Store registration ID in session for payment flow
                    request.session['pending_registration_id'] = registration.id
                    request.session['tournament_slug'] = slug

                    # Redirect based on payment status
                    if payment.status == 'success':
                        # Payment already completed, redirect to success page
                        return redirect('tournaments:tournament_payment_success', slug=slug, ref=payment.reference)
                    else:
                        # Redirect to payment page
                        return redirect('tournaments:tournament_payment', slug=slug, ref=payment.reference)

            except IntegrityError:
                messages.error(
                    request,
                    "That team name was just registered (duplicate). Please choose a different name."
                )
                return render(request, 'tournaments/tournament_register.html', {
                    'tournament': t,
                    'existing_registration': existing_registration,
                    'form': form
                })
        else:
            # Form validation failed
            messages.error(request, "Please correct the errors below.")
    else:
        # GET request - initialize form with existing data if editing
        if existing_registration:
            # Pre-populate form with existing registration data
            initial_data = {
                'team_name': existing_registration.team_name,
                'captain_name': existing_registration.captain_name,
                'captain_phone': existing_registration.phone,
                'email': existing_registration.email,
            }
            
            # Parse players data
            try:
                players_data = eval(existing_registration.players) if existing_registration.players else []
                for i, player in enumerate(players_data, 1):
                    if i <= t.team_size_max:
                        initial_data[f'player_{i}_name'] = player.get('name', '')
                        initial_data[f'player_{i}_phone'] = player.get('phone', '')
            except:
                pass
            
            form = TournamentRegistrationForm(initial=initial_data, tournament=t)
        else:
            form = TournamentRegistrationForm(tournament=t)

    return render(request, 'tournaments/tournament_register.html', {
        'tournament': t,
        'existing_registration': existing_registration,
        'form': form
    })


def tournament_payment(request, slug, ref):
    """Payment page for tournament registration"""
    t = get_object_or_404(Tournament, slug=slug)
    payment = get_object_or_404(Payment, reference=ref)
    
    if payment.status != 'pending':
        messages.error(request, "This payment has already been processed.")
        return redirect('tournaments:tournament_detail', slug=slug)
    
    return render(request, 'tournaments/tournament_payment.html', {
        'tournament': t, 
        'payment': payment
    })


def tournament_payment_process(request, slug, ref):
    """Process the payment (demo version)"""
    if request.method != 'POST':
        return redirect('tournaments:tournament_payment', slug=slug, ref=ref)
    
    t = get_object_or_404(Tournament, slug=slug)
    payment = get_object_or_404(Payment, reference=ref)
    
    if payment.status != 'pending':
        messages.error(request, "This payment has already been processed.")
        return redirect('tournaments:tournament_detail', slug=slug)
    
    try:
        with transaction.atomic():
            # Mark payment as successful (demo version)
            payment.status = 'success'
            payment.provider = 'demo'
            payment.save()
            
            # Update registration status if needed
            registration = TournamentRegistration.objects.get(payment=payment)
            
            # Clear session data
            if 'pending_registration_id' in request.session:
                del request.session['pending_registration_id']
            if 'tournament_slug' in request.session:
                del request.session['tournament_slug']
            
            messages.success(request, "Payment successful! Your team is now registered for the tournament.")
            return redirect('tournaments:tournament_payment_success', slug=slug, ref=payment.reference)
            
    except Exception as e:
        messages.error(request, f"Payment processing failed: {str(e)}")
        return redirect('tournaments:tournament_payment', slug=slug, ref=ref)


def tournament_payment_success(request, slug, ref):
    t = get_object_or_404(Tournament, slug=slug)
    payment = get_object_or_404(Payment, reference=ref)
    registration = get_object_or_404(TournamentRegistration, payment=payment)
    
    return render(request, 'tournaments/tournament_payment_success.html', {
        'tournament': t, 
        'payment': payment,
        'registration': registration
    })
# tournaments/views_manage.py
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test, login_required
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .models import Tournament, TournamentRegistration, TournamentUnit
from booking.models import Turf
from .forms import TournamentForm, TournamentUnitForm

def _is_site_admin(user):
    # staff users OR custom profile role == 'admin'
    return user.is_authenticated and (user.is_staff or getattr(getattr(user, "profile", None), "role", "") == "admin")

require_admin = user_passes_test(_is_site_admin)

# ---------- TOURNAMENTS ----------
STATUS_CHOICES = [
    ('draft', 'Draft'),
    ('published', 'Published'),
    ('closed', 'Registration Closed'),
    ('completed', 'Completed'),
    ('cancelled', 'Cancelled'),
]
@require_admin 
def manage_tournament_list(request):
    qs = (Tournament.objects
          .select_related("turf", "unit")
          .annotate(teams=Count("registrations")))

    turf_id = request.GET.get("turf")
    status = request.GET.get("status")

    if turf_id:
        qs = qs.filter(turf_id=turf_id)
    if status:
        qs = qs.filter(status=status)

    turfs = Turf.objects.order_by("name")
    ctx = {
        "tournaments": qs.order_by("-start_date"),
        "turfs": turfs,
        "filter_turf": turf_id,
        "filter_status": status,
        "STATUS_CHOICES": STATUS_CHOICES,   # <-- add
    }
    return render(request, "tournaments/tournament_list.html", ctx)


@require_admin
def manage_tournament_create(request):
    if request.method == "POST":
        form = TournamentForm(request.POST, request.FILES)
        if form.is_valid():
            obj = form.save(commit=False)
            if obj.status == "draft" and obj.registration_open:
                messages.warning(request, "Draft tournament is open for registration. Consider publishing.")
            obj.save()
            messages.success(request, "Tournament created.")
            return redirect("tournaments:tournament_list")
    else:
        form = TournamentForm()
    return render(request, "tournaments/tournament_form.html", {"form": form, "mode": "create"})

@require_admin
def manage_tournament_edit(request, pk):
    obj = get_object_or_404(Tournament, pk=pk)
    if request.method == "POST":
        form = TournamentForm(request.POST, request.FILES, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Tournament updated.")
            return redirect("tournaments:tournament_list")
    else:
        form = TournamentForm(instance=obj)
    return render(request, "tournaments/tournament_form.html", {"form": form, "mode": "edit", "obj": obj})

@require_admin
def manage_tournament_delete(request, pk):
    obj = get_object_or_404(Tournament, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Tournament deleted.")
        return redirect("tournaments:tournament_list")
    return render(request, "tournaments/confirm_delete.html", {"obj": obj, "title": obj.title})

@require_admin
def manage_tournament_registrations(request, pk):
    obj = get_object_or_404(Tournament, pk=pk)
    regs = (TournamentRegistration.objects
            .filter(tournament=obj)
            .select_related("payment")
            .order_by("-created_at"))
    return render(request, "tournaments/registration_list.html", {"tournament": obj, "registrations": regs})

# ---------- UNITS (SUB-TURFS) ----------
@require_admin
def manage_units_list(request):
    turf_id = request.GET.get("turf")
    turfs = Turf.objects.order_by("name")
    units = TournamentUnit.objects.select_related("turf").order_by("turf__name", "name")
    if turf_id:
        units = units.filter(turf_id=turf_id)
    return render(request, "tournaments/units_list.html", {"units": units, "turfs": turfs, "filter_turf": turf_id})

@require_admin
def manage_units_create(request):
    initial = {}
    if request.GET.get("turf"):
        initial["turf"] = request.GET.get("turf")
    if request.method == "POST":
        form = TournamentUnitForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Unit created.")
            return redirect("tournaments:units_list")
    else:
        form = TournamentUnitForm(initial=initial)
    return render(request, "tournaments/unit_form.html", {"form": form, "mode": "create"})

@require_admin
def manage_units_edit(request, pk):
    unit = get_object_or_404(TournamentUnit, pk=pk)
    if request.method == "POST":
        form = TournamentUnitForm(request.POST, instance=unit)
        if form.is_valid():
            form.save()
            messages.success(request, "Unit updated.")
            return redirect("tournaments:units_list")
    else:
        form = TournamentUnitForm(instance=unit)
    return render(request, "tournaments/unit_form.html", {"form": form, "mode": "edit", "obj": unit})

@require_admin
def manage_units_delete(request, pk):
    unit = get_object_or_404(TournamentUnit, pk=pk)
    if request.method == "POST":
        unit.delete()
        messages.success(request, "Unit deleted.")
        return redirect("tournaments:units_list")
    return render(request, "tournaments/confirm_delete.html", {"obj": unit, "title": unit.name})
