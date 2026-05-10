from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            'id', 'first_name', 'last_name', 'email', 'role', 
            'telephone', 'bureau_vote', 'created_by', 'is_admin', 'is_active'
        )
        read_only_fields = ('id', 'is_admin', 'role', 'created_by')


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    default_error_messages = {
        'no_active_account': 'Identifiants incorrects.',
    }

    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user).data
        return data


class AdminUserCreateSerializer(serializers.ModelSerializer):
    """Pour la création de Présidents de Centre par l'Administrateur."""
    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name')

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('Un utilisateur avec cet e-mail existe déjà.')
        return value

    def create(self, validated_data):
        from .emails import send_account_created_email
        from .utils import generate_temp_password

        email = validated_data['email']
        role = 'PRESIDENT'
        
        draft = User(
            email=email,
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
        )
        plain = generate_temp_password(8, draft)
        user = User.objects.create_user(
            email=email,
            password=plain,
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            role=role,
            is_active=True,
            created_by=self.context['request'].user if 'request' in self.context else None
        )
        try:
            send_account_created_email(user, plain)
        except Exception:
            user.delete()
            raise serializers.ValidationError(
                {
                    'detail': (
                        'Création annulée : l’e-mail de bienvenue n’a pas pu être envoyé. '
                        'Vérifiez la configuration SMTP ou réessayez plus tard.'
                    )
                }
            ) from None
        return user


class AgentUserCreateSerializer(serializers.ModelSerializer):
    """Pour la création d'Agents Électoraux par les Présidents de Centre."""
    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name', 'telephone', 'bureau_vote')
        extra_kwargs = {
            'telephone': {'required': True},
            'bureau_vote': {'required': True},
        }

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('Un utilisateur avec cet e-mail existe déjà.')
        return value

    def create(self, validated_data):
        from .emails import send_account_created_email
        from .utils import generate_temp_password

        email = validated_data['email']
        role = 'AGENT'
        
        draft = User(
            email=email,
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
        )
        plain = generate_temp_password(8, draft)
        user = User.objects.create_user(
            email=email,
            password=plain,
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            telephone=validated_data.get('telephone'),
            bureau_vote=validated_data.get('bureau_vote'),
            role=role,
            is_active=True,
            created_by=self.context['request'].user if 'request' in self.context else None
        )
        try:
            send_account_created_email(user, plain)
        except Exception:
            user.delete()
            raise serializers.ValidationError(
                {
                    'detail': (
                        'Création annulée : l’e-mail de bienvenue n’a pas pu être envoyé. '
                        'Vérifiez la configuration SMTP ou réessayez plus tard.'
                    )
                }
            ) from None
        return user


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate(self, attrs):
        try:
            uid_decoded = force_str(urlsafe_base64_decode(attrs['uid']))
            user = User.objects.get(pk=uid_decoded)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            raise serializers.ValidationError('Lien invalide ou expiré.') from None

        if not default_token_generator.check_token(user, attrs['token']):
            raise serializers.ValidationError('Lien invalide ou expiré.')

        validate_password(attrs['new_password'], user)
        attrs['user'] = user
        return attrs

    def save(self):
        user = self.validated_data['user']
        user.set_password(self.validated_data['new_password'])
        user.save(update_fields=['password'])
        return user


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        validate_password(value, self.context['request'].user)
        return value

    def validate(self, attrs):
        user = self.context['request'].user
        if not user.check_password(attrs['old_password']):
            raise serializers.ValidationError(
                {'old_password': 'Mot de passe actuel incorrect.'}
            )
        return attrs

    def save(self):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save(update_fields=['password'])
        return user
