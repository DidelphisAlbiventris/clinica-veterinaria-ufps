from django.db import migrations, models
import django.core.validators


class Migration(migrations.Migration):
    dependencies = [
        ("veterinaria", "0002_alter_cita_motivo"),
    ]

    operations = [
        migrations.AlterField(
            model_name="propietario",
            name="telefono",
            field=models.CharField(
                max_length=20,
                validators=[django.core.validators.RegexValidator(
                    regex=r"\A\+?[0-9]+\Z",
                    message="Ingrese un número telefónico válido. Solo se permiten dígitos y un signo + opcional al inicio",
                )],
            ),
        ),
    ]
