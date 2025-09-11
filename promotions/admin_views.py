# Promotions app is currently disabled - will be enabled later

# from django.shortcuts import render
# from django.contrib.admin.views.decorators import staff_member_required
# from django.db.models import Count, Sum, Avg
# from django.utils import timezone
# from datetime import timedelta
# from .models import (
#     PromoCode, PromoCodeUsage, ReferralProgram, ReferralCode, 
#     Referral, Reward, UserWallet, WalletTransaction
# )

# @staff_member_required
# def promotions_dashboard(request):
#     """Main promotions dashboard for admin users"""
#     # Get basic statistics
#     total_promo_codes = PromoCode.objects.count()
#     active_promo_codes = PromoCode.objects.filter(is_active=True).count()
#     total_referrals = Referral.objects.count()
#     total_wallets = UserWallet.objects.count()
    
#     # Get recent activity
#     recent_promo_usage = PromoCodeUsage.objects.select_related('promo_code', 'user').order_by('-used_at')[:5]
#     recent_referrals = Referral.objects.select_related('referrer', 'referee').order_by('-created_at')[:5]
#     recent_wallet_transactions = WalletTransaction.objects.select_related('wallet__user').order_by('-created_at')[:5]
    
#     context = {
#         'total_promo_codes': total_promo_codes,
#         'active_promo_codes': active_promo_codes,
#         'total_referrals': total_referrals,
#         'total_wallets': total_wallets,
#         'recent_promo_usage': recent_promo_usage,
#         'recent_referrals': recent_referrals,
#         'recent_wallet_transactions': recent_wallet_transactions,
#     }
    
#     return render(request, 'admin/promotions_dashboard.html', context)

# @staff_member_required
# def promo_codes_analytics(request):
#     """Analytics for promo codes"""
#     # Get promo code usage statistics
#     promo_codes = PromoCode.objects.annotate(
#         usage_count=Count('usage'),
#         total_discount=Sum('usage__discount_amount')
#     ).order_by('-usage_count')
    
#     # Get daily usage for the last 30 days
#     end_date = timezone.now()
#     start_date = end_date - timedelta(days=30)
#     daily_usage = PromoCodeUsage.objects.filter(
#         used_at__range=[start_date, end_date]
#     ).extra(
#         select={'day': 'date(used_at)'}
#     ).values('day').annotate(count=Count('id')).order_by('day')
    
#     context = {
#         'promo_codes': promo_codes,
#         'daily_usage': daily_usage,
#     }
    
#     return render(request, 'admin/promo_codes_analytics.html', context)

# @staff_member_required
# def referral_analytics(request):
#     """Analytics for referral program"""
#     # Get referral statistics
#     referrals = Referral.objects.select_related('referrer', 'referee', 'program').order_by('-created_at')
#     total_referrals = referrals.count()
#     completed_referrals = referrals.filter(status='completed').count()
#     total_rewards = Reward.objects.filter(status='credited').aggregate(total=Sum('reward_value'))['total'] or 0
    
#     # Get top referrers
#     top_referrers = Referral.objects.values('referrer__username').annotate(
#         count=Count('id')
#     ).order_by('-count')[:10]
    
#     context = {
#         'referrals': referrals[:20],  # Show last 20 referrals
#         'total_referrals': total_referrals,
#         'completed_referrals': completed_referrals,
#         'total_rewards': total_rewards,
#         'top_referrers': top_referrers,
#     }
    
#     return render(request, 'admin/referral_analytics.html', context)

# @staff_member_required
# def wallet_analytics(request):
#     """Analytics for user wallets"""
#     # Get wallet statistics
#     wallets = UserWallet.objects.select_related('user').order_by('-balance')
#     total_wallets = wallets.count()
#     total_balance = wallets.aggregate(total=Sum('balance'))['total'] or 0
#     total_earned = wallets.aggregate(total=Sum('total_earned'))['total'] or 0
#     total_spent = wallets.aggregate(total=Sum('total_spent'))['total'] or 0
    
#     # Get recent transactions
#     recent_transactions = WalletTransaction.objects.select_related(
#         'wallet__user'
#     ).order_by('-created_at')[:20]
    
#     context = {
#         'wallets': wallets[:10],  # Show top 10 wallets by balance
#         'total_wallets': total_wallets,
#         'total_balance': total_balance,
#         'total_earned': total_earned,
#         'total_spent': total_spent,
#         'recent_transactions': recent_transactions,
#     }
    
#     return render(request, 'admin/wallet_analytics.html', context)
