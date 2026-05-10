from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .emails import send_account_created_email, send_password_reset_email
from .models import User
from .permissions import IsAdmin, IsPresident
from .serializers import (
    AdminUserCreateSerializer,
    AgentUserCreateSerializer,
    ChangePasswordSerializer,
    EmailTokenObtainPairSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    UserSerializer,
)
from .utils import generate_temp_password


class LoginView(TokenObtainPairView):
    permission_classes = (AllowAny,)
    serializer_class = EmailTokenObtainPairSerializer


class MeView(generics.RetrieveAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class PresidentViewSet(viewsets.ModelViewSet):
    """CRUD pour les Présidents de Centre (Admin uniquement)."""
    queryset = User.objects.filter(role='PRESIDENT')
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsAdmin]

    def get_serializer_class(self):
        if self.action == 'create':
            return AdminUserCreateSerializer
        return UserSerializer

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, pk=None):
        user = self.get_object()
        user.is_active = not user.is_active
        user.save()
        status_str = "activé" if user.is_active else "désactivé"
        return Response({"detail": f"Compte {status_str}."}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='reset-password')
    def reset_password(self, request, pk=None):
        user = self.get_object()
        plain = generate_temp_password(8, user)
        user.set_password(plain)
        user.save()
        send_account_created_email(user, plain)
        return Response({"detail": "Nouveau mot de passe généré et envoyé par e-mail."}, status=status.HTTP_200_OK)


class AgentViewSet(viewsets.ModelViewSet):
    """CRUD pour les Agents Électoraux (Président uniquement)."""
    queryset = User.objects.filter(role='AGENT')
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsPresident]

    def get_queryset(self):
        """Les présidents ne voient que les agents qu'ils ont créés."""
        return User.objects.filter(role='AGENT', created_by=self.request.user)

    def get_serializer_class(self):
        if self.action == 'create':
            return AgentUserCreateSerializer
        return UserSerializer

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, pk=None):
        user = self.get_object()
        user.is_active = not user.is_active
        user.save()
        status_str = "activé" if user.is_active else "désactivé"
        return Response({"detail": f"Compte {status_str}."}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='reset-password')
    def reset_password(self, request, pk=None):
        user = self.get_object()
        plain = generate_temp_password(8, user)
        user.set_password(plain)
        user.save()
        send_account_created_email(user, plain)
        return Response({"detail": "Nouveau mot de passe généré et envoyé par e-mail."}, status=status.HTTP_200_OK)


class PasswordResetRequestView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request):
        ser = PasswordResetRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        email = ser.validated_data['email']
        neutral = {
            'detail': (
                'Si cette adresse e-mail correspond à un compte actif, '
                'un message avec un lien de réinitialisation vous a été envoyé.'
            )
        }
        try:
            user = User.objects.get(email__iexact=email, is_active=True)
        except User.DoesNotExist:
            return Response(neutral, status=status.HTTP_200_OK)

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        base = (settings.FRONT_URL or '').rstrip('/')
        path = f'/reinitialiser-mot-de-passe?uid={uid}&token={token}'
        reset_link = f'{base}{path}' if base else path

        try:
            send_password_reset_email(user, reset_link)
        except Exception:
            return Response(
                {
                    'detail': (
                        'Impossible d’envoyer l’e-mail pour le moment. '
                        'Réessayez plus tard ou contactez le support.'
                    )
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response(neutral, status=status.HTTP_200_OK)


class PasswordResetConfirmView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request):
        ser = PasswordResetConfirmSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(
            {'detail': 'Mot de passe mis à jour. Vous pouvez vous connecter.'},
            status=status.HTTP_200_OK,
        )


class ChangePasswordView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        ser = ChangePasswordSerializer(data=request.data, context={'request': request})
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(
            {'detail': 'Mot de passe modifié.'},
            status=status.HTTP_200_OK,
        )
