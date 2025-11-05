#!/usr/bin/env python3
"""
Multi-client testing scenarios for MQTT Twitter-like Pub-Sub System.
Tests multiple publisher and subscriber instances.
"""

import unittest
import threading
import time
import queue
from mqtt_client import MQTTPublisher, MQTTSubscriber
from config_manager import config_manager

class TestMultiClient(unittest.TestCase):
    """Test multi-client scenarios."""
    
    def setUp(self):
        """Set up test environment."""
        self.test_hashtag = "test_multi"
        self.publishers = []
        self.subscribers = []
        self.received_messages = queue.Queue()
        
    def tearDown(self):
        """Clean up test environment."""
        # Disconnect all clients
        for pub in self.publishers:
            if pub.is_connected():
                pub.disconnect()
        
        for sub in self.subscribers:
            if sub.is_connected():
                sub.disconnect()
        
        # Wait a bit for cleanup
        time.sleep(1)
    
    def create_publisher(self, client_id: str) -> MQTTPublisher:
        """Create and connect a publisher client."""
        publisher = MQTTPublisher(client_id)
        success = publisher.connect_to_broker()
        self.assertTrue(success, f"Failed to connect publisher {client_id}")
        self.publishers.append(publisher)
        return publisher
    
    def create_subscriber(self, client_id: str) -> MQTTSubscriber:
        """Create and connect a subscriber client."""
        subscriber = MQTTSubscriber(client_id)
        
        # Add message callback to collect received messages
        def message_callback(topic, message):
            self.received_messages.put((topic, message, client_id))
        
        subscriber.add_message_callback(message_callback)
        
        success = subscriber.connect_to_broker()
        self.assertTrue(success, f"Failed to connect subscriber {client_id}")
        self.subscribers.append(subscriber)
        return subscriber
    
    def test_single_publisher_multiple_subscribers(self):
        """Test one publisher sending to multiple subscribers."""
        print("Testing: Single publisher, multiple subscribers")
        
        # Create one publisher
        publisher = self.create_publisher("test_pub_1")
        
        # Create multiple subscribers
        num_subscribers = 3
        subscribers = []
        for i in range(num_subscribers):
            sub = self.create_subscriber(f"test_sub_{i+1}")
            success = sub.subscribe_to_hashtag(self.test_hashtag)
            self.assertTrue(success, f"Failed to subscribe subscriber {i+1}")
            subscribers.append(sub)
        
        # Wait for subscriptions to be established
        time.sleep(2)
        
        # Publish a test message
        test_message = "Hello from single publisher!"
        success = publisher.publish_tweet("testuser", test_message, self.test_hashtag)
        self.assertTrue(success, "Failed to publish message")
        
        # Wait for message delivery
        time.sleep(2)
        
        # Verify all subscribers received the message
        received_count = 0
        received_by = set()
        
        while not self.received_messages.empty():
            topic, message, subscriber_id = self.received_messages.get()
            if topic == self.test_hashtag and test_message in message:
                received_count += 1
                received_by.add(subscriber_id)
        
        self.assertEqual(received_count, num_subscribers, 
                        f"Expected {num_subscribers} messages, got {received_count}")
        self.assertEqual(len(received_by), num_subscribers,
                        f"Not all subscribers received the message: {received_by}")
        
        print(f"✓ Message delivered to all {num_subscribers} subscribers")
    
    def test_multiple_publishers_single_subscriber(self):
        """Test multiple publishers sending to one subscriber."""
        print("Testing: Multiple publishers, single subscriber")
        
        # Create multiple publishers
        num_publishers = 3
        publishers = []
        for i in range(num_publishers):
            pub = self.create_publisher(f"test_pub_{i+1}")
            publishers.append(pub)
        
        # Create one subscriber
        subscriber = self.create_subscriber("test_sub_1")
        success = subscriber.subscribe_to_hashtag(self.test_hashtag)
        self.assertTrue(success, "Failed to subscribe")
        
        # Wait for subscription to be established
        time.sleep(2)
        
        # Publish messages from all publishers
        test_messages = []
        for i, pub in enumerate(publishers):
            message = f"Message from publisher {i+1}"
            success = pub.publish_tweet(f"user{i+1}", message, self.test_hashtag)
            self.assertTrue(success, f"Failed to publish from publisher {i+1}")
            test_messages.append(message)
        
        # Wait for message delivery
        time.sleep(3)
        
        # Verify subscriber received all messages
        received_messages = []
        while not self.received_messages.empty():
            topic, message, subscriber_id = self.received_messages.get()
            if topic == self.test_hashtag:
                received_messages.append(message)
        
        self.assertEqual(len(received_messages), num_publishers,
                        f"Expected {num_publishers} messages, got {len(received_messages)}")
        
        # Verify all test messages were received
        for test_msg in test_messages:
            found = any(test_msg in received_msg for received_msg in received_messages)
            self.assertTrue(found, f"Test message '{test_msg}' not found in received messages")
        
        print(f"✓ Received all {num_publishers} messages from different publishers")
    
    def test_multiple_publishers_multiple_subscribers(self):
        """Test multiple publishers and multiple subscribers."""
        print("Testing: Multiple publishers, multiple subscribers")
        
        # Create multiple publishers
        num_publishers = 2
        publishers = []
        for i in range(num_publishers):
            pub = self.create_publisher(f"test_pub_{i+1}")
            publishers.append(pub)
        
        # Create multiple subscribers
        num_subscribers = 2
        subscribers = []
        for i in range(num_subscribers):
            sub = self.create_subscriber(f"test_sub_{i+1}")
            success = sub.subscribe_to_hashtag(self.test_hashtag)
            self.assertTrue(success, f"Failed to subscribe subscriber {i+1}")
            subscribers.append(sub)
        
        # Wait for subscriptions to be established
        time.sleep(2)
        
        # Publish messages from all publishers
        total_messages = 0
        for i, pub in enumerate(publishers):
            for j in range(2):  # Each publisher sends 2 messages
                message = f"Message {j+1} from publisher {i+1}"
                success = pub.publish_tweet(f"user{i+1}", message, self.test_hashtag)
                self.assertTrue(success, f"Failed to publish message {j+1} from publisher {i+1}")
                total_messages += 1
        
        # Wait for message delivery
        time.sleep(3)
        
        # Verify all subscribers received all messages
        expected_total_received = total_messages * num_subscribers
        actual_received = 0
        
        while not self.received_messages.empty():
            topic, message, subscriber_id = self.received_messages.get()
            if topic == self.test_hashtag:
                actual_received += 1
        
        self.assertEqual(actual_received, expected_total_received,
                        f"Expected {expected_total_received} total messages, got {actual_received}")
        
        print(f"✓ All {num_subscribers} subscribers received all {total_messages} messages")
    
    def test_concurrent_publishing(self):
        """Test concurrent publishing from multiple threads."""
        print("Testing: Concurrent publishing")
        
        # Create publisher
        publisher = self.create_publisher("test_pub_concurrent")
        
        # Create subscriber
        subscriber = self.create_subscriber("test_sub_concurrent")
        success = subscriber.subscribe_to_hashtag(self.test_hashtag)
        self.assertTrue(success, "Failed to subscribe")
        
        # Wait for subscription
        time.sleep(2)
        
        # Publish messages concurrently
        num_threads = 5
        messages_per_thread = 3
        
        def publish_messages(thread_id):
            for i in range(messages_per_thread):
                message = f"Concurrent message {i+1} from thread {thread_id}"
                publisher.publish_tweet(f"thread{thread_id}", message, self.test_hashtag)
                time.sleep(0.1)  # Small delay between messages
        
        # Start concurrent publishing threads
        threads = []
        for i in range(num_threads):
            thread = threading.Thread(target=publish_messages, args=(i+1,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Wait for message delivery
        time.sleep(3)
        
        # Count received messages
        received_count = 0
        while not self.received_messages.empty():
            topic, message, subscriber_id = self.received_messages.get()
            if topic == self.test_hashtag:
                received_count += 1
        
        expected_count = num_threads * messages_per_thread
        self.assertEqual(received_count, expected_count,
                        f"Expected {expected_count} messages, got {received_count}")
        
        print(f"✓ Successfully handled {expected_count} concurrent messages")

def run_multi_client_tests():
    """Run multi-client tests with proper setup."""
    print("MQTT Multi-Client Testing")
    print("========================")
    
    # Test broker connection first
    if not config_manager.test_broker_connection():
        print("✗ Cannot connect to MQTT broker. Skipping tests.")
        print(f"  Please ensure broker is running at {config_manager.get('broker', 'host')}:{config_manager.get('broker', 'port')}")
        return False
    
    print("✓ Broker connection successful")
    print()
    
    # Run tests
    suite = unittest.TestLoader().loadTestsFromTestCase(TestMultiClient)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()

if __name__ == "__main__":
    success = run_multi_client_tests()
    exit(0 if success else 1)