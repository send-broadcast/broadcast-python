from typing import Any, Dict, List, Optional, Union

from .base import BaseResource


class Subscribers(BaseResource):
    def list(self, **params: Any) -> Any:
        """List subscribers, 250 per page with ``pagination`` metadata.

        Filters, all optional and combinable: ``is_active``, ``source``,
        ``signup_campaign`` (exact match, Broadcast 3.15+), ``created_after``, ``created_before``, ``tags`` (AND logic), ``email``
        (partial, case-insensitive), ``confirmation_status``, ``custom_data``
        (JSONB containment).

        An unparseable ``created_after``/``created_before`` is *ignored* by the
        server rather than rejected, and comes back as a ``parameter_ignored``
        warning — so a bad timestamp silently widens the result set unless you
        check ``result.warnings``.
        """
        return self._get("/api/v1/subscribers.json", params)

    def find(self, email: str) -> Any:
        return self._get("/api/v1/subscribers/find.json", {"email": email})

    def engagement(
        self,
        email: Optional[str] = None,
        id: Optional[Union[str, int]] = None,  # noqa: A002
        type: Optional[str] = None,  # noqa: A002
        page: Optional[int] = None,
    ) -> Any:
        """A subscriber's sends, opens, clicks, bounces, complaints and
        unsubscribes in this channel, newest first, 250 per page (with
        ``pagination``). Name the subscriber by ``email`` or ``id``. ``type``
        is one of sent, delivered, opened, machine_opened, clicked,
        bot_clicked, bounced, complained, unsubscribed (Broadcast 3.14+)."""
        if email is None and id is None:
            raise ValueError("engagement needs email or id")
        params: Dict[str, Any] = {}
        if email is not None:
            params["email"] = email
        if id is not None:
            params["id"] = id
        if type is not None:
            params["type"] = type
        if page is not None:
            params["page"] = page
        return self._get("/api/v1/subscribers/engagement", params)

    def create(self, **attrs: Any) -> Any:
        """Create or upsert a subscriber.

        Attributes are wrapped under ``subscriber:`` on the wire, except
        ``double_opt_in`` and ``confirmation_template_id``, which the API
        expects at the top level.

        ``confirmed_at`` is admin-token only — it backdates the confirmation
        timestamp when migrating an already-confirmed list off another provider.
        It is ignored (with a warning) on update.

        ``unsubscribed_at`` (any token, create only, ISO 8601) stores the
        subscriber as unsubscribed in the same request, for migrating a list
        with its opt-outs intact: no confirmation email, 422 if it is in the
        future or sent with ``is_active=True``. To unsubscribe an existing
        subscriber, use :meth:`unsubscribe`.
        """
        double_opt_in = attrs.pop("double_opt_in", None)
        confirmation_template_id = attrs.pop("confirmation_template_id", None)

        payload: Dict[str, Any] = {"subscriber": attrs}
        if double_opt_in is not None:
            payload["double_opt_in"] = double_opt_in
        if confirmation_template_id is not None:
            payload["confirmation_template_id"] = confirmation_template_id

        return self._post("/api/v1/subscribers.json", payload)

    def update(self, email: str, custom_data_mode: Optional[str] = None, **attrs: Any) -> Any:
        """custom_data_mode: "replace" (the API default) stores custom_data as sent;
        "merge" changes only the keys sent, and a None value deletes that key."""
        payload: Dict[str, Any] = {"email": email, "subscriber": attrs}
        if custom_data_mode:
            payload["custom_data_mode"] = custom_data_mode
        return self._patch("/api/v1/subscribers.json", payload)

    def add_tags(self, email: str, tags: List[str]) -> Any:
        return self._post("/api/v1/subscribers/add_tag.json", {"email": email, "tags": tags})

    def remove_tags(self, email: str, tags: List[str]) -> Any:
        return self._delete("/api/v1/subscribers/remove_tag.json", {"email": email, "tags": tags})

    def activate(self, email: str) -> Any:
        return self._post("/api/v1/subscribers/activate.json", {"email": email})

    def deactivate(self, email: str) -> Any:
        return self._post("/api/v1/subscribers/deactivate.json", {"email": email})

    def unsubscribe(self, email: str) -> Any:
        return self._post("/api/v1/subscribers/unsubscribe.json", {"email": email})

    def resubscribe(self, email: str) -> Any:
        return self._post("/api/v1/subscribers/resubscribe.json", {"email": email})

    def redact(self, email: str) -> Any:
        """Irreversible: scrubs personal data while keeping aggregate counts."""
        return self._post("/api/v1/subscribers/redact.json", {"email": email})
