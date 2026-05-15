"""
URL configuration for attendance project.
"""
from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import TokenRefreshView

from rest_framework.routers import DefaultRouter
from pvs.views import CandidateViewSet, DashboardViewSet, PVViewSet
from users.views import (
    AgentViewSet,
    ChangePasswordView,
    LoginView,
    MeView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    PresidentViewSet,
)

router = DefaultRouter()
router.register(r'admin/presidents', PresidentViewSet, basename='admin-presidents')
router.register(r'president/agents', AgentViewSet, basename='president-agents')
router.register(r'candidates', CandidateViewSet, basename='candidates')
router.register(r'dashboard', DashboardViewSet, basename='dashboard')
router.register(r'pvs', PVViewSet, basename='pvs')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('pvs.urls')),
    path('api/', include(router.urls)),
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
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
