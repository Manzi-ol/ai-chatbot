import unittest

from app import app, detect_intent, safe_math


class MathTests(unittest.TestCase):
    def test_basic_arithmetic(self):
        self.assertEqual(safe_math("2 + 2"), 4)
        self.assertEqual(safe_math("12 * (3 + 1)"), 48)
        self.assertEqual(safe_math("2 ^ 5"), 32)

    def test_rejects_names_and_calls(self):
        with self.assertRaises(ValueError):
            safe_math("__import__('os').system('echo hi')")
        with self.assertRaises(ValueError):
            safe_math("x + 1")


class IntentTests(unittest.TestCase):
    def test_detects_intents(self):
        self.assertEqual(detect_intent("hello there"), "greeting")
        self.assertEqual(detect_intent("what can you do?"), "help")
        self.assertEqual(detect_intent("12 * 4"), "math")
        self.assertEqual(detect_intent("what time is it?"), "time")
        self.assertEqual(detect_intent("tell me a joke"), "unknown")

    def test_empty_message(self):
        self.assertEqual(detect_intent("   "), "empty")


class ChatApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def post(self, message):
        return self.client.post("/api/chat", json={"message": message})

    def test_index_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Offline AI Chatbot", response.data)

    def test_greeting(self):
        data = self.post("hello").get_json()
        self.assertEqual(data["intent"], "greeting")
        self.assertEqual(data["source"], "offline")
        self.assertIn("Hello", data["reply"])

    def test_help(self):
        data = self.post("help").get_json()
        self.assertEqual(data["intent"], "help")
        self.assertIn("math", data["reply"])

    def test_math(self):
        data = self.post("what is 12 * (3 + 1)?").get_json()
        self.assertEqual(data["intent"], "math")
        self.assertIn("48", data["reply"])

    def test_time(self):
        data = self.post("what time is it?").get_json()
        self.assertEqual(data["intent"], "time")
        self.assertIn("local time", data["reply"])

    def test_unknown_falls_back_offline(self):
        data = self.post("write me a poem about the sea").get_json()
        self.assertEqual(data["intent"], "unknown")
        self.assertEqual(data["source"], "offline")
        self.assertIn("offline", data["reply"])

    def test_missing_message_is_400(self):
        response = self.client.post("/api/chat", json={})
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()