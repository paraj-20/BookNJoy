from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from functools import reduce
import operator

from .models import CustomerSupport
from .forms_support import ContactForm, SupportTicketForm, SupportFilterForm


def contact_us(request):
    """Contact form view for customer support"""
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            # Get client IP and user agent
            ip_address = get_client_ip(request)
            user_agent = request.META.get('HTTP_USER_AGENT', '')
            
            # Create support ticket
            support_ticket = form.save(commit=False)
            support_ticket.ip_address = ip_address
            support_ticket.user_agent = user_agent
            
            # If user is logged in, associate with user account
            if request.user.is_authenticated:
                support_ticket.user = request.user
            
            support_ticket.save()
            
            # Send confirmation email to customer
            try:
                send_contact_confirmation(support_ticket)
            except Exception as e:
                print(f"Failed to send confirmation email: {e}")
            
            # Send notification to admin
            try:
                send_admin_notification(support_ticket)
            except Exception as e:
                print(f"Failed to send admin notification: {e}")
            
            messages.success(request, 'Thank you for contacting us! We have received your message and will get back to you soon.')
            return redirect('contact_us')
    else:
        form = ContactForm()
    
    return render(request, 'booking/contact_us.html', {'form': form})


def get_client_ip(request):
    """Get client IP address"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def send_contact_confirmation(support_ticket):
    """Send confirmation email to customer"""
    subject = f"Thank you for contacting us - Ticket #{support_ticket.id}"
    
    context = {
        'ticket': support_ticket,
        'site_name': 'BookNJoy',
        'support_email': settings.DEFAULT_FROM_EMAIL,
    }
    
    html_message = render_to_string('booking/emails/contact_confirmation.html', context)
    plain_message = render_to_string('booking/emails/contact_confirmation.txt', context)
    
    send_mail(
        subject=subject,
        message=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[support_ticket.email],
        html_message=html_message,
        fail_silently=True,
    )


def send_admin_notification(support_ticket):
    """Send notification email to admin"""
    subject = f"New Support Ticket #{support_ticket.id} - {support_ticket.subject}"
    
    context = {
        'ticket': support_ticket,
        'site_name': 'BookNJoy',
    }
    
    html_message = render_to_string('booking/emails/admin_support_notification.html', context)
    plain_message = render_to_string('booking/emails/admin_support_notification.txt', context)
    
    # Send to admin email (you can configure this in settings)
    admin_email = getattr(settings, 'ADMIN_EMAIL', settings.DEFAULT_FROM_EMAIL)
    
    send_mail(
        subject=subject,
        message=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[admin_email],
        html_message=html_message,
        fail_silently=True,
    )


@login_required
@user_passes_test(lambda u: u.is_staff)
def admin_support_dashboard(request):
    """Admin dashboard for customer support management"""
    # Get filter parameters
    filter_form = SupportFilterForm(request.GET)
    
    # Base queryset
    tickets = CustomerSupport.objects.all()
    
    # Apply filters
    if filter_form.is_valid():
        status = filter_form.cleaned_data.get('status')
        priority = filter_form.cleaned_data.get('priority')
        category = filter_form.cleaned_data.get('category')
        assigned_to = filter_form.cleaned_data.get('assigned_to')
        search = filter_form.cleaned_data.get('search')
        
        if status:
            tickets = tickets.filter(status=status)
        if priority:
            tickets = tickets.filter(priority=priority)
        if category:
            tickets = tickets.filter(category=category)
        if assigned_to:
            tickets = tickets.filter(assigned_to=assigned_to)
        if search:
            search_conditions = [
                Q(subject__icontains=search),
                Q(message__icontains=search),
                Q(name__icontains=search),
                Q(email__icontains=search),
            ]
            tickets = tickets.filter(reduce(operator.or_, search_conditions))
    
    # Pagination
    paginator = Paginator(tickets, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Statistics
    stats = {
        'total_tickets': CustomerSupport.objects.count(),
        'new_tickets': CustomerSupport.objects.filter(status=CustomerSupport.STATUS_NEW).count(),
        'in_progress_tickets': CustomerSupport.objects.filter(status=CustomerSupport.STATUS_IN_PROGRESS).count(),
        'resolved_tickets': CustomerSupport.objects.filter(status=CustomerSupport.STATUS_RESOLVED).count(),
        'urgent_tickets': CustomerSupport.objects.filter(priority=CustomerSupport.PRIORITY_URGENT).count(),
    }
    
    # Recent tickets
    recent_tickets = CustomerSupport.objects.order_by('-created_at')[:5]
    
    context = {
        'page_obj': page_obj,
        'filter_form': filter_form,
        'stats': stats,
        'recent_tickets': recent_tickets,
    }
    
    return render(request, 'booking/admin/support_dashboard.html', context)


@login_required
@user_passes_test(lambda u: u.is_staff)
def admin_support_detail(request, ticket_id):
    """Admin view for individual support ticket details"""
    ticket = get_object_or_404(CustomerSupport, id=ticket_id)
    
    if request.method == 'POST':
        form = SupportTicketForm(request.POST, instance=ticket)
        if form.is_valid():
            form.save()
            
            # If status changed to resolved, set resolved_at
            if ticket.status == CustomerSupport.STATUS_RESOLVED and not ticket.resolved_at:
                ticket.resolved_at = timezone.now()
                ticket.save()
            
            # Send response email to customer if admin_response is provided
            if ticket.admin_response and ticket.email:
                try:
                    send_admin_response(ticket)
                    messages.success(request, 'Ticket updated and response sent to customer.')
                except Exception as e:
                    messages.warning(request, f'Ticket updated but failed to send email: {e}')
            else:
                messages.success(request, 'Ticket updated successfully.')
            
            return redirect('admin_support_detail', ticket_id=ticket_id)
    else:
        form = SupportTicketForm(instance=ticket)
    
    # Get related tickets from same customer
    related_tickets = CustomerSupport.objects.filter(
        email=ticket.email
    ).exclude(id=ticket_id).order_by('-created_at')[:5]
    
    context = {
        'ticket': ticket,
        'form': form,
        'related_tickets': related_tickets,
    }
    
    return render(request, 'booking/admin/support_detail.html', context)


def send_admin_response(support_ticket):
    """Send admin response to customer"""
    subject = f"Re: {support_ticket.subject} - Ticket #{support_ticket.id}"
    
    context = {
        'ticket': support_ticket,
        'site_name': 'BookNJoy',
        'support_email': settings.DEFAULT_FROM_EMAIL,
    }
    
    html_message = render_to_string('booking/emails/admin_response.html', context)
    plain_message = render_to_string('booking/emails/admin_response.txt', context)
    
    send_mail(
        subject=subject,
        message=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[support_ticket.email],
        html_message=html_message,
        fail_silently=True,
    )


@login_required
@user_passes_test(lambda u: u.is_staff)
def admin_support_assign(request, ticket_id):
    """Assign ticket to admin user"""
    if request.method == 'POST':
        ticket = get_object_or_404(CustomerSupport, id=ticket_id)
        ticket.assign_to(request.user)
        return JsonResponse({'success': True, 'message': 'Ticket assigned successfully'})
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})


@login_required
@user_passes_test(lambda u: u.is_staff)
def admin_support_resolve(request, ticket_id):
    """Mark ticket as resolved"""
    if request.method == 'POST':
        ticket = get_object_or_404(CustomerSupport, id=ticket_id)
        ticket.mark_resolved(admin_user=request.user)
        return JsonResponse({'success': True, 'message': 'Ticket marked as resolved'})
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})


@login_required
@user_passes_test(lambda u: u.is_staff)
def admin_support_stats(request):
    """API endpoint for support statistics"""
    stats = {
        'total_tickets': CustomerSupport.objects.count(),
        'new_tickets': CustomerSupport.objects.filter(status=CustomerSupport.STATUS_NEW).count(),
        'in_progress_tickets': CustomerSupport.objects.filter(status=CustomerSupport.STATUS_IN_PROGRESS).count(),
        'resolved_tickets': CustomerSupport.objects.filter(status=CustomerSupport.STATUS_RESOLVED).count(),
        'urgent_tickets': CustomerSupport.objects.filter(priority=CustomerSupport.PRIORITY_URGENT).count(),
    }
    
    # Category breakdown
    category_stats = CustomerSupport.objects.values('category').annotate(
        count=Count('id')
    ).order_by('-count')
    
    # Priority breakdown
    priority_stats = CustomerSupport.objects.values('priority').annotate(
        count=Count('id')
    ).order_by('-count')
    
    return JsonResponse({
        'stats': stats,
        'category_stats': list(category_stats),
        'priority_stats': list(priority_stats),
    })


# Admin Contact Requests Views
@login_required
@user_passes_test(lambda u: u.is_staff)
def admin_contact_requests(request):
    """Admin view to manage contact requests"""
    from .models import ContactQuery
    
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    
    # Build queryset
    queryset = ContactQuery.objects.all()
    
    if status_filter:
        queryset = queryset.filter(status=status_filter)
    
    if search_query:
        queryset = queryset.filter(
            Q(subject__icontains=search_query) |
            Q(name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(message__icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(queryset, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Statistics
    total_queries = ContactQuery.objects.count()
    new_queries = ContactQuery.objects.filter(status='new').count()
    viewed_queries = ContactQuery.objects.filter(status='viewed').count()
    closed_queries = ContactQuery.objects.filter(status='closed').count()
    
    context = {
        'page_obj': page_obj,
        'total_queries': total_queries,
        'new_queries': new_queries,
        'viewed_queries': viewed_queries,
        'closed_queries': closed_queries,
        'status_filter': status_filter,
        'search_query': search_query,
    }
    
    return render(request, 'booking/admin/contact_requests.html', context)


@login_required
@user_passes_test(lambda u: u.is_staff)
def admin_contact_detail(request, query_id):
    """Admin view to view contact request details"""
    from .models import ContactQuery
    
    try:
        contact_query = ContactQuery.objects.get(id=query_id)
    except ContactQuery.DoesNotExist:
        messages.error(request, 'Contact request not found.')
        return redirect('booking:admin_contact_requests')
    
    if request.method == 'POST':
        # Handle status update
        new_status = request.POST.get('status')
        if new_status in ['new', 'viewed', 'closed']:
            contact_query.status = new_status
            contact_query.save()
            messages.success(request, f'Contact request marked as {new_status}.')
            return redirect('booking:admin_contact_detail', query_id=query_id)
    
    context = {
        'contact_query': contact_query,
    }
    
    return render(request, 'booking/admin/contact_detail.html', context)


@login_required
@user_passes_test(lambda u: u.is_staff)
def admin_contact_mark_viewed(request, query_id):
    """Mark contact request as viewed"""
    from .models import ContactQuery
    
    try:
        contact_query = ContactQuery.objects.get(id=query_id)
        contact_query.status = 'viewed'
        contact_query.save()
        messages.success(request, 'Contact request marked as viewed.')
    except ContactQuery.DoesNotExist:
        messages.error(request, 'Contact request not found.')
    
    return redirect('booking:admin_contact_requests')


@login_required
@user_passes_test(lambda u: u.is_staff)
def admin_contact_mark_closed(request, query_id):
    """Mark contact request as closed"""
    from .models import ContactQuery
    
    try:
        contact_query = ContactQuery.objects.get(id=query_id)
        contact_query.status = 'closed'
        contact_query.save()
        messages.success(request, 'Contact request marked as closed.')
    except ContactQuery.DoesNotExist:
        messages.error(request, 'Contact request not found.')
    
    return redirect('booking:admin_contact_requests')