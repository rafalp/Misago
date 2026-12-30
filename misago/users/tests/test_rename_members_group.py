import importlib

from django.apps import apps

from misago.users.models import Group

from ..enums import DefaultGroupId

migration = importlib.import_module("misago.users.migrations.0038_rename_members_group")


def test_rename_members_migration(db):
    Group.objects.filter(id=DefaultGroupId.REGISTERED).update(
        name="Members", slug="members"
    )
    migration.rename_member_groups(apps, None)
    group = Group.objects.get(id=DefaultGroupId.REGISTERED)
    assert group.name == "Registered"
    assert group.slug == "registered"


def test_rename_members_keep_custom_name(db):
    Group.objects.filter(id=DefaultGroupId.REGISTERED, slug="registered").update(
        name="Citizens", slug="members"
    )
    migration.rename_member_groups(apps, None)
    group = Group.objects.get(id=DefaultGroupId.REGISTERED)
    assert group.name == "Citizens"
    assert group.slug == "registered"


def test_rename_members_skips_slug(db):
    Group.objects.filter(id=DefaultGroupId.REGISTERED).update(
        name="Members", slug="members"
    )
    Group.objects.filter(id=DefaultGroupId.GUESTS).update(slug="registered")
    migration.rename_member_groups(apps, None)
    group = Group.objects.get(id=DefaultGroupId.REGISTERED)
    assert group.name == "Registered"
    assert group.slug == "members"
