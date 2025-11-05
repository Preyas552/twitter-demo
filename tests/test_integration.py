#!/usr/bin/env python3
"""
Integration tests for MQTT Twitter-like Pub-Sub System.
Tests end-to-end message flow and system integration.
"""

import unittest
import time
import queue
import threading
from mqtt_client import MQTTPublisher, MQTTSubscriber
from config_manager import config_manager

class TestIntegration(unittest.TestCase):
    """Test system integration scenarios."""
    
    def setUp(self):
        """Set up test environment."""
        self.publisher = None
        self.subscriber = None
        self.received_messages = queue.Queue()
    
    def tearDown(self):
        """Clean up test environment."""
        if self.publisher and self.publisher.is_connected():
            self.publisher.disconnect()
        if self.subscriber and self.subscriber.is_connected():
            self.subscriber.disconnect()
        time.sleep(1)
    
    def create_publisher_subscriber_pair(self, hashtag: str):
        """Create and connect a publisher-subscriber pair."""
        # Create publisher
        self.publisher = MQTTPublisher("integration_pub")
        pub_success = self.publisher.connect_to_broker()
        self.assertTrue(pub_success, "Failed to connect publisher")
        
        # Create subscriber
        self.subscriber = MQTTSubscriber("integration_sub")
        
        def message_callback(topic, message):
            self.received_messages.put((topic, message))
        
        self.subscriber.add_message_callback(message_callback)
        sub_success = self.subscriber.connect_to_broker()
        self.assertTrue(sub_success, "Failed to connect subscriber")
        
        # Subscribe to hashtag
        success = self.subscriber.subscribe_to_hashtag(hashtag)
        self.assertTrue(success, f"Failed to subscribe to {hashtag}")
        
        # Wait for subscription to be established
        time.sleep(2)
    
    def test_end_to_end_message_flow(self):
        """Test complete message flow from publisher to subscriber."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        print("Testing: End-to-end message flow")
        
        hashtag = "integration_test"
        self.create_publisher_subscriber_pair(hashtag)
        
        # Test data
        test_cases = [
            ("alice", "Hello world!", hashtag),
            ("bob", "Testing MQTT system", hashtag),
            ("charlie", "Real-time messaging works!", hashtag)
        ]
        
        # Publish messages
        for username, message, tag in test_cases:
            success = self.publisher.publish_tweet(username, message, tag)
            self.assertTrue(success, f"Failed to publish message from {username}")
            time.sleep(0.5)  # Small delay between messages
        
        # Wait for message delivery
        time.sleep(2)
        
        # Verify all messages received
        received_count = 0
        received_messages = []
        
        while not self.received_messages.empty():
            topic, message = self.received_messages.get()
            received_messages.append((topic, message))
            received_count += 1
        
        self.assertEqual(received_count, len(test_cases), 
                        f"Expected {len(test_cases)} messages, got {received_count}")
        
        # Verify message content and format
        for i, (username, original_message, _) in enumerate(test_cases):
            topic, received_message = received_messages[i]
            self.assertEqual(topic, hashtag)
            
            expected_format = f"{username}: {original_message}"
            self.assertEqual(received_message, expected_format,
                           f"Message format incorrect for message {i+1}")
        
        print(f"✓ Successfully delivered {len(test_cases)} messages end-to-end")
    
    def test_hashtag_topic_consistency(self):
        """Test hashtag topic naming consistency."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        print("Testing: Hashtag topic consistency")
        
        # Test different hashtag formats
        test_hashtags = [
            ("python", "python"),      # Normal hashtag
            ("#javascript", "javascript"),  # With # prefix
            ("  coding  ", "coding"),   # With spaces
        ]
        
        for input_hashtag, expected_topic in test_hashtags:
            # Clear previous messages
            while not self.received_messages.empty():
                self.received_messages.get()
            
            self.create_publisher_subscriber_pair(input_hashtag)
            
            # Publish message
            success = self.publisher.publish_tweet("testuser", "Topic test", input_hashtag)
            self.assertTrue(success, f"Failed to publish to hashtag: {input_hashtag}")
            
            time.sleep(2)
            
            # Verify topic consistency
            self.assertFalse(self.received_messages.empty(), 
                           f"No message received for hashtag: {input_hashtag}")
            
            topic, message = self.received_messages.get()
            self.assertEqual(topic, expected_topic,
                           f"Topic mismatch for hashtag '{input_hashtag}': expected '{expected_topic}', got '{topic}'")
            
            # Clean up for next iteration
            self.tearDown()
        
        print("✓ Hashtag topic naming is consistent")
    
    def test_connection_recovery(self):
        """Test connection recovery after disconnection."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        print("Testing: Connection recovery")
        
        hashtag = "recovery_test"
        self.create_publisher_subscriber_pair(hashtag)
        
        # Publish initial message
        success = self.publisher.publish_tweet("user1", "Before disconnect", hashtag)
        self.assertTrue(success)
        time.sleep(1)
        
        # Verify initial message received
        self.assertFalse(self.received_messages.empty())
        self.received_messages.get()  # Clear the message
        
        # Simulate disconnection by manually disconnecting
        self.publisher.disconnect()
        self.subscriber.disconnect()
        
        # Wait a moment
        time.sleep(2)
        
        # Reconnect
        pub_success = self.publisher.connect_to_broker()
        sub_success = self.subscriber.connect_to_broker()
        
        self.assertTrue(pub_success, "Failed to reconnect publisher")
        self.assertTrue(sub_success, "Failed to reconnect subscriber")
        
        # Re-subscribe
        success = self.subscriber.subscribe_to_hashtag(hashtag)
        self.assertTrue(success, "Failed to re-subscribe after reconnection")
        
        time.sleep(2)  # Wait for subscription
        
        # Publish message after reconnection
        success = self.publisher.publish_tweet("user2", "After reconnect", hashtag)
        self.assertTrue(success, "Failed to publish after reconnection")
        
        time.sleep(2)
        
        # Verify message received after reconnection
        self.assertFalse(self.received_messages.empty(), 
                        "No message received after reconnection")
        
        topic, message = self.received_messages.get()
        self.assertEqual(topic, hashtag)
        self.assertIn("After reconnect", message)
        
        print("✓ Connection recovery successful")
    
    def test_message_ordering(self):
        """Test message ordering and delivery."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        print("Testing: Message ordering")
        
        hashtag = "ordering_test"
        self.create_publisher_subscriber_pair(hashtag)
        
        # Publish messages in sequence
        num_messages = 5
        for i in range(num_messages):
            message = f"Message {i+1}"
            success = self.publisher.publish_tweet("testuser", message, hashtag)
            self.assertTrue(success, f"Failed to publish message {i+1}")
            time.sleep(0.1)  # Small delay to ensure ordering
        
        # Wait for all messages
        time.sleep(2)
        
        # Collect received messages
        received_messages = []
        while not self.received_messages.empty():
            topic, message = self.received_messages.get()
            received_messages.append(message)
        
        self.assertEqual(len(received_messages), num_messages,
                        f"Expected {num_messages} messages, got {len(received_messages)}")
        
        # Verify message order (messages should be received in order)
        for i in range(num_messages):
            expected_content = f"Message {i+1}"
            self.assertIn(expected_content, received_messages[i],
                         f"Message {i+1} not in expected position")
        
        print(f"✓ All {num_messages} messages received in correct order")
    
    def test_special_characters_in_messages(self):
        """Test handling of special characters in messages."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        print("Testing: Special characters in messages")
        
        hashtag = "special_chars"
        self.create_publisher_subscriber_pair(hashtag)
        
        # Test messages with special characters
        special_messages = [
            "Hello with émojis! 🚀🎉",
            "Unicode test: αβγδε",
            "Symbols: !@#$%^&*()",
            "Quotes: 'single' and \"double\"",
            "Newlines and\ttabs",
        ]
        
        for i, message in enumerate(special_messages):
            success = self.publisher.publish_tweet(f"user{i+1}", message, hashtag)
            self.assertTrue(success, f"Failed to publish message with special chars: {message}")
            time.sleep(0.5)
        
        time.sleep(2)
        
        # Verify all messages received correctly
        received_count = 0
        while not self.received_messages.empty():
            topic, received_message = self.received_messages.get()
            self.assertEqual(topic, hashtag)
            
            # Find which original message this corresponds to
            found = False
            for original in special_messages:
                if original in received_message:
                    found = True
                    break
            
            self.assertTrue(found, f"Original message not found in received: {received_message}")
            received_count += 1
        
        self.assertEqual(received_count, len(special_messages),
                        f"Expected {len(special_messages)} messages, got {received_count}")
        
        print(f"✓ All {len(special_messages)} messages with special characters handled correctly")

def run_integration_tests():
    """Run integration tests."""
    print("MQTT Integration Testing")
    print("=======================")
    
    # Test broker connection first
    if not config_manager.test_broker_connection():
        print("✗ Cannot connect to MQTT broker. Skipping tests.")
        print(f"  Please ensure broker is running at {config_manager.get('broker', 'host')}:{config_manager.get('broker', 'port')}")
        return False
    
    print("✓ Broker connection successful")
    print()
    
    # Run tests
    suite = unittest.TestLoader().loadTestsFromTestCase(TestIntegration)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()

if __name__ == "__main__":
    success = run_integration_tests()
    exit(0 if success else 1)