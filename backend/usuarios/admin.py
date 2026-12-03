from django.contrib import admin

from .models import IdentidadFirebase


@admin.register(IdentidadFirebase)
class IdentidadFirebaseAdmin(admin.ModelAdmin):
    list_display = ("id", "usuario", "firebase_uid")
    search_fields = ("firebase_uid", "usuario__username", "usuario__email")
    readonly_fields = ("id", "usuario", "firebase_uid")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
