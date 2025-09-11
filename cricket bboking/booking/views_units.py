from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import JsonResponse
from .models import Turf, TurfUnit
from .forms_units import TurfUnitForm, TurfUnitBulkForm
from django.contrib.auth.decorators import user_passes_test


def is_owner(user):
    """Check if user is an owner"""
    return hasattr(user, 'profile') and user.profile.role == 'owner'


def is_admin(user):
    """Check if user is an admin"""
    return hasattr(user, 'profile') and user.profile.role == 'admin'

def check_unit_permissions(user, turf=None):
    """Check if user has permission to manage units"""
    user_is_admin = hasattr(user, 'profile') and user.profile.role in ['admin', 'super_admin']
    user_is_owner = hasattr(user, 'profile') and user.profile.role == 'owner'
    user_is_superuser = user.is_superuser
    
    # Basic permission check
    has_permission = user_is_admin or user_is_owner or user_is_superuser
    
    # If user is owner and turf is provided, check ownership
    if has_permission and user_is_owner and turf and turf.owner != user:
        has_permission = False
    
    return {
        'has_permission': has_permission,
        'is_admin': user_is_admin or user_is_superuser,
        'is_owner': user_is_owner,
        'is_superuser': user_is_superuser
    }


@login_required
def unit_management(request, turf_id):
    """Display and manage units for a specific turf"""
    turf = get_object_or_404(Turf, id=turf_id)
    
    # Check permissions
    permissions = check_unit_permissions(request.user, turf)
    
    if not permissions['has_permission']:
        if permissions['is_owner']:
            messages.error(request, "You don't have permission to manage units for this turf.")
            return redirect('booking:owner_turf_management')
        else:
            messages.error(request, "You don't have permission to manage units.")
            return redirect('booking:owner_home')
    
    units = turf.turf_units.all().order_by('order', 'name')
    
    context = {
        'turf': turf,
        'units': units,
        'page_title': f'Manage Units - {turf.name}',
        'is_owner': permissions['is_owner'],
        'is_admin': permissions['is_admin']
    }
    
    return render(request, 'booking/units/unit_management.html', context)


@login_required
def unit_add(request, turf_id):
    """Add a new unit to a turf"""
    turf = get_object_or_404(Turf, id=turf_id)
    
    # Check permissions
    permissions = check_unit_permissions(request.user, turf)
    
    if not permissions['has_permission']:
        if permissions['is_owner']:
            messages.error(request, "You don't have permission to add units for this turf.")
            return redirect('booking:owner_turf_management')
        else:
            messages.error(request, "You don't have permission to add units.")
            return redirect('booking:owner_home')
    
    if request.method == 'POST':
        form = TurfUnitForm(turf=turf, data=request.POST, files=request.FILES)
        if form.is_valid():
            unit = form.save(commit=False)
            unit.turf = turf
            unit.save()
            messages.success(request, f'Unit "{unit.name}" has been added successfully!')
            return redirect('booking:unit_management', turf_id=turf.id)
    else:
        form = TurfUnitForm(turf=turf)
    
    context = {
        'form': form,
        'turf': turf,
        'page_title': f'Add Unit - {turf.name}',
        'is_owner': permissions['is_owner'],
        'is_admin': permissions['is_admin']
    }
    
    return render(request, 'booking/units/unit_form.html', context)


@login_required
def unit_edit(request, unit_id):
    """Edit an existing unit"""
    unit = get_object_or_404(TurfUnit, id=unit_id)
    
    # Check permissions
    permissions = check_unit_permissions(request.user, unit.turf)
    
    if not permissions['has_permission']:
        if permissions['is_owner']:
            messages.error(request, "You don't have permission to edit this unit.")
            return redirect('booking:owner_turf_management')
        else:
            messages.error(request, "You don't have permission to edit units.")
            return redirect('booking:owner_home')
    
    if request.method == 'POST':
        form = TurfUnitForm(turf=unit.turf, data=request.POST, files=request.FILES, instance=unit)
        if form.is_valid():
            form.save()
            messages.success(request, f'Unit "{unit.name}" has been updated successfully!')
            return redirect('booking:unit_management', turf_id=unit.turf.id)
    else:
        form = TurfUnitForm(turf=unit.turf, instance=unit)
    
    context = {
        'form': form,
        'unit': unit,
        'turf': unit.turf,
        'page_title': f'Edit Unit - {unit.name}',
        'is_owner': permissions['is_owner'],
        'is_admin': permissions['is_admin']
    }
    
    return render(request, 'booking/units/unit_form.html', context)


@login_required
def unit_delete(request, unit_id):
    """Delete a unit"""
    unit = get_object_or_404(TurfUnit, id=unit_id)
    
    # Check permissions
    permissions = check_unit_permissions(request.user, unit.turf)
    
    if not permissions['has_permission']:
        if permissions['is_owner']:
            messages.error(request, "You don't have permission to delete this unit.")
            return redirect('booking:owner_turf_management')
        else:
            messages.error(request, "You don't have permission to delete units.")
            return redirect('booking:owner_home')
    
    if request.method == 'POST':
        unit_name = unit.name
        turf_id = unit.turf.id
        unit.delete()
        messages.success(request, f'Unit "{unit_name}" has been deleted successfully!')
        return redirect('booking:unit_management', turf_id=turf_id)
    
    context = {
        'unit': unit,
        'turf': unit.turf,
        'page_title': f'Delete Unit - {unit.name}',
        'is_owner': permissions['is_owner'],
        'is_admin': permissions['is_admin']
    }
    
    return render(request, 'booking/units/unit_delete_confirm.html', context)


@login_required
def unit_bulk_add(request):
    """Bulk add multiple units to a turf"""
    
    # Check permissions
    permissions = check_unit_permissions(request.user)
    
    if not permissions['has_permission']:
        messages.error(request, "You don't have permission to add units.")
        return redirect('booking:owner_home')
    
    if request.method == 'POST':
        form = TurfUnitBulkForm(user=request.user, data=request.POST)
        if form.is_valid():
            try:
                created_units = form.save()
                if created_units:
                    messages.success(
                        request, 
                        f'Successfully created {len(created_units)} units for {form.cleaned_data["turf"].name}!'
                    )
                else:
                    messages.warning(request, 'No new units were created. Units with those names may already exist.')
                return redirect('booking:unit_management', turf_id=form.cleaned_data['turf'].id)
            except Exception as e:
                messages.error(request, f'Error creating units: {str(e)}')
    else:
        form = TurfUnitBulkForm(user=request.user)
    
    context = {
        'form': form,
        'page_title': 'Bulk Add Units',
        'is_owner': permissions['is_owner'],
        'is_admin': permissions['is_admin']
    }
    
    return render(request, 'booking/units/unit_bulk_form.html', context)


@login_required
def unit_toggle_status(request, unit_id):
    """Toggle unit active status"""
    unit = get_object_or_404(TurfUnit, id=unit_id)
    
    # Check permissions
    permissions = check_unit_permissions(request.user, unit.turf)
    
    if not permissions['has_permission']:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    unit.is_active = not unit.is_active
    unit.save()
    
    return JsonResponse({
        'success': True,
        'is_active': unit.is_active,
        'message': f'Unit "{unit.name}" is now {"active" if unit.is_active else "inactive"}'
    })


@login_required
def unit_reorder(request, turf_id):
    """Reorder units for a turf"""
    turf = get_object_or_404(Turf, id=turf_id)
    
    # Check permissions
    permissions = check_unit_permissions(request.user, turf)
    
    if not permissions['has_permission']:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'POST':
        try:
            unit_orders = request.POST.getlist('unit_orders[]')
            
            for i, unit_id in enumerate(unit_orders):
                unit = TurfUnit.objects.get(id=unit_id, turf=turf)
                unit.order = i + 1
                unit.save()
            
            return JsonResponse({'success': True, 'message': 'Units reordered successfully!'})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)
