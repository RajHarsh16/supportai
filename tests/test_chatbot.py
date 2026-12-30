import unittest
from nlp_engine.analyzer import analyze_message
from ai_engine.responder import generate_support_reply
from database.db import initialize_database


class TestEcommerceSupportChatbot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        initialize_database()

    def test_greeting_intent(self):
        res = analyze_message("Hello there!")
        self.assertEqual(res["intent"], "greeting")

    def test_order_entity_extraction(self):
        res1 = analyze_message("Where is my order ORD1001?")
        self.assertEqual(res1["intent"], "order_status")
        self.assertEqual(res1["entities"]["order_code"], "ORD1001")

        res2 = analyze_message("where is my order number 1005")
        self.assertEqual(res2["intent"], "order_status")
        self.assertEqual(res2["entities"]["order_code"], "ORD1005")

    def test_valid_and_invalid_order_lookup(self):
        valid_msg = "Check ORD1001"
        reply_valid = generate_support_reply(valid_msg, analyze_message(valid_msg), [], "Raj")
        self.assertIn("ORD1001", reply_valid)
        self.assertIn("Shipped", reply_valid)

        invalid_msg = "where is my order number 9999"
        reply_invalid = generate_support_reply(invalid_msg, analyze_message(invalid_msg), [], "Raj")
        self.assertIn("couldn't find order ORD9999", reply_invalid)

    def test_ticket_escalation(self):
        msg = "I need to talk to a human agent"
        reply = generate_support_reply(msg, analyze_message(msg), [], "Raj")
        self.assertIn("Support Ticket #", reply)


if __name__ == "__main__":
    unittest.main()
