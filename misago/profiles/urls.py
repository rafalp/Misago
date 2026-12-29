from django.urls import path

from ..plugins.extensions import extensions
from .views import (
    UserAboutProfileView,
    UserFollowersProfileView,
    UserFollowingProfileView,
    UserIndexProfileView,
    UserLikesProfileView,
    UserPostsProfileView,
    UserThreadsProfileView,
)

user_index_profile_view = extensions.get(UserIndexProfileView).as_view()
user_about_profile_view = extensions.get(UserAboutProfileView).as_view()
user_posts_profile_view = extensions.get(UserPostsProfileView).as_view()
user_threads_profile_view = extensions.get(UserThreadsProfileView).as_view()
user_likes_profile_view = extensions.get(UserLikesProfileView).as_view()
user_following_profile_view = extensions.get(UserFollowingProfileView).as_view()
user_followers_profile_view = extensions.get(UserFollowersProfileView).as_view()


urlpatterns = [
    path("u/<slug:slug>/<int:user_id>/", user_index_profile_view, name="user"),
    path(
        "u/<slug:slug>/<int:user_id>/about/", user_about_profile_view, name="user-about"
    ),
    path(
        "u/<slug:slug>/<int:user_id>/posts/", user_posts_profile_view, name="user-posts"
    ),
    path(
        "u/<slug:slug>/<int:user_id>/threads/",
        user_threads_profile_view,
        name="user-threads",
    ),
    path(
        "u/<slug:slug>/<int:user_id>/likes/", user_likes_profile_view, name="user-likes"
    ),
    path(
        "u/<slug:slug>/<int:user_id>/following/",
        user_following_profile_view,
        name="user-following",
    ),
    path(
        "u/<slug:slug>/<int:user_id>/followers/",
        user_followers_profile_view,
        name="user-followers",
    ),
]
