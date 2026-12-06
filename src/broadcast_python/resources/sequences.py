from typing import Any, Dict, Optional, Union

from .base import BaseResource

Id = Union[str, int]


def _version_params(version: Optional[str]) -> Dict[str, Any]:
    """``version``: ``live`` (the published steps) or ``draft``, sent only when given (Broadcast 3.14+)."""
    return {} if version is None else {"version": version}


class Sequences(BaseResource):
    def list(self, **params: Any) -> Any:
        return self._get("/api/v1/sequences", params)

    def get(self, id: Id, include_steps: bool = False, version: Optional[str] = None) -> Any:  # noqa: A002
        """``include_steps`` adds the step summaries; ``version`` (``live`` or ``draft``,
        Broadcast 3.14+) picks which steps. Default: the draft when one exists."""
        params: Dict[str, Any] = {"include_steps": True} if include_steps else {}
        params.update(_version_params(version))
        return self._get("/api/v1/sequences/{}".format(id), params)

    def create(self, **attrs: Any) -> Any:
        """Nests the attributes under ``sequence``: the server reads ``params.require(:sequence)``,
        and Rails drops non-column keys (such as ``taggify_list``) from a flat body.
        A call that already passes ``sequence={...}`` is sent as is.
        """
        return self._post("/api/v1/sequences", self._wrap("sequence", attrs))

    def update(self, id: Id, **attrs: Any) -> Any:  # noqa: A002
        """Nests the attributes under ``sequence``: the server reads ``params.require(:sequence)``,
        and Rails drops non-column keys (such as ``taggify_list``) from a flat body.
        A call that already passes ``sequence={...}`` is sent as is.
        """
        return self._patch("/api/v1/sequences/{}".format(id), self._wrap("sequence", attrs))

    def delete(self, id: Id) -> Any:  # noqa: A002
        return self._delete("/api/v1/sequences/{}".format(id))

    # --- Subscriber enrollment ---
    #
    # Both nest the attributes under ``subscriber``, because the API reads them
    # with ``params.require(:subscriber)``. Sent flat, the server answers 400.

    def add_subscriber(self, sequence_id: Id, **attrs: Any) -> Any:
        """Enrolls a subscriber: ``add_subscriber(id, email=..., first_name=..., last_name=...)``.

        The client wraps the fields in ``subscriber``. A call that already passes
        ``subscriber={...}`` is sent as is.
        """
        body = attrs if isinstance(attrs.get("subscriber"), dict) else {"subscriber": attrs}
        return self._post("/api/v1/sequences/{}/add_subscriber".format(sequence_id), body)

    def remove_subscriber(self, sequence_id: Id, email: str) -> Any:
        body = {"subscriber": {"email": email}}
        return self._delete("/api/v1/sequences/{}/remove_subscriber".format(sequence_id), body)

    def list_subscribers(
        self,
        sequence_id: Id,
        page: int = 1,
        status: Optional[str] = None,
        step_id: Optional[Id] = None,
        waiting_for_room: Optional[bool] = None,
    ) -> Any:
        """The filters (Broadcast 3.13+) are sent only when given: ``status``
        (active, completed, paused, busy, error, removed), ``step_id``, and
        ``waiting_for_room`` (sent as ``true``/``false``)."""
        params: Dict[str, Any] = {"page": page}
        if status is not None:
            params["status"] = status
        if step_id is not None:
            params["step_id"] = step_id
        if waiting_for_room is not None:
            params["waiting_for_room"] = "true" if waiting_for_room else "false"
        return self._get("/api/v1/sequences/{}/list_subscribers".format(sequence_id), params)

    def diagnostics(self, sequence_id: Id) -> Any:
        """Why subscribers do or do not get the sequence email, in one read (Broadcast 3.13+)."""
        return self._get("/api/v1/sequences/{}/diagnostics".format(sequence_id))

    # --- Draft and live versions (Broadcast 3.14+) ---
    #
    # While subscribers are on a sequence's steps (``live`` in the sequence JSON),
    # step creates, updates, deletes and moves go to an unpublished draft (the
    # response has the warning ``saved_to_draft``), and subscribers keep
    # following the published steps until ``publish``.

    def draft(self, sequence_id: Id) -> Any:
        """The draft: what publishing it changes (added, changed, removed and moved
        public step ids), the removed steps with subscribers and the step they move
        to, and the errors that stop a publish (``publishable``). Read-only;
        ``has_draft`` is false when there is no draft."""
        return self._get("/api/v1/sequences/{}/draft".format(sequence_id))

    def publish(self, sequence_id: Id) -> Any:
        """Makes the draft the live version. Step ids stay the same; subscribers on
        a removed step move to the next step that survives. Cannot be undone: read
        ``draft`` first. Raises ValidationError (422) when there is no draft or it
        is not valid (``errors[].code``: no_draft, entry_point_count,
        missing_parent, missing_branches, invalid_step); nothing is changed then."""
        return self._post("/api/v1/sequences/{}/publish".format(sequence_id))

    def discard_draft(self, sequence_id: Id) -> Any:
        """Deletes the draft; the published steps stay. Raises ValidationError
        (422, code no_draft) when there is no draft."""
        return self._delete("/api/v1/sequences/{}/draft".format(sequence_id))

    # --- Steps ---
    #
    # Steps hang off the sequences resource rather than a top-level one,
    # matching the nested routes.

    def list_steps(self, sequence_id: Id, version: Optional[str] = None) -> Any:
        """``version``: ``live`` or ``draft`` (Broadcast 3.14+). Step ids are public ids in both."""
        return self._get("/api/v1/sequences/{}/steps".format(sequence_id), _version_params(version))

    def get_step(self, sequence_id: Id, step_id: Id, version: Optional[str] = None) -> Any:
        # The verb and the path stay on one line: Broadcast's CI reads this file line by line
        # to check that the SDK has every API operation (bin/rails openapi:coverage_check).
        params = _version_params(version)
        return self._get("/api/v1/sequences/{}/steps/{}".format(sequence_id, step_id), params)

    def create_step(self, sequence_id: Id, **attrs: Any) -> Any:
        """Nests the attributes under ``sequence_step``: the server reads ``params.require(:sequence_step)``,
        and Rails drops non-column keys (such as ``taggify_list``) from a flat body.
        A call that already passes ``sequence_step={...}`` is sent as is.
        """
        body = self._wrap("sequence_step", attrs)
        return self._post("/api/v1/sequences/{}/steps".format(sequence_id), body)

    def update_step(self, sequence_id: Id, step_id: Id, **attrs: Any) -> Any:
        """Nests the attributes under ``sequence_step``: the server reads ``params.require(:sequence_step)``,
        and Rails drops non-column keys (such as ``taggify_list``) from a flat body.
        A call that already passes ``sequence_step={...}`` is sent as is.
        """
        body = self._wrap("sequence_step", attrs)
        return self._patch("/api/v1/sequences/{}/steps/{}".format(sequence_id, step_id), body)

    def move_step(self, sequence_id: Id, step_id: Id, under_id: Id) -> Any:
        """Reorders a step to sit directly after ``under_id``."""
        body = {"under_id": under_id}
        return self._post("/api/v1/sequences/{}/steps/{}/move".format(sequence_id, step_id), body)

    def delete_step(self, sequence_id: Id, step_id: Id) -> Any:
        return self._delete("/api/v1/sequences/{}/steps/{}".format(sequence_id, step_id))
