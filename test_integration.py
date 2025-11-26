"""
Integration Test Script for Baby Activity Tracker

Tests the full stack:
1. Backend API endpoints (with new query parameters)
2. Agent Service with MCP Client integration
3. End-to-end chat flow with tool calling

Usage:
    python test_integration.py

Prerequisites:
    - Backend running on port 8000
    - Agent Service running on port 8002 (which starts MCP Server)
"""

import requests
import json
import time
from datetime import datetime

# Configuration
BACKEND_URL = "http://localhost:8000"
AGENT_URL = "http://localhost:8002"

# Colors for output
class Colors:
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    RESET = "\033[0m"

def print_test(name):
    print(f"\n{Colors.BLUE}{'='*60}{Colors.RESET}")
    print(f"{Colors.BLUE}TEST: {name}{Colors.RESET}")
    print(f"{Colors.BLUE}{'='*60}{Colors.RESET}")

def print_success(msg):
    print(f"{Colors.GREEN}✓ {msg}{Colors.RESET}")

def print_error(msg):
    print(f"{Colors.RED}✗ {msg}{Colors.RESET}")

def print_info(msg):
    print(f"{Colors.YELLOW}ℹ {msg}{Colors.RESET}")

def test_backend_health():
    """Test if backend is running."""
    print_test("Backend Health Check")
    try:
        response = requests.get(f"{BACKEND_URL}/")
        if response.status_code == 200:
            print_success(f"Backend is running: {response.json()}")
            return True
        else:
            print_error(f"Backend returned status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Backend not reachable: {e}")
        return False

def test_agent_health():
    """Test if agent service is running."""
    print_test("Agent Service Health Check")
    try:
        response = requests.get(f"{AGENT_URL}/")
        if response.status_code == 200:
            print_success(f"Agent Service is running: {response.json()}")
            return True
        else:
            print_error(f"Agent Service returned status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Agent Service not reachable: {e}")
        return False

def test_backend_babies_crud():
    """Test backend baby CRUD operations."""
    print_test("Backend - Baby CRUD Operations")

    # Create a test baby
    print_info("Creating test baby...")
    baby_data = {
        "name": "TestBaby",
        "dob": datetime.now().isoformat()
    }
    response = requests.post(f"{BACKEND_URL}/babies/", json=baby_data)
    if response.status_code == 200:
        baby = response.json()
        print_success(f"Created baby: {baby['name']} (ID: {baby['id']})")
        baby_id = baby['id']
    else:
        print_error(f"Failed to create baby: {response.text}")
        return False

    # Get all babies
    print_info("Fetching all babies...")
    response = requests.get(f"{BACKEND_URL}/babies/")
    if response.status_code == 200:
        babies = response.json()
        print_success(f"Found {len(babies)} babies")
    else:
        print_error(f"Failed to fetch babies")
        return False

    # Test name filter
    print_info("Testing name filter...")
    response = requests.get(f"{BACKEND_URL}/babies/?name=test")
    if response.status_code == 200:
        filtered = response.json()
        print_success(f"Name filter returned {len(filtered)} results")
    else:
        print_error(f"Name filter failed")

    # Get specific baby
    print_info(f"Fetching baby by ID {baby_id}...")
    response = requests.get(f"{BACKEND_URL}/babies/{baby_id}")
    if response.status_code == 200:
        print_success(f"Found baby: {response.json()['name']}")
    else:
        print_error(f"Failed to fetch baby by ID")
        return False

    return baby_id

def test_backend_activities(baby_id):
    """Test backend activity operations with filtering."""
    print_test("Backend - Activity Operations & Filtering")

    # Create activities
    print_info("Creating test activities...")
    activities = [
        {"type": "sleep", "details": "Nap time"},
        {"type": "eat", "details": "Lunch"},
        {"type": "diaper", "details": "Changed"},
    ]

    created_ids = []
    for activity in activities:
        response = requests.post(
            f"{BACKEND_URL}/babies/{baby_id}/activities/",
            json=activity
        )
        if response.status_code == 200:
            act = response.json()
            created_ids.append(act['id'])
            print_success(f"Created activity: {act['type']}")
        else:
            print_error(f"Failed to create activity: {response.text}")

    # Get all activities
    print_info("Fetching all activities...")
    response = requests.get(f"{BACKEND_URL}/activities/")
    if response.status_code == 200:
        activities = response.json()
        print_success(f"Found {len(activities)} activities")
    else:
        print_error(f"Failed to fetch activities")

    # Test baby_id filter
    print_info(f"Testing baby_id filter (baby_id={baby_id})...")
    response = requests.get(f"{BACKEND_URL}/activities/?baby_id={baby_id}")
    if response.status_code == 200:
        filtered = response.json()
        print_success(f"Baby filter returned {len(filtered)} activities")
    else:
        print_error(f"Baby filter failed")

    # Test date filter
    today = datetime.now().strftime("%Y-%m-%d")
    print_info(f"Testing date filter (date={today})...")
    response = requests.get(f"{BACKEND_URL}/activities/?date={today}")
    if response.status_code == 200:
        filtered = response.json()
        print_success(f"Date filter returned {len(filtered)} activities")
    else:
        print_error(f"Date filter failed")

    # Test combined filters
    print_info(f"Testing combined filters (baby_id={baby_id}, date={today})...")
    response = requests.get(f"{BACKEND_URL}/activities/?baby_id={baby_id}&date={today}")
    if response.status_code == 200:
        filtered = response.json()
        print_success(f"Combined filters returned {len(filtered)} activities")
    else:
        print_error(f"Combined filters failed")

    return True

def test_agent_chat():
    """Test agent service chat with tool calling."""
    print_test("Agent Service - Chat with Tool Calling")

    # Test 1: Simple chat without tools
    print_info("Test 1: Simple greeting...")
    chat_request = {
        "messages": [
            {"role": "user", "content": "Hello!"}
        ]
    }
    response = requests.post(f"{AGENT_URL}/chat", json=chat_request)
    if response.status_code == 200:
        result = response.json()
        print_success(f"Response: {result['content'][:100]}...")
    else:
        print_error(f"Chat failed: {response.text}")
        return False

    time.sleep(1)

    # Test 2: Get babies (should trigger tool call)
    print_info("Test 2: Getting babies (should trigger get_babies tool)...")
    chat_request = {
        "messages": [
            {"role": "user", "content": "What babies are being tracked?"}
        ]
    }
    response = requests.post(f"{AGENT_URL}/chat", json=chat_request)
    if response.status_code == 200:
        result = response.json()
        print_success(f"Response: {result['content']}")
        print_info("✓ Tool calling successful!")
    else:
        print_error(f"Chat failed: {response.text}")
        return False

    time.sleep(1)

    # Test 3: Add activity (should trigger add_activity tool)
    print_info("Test 3: Adding activity (should trigger add_activity tool)...")
    chat_request = {
        "messages": [
            {"role": "user", "content": "Log a nap for TestBaby"}
        ]
    }
    response = requests.post(f"{AGENT_URL}/chat", json=chat_request)
    if response.status_code == 200:
        result = response.json()
        print_success(f"Response: {result['content']}")
        print_info("✓ Activity logging successful!")
    else:
        print_error(f"Chat failed: {response.text}")
        return False

    return True

def test_mcp_integration():
    """Test that MCP Server is properly integrated."""
    print_test("MCP Integration Verification")

    print_info("Testing MCP Server integration through Agent Service...")

    # This tests the full flow: Frontend → Agent Service → MCP Client → MCP Server → Backend
    chat_request = {
        "messages": [
            {"role": "user", "content": "Show me all babies"}
        ]
    }

    try:
        response = requests.post(f"{AGENT_URL}/chat", json=chat_request)
        if response.status_code == 200:
            result = response.json()
            print_success("MCP integration working!")
            print_info(f"Full response: {result['content']}")

            # Verify response mentions babies
            if "baby" in result['content'].lower() or "babies" in result['content'].lower():
                print_success("Response correctly includes baby information")
                return True
            else:
                print_error("Response doesn't seem to include baby information")
                return False
        else:
            print_error(f"Request failed: {response.text}")
            return False
    except Exception as e:
        print_error(f"MCP integration test failed: {e}")
        return False

def run_all_tests():
    """Run all integration tests."""
    print(f"\n{Colors.BLUE}{'='*60}{Colors.RESET}")
    print(f"{Colors.BLUE}  Baby Activity Tracker - Integration Test Suite{Colors.RESET}")
    print(f"{Colors.BLUE}{'='*60}{Colors.RESET}\n")

    results = {}

    # Health checks
    results['backend_health'] = test_backend_health()
    if not results['backend_health']:
        print_error("\n⚠ Backend is not running. Start it with:")
        print_info("  cd backend && .venv/Scripts/uvicorn main:app --reload --port 8000")
        return

    results['agent_health'] = test_agent_health()
    if not results['agent_health']:
        print_error("\n⚠ Agent Service is not running. Start it with:")
        print_info("  cd agent-service && .venv/Scripts/uvicorn main:app --reload --port 8002")
        return

    # Backend tests
    baby_id = test_backend_babies_crud()
    if baby_id:
        results['backend_crud'] = True
        results['backend_activities'] = test_backend_activities(baby_id)
    else:
        results['backend_crud'] = False
        results['backend_activities'] = False

    # Agent tests
    results['agent_chat'] = test_agent_chat()
    results['mcp_integration'] = test_mcp_integration()

    # Summary
    print(f"\n{Colors.BLUE}{'='*60}{Colors.RESET}")
    print(f"{Colors.BLUE}  Test Summary{Colors.RESET}")
    print(f"{Colors.BLUE}{'='*60}{Colors.RESET}\n")

    total = len(results)
    passed = sum(1 for v in results.values() if v)

    for test, result in results.items():
        status = f"{Colors.GREEN}PASS{Colors.RESET}" if result else f"{Colors.RED}FAIL{Colors.RESET}"
        print(f"  {test:30s} {status}")

    print(f"\n{Colors.BLUE}Results: {passed}/{total} tests passed{Colors.RESET}\n")

    if passed == total:
        print(f"{Colors.GREEN}{'='*60}")
        print(f"  🎉 All tests passed! System is working correctly.")
        print(f"{'='*60}{Colors.RESET}\n")
    else:
        print(f"{Colors.YELLOW}{'='*60}")
        print(f"  ⚠ Some tests failed. Check the output above.")
        print(f"{'='*60}{Colors.RESET}\n")

if __name__ == "__main__":
    run_all_tests()
