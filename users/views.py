from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .emails import send_password_reset_email
from .models import User
from .permissions import IsAdmin
from .serializers import (
    AdminUserCreateSerializer,
    ChangePasswordSerializer,
    EmailTokenObtainPairSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    UserSerializer,
)


class LoginView(TokenObtainPairView):
    permission_classes = (AllowAny,)
    serializer_class = EmailTokenObtainPairSerializer


class MeView(generics.RetrieveAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class AdminUserCreateView(generics.CreateAPIView):
    permission_classes = (IsAuthenticated, IsAdmin)
    serializer_class = AdminUserCreateSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                'message': 'Utilisateur créé et e-mail de bienvenue envoyé.',
                'user': UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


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
