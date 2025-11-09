from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import DonorProfile, BloodBank, BloodInventory, DonationRequest

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'password', 'first_name', 'last_name', 'role')
        read_only_fields = ('id',)

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

class DonorProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    user_id = serializers.PrimaryKeyRelatedField(write_only=True, queryset=User.objects.all(), source='user')

    class Meta:
        model = DonorProfile
        fields = ('id', 'user', 'user_id', 'phone', 'city', 'blood_group', 'last_donation', 'available')
        read_only_fields = ('id', 'user')

class BloodBankSerializer(serializers.ModelSerializer):
    class Meta:
        model = BloodBank
        fields = ('id', 'name', 'city', 'address')

class BloodInventorySerializer(serializers.ModelSerializer):
    bank = BloodBankSerializer(read_only=True)
    bank_id = serializers.PrimaryKeyRelatedField(write_only=True, queryset=BloodBank.objects.all(), source='bank')

    class Meta:
        model = BloodInventory
        fields = ('id', 'bank', 'bank_id', 'blood_group', 'units')

class DonationRequestSerializer(serializers.ModelSerializer):
    donor = DonorProfileSerializer(read_only=True)
    donor_id = serializers.PrimaryKeyRelatedField(write_only=True, allow_null=True, required=False, queryset=DonorProfile.objects.all(), source='donor')
    requested_by = UserSerializer(read_only=True)

    class Meta:
        model = DonationRequest
        fields = ('id', 'donor', 'donor_id', 'requested_by', 'blood_group', 'units', 'status', 'created_at', 'reviewed_by', 'note')
        read_only_fields = ('id', 'status', 'created_at', 'requested_by', 'reviewed_by')

    def validate_blood_group(self, value):
        # Blood group validation enforced by model choices
        return value

    def create(self, validated_data):
        return super().create(validated_data)
