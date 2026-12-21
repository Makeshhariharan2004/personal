
from django.conf import settings
from authlib.integrations.django_client import OAuth


oauth = OAuth()

oauth.register(
    name="auth0",

    client_id=settings.AUTH0_CLIENT_ID,

    client_secret=settings.AUTH0_CLIENT_SECRET,

    server_metadata_url=(
        f"https://{settings.AUTH0_DOMAIN}/"
        ".well-known/openid-configuration"
    ),

    client_kwargs={
        "scope": "openid profile email",
        "code_challenge_method": "S256",
    },
)
