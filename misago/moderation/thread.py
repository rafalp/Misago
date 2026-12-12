from django.contrib import messages
from django.forms import Form
from django.http import HttpRequest
from django.utils.translation import pgettext, pgettext_lazy

from ..categories.tasks import synchronize_categories
from ..notifications.tasks import (
    delete_duplicate_watched_threads,
    notify_on_new_private_thread,
)
from ..permissions.check import permission_check
from ..permissions.privatethreads import check_hide_private_thread_permission
from ..permissions.proxy import UserPermissionsProxy
from ..permissions.threads import check_hide_thread_permission
from ..privatethreads.members import (
    add_private_thread_member,
    prefetch_private_thread_member_ids,
    set_private_thread_owner,
)
from ..search.threads import threads_search
from ..threadevents.create import (
    create_approved_thread_event,
    create_hidden_thread_event,
    create_locked_thread_event,
    create_merged_thread_event,
    create_moved_thread_event,
    create_pinned_category_thread_event,
    create_pinned_everywhere_thread_event,
    create_removed_reply_approval_thread_event,
    create_required_reply_approval_thread_event,
    create_took_ownership_thread_event,
    create_unhidden_thread_event,
    create_unlocked_thread_event,
    create_unpinned_thread_event,
)
from ..threadevents.models import ThreadEvent
from ..threadevents.threadflag import ensure_thread_has_events
from ..threads.approve import (
    approve_thread,
    remove_thread_reply_approval,
    require_thread_reply_approval,
)
from ..threads.delete import delete_thread
from ..threads.enums import ThreadPinned
from ..threads.hide import hide_thread, unhide_thread
from ..threads.lock import lock_thread, unlock_thread
from ..threads.merge import get_thread_merge_conflicts, merge_threads
from ..threads.models import Thread
from ..threads.move import move_thread
from ..threads.pin import pin_thread, unpin_thread
from ..threads.synchronize import synchronize_thread
from .actions import (
    ConfirmMixin,
    FormMixin,
    ModerationActionTemplateResult,
    ModerationResult,
    ThreadModerationAction,
)
from .forms import (
    HideForm,
    LockForm,
    MergeThreadConflictsForm,
    MergeThreadForm,
    MoveThreadsForm,
)
from .hooks import (
    get_private_thread_moderation_actions_hook,
    get_thread_moderation_actions_hook,
)
from .validators import validate_other_category_choices_exist


def get_thread_moderation_actions(
    user_permissions: UserPermissionsProxy,
    thread: Thread,
    request: HttpRequest | None = None,
) -> list[type[ThreadModerationAction]]:
    return get_thread_moderation_actions_hook(
        _get_thread_moderation_actions_action, user_permissions, thread, request
    )


def _get_thread_moderation_actions_action(
    user_permissions: UserPermissionsProxy,
    thread: Thread,
    request: HttpRequest | None = None,
) -> list[type[ThreadModerationAction]]:
    if user_permissions.is_category_moderator(thread.category_id):
        return _get_moderator_thread_moderation_actions(user_permissions, thread)

    return _get_user_thread_moderation_actions(user_permissions, thread)


def _get_moderator_thread_moderation_actions(
    user_permissions: UserPermissionsProxy,
    thread: Thread,
) -> list[type[ThreadModerationAction]]:
    actions = []

    if (
        user_permissions.is_global_moderator
        and thread.pinned != ThreadPinned.EVERYWHERE
    ):
        actions.append(PinEverywhereThreadModerationAction)

    if thread.pinned != ThreadPinned.CATEGORY:
        actions.append(PinCategoryThreadModerationAction)

    if thread.pinned:
        actions.append(UnpinThreadModerationAction)

    if thread.is_locked:
        actions.append(UnlockThreadModerationAction)
    else:
        actions.append(LockThreadModerationAction)

    if thread.is_hidden:
        actions.append(UnhideThreadModerationAction)
    else:
        actions.append(HideThreadModerationAction)

    if thread.is_unapproved:
        actions.append(ApproveThreadModerationAction)

    if thread.require_reply_approval:
        actions.append(RemoveThreadReplyApprovalModerationAction)
    else:
        actions.append(RequireThreadReplyApprovalModerationAction)

    return actions + [
        MoveThreadModerationAction,
        MergeThreadModerationAction,
        DeleteThreadModerationAction,
    ]


def _get_user_thread_moderation_actions(
    user_permissions: UserPermissionsProxy,
    thread: Thread,
) -> list[type[ThreadModerationAction]]:
    if not thread.is_hidden:
        with permission_check():
            check_hide_thread_permission(user_permissions, thread)
            return [HideOwnThreadModerationAction]

    return []


def get_private_thread_moderation_actions(
    user_permissions: UserPermissionsProxy,
    thread: Thread,
    request: HttpRequest | None = None,
) -> list[type[ThreadModerationAction]]:
    return get_private_thread_moderation_actions_hook(
        _get_private_thread_moderation_actions_action, user_permissions, thread, request
    )


def _get_private_thread_moderation_actions_action(
    user_permissions: UserPermissionsProxy,
    thread: Thread,
    request: HttpRequest | None = None,
) -> list[type[ThreadModerationAction]]:
    if user_permissions.is_private_threads_moderator:
        return _get_moderator_private_thread_moderation_actions(
            user_permissions, thread
        )

    return _get_user_private_thread_moderation_actions(user_permissions, thread)


def _get_moderator_private_thread_moderation_actions(
    user_permissions: UserPermissionsProxy,
    thread: Thread,
) -> list[type[ThreadModerationAction]]:
    actions = []

    if thread.is_locked:
        actions.append(UnlockThreadModerationAction)
    else:
        actions.append(LockThreadModerationAction)

    if thread.is_hidden:
        actions.append(UnhideThreadModerationAction)
    else:
        actions.append(HideThreadModerationAction)

    if user_permissions.user.id != thread.private_thread_owner_id:
        actions.append(TakeOwnershipPrivateThreadModerationAction)

    if thread.is_unapproved:
        actions.append(ApprovePrivateThreadModerationAction)

    if thread.require_reply_approval:
        actions.append(RemoveThreadReplyApprovalModerationAction)
    else:
        actions.append(RequireThreadReplyApprovalModerationAction)

    return actions + [
        DeleteThreadModerationAction,
    ]


def _get_user_private_thread_moderation_actions(
    user_permissions: UserPermissionsProxy,
    thread: Thread,
) -> list[type[ThreadModerationAction]]:
    if not thread.is_hidden:
        with permission_check():
            check_hide_private_thread_permission(user_permissions, thread)
            return [HideOwnThreadModerationAction]

    return []


class PinEverywhereThreadModerationAction(ThreadModerationAction):
    id = "pin_everywhere"
    button_label = pgettext_lazy("thread moderation button label", "Pin everywhere")

    def execute(self) -> ModerationResult:
        request = self.request
        thread = self.thread

        ensure_thread_has_events(thread, commit=False)
        pin_thread(thread, everywhere=True, request=request)

        thread_event = create_pinned_everywhere_thread_event(
            thread, request.user, request=request
        )

        messages.success(
            request,
            pgettext("thread moderation success", "Thread pinned everywhere"),
        )

        return ModerationResult(updated_items=[thread], thread_events=[thread_event])


class PinCategoryThreadModerationAction(ThreadModerationAction):
    id = "pin_category"
    button_label = pgettext_lazy("thread moderation button label", "Pin in category")

    def execute(self) -> ModerationResult:
        request = self.request
        thread = self.thread

        ensure_thread_has_events(thread, commit=False)
        pin_thread(thread, everywhere=False, request=request)

        thread_event = create_pinned_category_thread_event(
            thread, request.user, request=request
        )

        messages.success(
            request,
            pgettext("thread moderation success", "Thread pinned in category"),
        )

        return ModerationResult(updated_items=[thread], thread_events=[thread_event])


class UnpinThreadModerationAction(ThreadModerationAction):
    id = "unpin"
    button_label = pgettext_lazy("thread moderation button label", "Unpin")

    def execute(self) -> ModerationResult:
        request = self.request
        thread = self.thread

        ensure_thread_has_events(thread, commit=False)
        unpin_thread(thread, request=request)

        thread_event = create_unpinned_thread_event(
            thread, request.user, request=request
        )

        messages.success(
            request,
            pgettext("thread moderation success", "Thread unpinned"),
        )

        return ModerationResult(updated_items=[thread], thread_events=[thread_event])


class LockThreadModerationAction(FormMixin, ThreadModerationAction):
    id = "lock"
    full_name = pgettext_lazy("thread moderation action name", "Lock thread")
    button_label = pgettext_lazy("thread moderation button label", "Lock")

    form_class = LockForm
    template_name = "misago/moderation/lock.html"

    def form_valid(self, form) -> ModerationResult:
        request = self.request
        thread = self.thread

        ensure_thread_has_events(thread, commit=False)
        lock_thread(
            thread, request.user, form.cleaned_data["lock_reason"], request=request
        )

        thread_event = create_locked_thread_event(thread, request.user, request=request)

        messages.success(
            request,
            pgettext("thread moderation success", "Thread locked"),
        )

        return ModerationResult(updated_items=[thread], thread_events=[thread_event])


class UnlockThreadModerationAction(ThreadModerationAction):
    id = "unlock"
    button_label = pgettext_lazy("thread moderation button label", "Unlock")

    def execute(self) -> ModerationResult:
        request = self.request
        thread = self.thread

        ensure_thread_has_events(thread, commit=False)
        unlock_thread(thread, request=request)

        thread_event = create_unlocked_thread_event(
            thread, request.user, request=request
        )

        messages.success(
            request,
            pgettext("thread moderation success", "Thread unlocked"),
        )

        return ModerationResult(updated_items=[thread], thread_events=[thread_event])


class HideThreadModerationAction(FormMixin, ThreadModerationAction):
    id = "hide"
    full_name = pgettext_lazy("thread moderation action name", "Hide thread")
    button_label = pgettext_lazy("thread moderation button label", "Hide")

    form_class = HideForm
    template_name = "misago/moderation/hide.html"

    def form_valid(self, form) -> ModerationResult:
        request = self.request
        thread = self.thread

        ensure_thread_has_events(thread, commit=False)
        hide_thread(
            thread, request.user, form.cleaned_data["hide_reason"], request=request
        )

        thread_event = create_hidden_thread_event(thread, request.user, request=request)

        synchronize_categories.delay([thread.category_id])

        messages.success(
            request,
            pgettext("thread moderation success", "Thread hidden"),
        )

        return self.get_result(thread, thread_event)

    def get_result(self, thread: Thread, thread_event: ThreadEvent) -> ModerationResult:
        return ModerationResult(updated_items=[thread], thread_events=[thread_event])


class HideOwnThreadModerationAction(HideThreadModerationAction):
    def get_result(self, thread: Thread, thread_event: ThreadEvent) -> ModerationResult:
        return ModerationResult(deleted_items=[thread])


class UnhideThreadModerationAction(ThreadModerationAction):
    id = "unhide"
    button_label = pgettext_lazy("thread moderation button label", "Unhide")

    def execute(self) -> ModerationResult:
        request = self.request
        thread = self.thread

        ensure_thread_has_events(thread, commit=False)
        unhide_thread(thread, request=request)

        thread_event = create_unhidden_thread_event(
            thread, request.user, request=request
        )

        synchronize_categories.delay([thread.category_id])

        messages.success(
            request,
            pgettext("thread moderation success", "Thread unhidden"),
        )

        return ModerationResult(updated_items=[thread], thread_events=[thread_event])


class TakeOwnershipPrivateThreadModerationAction(ConfirmMixin, ThreadModerationAction):
    id = "ownership"
    full_name = pgettext_lazy("thread moderation action name", "Take thread ownership")
    button_label = pgettext_lazy("thread moderation button label", "Take ownership")
    confirmation_message = pgettext_lazy(
        "thread moderation",
        "Take ownership of this thread?",
    )

    def confirmed(self) -> ModerationResult:
        request = self.request
        thread = self.thread
        user = request.user

        add_private_thread_member(thread, user)
        set_private_thread_owner(thread, user, request=request)
        thread.private_thread_owner = user

        threads_search.update_thread_members(thread, thread.private_thread_member_ids)

        thread_event = create_took_ownership_thread_event(thread, user, request=request)
        ensure_thread_has_events(thread)

        messages.success(
            request,
            pgettext("thread moderation success", "Ownership taken"),
        )

        return ModerationResult(
            context={"updated_members": True}, thread_events=[thread_event]
        )


class ApproveThreadModerationAction(ThreadModerationAction):
    id = "approve"
    button_label = pgettext_lazy("thread moderation button label", "Approve")

    def execute(self) -> ModerationResult:
        request = self.request
        thread = self.thread

        ensure_thread_has_events(thread, commit=False)
        approve_thread(thread, request=request)

        thread_event = create_approved_thread_event(
            thread, request.user, request=request
        )

        self.send_notifications()

        synchronize_categories.delay([thread.category_id])

        messages.success(
            request,
            pgettext("thread moderation success", "Thread approved"),
        )

        return ModerationResult(updated_items=[thread], thread_events=[thread_event])

    def send_notifications(self):
        pass


class ApprovePrivateThreadModerationAction(ApproveThreadModerationAction):
    def send_notifications(self):
        thread = self.thread

        prefetch_private_thread_member_ids([thread])
        member_ids = thread.private_thread_member_ids
        if thread.starter_id in member_ids:
            member_ids.remove(thread.starter_id)

        notify_on_new_private_thread.delay(thread.starter_id, thread.id, member_ids)


class RequireThreadReplyApprovalModerationAction(ThreadModerationAction):
    id = "require_reply_approval"
    button_label = pgettext_lazy(
        "thread moderation button label", "Require reply approval"
    )

    def execute(self) -> ModerationResult:
        request = self.request
        thread = self.thread

        ensure_thread_has_events(thread, commit=False)
        require_thread_reply_approval(thread, request=request)

        thread_event = create_required_reply_approval_thread_event(
            thread, request.user, request=request
        )

        messages.success(
            request,
            pgettext("thread moderation success", "Reply approval required"),
        )

        return ModerationResult(updated_items=[thread], thread_events=[thread_event])


class RemoveThreadReplyApprovalModerationAction(ThreadModerationAction):
    id = "remove_reply_approval"
    button_label = pgettext_lazy(
        "thread moderation button label", "Remove reply approval"
    )

    def execute(self) -> ModerationResult:
        request = self.request
        thread = self.thread

        ensure_thread_has_events(thread, commit=False)
        remove_thread_reply_approval(thread, request=request)

        thread_event = create_removed_reply_approval_thread_event(
            thread, request.user, request=request
        )

        messages.success(
            request,
            pgettext("thread moderation success", "Reply approval removed"),
        )

        return ModerationResult(updated_items=[thread], thread_events=[thread_event])


class MoveThreadModerationAction(FormMixin, ThreadModerationAction):
    id = "move"
    full_name = pgettext_lazy("thread moderation action name", "Move thread")
    button_label = pgettext_lazy("thread moderation button label", "Move")

    form_class = MoveThreadsForm
    template_name = "misago/moderation/move_threads.html"

    def validate(self):
        request = self.request

        validate_other_category_choices_exist(
            request.user_permissions,
            request.categories,
            pgettext(
                "thread moderation validation",
                "There are no other categories you can move this thread to.",
            ),
        )

    def get_form(self, form_submitted: bool):
        request = self.request

        kwargs = {
            "request": request,
            "prefix": self.form_prefix,
            "invalid_category_choices": [self.thread.category_id],
        }

        if form_submitted:
            return self.form_class(request.POST, **kwargs)

        return self.form_class(**kwargs)

    def form_valid(self, form) -> ModerationResult:
        request = self.request
        thread = self.thread

        old_category = self.category
        new_category = form.cleaned_data["category"]

        ensure_thread_has_events(thread, commit=False)

        move_thread(thread, new_category, request=request)

        thread_event = create_moved_thread_event(
            thread, old_category, request.user, request=request
        )

        synchronize_categories.delay([old_category.id, new_category.id])

        messages.success(
            request,
            pgettext("thread moderation success", "Thread moved"),
        )

        return ModerationResult(updated_items=[thread], thread_events=[thread_event])


class MergeThreadModerationAction(FormMixin, ThreadModerationAction):
    id = "merge"
    full_name = pgettext_lazy("thread moderation action name", "Merge thread")
    button_label = pgettext_lazy("thread moderation button label", "Merge")

    form_class = MergeThreadForm
    template_name = "misago/moderation/merge_thread.html"

    conflicts_form_class = MergeThreadConflictsForm
    conflicts_template_name = "misago/moderation/merge_thread_conflicts.html"

    def get_form(self, form_submitted: bool):
        request = self.request

        kwargs = {
            "request": request,
            "prefix": self.form_prefix,
            "thread": self.thread,
        }

        if form_submitted:
            return self.form_class(request.POST, **kwargs)

        return self.form_class(**kwargs)

    def form_valid(self, form) -> ModerationResult:
        request = self.request
        thread = self.thread
        other_thread = form.cleaned_data["other_thread"]

        conflicts = get_thread_merge_conflicts([thread, other_thread], request)
        conflicts_resolutions = {}

        handle_conflicts = any([len(conflict) > 1 for conflict in conflicts.values()])
        if handle_conflicts:
            form_kwargs = {
                "request": request,
                "prefix": self.form_prefix,
                "conflicts": conflicts,
            }

            if request.POST.get("confirm_conflicts"):
                conflicts_form = self.conflicts_form_class(request.POST, **form_kwargs)

                if conflicts_form.is_valid():
                    conflicts_resolutions = conflicts_form.get_conflicts_resolutions()
                else:
                    return self.get_conflicts_form_result(form, conflicts_form)

            else:
                conflicts_form = self.conflicts_form_class(**form_kwargs)
                return self.get_conflicts_form_result(form, conflicts_form)

        else:
            conflicts_resolutions = {
                conflict: choices[0] for conflict, choices in conflicts.items()
            }

        categories = [thread.category_id]
        if thread.category_id != other_thread.category_id:
            categories.append(other_thread.category_id)

        if form.cleaned_data["direction"] == "other":
            target_thread, other_thread = other_thread, thread
        else:
            target_thread = thread

        merge_threads(
            target_thread, [other_thread], conflicts_resolutions, request=request
        )

        create_merged_thread_event(
            target_thread, other_thread, request.user, request=request
        )

        synchronize_thread(target_thread, request=request)

        threads_search.update_thread_first_post(target_thread)

        synchronize_categories.delay(list(categories))
        delete_duplicate_watched_threads.delay(target_thread.id)

        messages.success(
            request,
            pgettext("thread moderation success", "Threads merged"),
        )

        return self.get_result(target_thread, other_thread)

    def get_conflicts_form_result(self, merge_form: Form, conflicts_form: Form):
        return ModerationActionTemplateResult(
            context={
                "template_name": self.conflicts_template_name,
                "merge_form": merge_form,
                "conflicts_form": conflicts_form,
            },
        )

    def get_result(
        self, target_thread: Thread, other_thread: Thread
    ) -> ModerationResult:
        refresh = False
        redirect_to = self.get_redirect_url(target_thread)

        if target_thread == self.thread:
            refresh = self.request.path == redirect_to[: redirect_to.rindex("/") + 1]

        return ModerationResult(
            updated_items=[target_thread],
            deleted_items=[other_thread],
            refresh=refresh,
            redirect_to=redirect_to,
        )

    def get_redirect_url(self, thread: Thread) -> str:
        from ..threads.threadtypes import thread_type

        return thread_type.get_post_redirect_url(thread.last_post)


class DeleteThreadModerationAction(ConfirmMixin, ThreadModerationAction):
    id = "delete"
    full_name = pgettext_lazy("thread moderation action name", "Delete thread")
    button_label = pgettext_lazy("thread moderation button label", "Delete")
    confirmation_message = pgettext_lazy(
        "thread moderation",
        "Are you sure you want to delete this thread? This can't be undone.",
    )

    def confirmed(self) -> ModerationResult:
        request = self.request
        thread = self.thread

        delete_thread(thread, request=request)
        synchronize_categories.delay([thread.category_id])

        messages.success(
            request,
            pgettext("thread moderation success", "Thread deleted"),
        )

        return ModerationResult(deleted_items=[thread])
