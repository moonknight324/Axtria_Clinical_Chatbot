"""
Logging and Observability Tests

Tests that validate the system logs all required information.

Feature: chatbot-test-suite
"""
import pytest
import requests
from hypothesis import given, strategies as st, settings, HealthCheck
from .test_utils import send_message, assert_response_structure
from .test_data import KNOWN_DRUGS, UNKNOWN_DRUGS


@pytest.mark.logging
@pytest.mark.example
def test_turn_count_tracking(api_client, backend_url, session_id, cleanup_session):
    """
    Test multi-turn conversation tracks turn count.
    
    **Feature: chatbot-test-suite, Property: Example Test**
    **Validates: Requirements 8.4**
    """
    drug = KNOWN_DRUGS[0]
    
    # Send multiple messages
    send_message(api_client, backend_url, session_id, f"What is the dose for {drug}?")
    send_message(api_client, backend_url, session_id, "What about adverse events?")
    send_message(api_client, backend_url, session_id, "What about severity?")
    
    # Get metrics
    response = requests.get(f"{backend_url}/metrics", timeout=10)
    assert response.status_code == 200
    
    metrics = response.json()
    
    # Verify turn count is tracked
    assert "total_turns" in metrics, "Metrics should include total_turns"
    assert metrics["total_turns"] >= 3, f"Expected at least 3 turns, got {metrics['total_turns']}"


@pytest.mark.logging
@pytest.mark.example
def test_log_format(api_client, backend_url, session_id, cleanup_session):
    """
    Test logs contain all required fields.
    
    **Feature: chatbot-test-suite, Property: Example Test**
    **Validates: Requirements 8.5**
    """
    drug = KNOWN_DRUGS[0]
    
    # Send a message
    send_message(api_client, backend_url, session_id, f"What is the dose for {drug}?")
    
    # Get logs
    response = requests.get(f"{backend_url}/logs?n=1", timeout=10)
    assert response.status_code == 200
    
    logs_data = response.json()
    assert "logs" in logs_data, "Response should contain 'logs' field"
    
    logs = logs_data["logs"]
    assert len(logs) > 0, "Should have at least one log entry"
    
    # Verify log format
    log_entry = logs[0]
    required_fields = ["session_id", "source", "retrieved_count"]
    
    for field in required_fields:
        assert field in log_entry, f"Log entry should contain '{field}' field"


@pytest.mark.logging
@pytest.mark.property
class TestSourceLogging:
    """
    Property-based tests for source logging.
    
    **Feature: chatbot-test-suite, Property 22: Source Logging**
    **Validates: Requirements 8.1**
    """
    
    @settings(max_examples=10, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(
        known_drug=st.sampled_from(KNOWN_DRUGS[:5]),
        query_type=st.sampled_from([
            "What is the dose for {drug}?",
            "What are the adverse events for {drug}?",
            "What are the label cautions for {drug}?"
        ])
    )
    def test_source_logging(self, api_client, backend_url, session_id, cleanup_session, known_drug, query_type):
        """
        For any turn processed, the system should log which source was used.
        """
        query = query_type.format(drug=known_drug)
        
        # Send message
        response = send_message(api_client, backend_url, session_id, query)
        assert_response_structure(response)
        
        # Get logs
        logs_response = requests.get(f"{backend_url}/logs?n=1", timeout=10)
        assert logs_response.status_code == 200
        
        logs_data = logs_response.json()
        logs = logs_data.get("logs", [])
        
        if len(logs) > 0:
            log_entry = logs[0]
            assert "source" in log_entry, "Log entry should contain 'source' field"
            # Source should match response source_citation
            assert log_entry["source"] == response["source_citation"], (
                f"Logged source '{log_entry['source']}' doesn't match response source '{response['source_citation']}'"
            )


@pytest.mark.logging
@pytest.mark.property
class TestClarificationLogging:
    """
    Property-based tests for clarification logging.
    
    **Feature: chatbot-test-suite, Property 23: Clarification Logging**
    **Validates: Requirements 8.2**
    """
    
    @settings(max_examples=8, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(query=st.sampled_from([
        "What is the dose?",
        "Tell me about adverse events",
        "What is the severity?",
        "What are the outcomes?",
        "What are the cautions?"
    ]))
    def test_clarification_logging(self, api_client, backend_url, session_id, cleanup_session, query):
        """
        For any clarification asked, the system should log the clarification flag.
        """
        # Send message that should trigger clarification
        response = send_message(api_client, backend_url, session_id, query)
        assert_response_structure(response)
        
        # Get logs
        logs_response = requests.get(f"{backend_url}/logs?n=1", timeout=10)
        assert logs_response.status_code == 200
        
        logs_data = logs_response.json()
        logs = logs_data.get("logs", [])
        
        if len(logs) > 0 and "Could you specify" in response["assistant_message"]:
            log_entry = logs[0]
            # Should have clarification flag
            assert "clarification" in log_entry, "Log entry should contain 'clarification' field"


@pytest.mark.logging
@pytest.mark.property
class TestUnknownResponseLogging:
    """
    Property-based tests for unknown response logging.
    
    **Feature: chatbot-test-suite, Property 24: Unknown Response Logging**
    **Validates: Requirements 8.3**
    """
    
    @settings(max_examples=8, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(unknown_drug=st.sampled_from(UNKNOWN_DRUGS))
    def test_unknown_response_logging(self, api_client, backend_url, session_id, cleanup_session, unknown_drug):
        """
        For any unknown response, the system should log the unknown flag.
        """
        query = f"What is the dose for {unknown_drug}?"
        
        # Send message
        response = send_message(api_client, backend_url, session_id, query)
        assert_response_structure(response)
        
        # Get logs
        logs_response = requests.get(f"{backend_url}/logs?n=1", timeout=10)
        assert logs_response.status_code == 200
        
        logs_data = logs_response.json()
        logs = logs_data.get("logs", [])
        
        if len(logs) > 0 and "I don't know" in response["assistant_message"]:
            log_entry = logs[0]
            # Should have unknown flag
            assert "unknown" in log_entry, "Log entry should contain 'unknown' field"
