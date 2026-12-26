from __future__ import annotations

from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import AfterValidator, BaseModel, SecretStr, StringConstraints

from app.config import Settings, load_settings
from app.limits import AttemptLimiter
from app.passwords import (
    MAX_BYTES,
    MIN_LENGTH,
    HashInfo,
    PasswordService,
    fits_bcrypt,
)
from app.service import (
    AuthService,
    InvalidCredentials,
    LoginResult,
    TooManyAttempts,
    UsernameTaken,
)
from app.store import UserStore

STATIC_FILES = Path(__file__).with_name("static")
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; "
        "img-src 'self'; connect-src 'self'; form-action 'self'; base-uri 'none'; "
        "frame-ancestors 'none'"
    ),
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "Cross-Origin-Opener-Policy": "same-origin",
}


def _within_bcrypt_limit(password: SecretStr) -> SecretStr:
    value = password.get_secret_value()
    if any("\ud800" <= character <= "\udfff" for character in value):
        raise ValueError("password contains an invalid character")
    if not fits_bcrypt(value):
        raise ValueError(f"password must be at most {MAX_BYTES} bytes")
    return password


def _long_enough(password: SecretStr) -> SecretStr:
    if len(password.get_secret_value()) < MIN_LENGTH:
        raise ValueError(f"password must be at least {MIN_LENGTH} characters")
    return password


Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, pattern=r"^[A-Za-z0-9_.\-]{3,32}$", max_length=64
    ),
]
Password = Annotated[SecretStr, AfterValidator(_within_bcrypt_limit)]
NewPassword = Annotated[Password, AfterValidator(_long_enough)]


class LoginRequest(BaseModel):
    username: Username
    password: Password


class RegisterRequest(BaseModel):
    username: Username
    password: NewPassword


class LabAccountRequest(RegisterRequest):
    record: Literal["sha256", "bcrypt-10"]


class Record(BaseModel):
    scheme: str
    cost: int | None


class LoginResponse(BaseModel):
    username: str
    before: Record
    after: Record
    upgraded: bool


class AccountResponse(BaseModel):
    username: str


class PolicyResponse(BaseModel):
    scheme: str
    cost: int
    min_password_length: int
    max_password_bytes: int
    account_attempts: int
    attempt_window_seconds: int
    lab_mode: bool


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    store = UserStore(settings.database_path)
    if store.highest_bcrypt_cost() > settings.bcrypt_cost:
        raise ValueError("BCRYPT_COST is lower than the cost of a stored password")
    service = AuthService(
        store,
        PasswordService(settings.bcrypt_cost),
        AttemptLimiter(settings.account_attempts, settings.attempt_window_seconds),
        AttemptLimiter(settings.client_attempts, settings.attempt_window_seconds),
    )
    app = FastAPI(title="bcrypt-auth-lab", docs_url=None, redoc_url=None)
    app.include_router(_auth_routes(service, settings))
    if settings.lab_mode:
        app.include_router(_lab_routes(service))
    _add_error_handlers(app)
    _add_security_headers(app)
    app.mount("/", StaticFiles(directory=STATIC_FILES, html=True))
    return app


def _add_security_headers(app: FastAPI) -> None:
    @app.middleware("http")
    async def security_headers(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response


def _auth_routes(service: AuthService, settings: Settings) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/policy")
    def policy() -> PolicyResponse:
        return PolicyResponse(
            scheme="bcrypt",
            cost=settings.bcrypt_cost,
            min_password_length=MIN_LENGTH,
            max_password_bytes=MAX_BYTES,
            account_attempts=settings.account_attempts,
            attempt_window_seconds=settings.attempt_window_seconds,
            lab_mode=settings.lab_mode,
        )

    @router.post("/register", status_code=201)
    def register(body: RegisterRequest, request: Request) -> AccountResponse:
        service.register(body.username, body.password.get_secret_value(), _client(request))
        return AccountResponse(username=body.username)

    @router.post("/login")
    def login(body: LoginRequest, request: Request) -> LoginResponse:
        result = service.login(body.username, body.password.get_secret_value(), _client(request))
        return _login_response(result)

    return router


def _lab_routes(service: AuthService) -> APIRouter:
    router = APIRouter(prefix="/api/lab")

    @router.post("/accounts", status_code=201)
    def create_outdated_account(body: LabAccountRequest, request: Request) -> AccountResponse:
        service.create_outdated(
            body.username, body.password.get_secret_value(), body.record, _client(request)
        )
        return AccountResponse(username=body.username)

    return router


def _add_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(InvalidCredentials)
    def invalid_credentials(_: Request, __: InvalidCredentials) -> JSONResponse:
        return JSONResponse({"detail": "Username or password is incorrect."}, 401)

    @app.exception_handler(UsernameTaken)
    def username_taken(_: Request, __: UsernameTaken) -> JSONResponse:
        return JSONResponse({"detail": "That username is taken."}, 409)

    @app.exception_handler(TooManyAttempts)
    def too_many_attempts(_: Request, error: TooManyAttempts) -> JSONResponse:
        return JSONResponse(
            {"detail": "Too many attempts. Try again later.", "retry_after": error.retry_after},
            429,
            headers={"Retry-After": str(error.retry_after)},
        )

    @app.exception_handler(RequestValidationError)
    def invalid_request(_: Request, error: RequestValidationError) -> JSONResponse:
        problems = [
            {"field": str(item["loc"][-1]), "message": item["msg"].removeprefix("Value error, ")}
            for item in error.errors()
        ]
        return JSONResponse({"detail": "Check the form.", "problems": problems}, 422)


def _client(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _login_response(result: LoginResult) -> LoginResponse:
    return LoginResponse(
        username=result.username,
        before=_record(result.before),
        after=_record(result.after),
        upgraded=result.upgraded,
    )


def _record(info: HashInfo) -> Record:
    return Record(scheme=info.scheme, cost=info.cost)
