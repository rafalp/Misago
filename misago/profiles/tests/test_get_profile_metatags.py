from ...users.avatars import set_default_avatar
from ..metatags import get_profile_metatags


def test_get_profile_metatags_returns_metadatags_dict(rf, dynamic_settings, user):
    request = rf.get("/")
    request.settings = dynamic_settings

    metatags = get_profile_metatags(request, user, "Title")
    assert isinstance(metatags, dict)


def test_get_profile_metatags_sets_robots_metatag(rf, dynamic_settings, user):
    request = rf.get("/")
    request.settings = dynamic_settings

    metatags = get_profile_metatags(request, user, "Title")
    assert metatags["robots"].name == "robots"
    assert metatags["robots"].content == "noindex,follow"


def test_get_profile_metatags_doesnt_set_image_if_user_has_no_avatar(
    rf, dynamic_settings, user
):
    request = rf.get("/")
    request.settings = dynamic_settings

    user.avatars = []
    user.save()

    metatags = get_profile_metatags(request, user, "Title")

    assert "image" not in metatags
    assert "image:alt" not in metatags
    assert "image:width" not in metatags
    assert "image:height" not in metatags


def test_get_profile_metatags_sets_image_from_user_avatar(rf, dynamic_settings, user):
    request = rf.get("/")
    request.settings = dynamic_settings

    metatags = get_profile_metatags(request, user, "Title")

    assert metatags["image"].property == "og:image"
    assert metatags["image"].content == "http://dummyimage.com/400/400"
    assert metatags["image:alt"].property == "og:image:alt"
    assert metatags["image:alt"].content == "User's avatar"
    assert metatags["image:width"].property == "og:image:width"
    assert metatags["image:width"].content == 400
    assert metatags["image:height"].property == "og:image:height"
    assert metatags["image:height"].content == 400
