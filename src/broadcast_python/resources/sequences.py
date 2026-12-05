from typing import Any, Dict, Optional, Union

from .base import BaseResource

Id = Union[str, int]


class Sequences(BaseResource):
    def list(self, **params: Any) -> Any:
        return self._get("/api/v1/sequences", params)

    def get(self, id: Id, include_steps: bool = False) -> Any:  # noqa: A002
        return self._get("/api/v1/sequences/{}".format(id), {"include_steps": True} if include_steps else {})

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

    # --- Steps ---
    #
    # Steps hang off the sequences resource rather than a top-level one,
    # matching the nested routes.

    def list_steps(self, sequence_id: Id) -> Any:
        return self._get("/api/v1/sequences/{}/steps".format(sequence_id))

    def get_step(self, sequence_id: Id, step_id: Id) -> Any:
        return self._get("/api/v1/sequences/{}/steps/{}".format(sequence_id, step_id))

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
