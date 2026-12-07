from rest_framework import serializers
from users.models import Payment, User


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = '__all__'


class UserSerializer(serializers.ModelSerializer):
    payments = PaymentSerializer(many=True, read_only=True)

    class Meta:
        model = User
        fields = ('id', 'email', 'password', 'phone', 'city', 'avatar', 'payments')
        extra_kwargs = {
            'password': {'write_only': True, 'required': False}
        }


class UserRegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'password', 'phone', 'city', 'avatar')
        extra_kwargs = {
            'password': {'write_only': True, 'required': True}
        }
