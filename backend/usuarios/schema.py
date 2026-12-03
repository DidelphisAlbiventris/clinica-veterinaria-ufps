from drf_spectacular.extensions import OpenApiAuthenticationExtension


class FirebaseAuthenticationExtension(OpenApiAuthenticationExtension):
    target_class = "usuarios.authentication.FirebaseAuthentication"
    name = "firebaseBearer"

    def get_security_definition(self, auto_schema):
        return {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
