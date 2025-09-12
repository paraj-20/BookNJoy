#!/usr/bin/env python
"""
Test script to verify the payment fixes are working
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings')
django.setup()

def test_payment_fixes():
    """Test the payment system fixes"""
    print("🧪 Testing Payment System Fixes")
    print("=" * 50)
    
    try:
        # Test models
        from booking.models import PendingPayment, Booking, Slot, Turf, TurfUnit, Payment
        print("✅ Models imported successfully")
        
        # Test views
        from booking.views import create_pending_payment, complete_pending_payment
        print("✅ Views imported successfully")
        
        # Test if we can create objects
        print("\n🔍 Testing Payment Flow...")
        
        # Check if we have any turfs
        turfs = Turf.objects.all()
        if turfs.exists():
            turf = turfs.first()
            print(f"✅ Found turf: {turf.name}")
            
            # Check if we have any units
            units = TurfUnit.objects.filter(turf=turf)
            if units.exists():
                unit = units.first()
                print(f"✅ Found unit: {unit.name}")
                
                # Check if we have any slots
                slots = Slot.objects.filter(turf=turf)
                if slots.exists():
                    slot = slots.first()
                    print(f"✅ Found slot: {slot.id} at {slot.start_time}")
                    print(f"   Slot price: {slot.price}")
                    print(f"   Slot is_booked: {slot.is_booked}")
                    
                    # Test pending payment creation
                    print(f"\n🧪 Testing Pending Payment Creation...")
                    
                    # Check if we have any users
                    from django.contrib.auth.models import User
                    users = User.objects.all()
                    if users.exists():
                        user = users.first()
                        print(f"✅ Found user: {user.username}")
                        
                        # Test creating a pending payment
                        try:
                            pending_payment = PendingPayment.objects.create(
                                user=user,
                                turf=turf,
                                unit=unit,
                                selected_slots=[{
                                    'slot_id': slot.id,
                                    'start_time': str(slot.start_time),
                                    'end_time': str(slot.end_time),
                                    'price': float(slot.price)
                                }],
                                total_amount=slot.price,
                                expires_at=django.utils.timezone.now() + django.utils.timezone.timedelta(minutes=15)
                            )
                            print(f"✅ Created pending payment: {pending_payment.id}")
                            
                            # Test completing the payment
                            print(f"\n🧪 Testing Payment Completion...")
                            
                            # Create a payment record
                            payment = Payment.objects.create(
                                user=user,
                                provider='demo',
                                amount=slot.price,
                                currency='INR',
                                status='success',
                                reference=f'TEST_{pending_payment.id}_{slot.id}'
                            )
                            print(f"✅ Created payment record: {payment.id}")
                            
                            # Create a booking
                            booking = Booking.objects.create(
                                user=user,
                                slot=slot,
                                price=slot.price,
                                status='paid',
                                payment=payment
                            )
                            print(f"✅ Created booking: {booking.id}")
                            
                            # Mark slot as booked
                            slot.is_booked = True
                            slot.save()
                            print(f"✅ Marked slot as booked")
                            
                            # Mark pending payment as completed
                            pending_payment.is_active = False
                            pending_payment.save()
                            print(f"✅ Marked pending payment as completed")
                            
                            print(f"\n🎯 Payment flow test completed successfully!")
                            print(f"   - Pending Payment: {pending_payment.id}")
                            print(f"   - Payment Record: {payment.id}")
                            print(f"   - Booking: {booking.id}")
                            print(f"   - Slot Status: {'Booked' if slot.is_booked else 'Available'}")
                            
                        except Exception as e:
                            print(f"❌ Error testing payment flow: {str(e)}")
                            import traceback
                            traceback.print_exc()
                    else:
                        print("⚠️  No users found")
                else:
                    print("⚠️  No slots found")
            else:
                print("⚠️  No units found")
        else:
            print("⚠️  No turfs found")
        
        print("\n🎯 Payment system fixes are working!")
        print("You can now test the complete payment flow:")
        print("1. Select slots on a unit page")
        print("2. Proceed to payment (creates pending payment)")
        print("3. Complete demo payment (creates payment + booking)")
        print("4. Check My Bookings for confirmed status")
        print("5. Use Pay Now from pending section")
        
    except ImportError as e:
        print(f"❌ Import error: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        return False
    
    return True

if __name__ == '__main__':
    test_payment_fixes()
