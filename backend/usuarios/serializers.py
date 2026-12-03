from rest_framework import serializers


class UsuarioActualSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    nombre = serializers.SerializerMethodField()
    correo = serializers.EmailField(source="email", read_only=True)

    def get_nombre(self, usuario) -> str:
        return usuario.get_full_name().strip() or "Usuario"
