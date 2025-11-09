from django.shortcuts import render, redirect
from django.contrib.auth import authenticate
from rest_framework import viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from django.contrib.auth import get_user_model
from .models import DonorProfile, BloodBank, BloodInventory, DonationRequest
from .serializers import (UserSerializer, DonorProfileSerializer,
                          BloodBankSerializer, BloodInventorySerializer,
                          DonationRequestSerializer)
from .permissions import IsAdmin
from django.db.models import Count, Sum
from django.urls import reverse
from django.http import HttpResponseRedirect
from django.contrib.auth import logout as auth_logout

User = get_user_model()

class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        # Expect user data and donor profile data (if registering as donor)
        user_data = request.data.get('user') or {}
        profile_data = request.data.get('profile') or {}
        user_data['role'] = user_data.get('role', 'DONOR')
        serializer = UserSerializer(data=user_data)
        if serializer.is_valid():
            user = serializer.save()
            # if donor, create profile
            if user.role == 'DONOR':
                profile_data['user'] = user.id
                profile_data['user_id'] = user.id
                dp_serializer = DonorProfileSerializer(data=profile_data)
                if dp_serializer.is_valid():
                    dp_serializer.save()
                else:
                    user.delete()
                    return Response({'errors': dp_serializer.errors}, status=400)
            token, _ = Token.objects.get_or_create(user=user)
            return Response({'token': token.key, 'user': UserSerializer(user).data})
        return Response({'errors': serializer.errors}, status=400)

class CustomAuthToken(ObtainAuthToken):
    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data,
                                           context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        token, created = Token.objects.get_or_create(user=user)
        return Response({'token': token.key, 'user': UserSerializer(user).data})

class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        request.auth.delete()
        return Response({'status':'logged out'})

class DonorViewSet(viewsets.ModelViewSet):
    queryset = DonorProfile.objects.select_related('user').all()
    serializer_class = DonorProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        blood_group = self.request.query_params.get('blood_group')
        available = self.request.query_params.get('available')
        if blood_group:
            qs = qs.filter(blood_group=blood_group)
        if available in ('true','True','1'):
            qs = qs.filter(available=True)
        return qs

class BloodBankViewSet(viewsets.ModelViewSet):
    queryset = BloodBank.objects.all()
    serializer_class = BloodBankSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

class BloodInventoryViewSet(viewsets.ModelViewSet):
    queryset = BloodInventory.objects.select_related('bank').all()
    serializer_class = BloodInventorySerializer
    permission_classes = [permissions.IsAuthenticated]

class DonationRequestViewSet(viewsets.ModelViewSet):
    queryset = DonationRequest.objects.select_related('donor','requested_by').all()
    serializer_class = DonationRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        user = self.request.user
        # attach requester
        serializer.save(requested_by=user)

    @action(detail=True, methods=['post'], permission_classes=[IsAdmin])
    def approve(self, request, pk=None):
        req = self.get_object()
        if req.status != DonationRequest.STATUS_PENDING:
            return Response({'detail': 'Already reviewed.'}, status=400)
        req.status = DonationRequest.STATUS_APPROVED
        req.reviewed_by = request.user
        req.save()
        # reduce inventory (naive: update first matching inventory)
        inv = BloodInventory.objects.filter(blood_group=req.blood_group).first()
        if inv:
            inv.units = max(0, inv.units - req.units)
            inv.save()
        return Response({'status':'approved', 'request_id': req.id})

    @action(detail=True, methods=['post'], permission_classes=[IsAdmin])
    def reject(self, request, pk=None):
        req = self.get_object()
        if req.status != DonationRequest.STATUS_PENDING:
            return Response({'detail': 'Already reviewed.'}, status=400)
        req.status = DonationRequest.STATUS_REJECTED
        req.reviewed_by = request.user
        req.save()
        return Response({'status':'rejected', 'request_id': req.id})

# Template views
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login as auth_login, authenticate
from django.shortcuts import get_object_or_404
from django.contrib import messages

@login_required
def donor_dashboard(request):
    user = request.user
    try:
        profile = user.donor_profile
    except DonorProfile.DoesNotExist:
        profile = None
    donations = profile.requests.all() if profile else []
    # available blood groups summary
    inventory = BloodInventory.objects.values('blood_group').annotate(total=Sum('units'))
    return render(request, 'donor_dashboard.html', {'profile': profile, 'donations': donations, 'inventory': inventory})

@login_required
def admin_dashboard(request):
    # only allow admin users
    if not request.user.is_staff and request.user.role != 'ADMIN':
        return redirect('login')
    total_donors = DonorProfile.objects.count()
    inventory = BloodInventory.objects.values('blood_group').annotate(total=Sum('units'))
    pending_requests = DonationRequest.objects.filter(status=DonationRequest.STATUS_PENDING).count()
    return render(request, 'admin_dashboard.html', {'total_donors': total_donors, 'inventory': inventory, 'pending_requests': pending_requests})


def dashboard(request):
    """Route users to the correct dashboard based on role.

    - If not authenticated -> redirect to login.
    - If admin/staff -> show admin dashboard.
    - If donor -> show donor dashboard.
    - Otherwise -> redirect to login.
    """
    if not request.user.is_authenticated:
        return HttpResponseRedirect(reverse('login'))

    # Admin priority
    user = request.user
    if getattr(user, 'role', '') == 'ADMIN' or user.is_staff:
        return admin_dashboard(request)

    # Donor default
    if getattr(user, 'role', '') == 'DONOR':
        return donor_dashboard(request)

    # fallback
    return HttpResponseRedirect(reverse('login'))


def logout_view(request):
    """Log out the current user (supports GET for convenience) and redirect to home."""
    auth_logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('/')

def register_page(request):
    """Template-based registration: creates a User and DonorProfile (if role=DONOR) and logs the user in."""
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')
        phone = request.POST.get('phone')
        city = request.POST.get('city')
        blood_group = request.POST.get('blood_group')
        role = request.POST.get('role', 'DONOR')

        # basic validation
        if not username or not password1 or not password2:
            messages.error(request, 'Username and password are required.')
            return render(request, 'register.html')
        if password1 != password2:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'register.html')
        if role == 'DONOR' and not blood_group:
            messages.error(request, 'Please select a blood group.')
            return render(request, 'register.html')

        # check uniqueness
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken.')
            return render(request, 'register.html')

        user = User(username=username, email=email, first_name=first_name, last_name=last_name, role=role)
        user.set_password(password1)
        user.save()

        if role == 'DONOR':
            DonorProfile.objects.create(user=user, phone=phone or '', city=city or '', blood_group=blood_group, available=True)

        # authenticate and login
        user = authenticate(request, username=username, password=password1)
        if user:
            auth_login(request, user)
            return redirect('donor-dashboard')
        else:
            messages.success(request, 'Account created. Please log in.')
            return redirect('login')

    return render(request, 'register.html')
