from django import forms
from django.contrib import admin

from .models import User


class UserAdminForm(forms.ModelForm):
    new_password = forms.CharField(label='Nouveau mot de passe', widget=forms.PasswordInput, required=False)

    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name', 'is_admin', 'is_active', 'is_staff')

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data.get('new_password'):
            user.set_password(self.cleaned_data['new_password'])
        if commit:
            user.save()
        return user


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    form = UserAdminForm
    ordering = ('email',)
    list_display = ('email', 'first_name', 'last_name', 'is_admin', 'is_staff', 'is_active', 'created_at')
    list_filter = ('is_admin', 'is_staff', 'is_active')
    search_fields = ('email', 'first_name', 'last_name')
    readonly_fields = ('created_at', 'last_login', 'date_joined')

    fieldsets = (
        (None, {'fields': ('email', 'new_password')}),
        ('Informations', {'fields': ('first_name', 'last_name', 'is_admin', 'is_active', 'is_staff')}),
        ('Sessions', {'fields': ('last_login',)}),
        ('Métadonnées', {'fields': ('created_at', 'date_joined')}),
    )
