from django.urls import path

from ..plugins.extensions import extensions
from .views import (
    AboutProfileView,
    FollowersProfileView,
    FollowingProfileView,
    IndexProfileView,
    LikesProfileView,
    PostsProfileView,
    ThreadsProfileView,
)

index_profile_view = extensions.get(IndexProfileView).as_view()
about_profile_view = extensions.get(AboutProfileView).as_view()
posts_profile_view = extensions.get(PostsProfileView).as_view()
threads_profile_view = extensions.get(ThreadsProfileView).as_view()
likes_profile_view = extensions.get(LikesProfileView).as_view()
following_profile_view = extensions.get(FollowingProfileView).as_view()
followers_profile_view = extensions.get(FollowersProfileView).as_view()


urlpatterns = [
    path("u/<slug:slug>/<int:user_id>/", index_profile_view, name="user"),
    path("u/<slug:slug>/<int:user_id>/about/", about_profile_view, name="user-about"),
    path("u/<slug:slug>/<int:user_id>/posts/", posts_profile_view, name="user-posts"),
    path(
        "u/<slug:slug>/<int:user_id>/threads/",
        threads_profile_view,
        name="user-threads",
    ),
    path("u/<slug:slug>/<int:user_id>/likes/", likes_profile_view, name="user-likes"),
    path(
        "u/<slug:slug>/<int:user_id>/following/",
        following_profile_view,
        name="user-following",
    ),
    path(
        "u/<slug:slug>/<int:user_id>/followers/",
        followers_profile_view,
        name="user-followers",
    ),
]
