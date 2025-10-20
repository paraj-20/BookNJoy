from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.contrib.auth.models import User
from .models import Turf, TurfUnit, PricingMatrix, Session, DayType
from .forms_pricing import PricingEntryForm, PricingEditForm
from django.contrib.auth.decorators import user_passes_test


def is_owner(user):
    """Check if user is an owner"""
    return hasattr(user, 'profile') and user.profile.role == 'owner'


@login_required
@user_passes_test(is_owner)
def pricing_entry_form(request):
    """Display and handle pricing entry form"""
    
    if request.method == 'POST':
        form = PricingEntryForm(user=request.user, data=request.POST)
        if form.is_valid():
            try:
                pricing_entries = form.save()
                messages.success(
                    request, 
                    f'Successfully created/updated pricing for {pricing_entries[0].unit.name} - {pricing_entries[0].day_type.name.title()}'
                )
                # Reset form and render same page with success message
                form = PricingEntryForm(user=request.user)
            except Exception as e:
                messages.error(request, f'Error saving pricing: {str(e)}')
    else:
        form = PricingEntryForm(user=request.user)
    
    return render(request, 'booking/owner/pricing_entry_form.html', {
        'form': form,
        'page_title': 'Add Pricing Entry'
    })


@login_required
@user_passes_test(is_owner)
def pricing_edit_form(request, pricing_id):
    """Display and handle pricing edit form"""
    pricing = get_object_or_404(PricingMatrix, id=pricing_id)
    
    # Check if user owns this pricing entry
    if pricing.unit.turf.owner != request.user:
        messages.error(request, "You don't have permission to edit this pricing entry.")
        return redirect('booking:owner_pricing_management')
    
    if request.method == 'POST':
        form = PricingEditForm(request.POST, instance=pricing)
        if form.is_valid():
            form.save()
            messages.success(request, 'Pricing entry updated successfully!')
            return redirect('booking:owner_pricing_management')
    else:
        form = PricingEditForm(instance=pricing)
    
    return render(request, 'booking/owner/pricing_edit_form.html', {
        'form': form,
        'pricing': pricing,
        'page_title': 'Edit Pricing Entry'
    })


@login_required
@user_passes_test(is_owner)
def get_units_for_turf(request):
    """AJAX endpoint to get units for a selected turf"""
    turf_id = request.GET.get('turf_id')
    
    if not turf_id:
        return JsonResponse({'units': []})
    
    try:
        turf = Turf.objects.get(id=turf_id, owner=request.user)
        units = turf.turf_units.filter(is_active=True).values('id', 'name')
        return JsonResponse({'units': list(units)})
    except Turf.DoesNotExist:
        return JsonResponse({'units': []})


@login_required
@user_passes_test(is_owner)
def delete_pricing_entry(request, pricing_id):
    """Delete a pricing entry"""
    pricing = get_object_or_404(PricingMatrix, id=pricing_id)
    
    # Check if user owns this pricing entry
    if pricing.unit.turf.owner != request.user:
        messages.error(request, "You don't have permission to delete this pricing entry.")
        return redirect('booking:owner_pricing_management')
    
    if request.method == 'POST':
        unit_name = pricing.unit.name
        day_type = pricing.day_type.name
        session_name = pricing.session.name
        pricing.delete()
        messages.success(
            request, 
            f'Deleted pricing entry for {unit_name} - {day_type.title()} - {session_name.title()}'
        )
        return redirect('booking:owner_pricing_management')
    
    return render(request, 'booking/owner/pricing_delete_confirm.html', {
        'pricing': pricing
    })


@login_required
@user_passes_test(is_owner)
def bulk_pricing_setup(request):
    """Bulk setup pricing for all units of a turf"""
    
    if request.method == 'POST':
        turf_id = request.POST.get('turf')
        day_type_id = request.POST.get('day_type')
        
        try:
            turf = Turf.objects.get(id=turf_id, owner=request.user)
            day_type = DayType.objects.get(id=day_type_id)
            
            # Get pricing values
            morning_price = request.POST.get('morning_price')
            afternoon_price = request.POST.get('afternoon_price')
            night_price = request.POST.get('night_price')
            
            if not all([morning_price, afternoon_price, night_price]):
                messages.error(request, 'Please provide prices for all time categories.')
                return redirect('booking:bulk_pricing_setup')
            
            # Get sessions
            morning_session = Session.objects.get(name='morning')
            afternoon_session = Session.objects.get(name='afternoon')
            night_session = Session.objects.get(name='night')
            
            created_count = 0
            updated_count = 0
            
            # Apply pricing to all units of the turf
            for unit in turf.turf_units.filter(is_active=True):
                # Morning pricing
                morning_pricing, created = PricingMatrix.objects.get_or_create(
                    unit=unit,
                    session=morning_session,
                    day_type=day_type,
                    defaults={'price': morning_price}
                )
                if not created:
                    morning_pricing.price = morning_price
                    morning_pricing.save()
                    updated_count += 1
                else:
                    created_count += 1
                
                # Afternoon pricing
                afternoon_pricing, created = PricingMatrix.objects.get_or_create(
                    unit=unit,
                    session=afternoon_session,
                    day_type=day_type,
                    defaults={'price': afternoon_price}
                )
                if not created:
                    afternoon_pricing.price = afternoon_price
                    afternoon_pricing.save()
                
                # Night pricing
                night_pricing, created = PricingMatrix.objects.get_or_create(
                    unit=unit,
                    session=night_session,
                    day_type=day_type,
                    defaults={'price': night_price}
                )
                if not created:
                    night_pricing.price = night_price
                    night_pricing.save()
            
            messages.success(
                request, 
                f'Successfully set pricing for {turf.name}. Created {created_count} new entries, updated {updated_count} existing entries.'
            )
            return redirect('booking:owner_pricing_management')
            
        except (Turf.DoesNotExist, DayType.DoesNotExist) as e:
            messages.error(request, f'Error: {str(e)}')
    
    # Get user's turfs
    turfs = Turf.objects.filter(owner=request.user)
    day_types = DayType.objects.all()
    
    return render(request, 'booking/owner/bulk_pricing_setup.html', {
        'turfs': turfs,
        'day_types': day_types,
        'page_title': 'Bulk Pricing Setup'
    })
