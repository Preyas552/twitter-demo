#!/usr/bin/env python3
"""
Test runner for all MQTT Twitter-like Pub-Sub System tests.
"""

import sys
import os

# Add parent directory to path to import modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from test_mqtt_client import run_core_tests
from test_integration import run_integration_tests
from test_multi_client import run_multi_client_tests

def main():
    """Run all test suites."""
    print("MQTT Twitter-like Pub-Sub System - Complete Test Suite")
    print("=====================================================")
    print()
    
    test_suites = [
        ("Core Functionality Tests", run_core_tests),
        ("Integration Tests", run_integration_tests),
        ("Multi-Client Tests", run_multi_client_tests),
    ]
    
    results = []
    
    for suite_name, test_function in test_suites:
        print(f"Running {suite_name}...")
        print("-" * 50)
        
        try:
            success = test_function()
            results.append((suite_name, success))
            
            if success:
                print(f"✓ {suite_name} PASSED")
            else:
                print(f"✗ {suite_name} FAILED")
        
        except Exception as e:
            print(f"✗ {suite_name} ERROR: {e}")
            results.append((suite_name, False))
        
        print()
    
    # Summary
    print("Test Summary")
    print("============")
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for suite_name, success in results:
        status = "PASS" if success else "FAIL"
        print(f"{suite_name}: {status}")
    
    print()
    print(f"Overall: {passed}/{total} test suites passed")
    
    if passed == total:
        print("🎉 All tests passed!")
        return True
    else:
        print("❌ Some tests failed.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)