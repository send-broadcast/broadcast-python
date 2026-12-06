from typing import Any, Union

from .base import BaseResource

Id = Union[str, int]


class WebhookEndpoints(BaseResource):
    def list(self, **params: Any) -> Any:
        return self._get("/api/v1/webhook_endpoints", params)

    def get(self, id: Id) -> Any:  # noqa: A002
        return self._get("/api/v1/webhook_endpoints/{}".format(id))

    def create(self, **attrs: Any) -> Any:
        """The ``secret`` is returned once, on create, and never again."""
        return self._post("/api/v1/webhook_endpoints", {"webhook_endpoint": attrs})

    def update(self, id: Id, **attrs: Any) -> Any:  # noqa: A002
        return self._patch("/api/v1/webhook_endpoints/{}".format(id), {"webhook_endpoint": attrs})

    def delete(self, id: Id) -> Any:  # noqa: A002
        return self._delete("/api/v1/webhook_endpoints/{}".format(id))

    def test(self, id: Id, event_type: str = "test.webhook") -> Any:  # noqa: A002
        return self._post("/api/v1/webhook_endpoints/{}/test".format(id), {"event_type": event_type})

    def deliveries(self, id: Id, **params: Any) -> Any:  # noqa: A002
        return self._get("/api/v1/webhook_endpoints/{}/deliveries".format(id), params)

    def retry_delivery(self, id: Id, delivery_id: Id) -> Any:  # noqa: A002
        """Send a delivery's event again now, as a new delivery with the same
        event id (so the receiver can drop a copy it already handled) and a new
        timestamp and signature. Returns the new delivery: status ``queued``, or
        ``held`` while the endpoint is delayed. 422 when the endpoint is
        inactive or the plugin that sends the event is off (Broadcast 3.14+)."""
        return self._post("/api/v1/webhook_endpoints/{}/deliveries/{}/retry".format(id, delivery_id))
