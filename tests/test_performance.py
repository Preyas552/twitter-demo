#!/usr/bin/env python3
"""
Performance and load testing for MQTT Twitter-like Pub-Sub System.
"""

import unittest
import time
import threading
import queue
import statistics
import psutil
import os
from mqtt_client import MQTTPublisher, MQTTSubscriber
from config_manager import config_manager

class TestPerformance(unittest.TestCase):
    """Test system performance under various loads."""
    
    def setUp(self):
        """Set up test environment."""
        self.publishers = []
        self.subscribers = []
        self.received_messages = queue.Queue()
        self.performance_data = {}
    
    def tearDown(self):
        """Clean up test environment."""
        # Disconnect all clients
        for pub in self.publishers:
            if pub.is_connected():
                pub.disconnect()
        
        for sub in self.subscribers:
            if sub.is_connected():
                sub.disconnect()
        
        time.sleep(2)  # Allow cleanup
    
    def create_publisher(self, client_id: str) -> MQTTPublisher:
        """Create and connect a publisher."""
        publisher = MQTTPublisher(client_id)
        success = publisher.connect_to_broker()
        self.assertTrue(success, f"Failed to connect publisher {client_id}")
        self.publishers.append(publisher)
        return publisher
    
    def create_subscriber(self, client_id: str, hashtag: str) -> MQTTSubscriber:
        """Create and connect a subscriber."""
        subscriber = MQTTSubscriber(client_id)
        
        def message_callback(topic, message):
            timestamp = time.time()
            self.received_messages.put((topic, message, timestamp, client_id))
        
        subscriber.add_message_callback(message_callback)
        success = subscriber.connect_to_broker()
        self.assertTrue(success, f"Failed to connect subscriber {client_id}")
        
        success = subscriber.subscribe_to_hashtag(hashtag)
        self.assertTrue(success, f"Failed to subscribe {client_id} to {hashtag}")
        
        self.subscribers.append(subscriber)
        return subscriber
    
    def measure_memory_usage(self):
        """Measure current memory usage."""
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / 1024 / 1024  # MB
    
    def test_high_frequency_publishing(self):
        """Test high-frequency message publishing."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        print("Testing: High-frequency publishing")
        
        hashtag = "perf_high_freq"
        publisher = self.create_publisher("perf_pub_freq")
        subscriber = self.create_subscriber("perf_sub_freq", hashtag)
        
        time.sleep(2)  # Wait for subscription
        
        # Test parameters
        num_messages = 100
        target_rate = 10  # messages per second
        interval = 1.0 / target_rate
        
        # Measure publishing performance
        start_time = time.time()
        publish_times = []
        
        for i in range(num_messages):
            msg_start = time.time()
            success = publisher.publish_tweet("perfuser", f"High freq message {i+1}", hashtag)
            msg_end = time.time()
            
            self.assertTrue(success, f"Failed to publish message {i+1}")
            publish_times.append(msg_end - msg_start)
            
            # Maintain target rate
            elapsed = msg_end - msg_start
            if elapsed < interval:
                time.sleep(interval - elapsed)
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Wait for message delivery
        time.sleep(3)
        
        # Analyze results
        actual_rate = num_messages / total_time
        avg_publish_time = statistics.mean(publish_times)
        max_publish_time = max(publish_times)
        
        # Count received messages
        received_count = 0
        while not self.received_messages.empty():
            self.received_messages.get()
            received_count += 1
        
        # Performance assertions
        self.assertGreaterEqual(actual_rate, target_rate * 0.8, 
                               f"Publishing rate too low: {actual_rate:.2f} < {target_rate * 0.8:.2f}")
        self.assertLess(avg_publish_time, 0.1, 
                       f"Average publish time too high: {avg_publish_time:.3f}s")
        self.assertEqual(received_count, num_messages, 
                        f"Message loss detected: {received_count}/{num_messages}")
        
        print(f"✓ Published {num_messages} messages at {actual_rate:.2f} msg/s")
        print(f"  Average publish time: {avg_publish_time:.3f}s")
        print(f"  Max publish time: {max_publish_time:.3f}s")
        print(f"  Message delivery: {received_count}/{num_messages}")
    
    def test_concurrent_publishers_load(self):
        """Test load with multiple concurrent publishers."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        print("Testing: Concurrent publishers load")
        
        hashtag = "perf_concurrent"
        num_publishers = 5
        messages_per_publisher = 20
        
        # Create publishers
        publishers = []
        for i in range(num_publishers):
            pub = self.create_publisher(f"perf_pub_{i+1}")
            publishers.append(pub)
        
        # Create subscriber
        subscriber = self.create_subscriber("perf_sub_concurrent", hashtag)
        
        time.sleep(2)  # Wait for subscription
        
        # Measure memory before load
        memory_before = self.measure_memory_usage()
        
        # Concurrent publishing function
        def publish_messages(publisher, pub_id):
            for i in range(messages_per_publisher):
                message = f"Concurrent message {i+1} from publisher {pub_id}"
                success = publisher.publish_tweet(f"user{pub_id}", message, hashtag)
                if not success:
                    print(f"Failed to publish message {i+1} from publisher {pub_id}")
                time.sleep(0.05)  # Small delay between messages
        
        # Start concurrent publishing
        start_time = time.time()
        threads = []
        
        for i, pub in enumerate(publishers):
            thread = threading.Thread(target=publish_messages, args=(pub, i+1))
            threads.append(thread)
            thread.start()
        
        # Wait for all publishers to complete
        for thread in threads:
            thread.join()
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Wait for message delivery
        time.sleep(3)
        
        # Measure memory after load
        memory_after = self.measure_memory_usage()
        memory_increase = memory_after - memory_before
        
        # Count received messages
        received_count = 0
        while not self.received_messages.empty():
            self.received_messages.get()
            received_count += 1
        
        expected_messages = num_publishers * messages_per_publisher
        
        # Performance assertions
        self.assertEqual(received_count, expected_messages,
                        f"Message loss in concurrent test: {received_count}/{expected_messages}")
        self.assertLess(memory_increase, 50,  # Less than 50MB increase
                       f"Memory usage increased too much: {memory_increase:.2f}MB")
        
        throughput = expected_messages / total_time
        
        print(f"✓ {num_publishers} concurrent publishers sent {expected_messages} messages")
        print(f"  Total time: {total_time:.2f}s")
        print(f"  Throughput: {throughput:.2f} msg/s")
        print(f"  Memory increase: {memory_increase:.2f}MB")
        print(f"  Message delivery: {received_count}/{expected_messages}")
    
    def test_message_latency(self):
        """Test message delivery latency."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        print("Testing: Message delivery latency")
        
        hashtag = "perf_latency"
        publisher = self.create_publisher("perf_pub_latency")
        subscriber = self.create_subscriber("perf_sub_latency", hashtag)
        
        time.sleep(2)  # Wait for subscription
        
        # Test parameters
        num_messages = 50
        latencies = []
        
        for i in range(num_messages):
            # Clear any existing messages
            while not self.received_messages.empty():
                self.received_messages.get()
            
            # Send message with timestamp
            send_time = time.time()
            message = f"Latency test {i+1} - {send_time}"
            success = publisher.publish_tweet("latencyuser", message, hashtag)
            self.assertTrue(success, f"Failed to publish latency test message {i+1}")
            
            # Wait for message reception (with timeout)
            received = False
            timeout = time.time() + 5  # 5 second timeout
            
            while time.time() < timeout:
                if not self.received_messages.empty():
                    topic, received_msg, receive_time, _ = self.received_messages.get()
                    if str(send_time) in received_msg:
                        latency = receive_time - send_time
                        latencies.append(latency)
                        received = True
                        break
                time.sleep(0.01)
            
            self.assertTrue(received, f"Message {i+1} not received within timeout")
            
            # Small delay between tests
            time.sleep(0.1)
        
        # Analyze latency statistics
        avg_latency = statistics.mean(latencies)
        min_latency = min(latencies)
        max_latency = max(latencies)
        p95_latency = statistics.quantiles(latencies, n=20)[18]  # 95th percentile
        
        # Performance assertions
        self.assertLess(avg_latency, 1.0, f"Average latency too high: {avg_latency:.3f}s")
        self.assertLess(p95_latency, 2.0, f"95th percentile latency too high: {p95_latency:.3f}s")
        
        print(f"✓ Measured latency for {num_messages} messages")
        print(f"  Average latency: {avg_latency:.3f}s")
        print(f"  Min latency: {min_latency:.3f}s")
        print(f"  Max latency: {max_latency:.3f}s")
        print(f"  95th percentile: {p95_latency:.3f}s")
    
    def test_subscriber_scalability(self):
        """Test scalability with multiple subscribers."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        print("Testing: Subscriber scalability")
        
        hashtag = "perf_scalability"
        num_subscribers = 10
        num_messages = 20
        
        # Create publisher
        publisher = self.create_publisher("perf_pub_scale")
        
        # Create multiple subscribers
        subscribers = []
        for i in range(num_subscribers):
            sub = self.create_subscriber(f"perf_sub_scale_{i+1}", hashtag)
            subscribers.append(sub)
        
        time.sleep(3)  # Wait for all subscriptions
        
        # Measure memory before load
        memory_before = self.measure_memory_usage()
        
        # Publish messages
        start_time = time.time()
        
        for i in range(num_messages):
            message = f"Scalability test message {i+1}"
            success = publisher.publish_tweet("scaleuser", message, hashtag)
            self.assertTrue(success, f"Failed to publish message {i+1}")
            time.sleep(0.1)
        
        # Wait for message delivery
        time.sleep(3)
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Measure memory after load
        memory_after = self.measure_memory_usage()
        memory_increase = memory_after - memory_before
        
        # Count received messages
        received_count = 0
        subscriber_counts = {}
        
        while not self.received_messages.empty():
            topic, message, timestamp, subscriber_id = self.received_messages.get()
            received_count += 1
            subscriber_counts[subscriber_id] = subscriber_counts.get(subscriber_id, 0) + 1
        
        expected_total = num_messages * num_subscribers
        
        # Performance assertions
        self.assertEqual(received_count, expected_total,
                        f"Total message count mismatch: {received_count}/{expected_total}")
        
        # Verify each subscriber received all messages
        for sub_id, count in subscriber_counts.items():
            self.assertEqual(count, num_messages,
                           f"Subscriber {sub_id} received {count}/{num_messages} messages")
        
        self.assertLess(memory_increase, 100,  # Less than 100MB increase
                       f"Memory usage increased too much: {memory_increase:.2f}MB")
        
        print(f"✓ {num_subscribers} subscribers received {num_messages} messages each")
        print(f"  Total messages delivered: {received_count}")
        print(f"  Total time: {total_time:.2f}s")
        print(f"  Memory increase: {memory_increase:.2f}MB")
    
    def test_resource_cleanup(self):
        """Test proper resource cleanup after heavy usage."""
        if not config_manager.test_broker_connection():
            self.skipTest("MQTT broker not available")
        
        print("Testing: Resource cleanup")
        
        # Measure initial memory
        initial_memory = self.measure_memory_usage()
        
        # Create and destroy multiple clients
        for cycle in range(3):
            hashtag = f"cleanup_test_{cycle}"
            
            # Create clients
            publishers = []
            subscribers = []
            
            for i in range(5):
                pub = self.create_publisher(f"cleanup_pub_{cycle}_{i}")
                sub = self.create_subscriber(f"cleanup_sub_{cycle}_{i}", hashtag)
                publishers.append(pub)
                subscribers.append(sub)
            
            time.sleep(1)
            
            # Use the clients briefly
            for i, pub in enumerate(publishers):
                pub.publish_tweet(f"user{i}", f"Cleanup test cycle {cycle}", hashtag)
            
            time.sleep(1)
            
            # Disconnect all clients
            for pub in publishers:
                pub.disconnect()
            for sub in subscribers:
                sub.disconnect()
            
            # Clear from our tracking lists
            self.publishers.clear()
            self.subscribers.clear()
            
            time.sleep(1)
        
        # Final memory measurement
        final_memory = self.measure_memory_usage()
        memory_increase = final_memory - initial_memory
        
        # Resource cleanup assertion
        self.assertLess(memory_increase, 30,  # Less than 30MB increase after cleanup
                       f"Memory not properly cleaned up: {memory_increase:.2f}MB increase")
        
        print(f"✓ Resource cleanup test completed")
        print(f"  Initial memory: {initial_memory:.2f}MB")
        print(f"  Final memory: {final_memory:.2f}MB")
        print(f"  Memory increase: {memory_increase:.2f}MB")

def run_performance_tests():
    """Run performance and load tests."""
    print("MQTT Performance and Load Testing")
    print("=================================")
    
    # Check if psutil is available
    try:
        import psutil
    except ImportError:
        print("Warning: psutil not available. Memory usage tests will be skipped.")
        print("Install with: pip install psutil")
    
    # Test broker connection first
    if not config_manager.test_broker_connection():
        print("✗ Cannot connect to MQTT broker. Skipping tests.")
        print(f"  Please ensure broker is running at {config_manager.get('broker', 'host')}:{config_manager.get('broker', 'port')}")
        return False
    
    print("✓ Broker connection successful")
    print()
    
    # Run tests
    suite = unittest.TestLoader().loadTestsFromTestCase(TestPerformance)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()

if __name__ == "__main__":
    success = run_performance_tests()
    exit(0 if success else 1)