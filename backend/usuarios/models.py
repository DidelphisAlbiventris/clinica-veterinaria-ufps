from django.conf import settings
from django.db import models


class IdentidadFirebase(models.Model):
    id = models.BigAutoField(primary_key=True)
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="identidad_firebase",
        null=False,
        blank=False,
    )
    firebase_uid = models.CharField(
        max_length=128,
        unique=True,
        null=False,
        blank=False,
    )

    class Meta:
        verbose_name = "identidad Firebase"
        verbose_name_plural = "identidades Firebase"
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(firebase_uid=""),
                name="identidad_firebase_uid_no_vacio",
            ),
        ]
