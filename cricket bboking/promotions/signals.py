# Promotions app is currently disabled - will be enabled later

# from django.db.models.signals import post_save
# from django.dispatch import receiver
# from django.contrib.auth.models import User
# from .models import UserWallet, ReferralCode

# @receiver(post_save, sender=User)
# def create_user_wallet(sender, instance, created, **kwargs):
#     """Create a wallet for new users"""
#     if created:
#         UserWallet.objects.create(user=instance)

# @receiver(post_save, sender=User)
# def create_referral_code(sender, instance, created, **kwargs):
#     """Create a referral code for new users"""
#     if created:
#         ReferralCode.objects.create(user=instance)
