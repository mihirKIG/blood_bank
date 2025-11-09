from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (DonorViewSet, BloodBankViewSet, BloodInventoryViewSet, DonationRequestViewSet,
                    RegisterView, CustomAuthToken, LogoutView, donor_dashboard, admin_dashboard,
                    register_page, dashboard, logout_view)

router = DefaultRouter()
router.register(r'donors', DonorViewSet, basename='donor')
router.register(r'bloodbanks', BloodBankViewSet, basename='bloodbank')
router.register(r'inventory', BloodInventoryViewSet, basename='inventory')
router.register(r'requests', DonationRequestViewSet, basename='request')

urlpatterns = [
    path('api/auth/register/', RegisterView.as_view(), name='api-register'),
    path('api/auth/login/', CustomAuthToken.as_view(), name='api-login'),
    path('api/auth/logout/', LogoutView.as_view(), name='api-logout'),
    path('api/', include(router.urls)),
    # template dashboards and registration
    path('dashboard/', dashboard, name='donor-dashboard'),
    path('admin-dashboard/', admin_dashboard, name='admin-dashboard'),
    path('register/', register_page, name='register'),
    path('logout/', logout_view, name='logout'),
]
