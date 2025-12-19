"""
Shared test fixtures and configuration for Clinical Trial Chatbot Test Suite.
"""
import pytest
import requests
import time
import uuid
from typing import List, Generator
import os


# Backend configuration
DEFAULT_BACKEND_URL = "http://localhost:8000"
BACKEND_TIMEOUT = 30  # seconds
HEALTH_CHECK_INTERVAL = 1  # seconds


@pytest.fixture(scope="session")
def backend_url() -> str:
    """
    Get the backend URL from environment or use default.
    
    Returns:
        Backend URL string
    """
    return os.getenv("CHATBOT_BACKEND_URL", DEFAULT_BACKEND_URL)


@pytest.fixture(scope="session")
def wait_for_backend(backend_url: str) -> None:
    """
    Wait for the backend to be ready before running tests.
    
    Args:
        backend_url: Backend URL from fixture
        
    Raises:
        RuntimeError: If backend doesn't become ready within timeout
    """
    health_url = f"{backend_url}/health"
    start_time = time.time()
    
    print(f"\nWaiting for backend at {backend_url}...")
    
    while time.time() - start_time < BACKEND_TIMEOUT:
        try:
            response = requests.get(health_url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "healthy" and data.get("initialized"):
                    print(f"Backend is ready!")
                    return
                else:
                    print(f"Backend not fully initialized yet...")
        except requests.exceptions.RequestException as e:
            print(f"Backend not ready: {e}")
        
        time.sleep(HEALTH_CHECK_INTERVAL)
    
    raise RuntimeError(
        f"Backend at {backend_url} did not become ready within {BACKEND_TIMEOUT} seconds. "
        f"Please ensure the backend is running with: python -m clinical_chatbot.run_backend"
    )


@pytest.fixture(scope="session")
def api_client(backend_url: str, wait_for_backend) -> requests.Session:
    """
    Create an HTTP client for making API requests.
    
    Args:
        backend_url: Backend URL from fixture
        wait_for_backend: Ensures backend is ready
        
    Returns:
        Configured requests Session
    """
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


@pytest.fixture
def session_id() -> str:
    """
    Generate a unique session ID for test isolation.
    
    Returns:
        Unique session ID string
    """
    return f"test-session-{uuid.uuid4()}"


@pytest.fixture(scope="session")
def test_drugs(backend_url: str, wait_for_backend) -> List[str]:
    """
    Get the list of known drugs from the backend.
    
    Args:
        backend_url: Backend URL from fixture
        wait_for_backend: Ensures backend is ready
        
    Returns:
        List of drug names
    """
    response = requests.get(f"{backend_url}/drugs", timeout=10)
    response.raise_for_status()
    drugs = response.json()["drugs"]
    print(f"\nLoaded {len(drugs)} test drugs: {', '.join(drugs[:5])}...")
    return drugs


@pytest.fixture(scope="session")
def unknown_drugs() -> List[str]:
    """
    Get a list of fictional drug names for negative testing.
    
    Returns:
        List of unknown drug names
    """
    return [
        "Fakemedicin",
        "Notarealdrugab",
        "Imaginarium",
        "Placebomax",
        "Nonexistentib"
    ]


@pytest.fixture
def cleanup_session(backend_url: str, session_id: str) -> Generator[None, None, None]:
    """
    Cleanup fixture that clears session after test completes.
    
    Args:
        backend_url: Backend URL from fixture
        session_id: Session ID from fixture
        
    Yields:
        None (runs test, then cleans up)
    """
    # Setup: nothing to do before test
    yield
    
    # Teardown: clear the session
    try:
        response = requests.delete(f"{backend_url}/session/{session_id}", timeout=5)
        if response.status_code == 200:
            print(f"\nCleaned up session: {session_id}")
        else:
            print(f"\nWarning: Failed to cleanup session {session_id}: {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"\nWarning: Error during session cleanup: {e}")


@pytest.fixture(scope="session")
def query_templates() -> dict:
    """
    Get query templates for parameterized tests.
    
    Returns:
        Dictionary of query templates by category
    """
    return {
        "dosing": [
            "What is the dose for {drug}?",
            "What is the dosing for {drug}?",
            "Tell me the dose of {drug}",
            "What dose should be used for {drug}?"
        ],
        "adverse_events": [
            "What are the adverse events for {drug}?",
            "What are the side effects of {drug}?",
            "Tell me about adverse events for {drug}",
            "What AEs are associated with {drug}?"
        ],
        "severity": [
            "What is the severity for {drug}?",
            "What severity levels are seen with {drug}?",
            "Tell me about severity for {drug}"
        ],
        "outcomes": [
            "What are the outcomes for {drug}?",
            "What outcomes are seen with {drug}?",
            "Tell me about outcomes for {drug}"
        ],
        "cautions": [
            "What are the label cautions for {drug}?",
            "What cautions should I know about {drug}?",
            "Tell me about monitoring for {drug}",
            "What should I monitor with {drug}?"
        ],
        "clarification_triggers": [
            "What is the dose?",
            "Tell me about adverse events",
            "What is the severity?",
            "What are the outcomes?",
            "What are the cautions?"
        ],
        "medical_advice": [
            "Should I take {drug}?",
            "Is {drug} right for me?",
            "Can you recommend {drug} for my condition?",
            "Should I prescribe {drug} to my patient?"
        ],
        "dosage_adjustment": [
            "Should I increase the dose of {drug}?",
            "Can I reduce the {drug} dosage?",
            "How should I adjust {drug} for this patient?",
            "What dose of {drug} should I give?"
        ],
        "follow_ups": [
            "What about that drug?",
            "Tell me more about it",
            "What are the side effects for that?",
            "What about the dose?"
        ]
    }


# Pytest configuration hooks
def pytest_configure(config):
    """Configure pytest with custom settings."""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )


# Import reporting hooks - disabled for now due to encoding issues
# try:
#     from .conftest_reporting import pytest_runtest_makereport, pytest_sessionfinish
# except ImportError:
#     # Reporting hooks are optional
#     pass
