"""Shared security extensions, created here so every blueprint can import them."""
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect

csrf = CSRFProtect()                              # CSRF token check on every POST
limiter = Limiter(key_func=get_remote_address)    # rate limiting per client IP
