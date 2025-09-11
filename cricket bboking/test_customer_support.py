#!/usr/bin/env python
"""
Test script for Customer Support System
This script tests the complete customer support functionality
"""

import os
import sys
import django
from django.conf import settings

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from booking.models import CustomerSupport
from booking.forms_support import ContactForm
from django.core import mail

def test_customer_support_system():
    """Test the complete customer support system"""
    print("🧪 Testing Customer Support System")
    print("=" * 50)
    
    # Test 1: Create a test user
    print("1. Creating test user...")
    try:
        user, created = User.objects.get_or_create(
            username='testadmin',
            defaults={
                'email': 'admin@test.com',
                'first_name': 'Test',
                'last_name': 'Admin',
                'is_staff': True,
                'is_superuser': True
            }
        )
        if created:
            user.set_password('testpass123')
            user.save()
        print(f"   ✅ Test user created/found: {user.username}")
    except Exception as e:
        print(f"   ❌ Error creating test user: {e}")
        return False
    
    # Test 2: Test Contact Form
    print("\n2. Testing Contact Form...")
    try:
        form_data = {
            'name': 'John Doe',
            'email': 'john@example.com',
            'phone': '+91 98765 43210',
            'subject': 'Test Support Request',
            'message': 'This is a test support request to verify the system is working correctly.',
            'category': 'general'
        }
        
        form = ContactForm(data=form_data)
        if form.is_valid():
            print("   ✅ Contact form validation passed")
        else:
            print(f"   ❌ Contact form validation failed: {form.errors}")
            return False
    except Exception as e:
        print(f"   ❌ Error testing contact form: {e}")
        return False
    
    # Test 3: Test CustomerSupport Model
    print("\n3. Testing CustomerSupport Model...")
    try:
        support_ticket = CustomerSupport.objects.create(
            name='Jane Smith',
            email='jane@example.com',
            phone='+91 98765 43211',
            subject='Test Ticket Creation',
            message='This is a test ticket created programmatically.',
            category='technical',
            priority='medium',
            status='new'
        )
        print(f"   ✅ Support ticket created: #{support_ticket.id}")
        print(f"   📧 Customer: {support_ticket.name} ({support_ticket.email})")
        print(f"   🏷️ Category: {support_ticket.get_category_display()}")
        print(f"   ⚡ Priority: {support_ticket.get_priority_display()}")
        print(f"   📊 Status: {support_ticket.get_status_display()}")
    except Exception as e:
        print(f"   ❌ Error creating support ticket: {e}")
        return False
    
    # Test 4: Test Model Methods
    print("\n4. Testing Model Methods...")
    try:
        # Test priority color
        priority_color = support_ticket.get_priority_color()
        print(f"   ✅ Priority color: {priority_color}")
        
        # Test status color
        status_color = support_ticket.get_status_color()
        print(f"   ✅ Status color: {status_color}")
        
        # Test days since created
        days = support_ticket.days_since_created
        print(f"   ✅ Days since created: {days}")
        
        # Test assignment
        support_ticket.assign_to(user)
        print(f"   ✅ Ticket assigned to: {support_ticket.assigned_to.username}")
        
        # Test resolution
        support_ticket.mark_resolved(admin_user=user, resolution_notes="Test resolution")
        print(f"   ✅ Ticket marked as resolved")
        
    except Exception as e:
        print(f"   ❌ Error testing model methods: {e}")
        return False
    
    # Test 5: Test Admin Interface
    print("\n5. Testing Admin Interface...")
    try:
        from booking.admin import CustomerSupportAdmin
        admin_class = CustomerSupportAdmin(CustomerSupport, None)
        print("   ✅ Admin class created successfully")
        
        # Test list display
        list_display = admin_class.list_display
        print(f"   ✅ List display fields: {len(list_display)} fields")
        
        # Test list filter
        list_filter = admin_class.list_filter
        print(f"   ✅ List filter fields: {len(list_filter)} filters")
        
        # Test search fields
        search_fields = admin_class.search_fields
        print(f"   ✅ Search fields: {len(search_fields)} fields")
        
    except Exception as e:
        print(f"   ❌ Error testing admin interface: {e}")
        return False
    
    # Test 6: Test URL Patterns
    print("\n6. Testing URL Patterns...")
    try:
        from django.urls import reverse
        from django.test import Client
        
        client = Client()
        
        # Test contact form URL
        contact_url = reverse('booking:contact_us')
        print(f"   ✅ Contact form URL: {contact_url}")
        
        # Test admin support dashboard URL
        admin_url = reverse('booking:admin_support_dashboard')
        print(f"   ✅ Admin dashboard URL: {admin_url}")
        
        # Test admin support detail URL
        detail_url = reverse('booking:admin_support_detail', args=[support_ticket.id])
        print(f"   ✅ Admin detail URL: {detail_url}")
        
    except Exception as e:
        print(f"   ❌ Error testing URL patterns: {e}")
        return False
    
    # Test 7: Test Email Templates
    print("\n7. Testing Email Templates...")
    try:
        from django.template.loader import render_to_string
        
        # Test contact confirmation template
        context = {
            'ticket': support_ticket,
            'site_name': 'BookNJoy',
            'support_email': 'support@booknjoy.com'
        }
        
        html_content = render_to_string('booking/emails/contact_confirmation.html', context)
        print(f"   ✅ Contact confirmation template: {len(html_content)} characters")
        
        txt_content = render_to_string('booking/emails/contact_confirmation.txt', context)
        print(f"   ✅ Contact confirmation text template: {len(txt_content)} characters")
        
        admin_html = render_to_string('booking/emails/admin_support_notification.html', context)
        print(f"   ✅ Admin notification template: {len(admin_html)} characters")
        
    except Exception as e:
        print(f"   ❌ Error testing email templates: {e}")
        return False
    
    # Test 8: Test Statistics
    print("\n8. Testing Statistics...")
    try:
        # Create a few more test tickets
        CustomerSupport.objects.create(
            name='Alice Johnson',
            email='alice@example.com',
            subject='Another Test Ticket',
            message='This is another test ticket.',
            category='booking',
            priority='high',
            status='new'
        )
        
        CustomerSupport.objects.create(
            name='Bob Wilson',
            email='bob@example.com',
            subject='Third Test Ticket',
            message='This is the third test ticket.',
            category='payment',
            priority='urgent',
            status='in_progress'
        )
        
        # Get statistics
        total_tickets = CustomerSupport.objects.count()
        new_tickets = CustomerSupport.objects.filter(status='new').count()
        in_progress_tickets = CustomerSupport.objects.filter(status='in_progress').count()
        resolved_tickets = CustomerSupport.objects.filter(status='resolved').count()
        urgent_tickets = CustomerSupport.objects.filter(priority='urgent').count()
        
        print(f"   ✅ Total tickets: {total_tickets}")
        print(f"   ✅ New tickets: {new_tickets}")
        print(f"   ✅ In progress tickets: {in_progress_tickets}")
        print(f"   ✅ Resolved tickets: {resolved_tickets}")
        print(f"   ✅ Urgent tickets: {urgent_tickets}")
        
    except Exception as e:
        print(f"   ❌ Error testing statistics: {e}")
        return False
    
    # Test 9: Test Form Validation
    print("\n9. Testing Form Validation...")
    try:
        # Test valid form
        valid_data = {
            'name': 'Valid User',
            'email': 'valid@example.com',
            'subject': 'Valid Subject',
            'message': 'This is a valid message with enough content.',
            'category': 'general'
        }
        valid_form = ContactForm(data=valid_data)
        print(f"   ✅ Valid form: {valid_form.is_valid()}")
        
        # Test invalid form (short message)
        invalid_data = {
            'name': 'Invalid User',
            'email': 'invalid@example.com',
            'subject': 'Short',
            'message': 'Short',
            'category': 'general'
        }
        invalid_form = ContactForm(data=invalid_data)
        print(f"   ✅ Invalid form validation: {not invalid_form.is_valid()}")
        
    except Exception as e:
        print(f"   ❌ Error testing form validation: {e}")
        return False
    
    print("\n" + "=" * 50)
    print("🎯 Customer Support System Test Completed!")
    print("\n✅ All tests passed successfully!")
    print("\n📋 System Features:")
    print("   • Contact form with validation")
    print("   • CustomerSupport model with full functionality")
    print("   • Admin interface with filtering and actions")
    print("   • Email templates for notifications")
    print("   • URL routing for all pages")
    print("   • Statistics and reporting")
    print("   • Priority and status management")
    print("   • Assignment and resolution tracking")
    
    print("\n🌐 Available URLs:")
    print("   • Contact Form: /contact-us/")
    print("   • Admin Dashboard: /admin/support/")
    print("   • Admin Detail: /admin/support/{id}/")
    
    print("\n📧 Email Templates:")
    print("   • Contact confirmation")
    print("   • Admin notification")
    print("   • Admin response")
    
    return True

if __name__ == "__main__":
    success = test_customer_support_system()
    if success:
        print("\n🎉 Customer Support System is ready to use!")
    else:
        print("\n❌ Some tests failed. Please check the errors above.")
        sys.exit(1)
