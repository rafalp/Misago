import pytest
from django.core.exceptions import PermissionDenied

from ..enums import CanSeeUserStatuses, PermissionValue
from ..profiles import can_see_user_status, check_see_user_profile_permission


def test_check_see_user_profile_permission_passes_if_user_has_permission(
    user_permissions_factory, user, other_user
):
    permissions = user_permissions_factory(user)
    check_see_user_profile_permission(permissions, other_user)


def test_check_see_user_profile_permission_fails_if_user_has_no_permission(
    user_permissions_factory, user, other_user, registered_group
):
    registered_group.can_see_user_profiles = PermissionValue.NO
    registered_group.save()

    permissions = user_permissions_factory(user)

    with pytest.raises(PermissionDenied):
        check_see_user_profile_permission(permissions, other_user)


def test_check_see_user_profile_permission_passes_user_without_permission_for_their_own_profile(
    user_permissions_factory, user, registered_group
):
    registered_group.can_see_user_profiles = PermissionValue.NO
    registered_group.save()

    permissions = user_permissions_factory(user)

    check_see_user_profile_permission(permissions, user)


def test_check_see_user_profile_permission_passes_if_anonymous_user_has_permission(
    user_permissions_factory, anonymous_user, user
):
    permissions = user_permissions_factory(anonymous_user)
    check_see_user_profile_permission(permissions, user)


def test_check_see_user_profile_permission_fails_if_anonymous_user_has_no_permission(
    user_permissions_factory, anonymous_user, user, guests_group
):
    guests_group.can_see_user_profiles = PermissionValue.NO
    guests_group.save()

    permissions = user_permissions_factory(anonymous_user)

    with pytest.raises(PermissionDenied):
        check_see_user_profile_permission(permissions, user)


@pytest.mark.parametrize(
    "permission_value",
    [
        CanSeeUserStatuses.ALWAYS,
        CanSeeUserStatuses.NOT_HIDDEN,
        CanSeeUserStatuses.NO,
    ],
)
@pytest.mark.parametrize("is_hiding_presence", (True, False))
def test_can_see_user_status_returns_true_if_user_views_their_own_status(
    user_permissions_factory,
    user,
    registered_group,
    permission_value,
    is_hiding_presence,
):
    registered_group.can_see_user_statuses = permission_value
    registered_group.save()

    user.is_hiding_presence = is_hiding_presence
    user.save()

    permissions = user_permissions_factory(user)
    assert can_see_user_status(permissions, user)


def test_can_see_user_status_returns_true_if_user_views_other_user_status(
    user_permissions_factory, user, other_user
):
    permissions = user_permissions_factory(user)
    assert can_see_user_status(permissions, other_user)


def test_can_see_user_status_returns_true_if_user_views_other_user_hidden_status_with_permission(
    user_permissions_factory, user, other_user, registered_group
):
    registered_group.can_see_user_statuses = CanSeeUserStatuses.ALWAYS
    registered_group.save()

    other_user.is_hiding_presence = True
    other_user.save()

    permissions = user_permissions_factory(user)
    assert can_see_user_status(permissions, other_user)


def test_can_see_user_status_returns_false_if_user_views_other_user_hidden_status(
    user_permissions_factory, user, other_user
):
    other_user.is_hiding_presence = True
    other_user.save()

    permissions = user_permissions_factory(user)
    assert not can_see_user_status(permissions, other_user)


def test_can_see_user_status_returns_true_if_anonymous_user_views_other_user_status(
    user_permissions_factory, anonymous_user, other_user
):
    permissions = user_permissions_factory(anonymous_user)
    assert can_see_user_status(permissions, other_user)


def test_can_see_user_status_returns_true_if_anonymous_user_views_other_user_hidden_status_with_permission(
    user_permissions_factory, anonymous_user, other_user, guests_group
):
    guests_group.can_see_user_statuses = CanSeeUserStatuses.ALWAYS
    guests_group.save()

    other_user.is_hiding_presence = True
    other_user.save()

    permissions = user_permissions_factory(anonymous_user)
    assert can_see_user_status(permissions, other_user)


def test_can_see_user_status_returns_false_if_anonymous_user_views_other_user_hidden_status(
    user_permissions_factory, anonymous_user, other_user
):
    other_user.is_hiding_presence = True
    other_user.save()

    permissions = user_permissions_factory(anonymous_user)
    assert not can_see_user_status(permissions, other_user)
