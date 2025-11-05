#!/usr/bin/env python3
"""
Unit tests for MQTT client functionality.
"""

import unittest
import time
import queue
import threading
from mqtt_client import BaseMQTTClient, MQTTPublisher, MQTTSubscriber
from config_manager import config_manager

class TestBaseMQTTClient(unittest.TestCase):
    """Test base MQTT client functionality."""
    
    def setUp(self):
        """Set up test environment."""
        self.client = BaseMQTTClient("test_base_client")
    
    def tearDown(self):
        """Clean up test environment."""
        if self.client.is_connected():
            self.client.disconnect()
        time.sleep(0.5)
    
    def test_client_initialization(self):
        """Test client initialization."""
        self.assertIsNotNone(self.client.client)
        self.assertEqual(self.client.client_id, "test_base_client")
        self.assertFalse(self.client.is_connected())
    
    def test_connection_to_broker(self):
        """Test connection to MQTT broker."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        success = self.client.connect_to_broker()
        self.assertTrue(success, "Failed to connect to broker")
        self.assertTrue(self.client.is_connected())
    
    def test_connection_callbacks(self):
        """Test connection callback functionality."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        callback_called = threading.Event()
        
        def connection_callback():
            callback_called.set()
        
        self.client.add_connection_callback(connection_callback)
        success = self.client.connect_to_broker()
        
        self.assertTrue(success)
        self.assertTrue(callback_called.wait(timeout=5), "Connection callback not called")
    
    def test_disconnection(self):
        """Test disconnection from broker."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        success = self.client.connect_to_broker()
        self.assertTrue(success)
        
        self.client.disconnect()
        self.assertFalse(self.client.is_connected())

class TestMQTTPublisher(unittest.TestCase):
    """Test MQTT publisher functionality."""
    
    def setUp(self):
        """Set up test environment."""
        self.publisher = MQTTPublisher("test_publisher")
        self.test_hashtag = "test_pub"
    
    def tearDown(self):
        """Clean up test environment."""
        if self.publisher.is_connected():
            self.publisher.disconnect()
        time.sleep(0.5)
    
    def test_publisher_initialization(self):
        """Test publisher initialization."""
        self.assertIsNotNone(self.publisher.client)
        self.assertEqual(self.publisher.client_id, "test_publisher")
        self.assertFalse(self.publisher.is_connected())
    
    def test_message_validation(self):
        """Test message validation."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        success = self.publisher.connect_to_broker()
        self.assertTrue(success)
        
        # Test empty username
        result = self.publisher.publish_tweet("", "test message", self.test_hashtag)
        self.assertFalse(result, "Should reject empty username")
        
        # Test empty message
        result = self.publisher.publish_tweet("testuser", "", self.test_hashtag)
        self.assertFalse(result, "Should reject empty message")
        
        # Test empty hashtag
        result = self.publisher.publish_tweet("testuser", "test message", "")
        self.assertFalse(result, "Should reject empty hashtag")
        
        # Test valid message
        result = self.publisher.publish_tweet("testuser", "test message", self.test_hashtag)
        self.assertTrue(result, "Should accept valid message")
    
    def test_message_formatting(self):
        """Test message formatting."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        success = self.publisher.connect_to_broker()
        self.assertTrue(success)
        
        # Create a subscriber to verify message format
        subscriber = MQTTSubscriber("test_format_sub")
        success = subscriber.connect_to_broker()
        self.assertTrue(success)
        
        received_messages = queue.Queue()
        
        def message_callback(topic, message):
            received_messages.put((topic, message))
        
        subscriber.add_message_callback(message_callback)
        success = subscriber.subscribe_to_hashtag(self.test_hashtag)
        self.assertTrue(success)
        
        time.sleep(1)  # Wait for subscription
        
        # Publish test message
        username = "testuser"
        message = "Hello world!"
        success = self.publisher.publish_tweet(username, message, self.test_hashtag)
        self.assertTrue(success)
        
        time.sleep(1)  # Wait for delivery
        
        # Verify message format
        self.assertFalse(received_messages.empty(), "No message received")
        topic, received_message = received_messages.get()
        
        expected_format = f"{username}: {message}"
        self.assertEqual(received_message, expected_format, 
                        f"Message format incorrect. Expected: '{expected_format}', Got: '{received_message}'")
        
        subscriber.disconnect()
    
    def test_publish_callback(self):
        """Test publish callback functionality."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        success = self.publisher.connect_to_broker()
        self.assertTrue(success)
        
        callback_called = threading.Event()
        
        def publish_callback(mid):
            callback_called.set()
        
        self.publisher.add_publish_callback(publish_callback)
        
        success = self.publisher.publish_tweet("testuser", "test message", self.test_hashtag)
        self.assertTrue(success)
        
        self.assertTrue(callback_called.wait(timeout=5), "Publish callback not called")

class TestMQTTSubscriber(unittest.TestCase):
    """Test MQTT subscriber functionality."""
    
    def setUp(self):
        """Set up test environment."""
        self.subscriber = MQTTSubscriber("test_subscriber")
        self.test_hashtag = "test_sub"
    
    def tearDown(self):
        """Clean up test environment."""
        if self.subscriber.is_connected():
            self.subscriber.disconnect()
        time.sleep(0.5)
    
    def test_subscriber_initialization(self):
        """Test subscriber initialization."""
        self.assertIsNotNone(self.subscriber.client)
        self.assertEqual(self.subscriber.client_id, "test_subscriber")
        self.assertFalse(self.subscriber.is_connected())
        self.assertEqual(len(self.subscriber.get_active_subscriptions()), 0)
    
    def test_hashtag_validation(self):
        """Test hashtag validation."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        success = self.subscriber.connect_to_broker()
        self.assertTrue(success)
        
        # Test empty hashtag
        result = self.subscriber.subscribe_to_hashtag("")
        self.assertFalse(result, "Should reject empty hashtag")
        
        # Test hashtag with spaces
        result = self.subscriber.subscribe_to_hashtag("test hashtag")
        self.assertFalse(result, "Should reject hashtag with spaces")
        
        # Test valid hashtag
        result = self.subscriber.subscribe_to_hashtag(self.test_hashtag)
        self.assertTrue(result, "Should accept valid hashtag")
    
    def test_subscription_management(self):
        """Test subscription and unsubscription."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        success = self.subscriber.connect_to_broker()
        self.assertTrue(success)
        
        # Test subscription
        result = self.subscriber.subscribe_to_hashtag(self.test_hashtag)
        self.assertTrue(result)
        self.assertIn(self.test_hashtag, self.subscriber.get_active_subscriptions())
        
        # Test duplicate subscription
        result = self.subscriber.subscribe_to_hashtag(self.test_hashtag)
        self.assertTrue(result)  # Should still succeed
        self.assertEqual(len(self.subscriber.get_active_subscriptions()), 1)
        
        # Test unsubscription
        result = self.subscriber.unsubscribe_from_hashtag(self.test_hashtag)
        self.assertTrue(result)
        self.assertNotIn(self.test_hashtag, self.subscriber.get_active_subscriptions())
    
    def test_message_reception(self):
        """Test message reception."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        success = self.subscriber.connect_to_broker()
        self.assertTrue(success)
        
        received_messages = queue.Queue()
        
        def message_callback(topic, message):
            received_messages.put((topic, message))
        
        self.subscriber.add_message_callback(message_callback)
        
        # Subscribe to hashtag
        success = self.subscriber.subscribe_to_hashtag(self.test_hashtag)
        self.assertTrue(success)
        
        time.sleep(1)  # Wait for subscription
        
        # Create publisher and send message
        publisher = MQTTPublisher("test_msg_pub")
        success = publisher.connect_to_broker()
        self.assertTrue(success)
        
        test_message = "Test message reception"
        success = publisher.publish_tweet("testuser", test_message, self.test_hashtag)
        self.assertTrue(success)
        
        time.sleep(1)  # Wait for delivery
        
        # Verify message received
        self.assertFalse(received_messages.empty(), "No message received")
        topic, message = received_messages.get()
        
        self.assertEqual(topic, self.test_hashtag)
        self.assertIn(test_message, message)
        
        publisher.disconnect()
    
    def test_multiple_subscriptions(self):
        """Test multiple hashtag subscriptions."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        success = self.subscriber.connect_to_broker()
        self.assertTrue(success)
        
        hashtags = ["test1", "test2", "test3"]
        
        # Subscribe to multiple hashtags
        for hashtag in hashtags:
            success = self.subscriber.subscribe_to_hashtag(hashtag)
            self.assertTrue(success)
        
        # Verify all subscriptions
        active_subs = self.subscriber.get_active_subscriptions()
        for hashtag in hashtags:
            self.assertIn(hashtag, active_subs)
        
        # Unsubscribe from one hashtag
        success = self.subscriber.unsubscribe_from_hashtag(hashtags[0])
        self.assertTrue(success)
        
        # Verify remaining subscriptions
        active_subs = self.subscriber.get_active_subscriptions()
        self.assertNotIn(hashtags[0], active_subs)
        self.assertIn(hashtags[1], active_subs)
        self.assertIn(hashtags[2], active_subs)

def run_core_tests():
    """Run core functionality tests."""
    print("MQTT Core Functionality Testing")
    print("===============================")
    
    # Test broker connection first
    if not config_manager.test_broker_connection():
        print("✗ Cannot connect to MQTT broker. Skipping tests.")
        print(f"  Please ensure broker is running at {config_manager.get('broker', 'host')}:{config_manager.get('broker', 'port')}")
        return False
    
    print("✓ Broker connection successful")
    print()
    
    # Run tests
    test_classes = [TestBaseMQTTClient, TestMQTTPublisher, TestMQTTSubscriber]
    
    overall_success = True
    for test_class in test_classes:
        print(f"Running {test_class.__name__}...")
        suite = unittest.TestLoader().loadTestsFromTestCase(test_class)
        runner = unittest.TextTestRunner(verbosity=1)
        result = runner.run(suite)
        
        if not result.wasSuccessful():
            overall_success = False
        print()
    
    return overall_success

if __name__ == "__main__":
    success = run_core_tests()
    exit(0 if success else 1)