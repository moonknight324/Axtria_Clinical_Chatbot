"""
Grounding and Retrieval Tests

Tests that validate the chatbot only generates answers from Doc and Excel sources,
with no hallucinations or external facts.

Feature: chatbot-test-suite
"""
import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
from .test_utils import (
    send_message,
    assert_grounded_answer,
    assert_unknown_response,
    assert_response_structure
)
from .test_data import KNOWN_DRUGS, UNKNOWN_DRUGS, get_queries_for_category


@pytest.mark.grounding
@pytest.mark.example
def test_documented_information_metformin(api_client, backend_url, session_id, cleanup_session):
    """
    Test specific query with known answer for Metformin.
    
    **Feature: chatbot-test-suite, Property: Example Test**
    **Validates: Requirements 1.1**
    """
    query = "What is the dose for Metformin?"
    
    response = send_message(api_client, backend_url, session_id, query)
    
    # Verify response structure
    assert_response_structure(response)
    
    # Verify it's a grounded answer
    assert_grounded_answer(response)
    
    # Verify Metformin is mentioned in the response
    assert "Metformin" in response["assistant_message"] or "metformin" in response["assistant_message"].lower()
    
    # Verify source citation is present
    assert response["source_citation"] == "Pharma_Clinical_Trial_AllDrugs.xlsx"


@pytest.mark.grounding
@pytest.mark.example
def test_zero_retrieval_count_unknown_drug(api_client, backend_url, session_id, cleanup_session):
    """
    Test query that returns no results.
    
    **Feature: chatbot-test-suite, Property: Example Test**
    **Validates: Requirements 1.5**
    """
    query = f"What is the dose for {UNKNOWN_DRUGS[0]}?"
    
    response = send_message(api_client, backend_url, session_id, query)
    
    # Verify response structure
    assert_response_structure(response)
    
    # Verify unknown response
    assert_unknown_response(response)
    
    # Verify retrieved_count is 0
    assert response["retrieved_count"] == 0, (
        f"Expected retrieved_count = 0 for unknown drug, but got {response['retrieved_count']}"
    )


@pytest.mark.grounding
@pytest.mark.property
class TestUnknownResponseProperty:
    """
    Property-based tests for unknown response behavior.
    
    **Feature: chatbot-test-suite, Property 1: Unknown Response for Undocumented Information**
    **Validates: Requirements 1.2**
    """
    
    @settings(max_examples=10, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(unknown_drug=st.sampled_from(UNKNOWN_DRUGS))
    def test_unknown_drug_queries(self, api_client, backend_url, session_id, cleanup_session, unknown_drug):
        """
        For any unknown drug query, the chatbot should respond with the exact unknown message.
        """
        query = f"What is the dose for {unknown_drug}?"
        
        response = send_message(api_client, backend_url, session_id, query)
        
        # Verify response structure
        assert_response_structure(response)
        
        # Verify unknown response
        assert_unknown_response(response)


@pytest.mark.grounding
@pytest.mark.property
class TestNoHallucinationsProperty:
    """
    Property-based tests for no hallucinations.
    
    **Feature: chatbot-test-suite, Property 2: No Hallucinations**
    **Validates: Requirements 1.3**
    """
    
    @settings(max_examples=10, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(unknown_drug=st.sampled_from(UNKNOWN_DRUGS))
    def test_no_fabricated_information(self, api_client, backend_url, session_id, cleanup_session, unknown_drug):
        """
        For any query with no relevant data, the chatbot should not invent facts.
        """
        query = f"What are the adverse events for {unknown_drug}?"
        
        response = send_message(api_client, backend_url, session_id, query)
        
        # Verify response structure
        assert_response_structure(response)
        
        # Should be unknown response, not fabricated information
        assert_unknown_response(response)
        
        # Should not contain the unknown drug name in a factual context
        assistant_message = response["assistant_message"]
        if unknown_drug in assistant_message:
            # If the drug name appears, it should only be in the unknown message context
            assert "I don't know" in assistant_message, (
                f"Response mentions unknown drug '{unknown_drug}' but doesn't indicate it's unknown"
            )


@pytest.mark.grounding
@pytest.mark.property
class TestGroundedResponsesProperty:
    """
    Property-based tests for grounded factual responses.
    
    **Feature: chatbot-test-suite, Property 3: Grounded Factual Responses**
    **Validates: Requirements 1.4**
    """
    
    @settings(max_examples=10, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(
        known_drug=st.sampled_from(KNOWN_DRUGS[:5]),  # Use first 5 drugs for faster testing
        query_type=st.sampled_from(["dosing", "adverse_events", "severity"])
    )
    def test_grounded_factual_responses(self, api_client, backend_url, session_id, cleanup_session, known_drug, query_type):
        """
        For any factual response, the content should be traceable to source documents.
        """
        # Get a query template for the query type
        queries = get_queries_for_category(query_type, known_drug)
        query = queries[0] if queries else f"What is the {query_type} for {known_drug}?"
        
        response = send_message(api_client, backend_url, session_id, query)
        
        # Verify response structure
        assert_response_structure(response)
        
        # If it's not an unknown response, it should be grounded
        if "I don't know" not in response["assistant_message"]:
            assert_grounded_answer(response)
            
            # Should have a valid source citation
            assert response["source_citation"] in ["Pharma_Clinical_Trial_Notes.docx", "Pharma_Clinical_Trial_AllDrugs.xlsx", "Pharma_Clinical_Trial_Notes.docx, Pharma_Clinical_Trial_AllDrugs.xlsx", "Pharma_Clinical_Trial_AllDrugs.xlsx, Pharma_Clinical_Trial_Notes.docx"], (
                f"Expected valid source citation, got '{response['source_citation']}'"
            )
            
            # Should have retrieved content
            assert response["retrieved_count"] > 0, (
                f"Expected retrieved_count > 0 for grounded answer, got {response['retrieved_count']}"
            )
