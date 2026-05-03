"""
URL configuration for attendance project.
"""
from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import TokenRefreshView

from users.views import (
    AdminUserCreateView,
    ChangePasswordView,
    LoginView,
    MeView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('pvs.urls')),
    path('api/auth/login/', LoginView.as_view(), name='auth-login'),
    path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('api/auth/password-reset/', PasswordResetRequestView.as_view(), name='password-reset'),
    path(
        'api/auth/password-reset/confirm/',
        PasswordResetConfirmView.as_view(),
        name='password-reset-confirm',
    ),
    path('api/users/me/', MeView.as_view(), name='users-me'),
    path('api/users/change-password/', ChangePasswordView.as_view(), name='users-change-password'),
    path('api/admin/users/', AdminUserCreateView.as_view(), name='admin-users-create'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
