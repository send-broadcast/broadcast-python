"""Wire-shape parity with broadcast-ruby, operation by operation.

Every assertion is method + path + body, because those are what the API sees.
The .json suffixes on subscribers/segments/transactionals are not cosmetic —
they are what the Ruby gem sends, and the coverage report matches on path.
"""

import unittest
from urllib.parse import parse_qs, urlparse

from support import make_client


def path_of(url):
    return urlparse(url).path


def query_of(url):
    return parse_qs(urlparse(url).query)


class TestDiscovery(unittest.TestCase):
    def test_whoami_status_prime(self):
        client, opener, _ = make_client()
        client.discovery.whoami()
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/whoami")
        client.discovery.status()
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/status")
        client.discovery.prime()
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/prime")

    def test_skill_is_raw_text(self):
        client, opener, _ = make_client(
            {"status": 200, "text": "# Skill", "headers": {"content-type": "text/plain; charset=utf-8"}}
        )
        result = client.discovery.skill()
        self.assertIsInstance(result, str)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/skill")

    def test_openapi_is_raw_yaml_text(self):
        client, opener, _ = make_client(
            {
                "status": 200,
                "text": "openapi: 3.1.0\n",
                "headers": {"content-type": "application/yaml; charset=utf-8"},
            }
        )
        result = client.discovery.openapi()
        self.assertIsInstance(result, str)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/openapi")

    def test_client_shims(self):
        client, opener, _ = make_client()
        client.whoami()
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/whoami")
        client.status()
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/status")
        client.prime()
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/prime")

    def test_channels_lists_the_channels_the_token_can_reach(self):
        client, opener, _ = make_client()
        client.discovery.channels()
        self.assertEqual(opener.last["method"], "GET")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/channels")
        client.channels()
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/channels")

    def test_channel_health(self):
        client, opener, _ = make_client()
        client.discovery.channel_health()
        self.assertEqual(opener.last["method"], "GET")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/channel_health")
        client.channel_health()
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/channel_health")


class TestSubscribers(unittest.TestCase):
    def test_list_and_find(self):
        client, opener, _ = make_client()
        client.subscribers.list(page=2, tags=["vip", "beta"])
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/subscribers.json")
        self.assertEqual(query_of(opener.last["url"])["tags[]"], ["vip", "beta"])

        client.subscribers.find("a@b.com")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/subscribers/find.json")
        self.assertEqual(query_of(opener.last["url"])["email"], ["a@b.com"])

    def test_engagement(self):
        client, opener, _ = make_client()
        client.subscribers.engagement(email="a@b.com")
        self.assertEqual(opener.last["method"], "GET")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/subscribers/engagement")
        self.assertEqual(query_of(opener.last["url"]), {"email": ["a@b.com"]})

        client.subscribers.engagement(id=7, type="clicked", page=2)
        self.assertEqual(query_of(opener.last["url"]), {"id": ["7"], "type": ["clicked"], "page": ["2"]})

        with self.assertRaises(ValueError):
            client.subscribers.engagement()

    def test_create_wraps_under_subscriber(self):
        client, opener, _ = make_client()
        client.subscribers.create(email="a@b.com", first_name="Ada", tags=["vip"])

        self.assertEqual(opener.last["method"], "POST")
        self.assertEqual(
            opener.last["body"], {"subscriber": {"email": "a@b.com", "first_name": "Ada", "tags": ["vip"]}}
        )

    def test_create_keeps_unsubscribed_at_inside_subscriber(self):
        client, opener, _ = make_client()
        client.subscribers.create(email="gone@b.com", unsubscribed_at="2025-03-14T09:30:00Z")

        self.assertEqual(
            opener.last["body"], {"subscriber": {"email": "gone@b.com", "unsubscribed_at": "2025-03-14T09:30:00Z"}}
        )

    def test_create_lifts_double_opt_in_to_top_level(self):
        client, opener, _ = make_client()
        client.subscribers.create(email="a@b.com", double_opt_in=True, confirmation_template_id=7)

        self.assertEqual(
            opener.last["body"],
            {"subscriber": {"email": "a@b.com"}, "double_opt_in": True, "confirmation_template_id": 7},
        )

    def test_update(self):
        client, opener, _ = make_client()
        client.subscribers.update("a@b.com", first_name="Grace")

        self.assertEqual(opener.last["method"], "PATCH")
        self.assertEqual(opener.last["body"], {"email": "a@b.com", "subscriber": {"first_name": "Grace"}})

    def test_tag_operations(self):
        client, opener, _ = make_client()
        client.subscribers.add_tags("a@b.com", ["vip"])
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/subscribers/add_tag.json")
        self.assertEqual(opener.last["body"], {"email": "a@b.com", "tags": ["vip"]})

        client.subscribers.remove_tags("a@b.com", ["vip"])
        self.assertEqual(opener.last["method"], "DELETE")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/subscribers/remove_tag.json")

    def test_lifecycle_actions(self):
        client, opener, _ = make_client()
        for action in ("activate", "deactivate", "unsubscribe", "resubscribe", "redact"):
            getattr(client.subscribers, action)("a@b.com")
            self.assertEqual(opener.last["method"], "POST", action)
            self.assertEqual(path_of(opener.last["url"]), "/api/v1/subscribers/{}.json".format(action))
            self.assertEqual(opener.last["body"], {"email": "a@b.com"})


class TestBroadcasts(unittest.TestCase):
    def test_crud_unwrapped(self):
        client, opener, _ = make_client()
        client.broadcasts.list()
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/broadcasts")

        client.broadcasts.get(5)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/broadcasts/5")

        client.broadcasts.create(subject="Hello")
        self.assertEqual(opener.last["body"], {"broadcast": {"subject": "Hello"}})

        client.broadcasts.update(5, subject="Edited")
        self.assertEqual(opener.last["method"], "PATCH")
        self.assertEqual(opener.last["body"], {"broadcast": {"subject": "Edited"}})

        # Non-column keys must land inside the wrapper, or Rails drops them.
        client.broadcasts.create(subject="Hello", taggify_list="a,b", email_headers={"X-A": "1"})
        self.assertEqual(
            opener.last["body"],
            {"broadcast": {"subject": "Hello", "taggify_list": "a,b", "email_headers": {"X-A": "1"}}},
        )

        # An already-wrapped body is sent unchanged.
        client.broadcasts.update(5, broadcast={"subject": "Wrapped"})
        self.assertEqual(opener.last["body"], {"broadcast": {"subject": "Wrapped"}})

        client.broadcasts.delete(5)
        self.assertEqual(opener.last["method"], "DELETE")

    def test_send_schedule_cancel(self):
        client, opener, _ = make_client()
        client.broadcasts.send(5)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/broadcasts/5/send_broadcast")

        client.broadcasts.schedule(5, scheduled_send_at="2026-08-01T09:00:00Z", scheduled_timezone="UTC")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/broadcasts/5/schedule_broadcast")
        self.assertEqual(
            opener.last["body"], {"scheduled_send_at": "2026-08-01T09:00:00Z", "scheduled_timezone": "UTC"}
        )

        client.broadcasts.cancel_schedule(5)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/broadcasts/5/cancel_schedule")

    def test_statistics(self):
        client, opener, _ = make_client()
        client.broadcasts.statistics(5)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/broadcasts/5/statistics")
        client.broadcasts.statistics_timeline(5, interval="hour")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/broadcasts/5/statistics/timeline")
        client.broadcasts.statistics_links(5)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/broadcasts/5/statistics/links")

        client.broadcasts.diagnostics(5)
        self.assertEqual(opener.last["method"], "GET")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/broadcasts/5/diagnostics")

    def test_rendered(self):
        client, opener, _ = make_client()
        client.broadcasts.rendered(5)
        self.assertEqual(opener.last["method"], "GET")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/broadcasts/5/rendered")
        self.assertEqual(query_of(opener.last["url"]), {})

        client.broadcasts.rendered(5, subscriber_id=42)
        self.assertEqual(query_of(opener.last["url"]), {"subscriber_id": ["42"]})


class TestSequences(unittest.TestCase):
    def test_crud(self):
        client, opener, _ = make_client()
        client.sequences.list()
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/sequences")

        client.sequences.get(3)
        self.assertNotIn("include_steps", query_of(opener.last["url"]))

        client.sequences.get(3, include_steps=True)
        self.assertEqual(query_of(opener.last["url"])["include_steps"], ["true"])

        client.sequences.create(label="Onboarding")
        self.assertEqual(opener.last["body"], {"sequence": {"label": "Onboarding"}})

        client.sequences.update(3, label="Renamed")
        self.assertEqual(opener.last["method"], "PATCH")
        self.assertEqual(opener.last["body"], {"sequence": {"label": "Renamed"}})

        client.sequences.create(sequence={"label": "Wrapped"})
        self.assertEqual(opener.last["body"], {"sequence": {"label": "Wrapped"}})

        client.sequences.delete(3)
        self.assertEqual(opener.last["method"], "DELETE")

    def test_enrollment(self):
        client, opener, _ = make_client()
        client.sequences.add_subscriber(3, email="a@b.com")
        self.assertEqual(opener.last["method"], "POST")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/sequences/3/add_subscriber")
        self.assertEqual(opener.last["body"], {"subscriber": {"email": "a@b.com"}})

        client.sequences.add_subscriber(3, email="a@b.com", first_name="Ada", last_name="Lovelace")
        self.assertEqual(
            opener.last["body"],
            {"subscriber": {"email": "a@b.com", "first_name": "Ada", "last_name": "Lovelace"}},
        )

        # An already-wrapped body is not wrapped twice.
        client.sequences.add_subscriber(3, subscriber={"email": "a@b.com", "first_name": "Ada"})
        self.assertEqual(opener.last["body"], {"subscriber": {"email": "a@b.com", "first_name": "Ada"}})

        client.sequences.remove_subscriber(3, "a@b.com")
        self.assertEqual(opener.last["method"], "DELETE")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/sequences/3/remove_subscriber")
        self.assertEqual(opener.last["body"], {"subscriber": {"email": "a@b.com"}})
        self.assertEqual(query_of(opener.last["url"]), {})

        client.sequences.list_subscribers(3, page=2)
        self.assertEqual(query_of(opener.last["url"])["page"], ["2"])

        client.sequences.diagnostics(3)
        self.assertEqual(opener.last["method"], "GET")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/sequences/3/diagnostics")

    def test_list_subscribers_filters(self):
        client, opener, _ = make_client()
        client.sequences.list_subscribers(3, status="active", step_id=5, waiting_for_room=True)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/sequences/3/list_subscribers")
        self.assertEqual(
            query_of(opener.last["url"]),
            {"page": ["1"], "status": ["active"], "step_id": ["5"], "waiting_for_room": ["true"]},
        )

        client.sequences.list_subscribers(3, waiting_for_room=False)
        self.assertEqual(query_of(opener.last["url"]), {"page": ["1"], "waiting_for_room": ["false"]})

        client.sequences.list_subscribers(3)
        self.assertEqual(query_of(opener.last["url"]), {"page": ["1"]})

    def test_steps(self):
        client, opener, _ = make_client()
        client.sequences.list_steps(3)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/sequences/3/steps")

        client.sequences.get_step(3, 9)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/sequences/3/steps/9")

        client.sequences.create_step(3, subject="Day 1", taggify_list="vip")
        self.assertEqual(opener.last["method"], "POST")
        self.assertEqual(opener.last["body"], {"sequence_step": {"subject": "Day 1", "taggify_list": "vip"}})

        client.sequences.create_step(3, sequence_step={"subject": "Wrapped"})
        self.assertEqual(opener.last["body"], {"sequence_step": {"subject": "Wrapped"}})

        client.sequences.update_step(3, 9, subject="Day 2")
        self.assertEqual(opener.last["method"], "PATCH")
        self.assertEqual(opener.last["body"], {"sequence_step": {"subject": "Day 2"}})

        client.sequences.move_step(3, 9, 4)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/sequences/3/steps/9/move")
        self.assertEqual(opener.last["body"], {"under_id": 4})

        client.sequences.delete_step(3, 9)
        self.assertEqual(opener.last["method"], "DELETE")

    def test_draft_publish_and_discard(self):
        client, opener, _ = make_client()
        client.sequences.draft(3)
        self.assertEqual(opener.last["method"], "GET")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/sequences/3/draft")

        client.sequences.publish(3)
        self.assertEqual(opener.last["method"], "POST")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/sequences/3/publish")

        client.sequences.discard_draft(3)
        self.assertEqual(opener.last["method"], "DELETE")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/sequences/3/draft")

    def test_version_sent_only_when_given(self):
        client, opener, _ = make_client()
        client.sequences.list_steps(3, version="live")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/sequences/3/steps")
        self.assertEqual(query_of(opener.last["url"]), {"version": ["live"]})

        client.sequences.list_steps(3)
        self.assertEqual(query_of(opener.last["url"]), {})

        client.sequences.get_step(3, 9, version="draft")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/sequences/3/steps/9")
        self.assertEqual(query_of(opener.last["url"]), {"version": ["draft"]})

        client.sequences.get(3, include_steps=True, version="live")
        self.assertEqual(query_of(opener.last["url"]), {"include_steps": ["true"], "version": ["live"]})


class TestTopics(unittest.TestCase):
    def test_topics(self):
        client, opener, _ = make_client()
        client.topics.list()
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/topics.json")

        client.topics.get(3)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/topics/3.json")

        client.topics.create(name="Webinars", custom_data_key="sub_webinars")
        self.assertEqual((opener.last["method"], path_of(opener.last["url"])), ("POST", "/api/v1/topics"))
        self.assertEqual(opener.last["body"], {"topic": {"name": "Webinars", "custom_data_key": "sub_webinars"}})

        client.topics.update(3, unset_receives=True)
        self.assertEqual((opener.last["method"], path_of(opener.last["url"])), ("PATCH", "/api/v1/topics/3"))
        self.assertEqual(opener.last["body"], {"topic": {"unset_receives": True}})

        client.topics.delete(3)
        self.assertEqual((opener.last["method"], path_of(opener.last["url"])), ("DELETE", "/api/v1/topics/3"))

    def test_subscriber_update_custom_data_mode(self):
        client, opener, _ = make_client()
        client.subscribers.update("a@b.com", custom_data={"sub_offers": False}, custom_data_mode="merge")
        self.assertEqual(
            opener.last["body"],
            {"email": "a@b.com", "custom_data_mode": "merge", "subscriber": {"custom_data": {"sub_offers": False}}},
        )

        client.subscribers.update("a@b.com", first_name="Grace")
        self.assertEqual(opener.last["body"], {"email": "a@b.com", "subscriber": {"first_name": "Grace"}})


class TestSegmentsTemplatesForms(unittest.TestCase):
    def test_segments(self):
        client, opener, _ = make_client()
        client.segments.list()
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/segments.json")

        client.segments.get(2)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/segments/2.json")

        client.segments.create(name="VIPs")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/segments")
        self.assertEqual(opener.last["body"], {"segment": {"name": "VIPs"}})

        client.segments.update(2, name="Renamed")
        self.assertEqual(opener.last["body"], {"segment": {"name": "Renamed"}})

    def test_templates(self):
        client, opener, _ = make_client()
        client.templates.create(label="Welcome", subject="Hi")
        self.assertEqual(opener.last["body"], {"template": {"label": "Welcome", "subject": "Hi"}})

        settings = {"confirmed": {"heading": "You're in", "body": "Thanks."}}
        client.templates.create(label="C", confirmation_page_settings=settings)
        self.assertEqual(opener.last["body"]["template"]["confirmation_page_settings"], settings)

    def test_opt_in_forms(self):
        client, opener, _ = make_client()
        client.opt_in_forms.create(label="Footer")
        self.assertEqual(opener.last["body"], {"opt_in_form": {"label": "Footer"}})

        client.opt_in_forms.analytics(6, start_date="2026-01-01", end_date="2026-02-01")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/opt_in_forms/6/analytics")
        self.assertEqual(query_of(opener.last["url"])["start_date"], ["2026-01-01"])

        client.opt_in_forms.analytics(6)
        self.assertEqual(query_of(opener.last["url"]), {})

        client.opt_in_forms.create_variant(6, name="B", weight=50)
        self.assertEqual(opener.last["body"], {"name": "B", "weight": 50})

        client.opt_in_forms.duplicate(6, label="Copy")
        self.assertEqual(opener.last["body"], {"label": "Copy"})

    def test_analytics_coerces_a_date_object(self):
        from datetime import date

        client, opener, _ = make_client()
        client.opt_in_forms.analytics(6, start_date=date(2026, 1, 1))
        self.assertEqual(query_of(opener.last["url"])["start_date"], ["2026-01-01"])


class TestOptInFormFrequency(unittest.TestCase):
    def test_trigger_frequencies(self):
        from broadcast_python import TRIGGER_FREQUENCIES

        self.assertEqual(
            TRIGGER_FREQUENCIES,
            ("always", "every_visit", "once_per_session", "once_per_day", "once_per_week", "once", "once_per_days"),
        )

    # The server decides which words it accepts; the client sends what it is
    # given, so an older server is never refused a word it would take.
    def test_trigger_settings_pass_through_verbatim(self):
        client, opener, _ = make_client()
        client.opt_in_forms.update(6, trigger_settings={"frequency": "weekly"})
        self.assertEqual(opener.last["body"], {"opt_in_form": {"trigger_settings": {"frequency": "weekly"}}})

    def test_unknown_frequency_raises_validation_error(self):
        from broadcast_python import ValidationError

        message = (
            'Trigger settings frequency "weekly" is not known. '
            "Use one of: always, every_visit, once_per_session, once_per_day, once_per_week, once"
        )
        client, _, _ = make_client({"status": 422, "body": {"error": message}})
        with self.assertRaises(ValidationError) as caught:
            client.opt_in_forms.update(6, trigger_settings={"frequency": "weekly"})
        self.assertIn('"weekly" is not known', str(caught.exception))


class TestEmailServers(unittest.TestCase):
    def test_crud_and_actions(self):
        client, opener, _ = make_client()
        client.email_servers.list(limit=10, offset=5)
        self.assertEqual(query_of(opener.last["url"])["limit"], ["10"])

        client.email_servers.create(name="SES")
        self.assertEqual(opener.last["body"], {"email_server": {"name": "SES"}})

        client.email_servers.test_connection(8)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/email_servers/8/test_connection")

        client.email_servers.copy_to_channel(8, 42)
        self.assertEqual(opener.last["body"], {"target_channel_id": 42})

        client.email_servers.usage(8)
        self.assertEqual(opener.last["method"], "GET")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/email_servers/8/usage")

    def test_update_strips_bullet_masked_credentials(self):
        messages = []
        logger = type("L", (), {"warning": lambda self, m: messages.append(m)})()
        client, opener, _ = make_client(logger=logger)

        client.email_servers.update(
            8, name="Renamed", smtp_password="••••••••", aws_secret_access_key="AKIA••••••••WXYZ"
        )

        self.assertEqual(opener.last["body"], {"email_server": {"name": "Renamed"}})
        self.assertEqual(len(messages), 2)

    def test_a_real_credential_is_sent(self):
        client, opener, _ = make_client()
        client.email_servers.update(8, smtp_password="genuinely-new-password")
        self.assertEqual(opener.last["body"], {"email_server": {"smtp_password": "genuinely-new-password"}})

    def test_only_known_credential_fields_are_scrubbed(self):
        client, opener, _ = make_client()
        client.email_servers.update(8, name="••••••••")
        self.assertEqual(opener.last["body"], {"email_server": {"name": "••••••••"}})


class TestWebhookEndpointsAndTransactionals(unittest.TestCase):
    def test_webhook_endpoints(self):
        client, opener, _ = make_client()
        client.webhook_endpoints.create(url="https://x.com/hook")
        self.assertEqual(opener.last["body"], {"webhook_endpoint": {"url": "https://x.com/hook"}})

        client.webhook_endpoints.test(1)
        self.assertEqual(opener.last["body"], {"event_type": "test.webhook"})

        client.webhook_endpoints.retry_delivery(1, 55)
        self.assertEqual(opener.last["method"], "POST")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/webhook_endpoints/1/deliveries/55/retry")

        client.webhook_endpoints.test(1, "email.sent")
        self.assertEqual(opener.last["body"], {"event_type": "email.sent"})

        client.webhook_endpoints.deliveries(1, page=2)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/webhook_endpoints/1/deliveries")

    def test_transactional_create_is_flat(self):
        client, opener, _ = make_client()
        client.transactionals.create(to="a@b.com", subject="Receipt", body="<p>T</p>", reply_to="s@b.com")

        self.assertEqual(path_of(opener.last["url"]), "/api/v1/transactionals.json")
        self.assertEqual(
            opener.last["body"],
            {"to": "a@b.com", "subject": "Receipt", "body": "<p>T</p>", "reply_to": "s@b.com"},
        )

    def test_omits_unprovided_keys(self):
        client, opener, _ = make_client()
        client.transactionals.create(to="a@b.com", subject="Hi", body="x")
        self.assertEqual(sorted(opener.last["body"].keys()), ["body", "subject", "to"])

    def test_idempotency_key_is_a_header_not_a_body_field(self):
        client, opener, _ = make_client()
        client.transactionals.create(to="a@b.com", subject="S", body="B", idempotency_key="order-42")

        self.assertEqual(opener.last["headers"]["idempotency-key"], "order-42")
        self.assertNotIn("idempotency_key", opener.last["body"])

    def test_blank_idempotency_key_sends_no_header(self):
        client, opener, _ = make_client()
        client.transactionals.create(to="a@b.com", subject="S", body="B", idempotency_key="   ")
        self.assertNotIn("idempotency-key", opener.last["headers"])

    def test_rejects_an_over_long_idempotency_key_before_sending(self):
        client, opener, _ = make_client()
        with self.assertRaises(ValueError) as ctx:
            client.transactionals.create(to="a@b.com", subject="S", body="B", idempotency_key="x" * 256)
        self.assertIn("255 characters or fewer", str(ctx.exception))
        self.assertEqual(len(opener.calls), 0)

    def test_accepts_exactly_255(self):
        client, opener, _ = make_client()
        client.transactionals.create(to="a@b.com", subject="S", body="B", idempotency_key="x" * 255)
        self.assertEqual(len(opener.last["headers"]["idempotency-key"]), 255)

    def test_get_transactional(self):
        client, opener, _ = make_client()
        client.transactionals.get(11)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/transactionals/11.json")

    def test_send_email_shim(self):
        client, opener, _ = make_client()
        client.send_email(to="a@b.com", subject="S", body="B")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/transactionals.json")


class TestAutopilots(unittest.TestCase):
    def test_crud(self):
        client, opener, _ = make_client()
        client.autopilots.list()
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/autopilots")

        client.autopilots.create(name="Weekly", ai_model="openai/gpt-4o")
        self.assertEqual(opener.last["body"], {"autopilot": {"name": "Weekly", "ai_model": "openai/gpt-4o"}})

        client.autopilots.update(2, copies_to_generate=5)
        self.assertEqual(opener.last["body"], {"autopilot": {"copies_to_generate": 5}})

        client.autopilots.delete(2)
        self.assertEqual(opener.last["method"], "DELETE")

    def test_lifecycle_and_runs(self):
        client, opener, _ = make_client()
        for action in ("activate", "pause", "deactivate"):
            getattr(client.autopilots, action)(2)
            self.assertEqual(path_of(opener.last["url"]), "/api/v1/autopilots/2/{}".format(action))

        client.autopilots.trigger_run(2)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/autopilots/2/trigger_run")

        client.autopilots.runs(2, limit=10)
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/autopilots/2/runs")

    def test_update_strips_a_masked_key(self):
        messages = []
        logger = type("L", (), {"warning": lambda self, m: messages.append(m)})()
        client, opener, _ = make_client(logger=logger)

        client.autopilots.update(2, openrouter_api_key="••••••••", ai_model="openai/gpt-4o")
        self.assertEqual(opener.last["body"], {"autopilot": {"ai_model": "openai/gpt-4o"}})
        self.assertEqual(len(messages), 1)

    def test_a_real_key_is_sent(self):
        client, opener, _ = make_client()
        client.autopilots.update(2, openrouter_api_key="sk-or-v1-realkey")
        self.assertEqual(opener.last["body"], {"autopilot": {"openrouter_api_key": "sk-or-v1-realkey"}})


class TestChannelScoping(unittest.TestCase):
    def test_injected_into_query_params(self):
        client, opener, _ = make_client(broadcast_channel_id=42)
        client.broadcasts.list()
        self.assertEqual(query_of(opener.last["url"])["broadcast_channel_id"], ["42"])

    def test_injected_into_bodies(self):
        client, opener, _ = make_client(broadcast_channel_id=42)
        client.broadcasts.create(subject="Hi")
        self.assertEqual(opener.last["body"], {"broadcast": {"subject": "Hi"}, "broadcast_channel_id": 42})

    def test_explicit_wins(self):
        client, opener, _ = make_client(broadcast_channel_id=42)
        client.broadcasts.list(broadcast_channel_id=7)
        self.assertEqual(query_of(opener.last["url"])["broadcast_channel_id"], ["7"])

    def test_with_channel_scopes_only_its_block(self):
        client, opener, _ = make_client()
        with client.with_channel(99):
            client.broadcasts.list()
        self.assertEqual(query_of(opener.last["url"])["broadcast_channel_id"], ["99"])

        client.broadcasts.list()
        self.assertNotIn("broadcast_channel_id", query_of(opener.last["url"]))

    def test_with_channel_restores_on_exception(self):
        client, opener, _ = make_client(broadcast_channel_id=42)
        try:
            with client.with_channel(99):
                raise RuntimeError("boom")
        except RuntimeError:
            pass

        client.broadcasts.list()
        self.assertEqual(query_of(opener.last["url"])["broadcast_channel_id"], ["42"])


class TestSuppressions(unittest.TestCase):
    def test_channel_list_add_remove(self):
        client, opener, _ = make_client()

        client.suppressions.list(page=2, email="example.com")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/suppressions.json")
        self.assertEqual(query_of(opener.last["url"])["page"], ["2"])
        self.assertEqual(query_of(opener.last["url"])["email"], ["example.com"])

        client.suppressions.add("blocked@example.com")
        self.assertEqual(opener.last["method"], "POST")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/suppressions.json")
        self.assertEqual(opener.last["body"], {"email": "blocked@example.com"})

        client.suppressions.remove("blocked@example.com")
        self.assertEqual(opener.last["method"], "DELETE")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/suppressions.json")
        self.assertEqual(opener.last["body"], {"email": "blocked@example.com"})

    def test_channel_bulk(self):
        client, opener, _ = make_client()

        client.suppressions.bulk_add(["a@example.com", "b@example.com"])
        self.assertEqual(opener.last["method"], "POST")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/suppressions/bulk.json")
        self.assertEqual(opener.last["body"], {"emails": ["a@example.com", "b@example.com"]})

        client.suppressions.bulk_remove(["a@example.com"])
        self.assertEqual(opener.last["method"], "DELETE")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/suppressions/bulk.json")
        self.assertEqual(opener.last["body"], {"emails": ["a@example.com"]})

    def test_check(self):
        client, opener, _ = make_client(
            {"body": {"email": "blocked@example.com", "suppressed": True, "scope": "global"}}
        )

        result = client.suppressions.check("blocked@example.com")
        self.assertEqual(opener.last["method"], "GET")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/suppressions/check.json")
        self.assertEqual(query_of(opener.last["url"])["email"], ["blocked@example.com"])
        self.assertTrue(result["suppressed"])
        self.assertEqual(result["scope"], "global")

    def test_global_list_add_remove_bulk(self):
        client, opener, _ = make_client()

        client.global_suppressions.list()
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/global_suppressions.json")

        client.global_suppressions.add("blocked@example.com")
        self.assertEqual(opener.last["method"], "POST")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/global_suppressions.json")
        self.assertEqual(opener.last["body"], {"email": "blocked@example.com"})

        client.global_suppressions.remove("blocked@example.com")
        self.assertEqual(opener.last["method"], "DELETE")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/global_suppressions.json")

        client.global_suppressions.bulk_add(["a@example.com"])
        self.assertEqual(opener.last["method"], "POST")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/global_suppressions/bulk.json")

        client.global_suppressions.bulk_remove(["a@example.com"])
        self.assertEqual(opener.last["method"], "DELETE")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/global_suppressions/bulk.json")
        self.assertEqual(opener.last["body"], {"emails": ["a@example.com"]})

    def test_global_has_no_check(self):
        client, _, _ = make_client()
        self.assertFalse(hasattr(client.global_suppressions, "check"))


class TestChannelDesign(unittest.TestCase):
    def test_get_reads_the_token_channel_brand_kit(self):
        kit = {
            "colors": {"accent": "#ff5500", "text": "#18181b"},
            "typography": {"font": "georgia", "font_stack": "Georgia, 'Times New Roman', serif"},
            "layout": {"width": 600, "radius": 8},
            "brand": {
                "logo_url": "https://mail.example.com/files/abc",
                "logo_width": 180,
                "website_url": "https://acme.example",
                "social_links": [{"network": "x", "url": "https://x.com/acme"}],
                "social_icon_style": "dark",
            },
        }
        client, opener, _ = make_client({"body": kit})

        result = client.channel_design.get()
        self.assertEqual(opener.last["method"], "GET")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/channel/design")
        self.assertIsNone(opener.last["body"])
        self.assertEqual(result["colors"]["accent"], "#ff5500")
        self.assertEqual(result["typography"]["font_stack"], "Georgia, 'Times New Roman', serif")
        self.assertEqual(result["layout"]["width"], 600)
        self.assertEqual(result["brand"]["social_links"], [{"network": "x", "url": "https://x.com/acme"}])

    def test_has_no_create_delete_or_list(self):
        client, _, _ = make_client()
        for method in ("create", "delete", "list"):
            self.assertFalse(hasattr(client.channel_design, method), method)

    # Broadcast 2.46.0: the brand kit is writable, partial, under channel_design.
    def test_update_sends_a_partial_kit_and_exposes_warnings(self):
        warning = {"code": "unrecognized_parameter", "param": "channel_design.layout.width", "message": "read-only"}
        client, opener, _ = make_client({"body": {"colors": {"accent": "#ff5500"}, "warnings": [warning]}})

        result = client.channel_design.update({"colors": {"accent": "#ff5500"}, "brand": {"logo_url": None}})
        self.assertEqual(opener.last["method"], "PATCH")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/channel/design")
        self.assertEqual(opener.last["body"], {"channel_design": {"colors": {"accent": "#ff5500"}, "brand": {"logo_url": None}}})
        self.assertEqual(result["colors"]["accent"], "#ff5500")
        self.assertEqual(result.warnings[0].param, "channel_design.layout.width")


class TestChannelSettings(unittest.TestCase):
    def test_get_reads_the_channel_settings(self):
        client, opener, _ = make_client({"body": {"general": {"name": "Northwind", "language": "de"}}})

        result = client.channel_settings.get()
        self.assertEqual(opener.last["method"], "GET")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/channel/settings")
        self.assertIsNone(opener.last["body"])
        self.assertEqual(result["general"]["language"], "de")

    def test_update_sends_partial_groups_and_exposes_warnings(self):
        warning = {"code": "unrecognized_parameter", "param": "channel_settings.general.domain", "message": "ignored"}
        client, opener, _ = make_client({"body": {"general": {"name": "Northwind"}, "warnings": [warning]}})
        legal = {"legal_notice_url": "https://northwind.example/impressum"}

        result = client.channel_settings.update({"unsubscribe_page": legal})
        self.assertEqual(opener.last["method"], "PATCH")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/channel/settings")
        self.assertEqual(opener.last["body"], {"channel_settings": {"unsubscribe_page": legal}})
        self.assertEqual(result.warnings[0].param, "channel_settings.general.domain")


class TestUsers(unittest.TestCase):
    def test_list_omits_none_params(self):
        client, opener, _ = make_client()
        client.users.list(limit=10, offset=5, q="ada", status="active")
        self.assertEqual(opener.last["method"], "GET")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/users")
        query = query_of(opener.last["url"])
        self.assertEqual(query["limit"], ["10"])
        self.assertEqual(query["offset"], ["5"])
        self.assertEqual(query["q"], ["ada"])
        self.assertEqual(query["status"], ["active"])

        client.users.list()
        self.assertEqual(query_of(opener.last["url"]), {})

    def test_get(self):
        client, opener, _ = make_client()
        client.users.get(7)
        self.assertEqual(opener.last["method"], "GET")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/users/7")

    def test_create_wraps_under_user(self):
        client, opener, _ = make_client()
        client.users.create(email="ada@example.com", first_name="Ada", last_name="L", password="x")
        self.assertEqual(opener.last["method"], "POST")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/users")
        self.assertEqual(
            opener.last["body"],
            {"user": {"email": "ada@example.com", "first_name": "Ada", "last_name": "L", "password": "x"}},
        )

    def test_update_wraps_under_user(self):
        client, opener, _ = make_client()
        client.users.update(7, first_name="Grace")
        self.assertEqual(opener.last["method"], "PATCH")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/users/7")
        self.assertEqual(opener.last["body"], {"user": {"first_name": "Grace"}})

    def test_deactivate_and_activate(self):
        client, opener, _ = make_client()
        client.users.deactivate(7)
        self.assertEqual(opener.last["method"], "POST")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/users/7/deactivate")

        client.users.activate(7)
        self.assertEqual(opener.last["method"], "POST")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/users/7/activate")

    def test_delete(self):
        client, opener, _ = make_client()
        client.users.delete(7)
        self.assertEqual(opener.last["method"], "DELETE")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/users/7")

    def test_channel_permissions_list(self):
        client, opener, _ = make_client()
        client.users.channel_permissions(7)
        self.assertEqual(opener.last["method"], "GET")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/users/7/channel_permissions")

    def test_set_channel_permissions_with_permissions(self):
        client, opener, _ = make_client()
        client.users.set_channel_permissions(7, 3, permissions={"subscribers_read": True})
        self.assertEqual(opener.last["method"], "PUT")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/users/7/channel_permissions/3")
        self.assertEqual(opener.last["body"], {"permissions": {"subscribers_read": True}})

    def test_set_channel_permissions_with_role(self):
        client, opener, _ = make_client()
        client.users.set_channel_permissions(7, 3, role="Viewer")
        self.assertEqual(opener.last["method"], "PUT")
        self.assertEqual(opener.last["body"], {"role": "Viewer"})

    def test_set_channel_permissions_with_preset_id(self):
        client, opener, _ = make_client()
        client.users.set_channel_permissions(7, 3, preset_id=12)
        self.assertEqual(opener.last["method"], "PUT")
        self.assertEqual(opener.last["body"], {"preset_id": 12})

    def test_set_channel_permissions_requires_exactly_one(self):
        client, opener, _ = make_client()
        with self.assertRaises(ValueError):
            client.users.set_channel_permissions(7, 3)
        with self.assertRaises(ValueError):
            client.users.set_channel_permissions(7, 3, permissions={"a": True}, role="Viewer")
        with self.assertRaises(ValueError):
            client.users.set_channel_permissions(
                7, 3, permissions={"a": True}, role="Viewer", preset_id=12
            )
        self.assertEqual(len(opener.calls), 0)

    def test_remove_channel_permissions(self):
        client, opener, _ = make_client()
        client.users.remove_channel_permissions(7, 3)
        self.assertEqual(opener.last["method"], "DELETE")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/users/7/channel_permissions/3")

    def test_bulk_channel_permissions_with_role(self):
        client, opener, _ = make_client()
        client.users.bulk_channel_permissions(7, [3, 4], role="Editor")
        self.assertEqual(opener.last["method"], "POST")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/users/7/channel_permissions/bulk")
        self.assertEqual(
            opener.last["body"], {"broadcast_channel_ids": [3, 4], "role": "Editor"}
        )

    def test_bulk_channel_permissions_requires_exactly_one(self):
        client, opener, _ = make_client()
        with self.assertRaises(ValueError):
            client.users.bulk_channel_permissions(7, [3, 4])
        with self.assertRaises(ValueError):
            client.users.bulk_channel_permissions(7, [3, 4], permissions={"a": True}, preset_id=1)
        self.assertEqual(len(opener.calls), 0)

    def test_system_permissions_get_and_update(self):
        client, opener, _ = make_client()
        client.users.system_permissions(7)
        self.assertEqual(opener.last["method"], "GET")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/users/7/system_permissions")

        client.users.update_system_permissions(7, {"user_management": True})
        self.assertEqual(opener.last["method"], "PATCH")
        self.assertEqual(path_of(opener.last["url"]), "/api/v1/users/7/system_permissions")
        self.assertEqual(opener.last["body"], {"permissions": {"user_management": True}})


if __name__ == "__main__":
    unittest.main()
