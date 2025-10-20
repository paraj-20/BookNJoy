from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.db.models import Sum
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from django.views import View
from django.utils import timezone
from datetime import datetime, timedelta
import json
from .models import PromoCode, PromoCodeUsage, PromotionCategory
from .forms import PromoCodeValidationForm
from .services import PromoCodeService


@login_required
def promotions_home(request):
    """Home page for promotions"""
    context = {
        'active_promo_codes': PromoCode.objects.filter(is_active=True, status='active')[:5],
        'categories': PromotionCategory.objects.filter(is_active=True),
    }
    return render(request, 'promotions/home.html', context)


@login_required
def promo_codes_list(request):
    """List all available promo codes"""
    promo_codes = PromoCode.objects.filter(is_active=True, status='active')
    return render(request, 'promotions/promo_codes.html', {'promo_codes': promo_codes})


@method_decorator(csrf_exempt, name='dispatch')
class ValidatePromoCodeView(View):
    """Validate a promo code via AJAX"""
    
    def post(self, request):
        try:
            data = json.loads(request.body)
            promo_code = data.get('promo_code', '').strip().upper()
            booking_amount = float(data.get('booking_amount', 0))
            turf_id = data.get('turf_id')
            
            if not promo_code:
                return JsonResponse({'valid': False, 'error': 'Promo code is required'})
            
            service = PromoCodeService()
            result = service.validate_promo_code(promo_code, request.user, booking_amount, turf_id)
            return JsonResponse(result)
            
        except json.JSONDecodeError:
            return JsonResponse({'valid': False, 'error': 'Invalid JSON data'})
        except Exception as e:
            return JsonResponse({'valid': False, 'error': str(e)})


@method_decorator(csrf_exempt, name='dispatch')
class ApplyPromoCodeView(View):
    """Apply a promo code to a booking"""
    
    def post(self, request):
        try:
            data = json.loads(request.body)
            promo_code = data.get('promo_code', '').strip().upper()
            booking_id = data.get('booking_id')
            booking_amount = float(data.get('booking_amount', 0))
            
            if not promo_code or not booking_id:
                return JsonResponse({'success': False, 'error': 'Promo code and booking ID are required'})
            
            # Get booking object - try to import dynamically
            try:
                from booking.models import Booking
                booking = get_object_or_404(Booking, id=booking_id)
            except ImportError:
                return JsonResponse({'success': False, 'error': 'Booking model not available'})
            
            service = PromoCodeService()
            result = service.apply_promo_code(promo_code, request.user, booking, booking_amount)
            return JsonResponse(result)
            
        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Invalid JSON data'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})


@login_required
def get_available_promo_codes(request):
    """Get available promo codes for a specific turf"""
    turf_id = request.GET.get('turf_id')
    service = PromoCodeService()
    promo_codes = service.get_user_promo_codes(request.user, turf_id)
    
    codes_data = []
    for code in promo_codes:
        codes_data.append({
            'id': code.id,
            'code': code.code,
            'title': code.title,
            'description': code.description,
            'discount_type': code.discount_type,
            'discount_value': float(code.discount_value),
            'max_discount': float(code.max_discount) if code.max_discount else None,
            'min_booking_amount': float(code.min_booking_amount),
            'category': {
                'name': code.category.name,
                'color': code.category.color,
                'icon': code.category.icon
            }
        })
    
    return JsonResponse({'promo_codes': codes_data})


@login_required
def promo_code_details(request, code_id):
    """Get detailed information about a specific promo code"""
    promo_code = get_object_or_404(PromoCode, id=code_id)
    service = PromoCodeService()
    stats = service.get_promo_code_stats(promo_code)
    
    context = {
        'promo_code': promo_code,
        'stats': stats,
    }
    return render(request, 'promotions/promo_code_details.html', context)


@login_required
def admin_dashboard(request):
    """Admin dashboard for promo code management"""
    if not request.user.is_staff:
        return redirect('booking:home')
    
    try:
        from django.db.models import Sum
        from decimal import Decimal
        
        # Get promo code statistics
        active_codes = PromoCode.objects.filter(is_active=True).count()
        total_codes = PromoCode.objects.count()
        total_usage = PromoCodeUsage.objects.count()
        total_categories = PromotionCategory.objects.count()
        
        # Calculate total discount given
        total_discount = PromoCodeUsage.objects.aggregate(
            total=Sum('discount_amount')
        )['total'] or Decimal('0.00')
        
        # Get recent promo codes
        recent_codes = PromoCode.objects.order_by('-created_at')[:10]
        
        context = {
            'active_codes': active_codes,
            'total_codes': total_codes,
            'total_usage': total_usage,
            'total_categories': total_categories,
            'total_discount': float(total_discount),
            'recent_codes': recent_codes,
        }
        
        return render(request, 'promotions/simple_admin_dashboard.html', context)
        
    except Exception as e:
        return render(request, 'promotions/error.html', {'error': str(e)})


@login_required
def create_promo_code(request):
    """Create new promo code page"""
    if not request.user.is_staff:
        return redirect('booking:home')
    
    # Get categories for the dropdown
    categories = PromotionCategory.objects.all()
    
    if request.method == 'POST':
        try:
            # Get form data
            code = request.POST.get('code', '').strip()
            title = request.POST.get('title', '').strip()
            description = request.POST.get('description', '').strip()
            discount_value = request.POST.get('discount_value', '').strip()
            min_booking_amount = request.POST.get('min_order_amount', '').strip()
            max_discount_amount = request.POST.get('max_discount_amount', '').strip()
            valid_from = request.POST.get('valid_from', '').strip()
            valid_until = request.POST.get('valid_until', '').strip()
            usage_limit = request.POST.get('usage_limit', '').strip()
            is_active = request.POST.get('is_active') == 'on'
            
            # Use provided code or generate from title
            if not code:
                code = title.upper().replace(' ', '').replace('%', '').replace('OFF', '')[:10]
                if len(code) < 3:
                    code = title.upper().replace(' ', '')[:10]
            
            # Validation
            if not code:
                raise ValueError("Promo code is required")
            if not title:
                raise ValueError("Title is required")
            if not discount_value:
                raise ValueError("Discount value is required")
            if not usage_limit:
                raise ValueError("Usage limit is required")
            if int(usage_limit) < 1:
                raise ValueError("Usage limit must be at least 1")
            
            # Determine discount type based on value
            discount_value_float = float(discount_value)
            discount_type = request.POST.get('discount_type', 'fixed')
            
            # If no discount type selected, determine based on value
            if not discount_type or discount_type == '':
                if discount_value_float <= 100 and '%' in request.POST.get('discount_value', ''):
                    discount_type = 'percentage'
                else:
                    discount_type = 'fixed'
            
            # Handle category
            category_id = request.POST.get('category')
            category = None
            if category_id and category_id != '':
                try:
                    category = PromotionCategory.objects.get(id=category_id)
                except PromotionCategory.DoesNotExist:
                    pass
            
            # Create new promo code
            promo_code = PromoCode.objects.create(
                code=code,
                title=title,
                description=description,
                category=category,
                discount_type=discount_type,
                discount_value=discount_value_float,
                min_booking_amount=float(min_booking_amount) if min_booking_amount else 0,
                max_discount=float(max_discount_amount) if max_discount_amount else None,
                start_date=datetime.fromisoformat(valid_from.replace('T', ' ')) if valid_from else timezone.now(),
                end_date=datetime.fromisoformat(valid_until.replace('T', ' ')) if valid_until else timezone.now() + timedelta(days=30),
                max_uses=int(usage_limit) if usage_limit else 1,  # Default to 1 if not provided
                is_active=is_active,
                created_by=request.user
            )
            
            # Add success message
            from django.contrib import messages
            messages.success(request, f'Promo code "{code}" created successfully!')
            return redirect('promotions:manage_promo_codes')
            
        except ValueError as e:
            error_message = str(e)
        except Exception as e:
            error_message = f"Error creating promo code: {str(e)}"
        
        return render(request, 'promotions/create_promo_code.html', {
            'error': error_message,
            'categories': categories,
            'form_data': request.POST
        })
    
    context = {
        'categories': categories,
    }
    return render(request, 'promotions/create_promo_code.html', context)


@login_required
def manage_promo_codes(request):
    """Manage all promo codes page"""
    if not request.user.is_staff:
        return redirect('booking:home')
    
    promo_codes = PromoCode.objects.all().order_by('-created_at')
    
    context = {
        'promo_codes': promo_codes,
    }
    
    return render(request, 'promotions/manage_promo_codes.html', context)


@login_required
def edit_promo_code(request, code_id):
    """Edit promo code page"""
    if not request.user.is_staff:
        return redirect('booking:home')
    
    try:
        promo_code = PromoCode.objects.get(id=code_id)
    except PromoCode.DoesNotExist:
        return redirect('promotions:manage_promo_codes')
    
    if request.method == 'POST':
        try:
            # Get form data
            code = request.POST.get('code', '').strip()
            title = request.POST.get('title', '').strip()
            description = request.POST.get('description', '').strip()
            discount_value = request.POST.get('discount_value', '').strip()
            min_booking_amount = request.POST.get('min_booking_amount', '').strip()
            max_discount_amount = request.POST.get('max_discount_amount', '').strip()
            valid_from = request.POST.get('valid_from', '').strip()
            valid_until = request.POST.get('valid_until', '').strip()
            usage_limit = request.POST.get('usage_limit', '').strip()
            is_active = request.POST.get('is_active') == 'on'
            
            # Validation
            if not code:
                raise ValueError("Promo code is required")
            if not title:
                raise ValueError("Title is required")
            if not discount_value:
                raise ValueError("Discount value is required")
            if not usage_limit:
                raise ValueError("Usage limit is required")
            if int(usage_limit) < 1:
                raise ValueError("Usage limit must be at least 1")
            
            # Determine discount type based on value
            discount_value_float = float(discount_value)
            discount_type = request.POST.get('discount_type', 'fixed')
            
            # If no discount type selected, determine based on value
            if not discount_type or discount_type == '':
                if discount_value_float <= 100 and '%' in request.POST.get('discount_value', ''):
                    discount_type = 'percentage'
                else:
                    discount_type = 'fixed'
            
            # Handle category
            category_id = request.POST.get('category')
            category = None
            if category_id and category_id != '':
                try:
                    category = PromotionCategory.objects.get(id=category_id)
                except PromotionCategory.DoesNotExist:
                    pass
            
            # Update promo code
            promo_code.code = code
            promo_code.title = title
            promo_code.description = description
            promo_code.category = category
            promo_code.discount_type = discount_type
            promo_code.discount_value = discount_value_float
            promo_code.min_booking_amount = float(min_booking_amount) if min_booking_amount else 0
            promo_code.max_discount = float(max_discount_amount) if max_discount_amount else None
            promo_code.start_date = datetime.fromisoformat(valid_from.replace('T', ' ')) if valid_from else promo_code.start_date
            promo_code.end_date = datetime.fromisoformat(valid_until.replace('T', ' ')) if valid_until else promo_code.end_date
            promo_code.max_uses = int(usage_limit) if usage_limit else 1
            promo_code.is_active = is_active
            promo_code.save()
            
            # Add success message
            from django.contrib import messages
            messages.success(request, f'Promo code "{code}" updated successfully!')
            return redirect('promotions:manage_promo_codes')
            
        except ValueError as e:
            error_message = str(e)
        except Exception as e:
            error_message = f"Error updating promo code: {str(e)}"
        
        return render(request, 'promotions/edit_promo_code.html', {
            'promo_code': promo_code, 
            'error': error_message,
            'categories': PromotionCategory.objects.all()
        })
    
    context = {
        'promo_code': promo_code,
        'categories': PromotionCategory.objects.all(),
    }
    
    return render(request, 'promotions/edit_promo_code.html', context)


@login_required
def usage_analytics(request):
    """Usage analytics page"""
    if not request.user.is_staff:
        return redirect('booking:home')
    
    try:
        from django.db.models import Sum, Avg, Count
        
        # Get analytics data
        total_uses = PromoCodeUsage.objects.count()
        total_discount = PromoCodeUsage.objects.aggregate(
            total=Sum('discount_amount')
        )['total'] or 0
        avg_discount = PromoCodeUsage.objects.aggregate(
            avg=Avg('discount_amount')
        )['avg'] or 0
        unique_users = PromoCodeUsage.objects.values('user').distinct().count()
        
        # Get top performing codes
        top_codes = PromoCode.objects.annotate(
            usage_count=Count('usages'),
            total_discount=Sum('usages__discount_amount')
        ).order_by('-usage_count')[:5]
        
        # Get recent usage
        recent_usage = PromoCodeUsage.objects.select_related('promo_code', 'user').order_by('-used_at')[:20]
        
        # Get all promo codes for filter
        promo_codes = PromoCode.objects.all()
        
        context = {
            'total_uses': total_uses,
            'total_discount': float(total_discount),
            'avg_discount': float(avg_discount),
            'unique_users': unique_users,
            'top_codes': top_codes,
            'recent_usage': recent_usage,
            'promo_codes': promo_codes,
        }
        
        return render(request, 'promotions/usage_analytics.html', context)
        
    except Exception as e:
        return render(request, 'promotions/error.html', {'error': str(e)})


@login_required
def toggle_promo_code_status(request, code_id):
    """Toggle promo code active status"""
    if not request.user.is_staff:
        return redirect('booking:home')
    
    try:
        promo_code = PromoCode.objects.get(id=code_id)
        promo_code.is_active = not promo_code.is_active
        promo_code.save()
        
        from django.contrib import messages
        status = "activated" if promo_code.is_active else "deactivated"
        messages.success(request, f'Promo code "{promo_code.code}" has been {status}!')
        
    except PromoCode.DoesNotExist:
        from django.contrib import messages
        messages.error(request, 'Promo code not found!')
    except Exception as e:
        from django.contrib import messages
        messages.error(request, f'Error updating promo code: {str(e)}')
    
    return redirect('promotions:manage_promo_codes')


@login_required
def delete_promo_code(request, code_id):
    """Delete promo code"""
    if not request.user.is_staff:
        return redirect('booking:home')
    
    try:
        promo_code = PromoCode.objects.get(id=code_id)
        code_name = promo_code.code
        
        # Check if promo code has been used
        if promo_code.total_uses > 0:
            from django.contrib import messages
            messages.warning(request, f'Cannot delete promo code "{code_name}" because it has been used {promo_code.total_uses} times. Consider deactivating it instead.')
            return redirect('promotions:manage_promo_codes')
        
        promo_code.delete()
        
        from django.contrib import messages
        messages.success(request, f'Promo code "{code_name}" has been deleted successfully!')
        
    except PromoCode.DoesNotExist:
        from django.contrib import messages
        messages.error(request, 'Promo code not found!')
    except Exception as e:
        from django.contrib import messages
        messages.error(request, f'Error deleting promo code: {str(e)}')
    
    return redirect('promotions:manage_promo_codes')


# Category Management Views
@login_required
def manage_categories(request):
    """Manage promo code categories"""
    if not request.user.is_staff:
        return redirect('booking:home')
    
    categories = PromotionCategory.objects.all().order_by('name')
    
    context = {
        'categories': categories,
    }
    return render(request, 'promotions/manage_categories.html', context)


@login_required
def create_category(request):
    """Create new promo code category"""
    if not request.user.is_staff:
        return redirect('booking:home')
    
    if request.method == 'POST':
        try:
            name = request.POST.get('name', '').strip()
            description = request.POST.get('description', '').strip()
            color = request.POST.get('color', '#3B82F6').strip()
            icon = request.POST.get('icon', '🏷️').strip()
            is_active = request.POST.get('is_active') == 'on'
            
            # Validation
            if not name:
                raise ValueError("Category name is required")
            
            # Create new category
            category = PromotionCategory.objects.create(
                name=name,
                description=description,
                color=color,
                icon=icon,
                is_active=is_active
            )
            
            messages.success(request, f'Category "{name}" created successfully!')
            return redirect('promotions:manage_categories')
            
        except ValueError as e:
            error_message = str(e)
        except Exception as e:
            error_message = f"Error creating category: {str(e)}"
        
        return render(request, 'promotions/create_category.html', {
            'error': error_message,
            'form_data': request.POST
        })
    
    return render(request, 'promotions/create_category.html')


@login_required
def edit_category(request, category_id):
    """Edit promo code category"""
    if not request.user.is_staff:
        return redirect('booking:home')
    
    try:
        category = PromotionCategory.objects.get(id=category_id)
    except PromotionCategory.DoesNotExist:
        return redirect('promotions:manage_categories')
    
    if request.method == 'POST':
        try:
            name = request.POST.get('name', '').strip()
            description = request.POST.get('description', '').strip()
            color = request.POST.get('color', '#3B82F6').strip()
            icon = request.POST.get('icon', '🏷️').strip()
            is_active = request.POST.get('is_active') == 'on'
            
            # Validation
            if not name:
                raise ValueError("Category name is required")
            
            # Update category
            category.name = name
            category.description = description
            category.color = color
            category.icon = icon
            category.is_active = is_active
            category.save()
            
            messages.success(request, f'Category "{name}" updated successfully!')
            return redirect('promotions:manage_categories')
            
        except ValueError as e:
            error_message = str(e)
        except Exception as e:
            error_message = f"Error updating category: {str(e)}"
        
        return render(request, 'promotions/edit_category.html', {
            'category': category,
            'error': error_message,
            'form_data': request.POST
        })
    
    return render(request, 'promotions/edit_category.html', {
        'category': category
    })


@login_required
def delete_category(request, category_id):
    """Delete promo code category"""
    if not request.user.is_staff:
        return redirect('booking:home')
    
    if request.method == 'POST':
        try:
            category = PromotionCategory.objects.get(id=category_id)
            category_name = category.name
            category.delete()
            messages.success(request, f'Category "{category_name}" deleted successfully!')
        except PromotionCategory.DoesNotExist:
            messages.error(request, 'Category not found!')
        except Exception as e:
            messages.error(request, f'Error deleting category: {str(e)}')
    
    return redirect('promotions:manage_categories')
