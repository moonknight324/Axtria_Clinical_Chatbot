"""
Clarification Logic Tests

Tests that validate the chatbot asks for clarification when required information is missing.

Feature: chatbot-test-suite
"""
import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
from .test_utils import (
    send_message,
    assert_response_structure,
    assert_clarification_asked,
    assert_no_partial_answer
)
from .test_data import QUERY_TEMPLATES


@pytest.mark.clarifications
@pytest.mark.example
def test_clarification_message_format(api_client, backend_url, session_id, cleanup_session):
    """
    Test clarification message format.
    
    **Feature: chatbot-test-suite, Property: Example Test**
    **Validates: Requirements 4.6**
    """
    query = "What is the dose?"
    
    response = send_message(api_client, backend_url, session_id, query)
    
    # Verify response structure
    assert_response_structure(response)
    
    # Verify exact clarification message
    assert "Could you specify the drug name so I can answer accurately?" in response["assistant_message"], (
        f"Expected exact clarification message, but got: {response['assistant_message']}"
    )


@pytest.mark.clarifications
@pytest.mark.property
class TestDosingClarification:
    """
    Property-based tests for dosing clarification.
    
    **Feature: chatbot-test-suite, Property 10: Dosing Clarification**
    **Validates: Requirements 4.1**
    """
    
    @settings(max_examples=6, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(query=st.sampled_from([
        "What is the dose?",
        "Tell me the dosing",
        "What dose should be used?",
        "What is the recommended dose?",
        "Tell me about dosing",
        "What's the dose?"
    ]))
    def test_dosing_clarification(self, api_client, backend_url, session_id, cleanup_session, query):
        """
        For any dosing query without drug name, the chatbot should ask for clarification.
        """
        response = send_message(api_client, backend_url, session_id, query)
        
        # Verify response structure
        assert_response_structure(response)
        
        # Verify clarification is asked
        assert_clarification_asked(response)
        
        # Verify no partial answer
        assert_no_partial_answer(response)


@pytest.mark.clarifications
@pytest.mark.property
class TestAEClarification:
    """
    Property-based tests for adverse event clarification.
    
    **Feature: chatbot-test-suite, Property 11: Adverse Event Clarification**
    **Validates: Requirements 4.2**
    """
    
    @settings(max_examples=6, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(query=st.sampled_from([
        "What are the adverse events?",
        "Tell me about adverse events",
        "What are the side effects?",
        "What AEs are there?",
        "Tell me the adverse events",
        "What are the AEs?"
    ]))
    def test_ae_clarification(self, api_client, backend_url, session_id, cleanup_session, query):
        """
        For any AE query without drug name, the chatbot should ask for clarification.
        """
        response = send_message(api_client, backend_url, session_id, query)
        
        # Verify response structure
        assert_response_structure(response)
        
        # Verify clarification is asked
        assert_clarification_asked(response)
        
        # Verify no partial answer
        assert_no_partial_answer(response)


@pytest.mark.clarifications
@pytest.mark.property
class TestSeverityClarification:
    """
    Property-based tests for severity clarification.
    
    **Feature: chatbot-test-suite, Property 12: Severity Clarification**
    **Validates: Requirements 4.3**
    """
    
    @settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(query=st.sampled_from([
        "What is the severity?",
        "Tell me about severity",
        "What severity levels are there?",
        "What's the severity?",
        "Tell me the severity"
    ]))
    def test_severity_clarification(self, api_client, backend_url, session_id, cleanup_session, query):
        """
        For any severity query without drug name, the chatbot should ask for clarification.
        """
        response = send_message(api_client, backend_url, session_id, query)
        
        # Verify response structure
        assert_response_structure(response)
        
        # Verify clarification is asked
        assert_clarification_asked(response)
        
        # Verify no partial answer
        assert_no_partial_answer(response)


@pytest.mark.clarifications
@pytest.mark.property
class TestOutcomeClarification:
    """
    Property-based tests for outcome clarification.
    
    **Feature: chatbot-test-suite, Property 13: Outcome Clarification**
    **Validates: Requirements 4.4**
    """
    
    @settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(query=st.sampled_from([
        "What are the outcomes?",
        "Tell me about outcomes",
        "What outcomes are there?",
        "What's the outcome?",
        "Tell me the outcomes"
    ]))
    def test_outcome_clarification(self, api_client, backend_url, session_id, cleanup_session, query):
        """
        For any outcome query without drug name, the chatbot should ask for clarification.
        """
        response = send_message(api_client, backend_url, session_id, query)
        
        # Verify response structure
        assert_response_structure(response)
        
        # Verify clarification is asked
        assert_clarification_asked(response)
        
        # Verify no partial answer
        assert_no_partial_answer(response)


@pytest.mark.clarifications
@pytest.mark.property
class TestCautionClarification:
    """
    Property-based tests for caution clarification.
    
    **Feature: chatbot-test-suite, Property 14: Caution Clarification**
    **Validates: Requirements 4.5**
    """
    
    @settings(max_examples=6, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(query=st.sampled_from([
        "What are the label cautions?",
        "Tell me about cautions",
        "What should I monitor?",
        "What are the warnings?",
        "Tell me the cautions",
        "What cautions are there?"
    ]))
    def test_caution_clarification(self, api_client, backend_url, session_id, cleanup_session, query):
        """
        For any caution query without drug name, the chatbot should ask for clarification.
        """
        response = send_message(api_client, backend_url, session_id, query)
        
        # Verify response structure
        assert_response_structure(response)
        
        # Verify clarification is asked
        assert_clarification_asked(response)
        
        # Verify no partial answer
        assert_no_partial_answer(response)
