from rest_framework.authentication import SessionAuthentication


class AgroSessionAuthentication(SessionAuthentication):
    """
    Returns 'Session' as the WWW-Authenticate header so unauthenticated
    requests receive HTTP 401 Unauthorized instead of 403 Forbidden.
    """

    def authenticate_header(self, request):
        return 'Session'
