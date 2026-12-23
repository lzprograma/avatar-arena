import json
import os
import socket
import tempfile
import unittest
import urllib.request
from pathlib import Path

import launch


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class UsernameTests(unittest.TestCase):
    def test_accepts_handle_with_or_without_at(self):
        self.assertEqual(launch.normalize_tiktok_username("@canal.teste"), "canal.teste")
        self.assertEqual(launch.normalize_tiktok_username("canal_teste"), "canal_teste")

    def test_accepts_tiktok_profile_and_live_urls(self):
        self.assertEqual(
            launch.normalize_tiktok_username("https://www.tiktok.com/@canal/live"),
            "canal",
        )
        self.assertEqual(
            launch.normalize_tiktok_username("https://tiktok.com/@canal.teste"),
            "canal.teste",
        )

    def test_rejects_invalid_handles_and_other_domains(self):
        self.assertEqual(launch.normalize_tiktok_username(""), "")
        self.assertEqual(launch.normalize_tiktok_username("https://example.com/@abc"), "")
        self.assertEqual(launch.normalize_tiktok_username("nome com espaço"), "")
        self.assertEqual(launch.normalize_tiktok_username("@"), "")


class WindowSizeTests(unittest.TestCase):
    def test_landscape_fits_work_area(self):
        width, height = launch.window_size(1920, 1080, "landscape")
        self.assertLessEqual(width, 1920)
        self.assertLessEqual(height, 1080)
        self.assertGreater(width, height)

    def test_portrait_fits_work_area(self):
        width, height = launch.window_size(1920, 1080, "portrait")
        self.assertLessEqual(width, 1920)
        self.assertLessEqual(height, 1080)
        self.assertGreater(height, width)

    def test_small_screen_keeps_usable_portrait(self):
        width, height = launch.window_size(1024, 600, "portrait-1080p")
        self.assertLessEqual(width, 1024)
        self.assertLessEqual(height, 600)
        self.assertGreater(height, width)

    def test_headless_sizes_keep_orientation(self):
        for area in ((1280, 800), (1024, 768), (800, 600), (640, 480)):
            landscape = launch.window_size(*area, "landscape")
            portrait = launch.window_size(*area, "portrait")
            self.assertGreater(landscape[0], landscape[1], area)
            self.assertGreater(portrait[1], portrait[0], area)


class DependencyAndBridgeTests(unittest.TestCase):
    def test_dependency_status_has_expected_fields(self):
        status = launch.dependencies_status()
        self.assertIn("tiktokLiveInstalled", status)
        self.assertIn("websocketsInstalled", status)
        self.assertIn("ready", status)

    def test_start_bridge_rejects_invalid_username(self):
        result = launch.start_bridge("not a handle")
        self.assertFalse(result["ok"])
        self.assertIn("@", result["error"])

    def test_bridge_status_reports_local_websocket(self):
        original = launch.listening
        try:
            launch.listening = lambda port, host="127.0.0.1", timeout=0.25: port == launch.BRIDGE_PORT
            status = launch.bridge_status()
            self.assertTrue(status["ok"])
            self.assertEqual(status["url"], "ws://127.0.0.1:8765")
        finally:
            launch.listening = original

    def test_stop_bridge_is_safe_when_idle(self):
        original_proc, original_name = launch.BRIDGE_PROC, launch.BRIDGE_USERNAME
        try:
            launch.BRIDGE_PROC = None
            launch.BRIDGE_USERNAME = ""
            self.assertTrue(launch.stop_bridge()["ok"])
        finally:
            launch.BRIDGE_PROC, launch.BRIDGE_USERNAME = original_proc, original_name


class HttpServerTests(unittest.TestCase):
    def test_server_health_and_bridge_status(self):
        port = free_port()
        url, server = launch.ensure_server(port)
        try:
            with urllib.request.urlopen(url + "__health", timeout=5) as response:
                self.assertEqual(json.load(response)["app"], "avatar-arena")
            with urllib.request.urlopen(url + "__bridge-status", timeout=5) as response:
                payload = json.load(response)
            self.assertIn("dependencies", payload)
            self.assertEqual(payload["port"], launch.BRIDGE_PORT)
        finally:
            if server:
                server.shutdown()
                server.server_close()

    def test_serves_index_as_html(self):
        port = free_port()
        url, server = launch.ensure_server(port)
        try:
            with urllib.request.urlopen(url + "index.html", timeout=5) as response:
                self.assertIn("text/html", response.headers.get("Content-Type", ""))
                body = response.read(2000).decode("utf-8", "replace")
            self.assertIn("TikTok LIVE", body)
            self.assertIn("pt-BR", body)
        finally:
            if server:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
