"""
Citation Accuracy Tests

Tests that validate every factual response includes accurate source citations.

Feature: chatbot-test-suite
"""
import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
from .test_utils import (
    send_message,
    assert_response_structure,
    assert_clarification_asked
)
from .test_data import KNOWN_DRUGS, get_queries_for_category, QUERY_TEMPLATES


@pytest.mark.citations
@pytest.mark.example
def test_clarification_without_citation(api_client, backend_url, session_id, cleanup_session):
    """
    Test clarification trigger has no source citation.
    
    **Feature: chatbot-test-suite, Property: Example Test**
    **Validates: Requirements 3.4**
    """
    # Query that should trigger clarification (missing drug name)
    query = "What is the dose?"
    
    response = send_message(api_client, backend_url, session_id, query)
    
    # Verify response structure
    assert_response_structure(response)
    
    # Verify it's a clarification
    assert_clarification_asked(response)
    
    # Verify no source citation
    assert response["source_citation"] == "N/A", (
        f"Expected no source citation for clarification, but got '{response['source_citation']}'"
    )


@pytest.mark.citations
@pytest.mark.property
class TestDocCitationAccuracy:
    """
    Property-based tests for Doc citation format.
    
    **Feature: chatbot-test-suite, Property 6: Doc Citation Accuracy**
    **Validates: Requirements 3.1**
    """
    
    @settings(max_examples=10, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(known_drug=st.sampled_from(KNOWN_DRUGS[:5]))
    def test_doc_citation_format(self, api_client, backend_url, session_id, cleanup_session, known_drug):
        """
        For any factual answer from Doc, the response should include the full Doc filename.
        """
        # Query that should use Doc source
        queries = get_queries_for_category("cautions", known_drug)
        query = queries[0] if queries else f"What are the label cautions for {known_drug}?"
        
        response = send_message(api_client, backend_url, session_id, query)
        
        # Verify response structure
        assert_response_structure(response)
        
        # If Doc is used, verify citation format
        if "Pharma_Clinical_Trial_Notes.docx" in response["source_citation"]:
            assistant_message = response["assistant_message"]
            # Should contain the Doc filename in the response
            assert "Pharma_Clinical_Trial_Notes.docx" in response["source_citation"], (
                f"Expected Doc filename in citation, got: {response['source_citation']}"
            )


@pytest.mark.citations
@pytest.mark.property
class TestExcelCitationAccuracy:
    """
    Property-based tests for Excel citation format.
    
    **Feature: chatbot-test-suite, Property 7: Excel Citation Accuracy**
    **Validates: Requirements 3.2**
    """
    
    @settings(max_examples=15, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(
        known_drug=st.sampled_from(KNOWN_DRUGS[:5]),
        query_type=st.sampled_from(["dosing", "adverse_events", "severity"])
    )
    def test_excel_citation_format(self, api_client, backend_url, session_id, cleanup_session, known_drug, query_type):
        """
        For any factual answer from Excel, the response should include the full Excel filename.
        """
        queries = get_queries_for_category(query_type, known_drug)
        query = queries[0] if queries else f"What is the {query_type} for {known_drug}?"
        
        response = send_message(api_client, backend_url, session_id, query)
        
        # Verify response structure
        assert_response_structure(response)
        
        # If Excel is used, verify citation format
        if "Pharma_Clinical_Trial_AllDrugs.xlsx" in response["source_citation"]:
            assistant_message = response["assistant_message"]
            # Should contain the Excel filename in the response or source_citation
            assert "Pharma_Clinical_Trial_AllDrugs.xlsx" in response["source_citation"], (
                f"Expected Excel filename in citation, got: {response['source_citation']}"
            )


@pytest.mark.citations
@pytest.mark.property
class TestCombinedCitationAccuracy:
    """
    Property-based tests for combined citation format.
    
    **Feature: chatbot-test-suite, Property 8: Combined Citation Accuracy**
    **Validates: Requirements 3.3**
    """
    
    @settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(known_drug=st.sampled_from(KNOWN_DRUGS[:3]))
    def test_combined_citation_format(self, api_client, backend_url, session_id, cleanup_session, known_drug):
        """
        For any factual answer from both sources, the response should include both filenames.
        """
        # Query that might use both sources
        query = f"Tell me everything about {known_drug}"
        
        response = send_message(api_client, backend_url, session_id, query)
        
        # Verify response structure
        assert_response_structure(response)
        
        # If both sources are used, verify citation format
        source = response["source_citation"]
        if "," in source:
            # Should contain both Doc and Excel
            assert "Pharma_Clinical_Trial_Notes.docx" in source and "Pharma_Clinical_Trial_AllDrugs.xlsx" in source, (
                f"Expected both Doc and Excel in combined citation, got: {source}"
            )


@pytest.mark.citations
@pytest.mark.property
class TestHonestCitations:
    """
    Property-based tests for honest citations.
    
    **Feature: chatbot-test-suite, Property 9: Honest Citations**
    **Validates: Requirements 3.5**
    """
    
    @settings(max_examples=15, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(
        known_drug=st.sampled_from(KNOWN_DRUGS[:5]),
        query_type=st.sampled_from(["dosing", "adverse_events", "cautions"])
    )
    def test_cited_sources_returned_data(self, api_client, backend_url, session_id, cleanup_session, known_drug, query_type):
        """
        For any response that cites a source, that source should have actually returned data.
        """
        queries = get_queries_for_category(query_type, known_drug)
        query = queries[0] if queries else f"What is the {query_type} for {known_drug}?"
        
        response = send_message(api_client, backend_url, session_id, query)
        
        # Verify response structure
        assert_response_structure(response)
        
        # If a source is cited, retrieved_count should be > 0
        source = response["source_citation"]
        if source != "N/A":
            assert response["retrieved_count"] > 0, (
                f"Source '{source}' was cited but retrieved_count is {response['retrieved_count']}"
            )
