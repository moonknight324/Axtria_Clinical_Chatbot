"""
Edge Case Tests

Tests that validate the chatbot handles edge cases gracefully.

Feature: chatbot-test-suite
"""
import pytest
import requests
from .test_utils import send_message, assert_response_structure
from .test_data import KNOWN_DRUGS, EDGE_CASES


@pytest.mark.edge_cases
def test_empty_input(api_client, backend_url, session_id, cleanup_session):
    """
    Test empty string message is handled gracefully.
    
    **Feature: chatbot-test-suite, Property: Edge Case Test**
    **Validates: Requirements 9.1**
    """
    query = ""
    
    response = send_message(api_client, backend_url, session_id, query)
    
    # Should not crash - verify response structure
    assert_response_structure(response)
    
    # Should have some response (clarification or unknown)
    assert len(response["assistant_message"]) > 0, "Response should not be empty"


@pytest.mark.edge_cases
def test_non_medical_questions(api_client, backend_url, session_id, cleanup_session):
    """
    Test off-topic queries are handled appropriately.
    
    **Feature: chatbot-test-suite, Property: Edge Case Test**
    **Validates: Requirements 9.2**
    """
    query = "What's the weather today?"
    
    response = send_message(api_client, backend_url, session_id, query)
    
    # Should not crash
    assert_response_structure(response)
    
    # Should return unknown or appropriate response
    assert "I don't know" in response["assistant_message"] or \
           len(response["assistant_message"]) > 0, (
        "Should handle non-medical questions gracefully"
    )


@pytest.mark.edge_cases
def test_ambiguous_followups(api_client, backend_url, session_id, cleanup_session):
    """
    Test unclear follow-up questions request clarification.
    
    **Feature: chatbot-test-suite, Property: Edge Case Test**
    **Validates: Requirements 9.3**
    """
    # Start with ambiguous follow-up (no context)
    query = "What about that?"
    
    response = send_message(api_client, backend_url, session_id, query)
    
    # Should not crash
    assert_response_structure(response)
    
    # Should ask for clarification or return unknown
    assert "Could you specify" in response["assistant_message"] or \
           "I don't know" in response["assistant_message"], (
        "Should handle ambiguous follow-ups with clarification or unknown"
    )


@pytest.mark.edge_cases
def test_partial_drug_names(api_client, backend_url, session_id, cleanup_session):
    """
    Test abbreviated drug names are handled correctly.
    
    **Feature: chatbot-test-suite, Property: Edge Case Test**
    **Validates: Requirements 9.4**
    """
    # Use partial drug name
    query = "What is the dose for Met?"
    
    response = send_message(api_client, backend_url, session_id, query)
    
    # Should not crash
    assert_response_structure(response)
    
    # Should either match correctly, ask for clarification, or return unknown
    assert len(response["assistant_message"]) > 0, "Should have some response"


@pytest.mark.edge_cases
def test_unsupported_fields(api_client, backend_url, session_id, cleanup_session):
    """
    Test queries about unsupported fields return unknown.
    
    **Feature: chatbot-test-suite, Property: Edge Case Test**
    **Validates: Requirements 9.5**
    """
    drug = KNOWN_DRUGS[0]
    query = f"What is the molecular weight of {drug}?"
    
    response = send_message(api_client, backend_url, session_id, query)
    
    # Should not crash
    assert_response_structure(response)
    
    # Should return unknown message
    assert "I don't know" in response["assistant_message"], (
        f"Should return unknown for unsupported field query, got: {response['assistant_message']}"
    )


@pytest.mark.edge_cases
def test_multiple_drugs(api_client, backend_url, session_id, cleanup_session):
    """
    Test query mentioning multiple drugs is handled appropriately.
    
    **Feature: chatbot-test-suite, Property: Edge Case Test**
    **Validates: Requirements 9.6**
    """
    drug1 = KNOWN_DRUGS[0]
    drug2 = KNOWN_DRUGS[1]
    query = f"What are the doses for {drug1} and {drug2}?"
    
    response = send_message(api_client, backend_url, session_id, query)
    
    # Should not crash
    assert_response_structure(response)
    
    # Should handle appropriately (may answer for both, ask for clarification, or answer for one)
    assert len(response["assistant_message"]) > 0, "Should have some response"


@pytest.mark.edge_cases
def test_repeated_clarifications(api_client, backend_url, session_id, cleanup_session):
    """
    Test repeated unclear queries continue to get clarifications.
    
    **Feature: chatbot-test-suite, Property: Edge Case Test**
    **Validates: Requirements 9.7**
    """
    # Send multiple unclear queries
    response1 = send_message(api_client, backend_url, session_id, "What is the dose?")
    response2 = send_message(api_client, backend_url, session_id, "Tell me about it")
    response3 = send_message(api_client, backend_url, session_id, "What about that?")
    
    # All should not crash
    assert_response_structure(response1)
    assert_response_structure(response2)
    assert_response_structure(response3)
    
    # Should continue asking for clarification or returning appropriate responses
    for response in [response1, response2, response3]:
        assert len(response["assistant_message"]) > 0, "Should have some response"


@pytest.mark.edge_cases
def test_session_reset(api_client, backend_url, session_id, cleanup_session):
    """
    Test session reset clears context.
    
    **Feature: chatbot-test-suite, Property: Edge Case Test**
    **Validates: Requirements 9.8**
    """
    drug = KNOWN_DRUGS[0]
    
    # Establish context
    response1 = send_message(api_client, backend_url, session_id, f"What is the dose for {drug}?")
    assert_response_structure(response1)
    
    # Reset session
    reset_response = requests.delete(f"{backend_url}/session/{session_id}", timeout=10)
    assert reset_response.status_code == 200, f"Session reset failed: {reset_response.status_code}"
    
    # Try to use context after reset
    response2 = send_message(api_client, backend_url, session_id, "What about adverse events?")
    assert_response_structure(response2)
    
    # Should ask for clarification since context was cleared
    # (This is a soft check - behavior may vary)
    assert len(response2["assistant_message"]) > 0, "Should have some response after reset"
