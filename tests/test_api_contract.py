"""
API Contract Tests

Tests that validate the API returns responses in the correct format.

Feature: chatbot-test-suite
"""
import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
from .test_utils import send_message, assert_response_structure
from .test_data import KNOWN_DRUGS, UNKNOWN_DRUGS


@pytest.mark.api_contract
@pytest.mark.example
def test_factual_answer_retrieved_count(api_client, backend_url, session_id, cleanup_session):
    """
    Test factual query has retrieved_count > 0.
    
    **Feature: chatbot-test-suite, Property: Example Test**
    **Validates: Requirements 7.4**
    """
    drug = KNOWN_DRUGS[0]
    query = f"What is the dose for {drug}?"
    
    response = send_message(api_client, backend_url, session_id, query)
    
    # Verify response structure
    assert_response_structure(response)
    
    # If it's a factual answer (not unknown, not clarification), should have retrieved_count > 0
    if "I don't know" not in response["assistant_message"] and \
       "Could you specify" not in response["assistant_message"]:
        assert response["retrieved_count"] > 0, (
            f"Expected retrieved_count > 0 for factual answer, but got {response['retrieved_count']}"
        )


@pytest.mark.api_contract
@pytest.mark.example
def test_unknown_response_retrieved_count(api_client, backend_url, session_id, cleanup_session):
    """
    Test unknown response has retrieved_count = 0.
    
    **Feature: chatbot-test-suite, Property: Example Test**
    **Validates: Requirements 7.5**
    """
    unknown_drug = UNKNOWN_DRUGS[0]
    query = f"What is the dose for {unknown_drug}?"
    
    response = send_message(api_client, backend_url, session_id, query)
    
    # Verify response structure
    assert_response_structure(response)
    
    # Unknown response should have retrieved_count = 0
    if "I don't know" in response["assistant_message"]:
        assert response["retrieved_count"] == 0, (
            f"Expected retrieved_count = 0 for unknown response, but got {response['retrieved_count']}"
        )


@pytest.mark.api_contract
@pytest.mark.property
class TestAPIResponseStructure:
    """
    Property-based tests for API response structure.
    
    **Feature: chatbot-test-suite, Property 21: API Response Structure**
    **Validates: Requirements 7.1, 7.2, 7.3**
    """
    
    @settings(max_examples=20, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(
        drug=st.sampled_from(KNOWN_DRUGS[:5] + UNKNOWN_DRUGS[:3]),
        query_type=st.sampled_from([
            "What is the dose for {drug}?",
            "What are the adverse events for {drug}?",
            "What is the severity for {drug}?",
            "Tell me about {drug}",
            "What are the outcomes for {drug}?"
        ])
    )
    def test_api_response_structure(self, api_client, backend_url, session_id, cleanup_session, drug, query_type):
        """
        For any valid chat request, the response should contain all required fields with correct types.
        """
        query = query_type.format(drug=drug)
        
        response = send_message(api_client, backend_url, session_id, query)
        
        # Verify response structure
        assert_response_structure(response)
        
        # Additional checks for field values
        assert isinstance(response["assistant_message"], str)
        assert len(response["assistant_message"]) > 0, "assistant_message should not be empty"
        
        assert isinstance(response["source_citation"], str)
        assert response["source_citation"] in ["Pharma_Clinical_Trial_Notes.docx", "Pharma_Clinical_Trial_AllDrugs.xlsx", "Pharma_Clinical_Trial_Notes.docx, Pharma_Clinical_Trial_AllDrugs.xlsx", "Pharma_Clinical_Trial_AllDrugs.xlsx, Pharma_Clinical_Trial_Notes.docx", "N/A"], (
            f"Invalid source_citation value: {response['source_citation']}"
        )
        
        assert isinstance(response["retrieved_count"], int)
        assert response["retrieved_count"] >= 0, (
            f"retrieved_count should be non-negative, got {response['retrieved_count']}"
        )
        
        # Consistency check: if source is N/A, retrieved_count should be 0
        if response["source_citation"] == "N/A":
            assert response["retrieved_count"] == 0, (
                f"When source is N/A, retrieved_count should be 0, got {response['retrieved_count']}"
            )
