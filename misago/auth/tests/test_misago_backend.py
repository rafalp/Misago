from ..backends import MisagoBackend

backend = MisagoBackend()


def test_misago_backend_authenticate_with_username_returns_user(user, user_password):
    authenticated_user = backend.authenticate(
        None, username=user.username, password=user_password
    )

    assert authenticated_user == user


def test_misago_backend_authenticate_with_email_returns_user(user, user_password):
    authenticated_user = backend.authenticate(
        None, username=user.email, password=user_password
    )

    assert authenticated_user == user


def test_misago_backend_authenticate_with_invalid_username_returns_none(
    user, user_password
):
    authenticated_user = backend.authenticate(
        None, username="invalid", password=user_password
    )

    assert authenticated_user is None


def test_misago_backend_authenticate_with_invalid_email_returns_none(
    user, user_password
):
    authenticated_user = backend.authenticate(
        None, username="invalid@email.com", password=user_password
    )

    assert authenticated_user is None


def test_misago_backend_authenticate_with_username_and_invalid_password_returns_none(
    user,
):
    authenticated_user = backend.authenticate(
        None, username=user.username, password="invalid"
    )

    assert authenticated_user is None


def test_misago_backend_authenticate_with_email_and_invalid_password_returns_none(user):
    authenticated_user = backend.authenticate(
        None, username=user.email, password="invalid"
    )

    assert authenticated_user is None


def test_misago_backend_authenticate_with_username_without_password_returns_none(user):
    authenticated_user = backend.authenticate(None, username=user.username)

    assert authenticated_user is None


def test_misago_backend_authenticate_with_email_without_password_returns_none(user):
    authenticated_user = backend.authenticate(None, username=user.email)

    assert authenticated_user is None


def test_misago_backend_authenticate_without_credentials_returns_none(
    db, user_password
):
    authenticated_user = backend.authenticate(None, password=user_password)

    assert authenticated_user is None


def test_misago_backend_authenticate_inactive_user_returns_none(
    inactive_user, user_password
):
    authenticated_user = backend.authenticate(
        None, username=inactive_user.username, password=user_password
    )

    assert authenticated_user is None


def test_misago_backend_get_user_returns_user_by_id(user):
    assert backend.get_user(user.id) == user


def test_misago_backend_get_user_returns_none_for_invalid_id(user):
    assert backend.get_user(user.id + 1) is None


def test_misago_backend_get_user_returns_none_for_inactive_user_id(inactive_user):
    assert backend.get_user(inactive_user.id) is None
