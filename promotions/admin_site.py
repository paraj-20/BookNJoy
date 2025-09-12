# Promotions app is currently disabled - will be enabled later

# from django.contrib.admin import AdminSite
# from django.contrib.admin.sites import site as default_site
# from django.utils.translation import gettext_lazy as _

# class PromotionsAdminSite(AdminSite):
#     site_header = "🎯 Promotions & Referrals Admin"
#     site_title = "Promotions Admin"
#     index_title = "Welcome to Promotions & Referrals Management"
    
#     # Use our custom templates
#     index_template = 'admin/index.html'
#     login_template = 'admin/login.html'
    
#     def get_app_list(self, request):
#         """
#         Return a sorted list of all the installed apps that have been
#         registered in this site.
#         """
#         app_list = super().get_app_list(request)
        
#         # Customize the promotions app display
#         for app in app_list:
#             if app['app_label'] == 'promotions':
#                 app['name'] = '🎯 Promotions & Referrals'
#                 app['has_module_perms'] = True
                
#                 # Customize model names
#                 for model in app['models']:
#                     if model['object_name'] == 'PromoCode':
#                         model['name'] = '🏷️ Promo Codes'
#                     elif model['object_name'] == 'PromotionCategory':
#                         model['name'] = '📂 Categories'
#                     elif model['object_name'] == 'ReferralProgram':
#                         model['name'] = '👥 Referral Programs'
#                     elif model['object_name'] == 'UserWallet':
#                         model['name'] = '💰 User Wallets'
#                     elif model['object_name'] == 'SpecialOffer':
#                         model['name'] = '🎁 Special Offers'
        
#         return app_list

# # Create our custom admin site instance
# promotions_admin_site = PromotionsAdminSite(name='promotions_admin')

# # Register all models with our custom admin site
# from .models import (
#     PromotionCategory, PromoCode, PromoCodeUsage, ReferralProgram, 
#     ReferralCode, Referral, Reward, SpecialOffer, UserWallet, WalletTransaction
# )

# # Import the admin classes
# from .admin import (
#     PromotionCategoryAdmin, PromoCodeAdmin, PromoCodeUsageAdmin,
#     ReferralProgramAdmin, ReferralCodeAdmin, ReferralAdmin, RewardAdmin,
#     SpecialOfferAdmin, UserWalletAdmin, WalletTransactionAdmin
# )

# # Register models with our custom admin site
# promotions_admin_site.register(PromotionCategory, PromotionCategoryAdmin)
# promotions_admin_site.register(PromoCode, PromoCodeAdmin)
# promotions_admin_site.register(PromoCodeUsage, PromoCodeUsageAdmin)
# promotions_admin_site.register(ReferralProgram, ReferralProgramAdmin)
# promotions_admin_site.register(ReferralCode, ReferralCodeAdmin)
# promotions_admin_site.register(Referral, ReferralAdmin)
# promotions_admin_site.register(Reward, RewardAdmin)
# promotions_admin_site.register(SpecialOffer, SpecialOfferAdmin)
# promotions_admin_site.register(UserWallet, UserWalletAdmin)
# promotions_admin_site.register(WalletTransaction, WalletTransactionAdmin)
