import re
import string
from abc import ABC, abstractmethod
from datetime import datetime
from functools import reduce
from html import escape
from itertools import batched
from time import time
from typing import TYPE_CHECKING, Iterable, TypedDict

from django.conf import settings
from django.contrib.postgres.search import (
    SearchHeadline,
    SearchRank,
    SearchVector,
)
from django.contrib.postgres.search import (
    SearchQuery as PgSearchQuery,
)
from django.db import transaction
from django.db.models import F, Max, QuerySet, Value
from django.db.models.functions import Left, Right
from django.utils.crypto import get_random_string

from ..categories.models import Category
from ..categories.proxy import CategoryProxy
from ..permissions.privatethreads import (
    filter_private_threads_posts_queryset,
    filter_private_threads_queryset,
)
from ..permissions.proxy import UserPermissionsProxy
from ..permissions.threads import filter_threads_posts_queryset, filter_threads_queryset
from ..threads.models import Post, Thread
from .enums import SearchMode, SearchSort
from .models import PostSearch, ThreadSearch
from .query import (
    SearchQuery,
    SearchQueryAnd,
    SearchQueryKeyword,
    SearchQueryNot,
    SearchQueryOr,
    SearchQueryPhrase,
)
from .types import ThreadsSearchResult, ThreadsSearchResultItem

if TYPE_CHECKING:
    from ..users.models import User


class ThreadsSearchUpdate(TypedDict, total=False):
    category: Category
    category_id: int

    starter: "User"
    starter_id: int

    is_hidden: bool
    is_unapproved: bool


class PostsSearchUpdate(TypedDict, total=False):
    category: Category
    category_id: int

    thread: Thread
    thread_id: int
    thread_title: str
    thread_is_hidden: bool
    thread_is_unapproved: bool

    poster: "User | None"
    poster_id: int | None

    is_hidden: bool
    is_unapproved: bool


class ThreadsSearchBackend(ABC):
    name: str

    def __init__(self, options: dict):
        pass

    def initialize(self):
        pass

    @abstractmethod
    def search_threads(
        self,
        search_query: SearchQuery,
        permissions: UserPermissionsProxy,
        categories: list[Category | CategoryProxy],
        threads: list[Thread] | None = None,
        users: list["User"] | None = None,
        after: datetime | None = None,
        before: datetime | None = None,
        mode: SearchMode = SearchMode.THREADS,
        order_by: SearchSort = SearchSort.RELEVANCE,
        offset: int = 0,
        limit: int = 40,
        long_excerpts: bool = True,
        **kwargs,
    ) -> ThreadsSearchResult:
        pass

    @abstractmethod
    def search_private_threads(
        self,
        search_query: SearchQuery,
        permissions: UserPermissionsProxy,
        threads: list[Thread] | None = None,
        users: list["User"] | None = None,
        after: datetime | None = None,
        before: datetime | None = None,
        mode: SearchMode = SearchMode.THREADS,
        order_by: SearchSort = SearchSort.RELEVANCE,
        offset: int = 0,
        limit: int = 40,
        long_excerpts: bool = True,
        **kwargs,
    ) -> ThreadsSearchResult:
        pass

    @abstractmethod
    def index_threads(self, threads: Iterable[Thread]):
        pass

    @abstractmethod
    def index_posts(self, posts: Iterable[tuple[Post, str]]):
        pass

    @abstractmethod
    def update_thread_first_post(self, thread: Thread):
        pass

    @abstractmethod
    def update_thread_title(self, thread: Thread):
        pass

    @abstractmethod
    def update_thread_members(self, thread: Thread, members: Iterable[int]):
        pass

    @abstractmethod
    def update_threads(
        self,
        update: ThreadsSearchUpdate,
        *,
        categories: Iterable[Category | CategoryProxy] | None = None,
        threads: Iterable[Thread] | None = None,
        starters: Iterable["User"] | None = None,
    ):
        pass

    @abstractmethod
    def update_posts(
        self,
        update: PostsSearchUpdate,
        *,
        categories: Iterable[Category | CategoryProxy] | None = None,
        threads: Iterable[Thread] | None = None,
        posts: Iterable[Post] | None = None,
        posters: Iterable["User"] | None = None,
    ):
        pass

    @abstractmethod
    def delete(
        self,
        *,
        categories: Iterable[Category | CategoryProxy] | None = None,
        threads: Iterable[Thread] | None = None,
        posts: Iterable[Post] | None = None,
        users: Iterable["User"] | None = None,
    ):
        pass

    @abstractmethod
    def clear(self):
        pass


class PostgreSQLSearchBackend(ThreadsSearchBackend):
    name = "PostgreSQL full-text search"
    search_config: str
    min_rank: float | None

    long_excerpt_lead_length: int
    long_excerpt_tail_length: int

    short_excerpt_lead_length: int
    short_excerpt_tail_length: int

    long_headline_min_words: int | None
    long_headline_max_words: int | None

    short_headline_min_words: int | None
    short_headline_max_words: int | None

    headline_marker_characters = string.ascii_letters + string.digits
    headline_max_fragments: int | None
    headline_short_word: int | None

    languages_configs = {
        "ar": "arabic",
        "hy": "armenian",
        "eu": "basque",
        "ca": "catalan",
        "da": "danish",
        "nl": "dutch",
        "en": "english",
        "fi": "finnish",
        "fr": "french",
        "de": "german",
        "el": "greek",
        "hi": "hindi",
        "hu": "hungarian",
        "id": "indonesian",
        "ga": "irish",
        "it": "italian",
        "lt": "lithuanian",
        "ne": "nepali",
        "nb": "norwegian",
        "pt": "portuguese",
        "ro": "romanian",
        "ru": "russian",
        "sr": "serbian",
        "es": "spanish",
        "sv": "swedish",
        "ta": "tamil",
        "tr": "turkish",
    }

    def __init__(self, options: dict):
        search_config = options.get("PG_SEARCH_CONFIG", "simple")
        if search_config == "auto":
            language, *_ = settings.LANGUAGE_CODE.replace("-", "_").partition("_")
            search_config = self.languages_configs.get(language, "simple")

        self.search_config = search_config
        self.min_rank = options.get("PG_MIN_RANK", 0.0001)

        self.long_excerpt_lead_length = options.get("PG_LONG_EXCERPT_LEAD_LENGTH", 50)
        self.long_excerpt_tail_length = options.get("PG_LONG_EXCERPT_TAIL_LENGTH", 50)

        self.short_excerpt_lead_length = options.get("PG_SHORT_EXCERPT_LEAD_LENGTH", 15)
        self.short_excerpt_tail_length = options.get("PG_SHORT_EXCERPT_TAIL_LENGTH", 15)

        self.long_headline_min_words = options.get("PG_HEADLINE_LONG_MIN_WORDS", 50)
        self.long_headline_max_words = options.get("PG_HEADLINE_LONG_MAX_WORDS", 51)

        self.short_headline_min_words = options.get("PG_HEADLINE_SHORT_MIN_WORDS", 25)
        self.short_headline_max_words = options.get("PG_HEADLINE_SHORT_MAX_WORDS", 26)

        self.headline_start_html = options.get("HEADLINE_START_HTML", "<strong>")
        self.headline_stop_html = options.get("HEADLINE_STOP_HTML", "</strong>")
        self.headline_max_fragments = options.get("PG_HEADLINE_MAX_FRAGMENTS", 1)
        self.headline_short_word = options.get("PG_HEADLINE_SHORT_WORD", 0)

    # Search operations

    def search_threads(
        self,
        search_query: SearchQuery,
        permissions: UserPermissionsProxy,
        categories: list[Category | CategoryProxy],
        threads: list[Thread] | None = None,
        users: list["User"] | None = None,
        after: datetime | None = None,
        before: datetime | None = None,
        mode: SearchMode = SearchMode.THREADS,
        order_by: SearchSort = SearchSort.RELEVANCE,
        long_excerpts: bool = True,
        offset: int = 0,
        limit: int = 40,
        **kwargs,
    ) -> ThreadsSearchResult:
        if isinstance(threads, list):
            thread_ids = [thread.id for thread in threads]
        else:
            thread_ids = filter_threads_queryset(permissions, categories).values("id")

        common_kwargs = dict(
            users=users,
            after=after,
            before=before,
            order_by=order_by,
            long_excerpts=long_excerpts,
            offset=offset,
            limit=limit,
            **kwargs,
        )

        if mode == SearchMode.THREAD_TITLES:
            return self._search_thread_titles(search_query, thread_ids, **common_kwargs)

        post_ids = filter_threads_posts_queryset(permissions, categories).values("id")

        if mode == SearchMode.THREADS:
            return self._search_threads(
                search_query, thread_ids, post_ids, **common_kwargs
            )

        if mode == SearchMode.POSTS:
            return self._search_posts(
                search_query, thread_ids, post_ids, **common_kwargs
            )

    def search_private_threads(
        self,
        search_query: SearchQuery,
        permissions: UserPermissionsProxy,
        threads: list[Thread] | None = None,
        users: list["User"] | None = None,
        after: datetime | None = None,
        before: datetime | None = None,
        mode: SearchMode = SearchMode.THREADS,
        order_by: SearchSort = SearchSort.RELEVANCE,
        long_excerpts: bool = True,
        offset: int = 0,
        limit: int = 40,
        **kwargs,
    ) -> ThreadsSearchResult:
        private_threads = Category.objects.private_threads()

        if isinstance(threads, list):
            thread_ids = [thread.id for thread in threads]
        else:
            thread_ids = filter_private_threads_queryset(
                permissions, private_threads.thread_set
            ).values("id")

        common_kwargs = dict(
            users=users,
            after=after,
            before=before,
            order_by=order_by,
            long_excerpts=long_excerpts,
            offset=offset,
            limit=limit,
            **kwargs,
        )

        if mode == SearchMode.THREAD_TITLES:
            return self._search_thread_titles(search_query, thread_ids, **common_kwargs)

        post_ids = filter_private_threads_posts_queryset(
            permissions, private_threads.post_set
        ).values("id")

        if mode == SearchMode.THREADS:
            return self._search_threads(
                search_query, thread_ids, post_ids, **common_kwargs
            )

        if mode == SearchMode.POSTS:
            return self._search_posts(
                search_query, thread_ids, post_ids, **common_kwargs
            )

    def _search_thread_titles(
        self,
        search_query: SearchQuery,
        thread_ids: list[int] | QuerySet,
        users: list["User"] | None = None,
        after: datetime | None = None,
        before: datetime | None = None,
        order_by: SearchSort = SearchSort.RELEVANCE,
        long_excerpts: bool = True,
        offset: int = 0,
        limit: int = 50,
        **kwargs,
    ):
        rank_query = self.build_pg_rank_query(search_query)
        headline_markers = self.get_headline_markers()

        # Build search queryset
        queryset = ThreadSearch.objects.filter(
            thread_id__in=thread_ids,
            search_vector=self.build_pg_search_query(search_query),
        ).annotate(
            headline=self.get_title_headline(rank_query, headline_markers),
        )

        if users:
            queryset = queryset.filter(starter_id__in=[user.id for user in users])
        if after:
            queryset = queryset.filter(started_at__gte=after)
        if before:
            queryset = queryset.filter(started_at__lte=before)

        if order_by == SearchSort.RELEVANCE or self.min_rank:
            queryset = queryset.annotate(
                rank=SearchRank(F("search_vector"), rank_query),
            )
        if self.min_rank is not None:
            queryset = queryset.filter(rank__gt=self.min_rank)

        if order_by == SearchSort.RELEVANCE:
            queryset = queryset.order_by("-rank", "-thread_id")
        else:
            queryset = queryset.order_by("-thread_id")

        start_time = time()

        # Search threads
        threads = list(queryset[offset : offset + limit + 1])
        threads, has_more = threads[:limit], bool(threads[limit:])

        # Escape hatch for no results
        if not threads:
            return self._empty_threads_result(start_time)

        # Fetch posts
        posts_queryset = PostSearch.objects.filter(
            thread_id__in=[thread.thread_id for thread in threads],
            is_first_post=True,
        ).annotate(
            headline=self.get_content_headline(
                rank_query, headline_markers, long_excerpts
            ),
        )
        posts = {post.thread_id: post for post in posts_queryset}

        total_time = time() - start_time

        items: list[ThreadsSearchResultItem] = []
        for thread in threads:
            post = posts.get(thread.thread_id)
            if not post:
                continue

            items.append(
                ThreadsSearchResultItem(
                    post_id=post.post_id,
                    thread_title=self.format_headline(
                        thread.headline, headline_markers
                    ),
                    post_content=self.create_search_result_excerpt(
                        post.content, post.headline, headline_markers, long_excerpts
                    ),
                )
            )

        return ThreadsSearchResult(
            items=items,
            has_more=has_more,
            time=total_time,
        )

    def _search_threads(
        self,
        search_query: SearchQuery,
        thread_ids: list[int] | QuerySet,
        post_ids: QuerySet,
        users: list["User"] | None = None,
        after: datetime | None = None,
        before: datetime | None = None,
        order_by: SearchSort = SearchSort.RELEVANCE,
        long_excerpts: bool = True,
        offset: int = 0,
        limit: int = 50,
        **kwargs,
    ) -> ThreadsSearchResult:
        rank_query = self.build_pg_rank_query(search_query)
        headline_markers = self.get_headline_markers()

        queryset = PostSearch.objects.filter(
            thread_search_vector=self.build_pg_search_query(search_query),
            post_id__in=post_ids,
        )

        if users:
            queryset = queryset.filter(poster__in=users)
        if after:
            queryset = queryset.filter(posted_at__gte=after)
        if before:
            queryset = queryset.filter(posted_at__lte=before)

        # 1st query: search for matching threads
        threads_queryset = queryset
        filter_by_min_rank = self.min_rank

        if order_by == SearchSort.RELEVANCE or filter_by_min_rank:
            threads_queryset = threads_queryset.annotate(
                rank=SearchRank(F("thread_search_vector"), rank_query),
            )

        if filter_by_min_rank:
            threads_queryset = threads_queryset.filter(rank__gt=self.min_rank)

        if order_by == SearchSort.RELEVANCE:
            aggregate_by = "rank"
            queryset_order_by = ("-ordering", "-thread_id")
        else:
            aggregate_by = "thread_id"
            queryset_order_by = ("-thread_id",)

        start_time = time()

        result_threads_ids = list(
            threads_queryset.filter(
                thread_id__in=thread_ids,
                post_id__in=post_ids,
            )
            .values("thread_id")
            .annotate(ordering=Max(aggregate_by))
            .order_by(*queryset_order_by)
            .values_list("thread_id", flat=True)[offset : offset + limit + 1]
        )

        result_threads_ids, has_more = (
            result_threads_ids[:limit],
            bool(result_threads_ids[limit:]),
        )

        # 2nd query: pull oldest matching post per thread result
        posts = list(
            queryset.filter(
                thread_id__in=result_threads_ids,
            )
            .order_by("thread_id", "post_id")
            .annotate(
                headline=self.get_content_headline(
                    rank_query, headline_markers, long_excerpts
                ),
            )
            .distinct("thread_id")
        )

        if not posts:
            return self._empty_threads_result(start_time)

        thread_posts = {post.thread_id: post for post in posts}
        thread_headlines = self.get_thread_headlines(
            rank_query, thread_posts, headline_markers
        )

        # Sort posts by threads
        items = []
        for thread_id in result_threads_ids:
            if post := thread_posts.get(thread_id):
                items.append(
                    ThreadsSearchResultItem(
                        post_id=post.post_id,
                        thread_title=self.format_headline(
                            thread_headlines.get(thread_id, "MISSING"), headline_markers
                        ),
                        post_content=self.create_search_result_excerpt(
                            post.content, post.headline, headline_markers, long_excerpts
                        ),
                    )
                )

        total_time = time() - start_time

        return ThreadsSearchResult(
            items=items,
            has_more=has_more,
            time=total_time,
        )

    def _search_posts(
        self,
        search_query: SearchQuery,
        thread_ids: list[int] | QuerySet,
        post_ids: QuerySet,
        users: list["User"] | None = None,
        after: datetime | None = None,
        before: datetime | None = None,
        order_by: SearchSort = SearchSort.RELEVANCE,
        long_excerpts: bool = True,
        offset: int = 0,
        limit: int = 50,
        **kwargs,
    ) -> ThreadsSearchResult:
        rank_query = self.build_pg_rank_query(search_query)
        headline_markers = self.get_headline_markers()

        queryset = PostSearch.objects.filter(
            thread_id__in=thread_ids, post_id__in=post_ids
        )

        if users:
            queryset = queryset.filter(poster__in=users)
        if after:
            queryset = queryset.filter(posted_at__gte=after)
        if before:
            queryset = queryset.filter(posted_at__lte=before)

        queryset = queryset.filter(
            post_search_vector=self.build_pg_search_query(search_query),
        ).annotate(
            headline=self.get_content_headline(
                rank_query, headline_markers, long_excerpts
            ),
        )

        if order_by == SearchSort.RELEVANCE or self.min_rank:
            queryset = queryset.annotate(
                rank=SearchRank(F("post_search_vector"), rank_query),
            )
        if self.min_rank is not None:
            queryset = queryset.filter(rank__gt=self.min_rank)

        if order_by == SearchSort.RELEVANCE:
            queryset = queryset.order_by("-rank", "-post_id")
        else:
            queryset = queryset.order_by("-post_id")

        queryset = queryset[offset : offset + limit + 1]

        start_time = time()

        results = list(queryset)
        results, has_more = results[:limit], bool(results[limit:])

        if not results:
            return self._empty_threads_result(start_time)

        thread_headlines = self.get_thread_headlines(
            rank_query, [result.thread_id for result in results], headline_markers
        )

        total_time = time() - start_time

        return ThreadsSearchResult(
            items=[
                ThreadsSearchResultItem(
                    post_id=result.post_id,
                    thread_title=self.format_headline(
                        thread_headlines.get(result.thread_id, "MISSING"),
                        headline_markers,
                    ),
                    post_content=self.create_search_result_excerpt(
                        result.content, result.headline, headline_markers, long_excerpts
                    ),
                )
                for result in results
            ],
            has_more=has_more,
            time=total_time,
        )

    def build_pg_search_query(self, search_query: SearchQuery) -> PgSearchQuery:
        if isinstance(search_query, SearchQueryKeyword):
            return PgSearchQuery(
                search_query.value, config=self.search_config, search_type="plain"
            )

        if isinstance(search_query, SearchQueryPhrase):
            return PgSearchQuery(
                search_query.value, config=self.search_config, search_type="phrase"
            )

        if isinstance(search_query, SearchQueryNot):
            return ~self.build_pg_search_query(search_query.value)

        if isinstance(search_query, SearchQueryAnd):
            return reduce(
                lambda result, value: result & value,
                map(self.build_pg_search_query, search_query.value),
            )

        if isinstance(search_query, SearchQueryOr):
            return reduce(
                lambda result, value: result | value,
                map(self.build_pg_search_query, search_query.value),
            )

    def build_pg_rank_query(self, search_query: SearchQuery) -> PgSearchQuery | None:
        if isinstance(search_query, SearchQueryKeyword):
            return PgSearchQuery(
                search_query.value, config=self.search_config, search_type="plain"
            )

        if isinstance(search_query, SearchQueryPhrase):
            return PgSearchQuery(
                search_query.value, config=self.search_config, search_type="phrase"
            )

        if isinstance(search_query, SearchQueryNot):
            return None

        if isinstance(search_query, SearchQueryAnd):
            items = list(
                filter(bool, map(self.build_pg_rank_query, search_query.value))
            )
            if items:
                return reduce(lambda result, value: result & value, items)
            return None

        if isinstance(search_query, SearchQueryOr):
            items = list(
                filter(bool, map(self.build_pg_rank_query, search_query.value))
            )
            if items:
                return reduce(lambda result, value: result | value, items)
            return None

    def get_headline_markers(self) -> tuple[str, str]:
        return (
            get_random_string(16, self.headline_marker_characters),
            get_random_string(16, self.headline_marker_characters),
        )

    def format_headline(self, headline: str, markers: str):
        start_sel, stop_sel = markers
        return (
            escape(headline)
            .replace(start_sel, self.headline_start_html)
            .replace(stop_sel, self.headline_stop_html)
        )

    def get_thread_headlines(
        self,
        rank_query: PgSearchQuery,
        thread_ids: Iterable[int],
        markers: tuple[str, str],
    ) -> dict[int, str]:
        queryset = ThreadSearch.objects.filter(thread_id__in=thread_ids).annotate(
            headline=self.get_title_headline(rank_query, markers),
        )

        return {result.thread_id: result.headline for result in queryset}

    def get_title_headline(
        self, rank_query: PgSearchQuery, markers: tuple[str, str]
    ) -> SearchHeadline:
        start_sel, stop_sel = markers

        return SearchHeadline(
            "title",
            rank_query,
            start_sel=start_sel,
            stop_sel=stop_sel,
            highlight_all=True,
        )

    def get_content_headline(
        self, rank_query: PgSearchQuery, markers: tuple[str, str], long: bool = True
    ) -> SearchHeadline:
        start_sel, stop_sel = markers

        if long:
            max_words = self.long_headline_max_words
            min_words = self.long_headline_min_words
        else:
            max_words = self.short_headline_max_words
            min_words = self.short_headline_min_words

        return SearchHeadline(
            Left("content", 2000),
            rank_query,
            start_sel=start_sel,
            stop_sel=stop_sel,
            max_words=max_words,
            min_words=min_words,
            short_word=self.headline_short_word,
            max_fragments=self.headline_max_fragments,
        )

    def create_search_result_excerpt(
        self,
        content: str,
        headline: str,
        headline_markers: tuple[str, str],
        long: bool = True,
    ) -> str:
        headline_start, headline_stop = headline_markers
        raw_headline = headline.replace(headline_start, "").replace(headline_stop, "")

        headline_start = content.index(raw_headline)
        headline_end = headline_start + len(raw_headline)

        content_end = len(content)
        if headline_start == 0 and headline_end == content_end:
            return self.format_headline(headline, headline_markers)

        formatted_headline = self.format_headline(headline, headline_markers)

        if long:
            lead_length = self.long_excerpt_lead_length
            tail_length = self.long_excerpt_tail_length
        else:
            lead_length = self.short_excerpt_lead_length
            tail_length = self.short_excerpt_tail_length

        if headline_start < lead_length:
            formatted_headline = escape(content[:headline_start]) + formatted_headline
        elif headline_start:
            formatted_headline = "..." + formatted_headline

        if content_end - headline_end < tail_length:
            formatted_headline += escape(content[headline_end:])
        elif headline_end < content_end:
            formatted_headline = formatted_headline + "..."

        return formatted_headline

    def _empty_threads_result(self, start_time: float) -> ThreadsSearchResult:
        return ThreadsSearchResult(
            items=[],
            has_more=False,
            time=time() - start_time,
        )

    # Indexing operations

    def index_threads(self, threads: Iterable[Thread]):
        for batch in batched(threads, 50):
            self._index_threads_batch(batch)

    @transaction.atomic
    def _index_threads_batch(self, threads: Iterable[Thread]):
        ThreadSearch.objects.filter(
            thread_id__in=[thread.id for thread in threads]
        ).delete()
        ThreadSearch.objects.bulk_create(
            [
                ThreadSearch(
                    category_id=thread.category_id,
                    thread_id=thread.id,
                    starter_id=thread.starter_id,
                    title=self.prepare_headline_value(thread.title),
                    search_vector=(
                        SearchVector(
                            Value(self.prepare_indexed_value(thread.title)),
                            config=self.search_config,
                        )
                    ),
                    started_at=thread.started_at,
                )
                for thread in threads
            ]
        )

    def index_posts(self, posts: Iterable[tuple[Post, str]]):
        for batch in batched(posts, 50):
            self._index_posts_batch(batch)

    @transaction.atomic
    def _index_posts_batch(self, posts: Iterable[tuple[Post, str]]):
        d = PostSearch.objects.filter(
            post_id__in=[post.id for post, _ in posts]
        ).delete()
        PostSearch.objects.bulk_create(
            [
                self._create_post_search(post, search_document)
                for post, search_document in posts
            ]
        )

    def _create_post_search(self, post: Post, search_document: str) -> PostSearch:
        thread = post.thread

        if post.id == thread.first_post_id:
            is_first_post = True
        else:
            is_first_post = False

        return PostSearch(
            category_id=post.category_id,
            thread_id=post.thread_id,
            post_id=post.id,
            poster_id=post.poster_id,
            content=self.prepare_headline_value(search_document),
            post_search_vector=(
                SearchVector(
                    Value(self.prepare_indexed_value(search_document)),
                    config=self.search_config,
                )
            ),
            thread_search_vector=(
                SearchVector(
                    Value(self.prepare_indexed_value(thread.title)),
                    config=self.search_config,
                    weight="B",
                )
                + SearchVector(
                    Value(self.prepare_indexed_value(search_document)),
                    config=self.search_config,
                )
            ),
            posted_at=post.posted_at,
            is_first_post=is_first_post,
        )

    def prepare_headline_value(self, value: str) -> str:
        return self.normalize_whitespaces(
            self.break_down_html_tags(value),
        )

    def break_down_html_tags(self, value: str) -> str:
        if "<" not in value and ">" not in value:
            return value

        clean_value: list[str] = []
        max_i = len(value) - 1

        for i, c in enumerate(value):
            if c == "<" or c == ">":
                if i and not clean_value[-1].isspace():
                    clean_value.append(" ")
                clean_value.append(c)
                if i < max_i and not value[i + 1].isspace():
                    clean_value.append(" ")
            else:
                clean_value.append(c)

        return "".join(clean_value)

    def normalize_whitespaces(self, value: str) -> str:
        return re.sub(r"\s+", " ", value)

    def prepare_indexed_value(self, value: str) -> str:
        return self.strip_html_tags(value)

    def strip_html_tags(self, value: str) -> str:
        if "<" not in value and ">" not in value:
            return value

        clean_value: list[str] = []
        max_i = len(value) - 1

        for i, c in enumerate(value):
            if c == "<" or c == ">":
                if (i and not clean_value[-1].isspace()) and (
                    i < max_i and not value[i + 1].isspace()
                ):
                    clean_value.append(" ")
            else:
                clean_value.append(c)

        return "".join(clean_value)

    # Update operations

    def update_thread_first_post(self, thread: Thread) -> 0:
        first_post_id = thread.first_post_id

        updated_posts = PostSearch.objects.filter(
            thread=thread,
            post_id=first_post_id,
            is_first_post=False,
        ).update(is_first_post=True)

        updated_posts += (
            PostSearch.objects.filter(
                thread=thread,
                is_first_post=True,
            )
            .exclude(post_id=first_post_id)
            .update(is_first_post=False)
        )

        return updated_posts

    def update_thread_title(self, thread: Thread) -> int:
        updated_count = ThreadSearch.objects.filter(thread=thread).update(
            title=self.prepare_headline_value(thread.title),
            search_vector=SearchVector(
                Value(self.prepare_indexed_value(thread.title)),
                config=self.search_config,
            ),
        )

        updated_count += self.update_posts(
            {"thread_title": thread.title}, threads=[thread]
        )

        return updated_count

    def update_thread_members(self, thread: Thread, members: Iterable[int]) -> int:
        return 0  # Not used

    _INDEXED_THREAD_FIELDS = {
        "category",
        "category_id",
        "starter",
        "starter_id",
    }

    def update_threads(
        self,
        update: ThreadsSearchUpdate,
        *,
        categories: Iterable[Category | CategoryProxy] | None = None,
        threads: Iterable[Thread] | None = None,
        starters: Iterable["User"] | None = None,
    ) -> int:
        if not any((categories, threads, starters)):
            raise ValueError("Provide at least one filter.")

        if "category" in update and "category_id" in update:
            raise ValueError(
                "'category' and 'category_id' can't be updated at the same time."
            )

        if "starter" in update and "starter_id" in update:
            raise ValueError(
                "'starter' and 'starter_id' can't be updated at the same time."
            )

        clean_update = {
            field: value
            for field, value in update.items()
            if field in self._INDEXED_THREAD_FIELDS
        }

        if not clean_update:
            return 0

        return self._select_threads(
            categories=categories,
            threads=threads,
            users=starters,
        ).update(**clean_update)

    _INDEXED_POST_FIELDS = {
        "category",
        "category_id",
        "thread",
        "thread_id",
        "thread_title",
        "poster",
        "poster_id",
    }

    def update_posts(
        self,
        update: PostsSearchUpdate,
        *,
        categories: Iterable[Category | CategoryProxy] | None = None,
        threads: Iterable[Thread] | None = None,
        posts: Iterable[Post] | None = None,
        posters: Iterable["User"] | None = None,
    ) -> int:
        if not any((categories, threads, posts, posters)):
            raise ValueError("Provide at least one filter.")

        if "category" in update and "category_id" in update:
            raise ValueError(
                "'category' and 'category_id' can't be updated at the same time."
            )

        if "thread" in update and "thread_id" in update:
            raise ValueError(
                "'thread' and 'thread_id' can't be updated at the same time."
            )

        if "poster" in update and "poster_id" in update:
            raise ValueError(
                "'poster' and 'poster_id' can't be updated at the same time."
            )

        clean_update = {
            field: value
            for field, value in update.items()
            if field in self._INDEXED_POST_FIELDS
        }

        if not clean_update:
            return 0

        if thread_title := clean_update.pop("thread_title", None):
            clean_update["thread_search_vector"] = SearchVector(
                Value(self.prepare_indexed_value(thread_title)),
                config=self.search_config,
                weight="A",
            ) + SearchVector(
                F("post_search_vector"),
                config=self.search_config,
                weight="A",
            )

        return self._select_posts(
            categories=categories,
            threads=threads,
            posts=posts,
            users=posters,
        ).update(**clean_update)

    def delete(
        self,
        *,
        categories: Iterable[Category | CategoryProxy] | None = None,
        threads: Iterable[Thread] | None = None,
        posts: Iterable[Post] | None = None,
        users: Iterable["User"] | None = None,
    ) -> int:
        deleted_total = 0

        if any((categories, threads, users)):
            deleted_threads, _ = self._select_threads(
                categories=categories,
                threads=threads,
                users=users,
            ).delete()

            deleted_total += deleted_threads

        if any((categories, threads, posts, users)):
            deleted_posts, _ = self._select_posts(
                categories=categories,
                threads=threads,
                posts=posts,
                users=users,
            ).delete()

            deleted_total += deleted_posts

        return deleted_total

    def _select_threads(
        self,
        *,
        categories: Iterable[Category | CategoryProxy] | None = None,
        threads: Iterable[Thread] | None = None,
        users: Iterable["User"] | None = None,
    ) -> QuerySet:
        filters = {}

        if categories:
            category_ids = [category.id for category in categories]
            filters["category_id__in"] = category_ids
        if threads:
            filters["thread__in"] = threads
        if users:
            filters["starter__in"] = users

        return ThreadSearch.objects.filter(**filters)

    def _select_posts(
        self,
        *,
        categories: Iterable[Category | CategoryProxy] | None = None,
        threads: Iterable[Thread] | None = None,
        posts: Iterable[Post] | None = None,
        users: Iterable["User"] | None = None,
    ) -> QuerySet:
        filters = {}

        if categories:
            category_ids = [category.id for category in categories]
            filters["category_id__in"] = category_ids
        if threads:
            filters["thread__in"] = threads
        if posts:
            filters["post__in"] = posts
        if users:
            filters["poster__in"] = users

        return PostSearch.objects.filter(**filters)

    def clear(self):
        ThreadSearch.objects.all().delete()
        PostSearch.objects.all().delete()
