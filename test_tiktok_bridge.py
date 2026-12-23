import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent / "bridge"))
import tiktok_bridge


class UsernameTests(unittest.TestCase):
    def test_normalizes_handles(self):
        self.assertEqual(tiktok_bridge.normalize_username("@meu.canal"), "meu.canal")
        self.assertEqual(tiktok_bridge.normalize_username("meu_canal"), "meu_canal")

    def test_normalizes_tiktok_urls(self):
        self.assertEqual(
            tiktok_bridge.normalize_username("https://www.tiktok.com/@canal/live"),
            "canal",
        )

    def test_rejects_invalid_values(self):
        self.assertEqual(tiktok_bridge.normalize_username("https://example.com/@abc"), "")
        self.assertEqual(tiktok_bridge.normalize_username("nome com espaço"), "")
        self.assertEqual(tiktok_bridge.normalize_username(""), "")


class EventMappingTests(unittest.TestCase):
    def test_extracts_user_name_and_avatar(self):
        image = SimpleNamespace(url_list=["https://cdn.example/avatar.webp"])
        user = SimpleNamespace(
            nickname="Pessoa",
            display_id="pessoa",
            unique_id="pessoa",
            id=123,
            avatar_thumb=image,
        )
        self.assertEqual(tiktok_bridge.user_name(user), "Pessoa")
        self.assertEqual(tiktok_bridge.avatar_url(user), "https://cdn.example/avatar.webp")

    def test_like_without_user_is_attributed_to_crowd_not_a_fake_person(self):
        event = SimpleNamespace(user=None, count=23)
        payload = tiktok_bridge.like_event_payload(event)
        self.assertEqual(payload["name"], tiktok_bridge.TORCIDA)
        self.assertEqual(payload["count"], 23)
        self.assertEqual(payload["avatar"], "")

    def test_like_count_is_bounded(self):
        event = SimpleNamespace(user=None, count=10000)
        self.assertEqual(tiktok_bridge.like_event_payload(event)["count"], 100)

    def test_gift_streak_intermediate_events_are_ignored(self):
        gift = SimpleNamespace(name="Rosa")
        event = SimpleNamespace(user=SimpleNamespace(nickname="Pessoa"), gift=gift, streaking=True)
        self.assertIsNone(tiktok_bridge.gift_payload(event))

    def test_final_gift_event_is_mapped(self):
        gift = SimpleNamespace(name="Rosa")
        user = SimpleNamespace(nickname="Pessoa", avatar_thumb=None)
        event = SimpleNamespace(user=user, gift=gift, streaking=False, repeat_count=3)
        payload = tiktok_bridge.gift_payload(event)
        self.assertEqual(payload["type"], "gift")
        self.assertEqual(payload["name"], "Pessoa")
        self.assertEqual(payload["raw"], "Rosa")
        self.assertEqual(payload["count"], 3)


if __name__ == "__main__":
    unittest.main()
