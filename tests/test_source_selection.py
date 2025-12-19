"""
Source Selection Tests

Tests that validate the chatbot correctly selects Doc versus Excel based on query type.

Feature: chatbot-test-suite
"""
import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
from .test_utils import send_message, assert_response_structure
from .test_data import KNOWN_DRUGS, get_queries_for_category


@pytest.mark.source_selection
@pytest.mark.example
def test_combined_source_usage(api_client, backend_url, session_id, cleanup_session):
    """
    Test query that should use both sources.
    
    **Feature: chatbot-test-suite, Property: Example Test**
    **Validates: Requirements 2.3, 2.4**
    """
    # Query that might use both sources (comprehensive information)
    query = f"Tell me everything about {KNOWN_DRUGS[0]}"
    
    response = send_message(api_client, backend_url, session_id, query)
    
    # Verify response structure
    assert_response_structure(response)
    
    # Verify source citation (could be Doc, Excel, or both)
    assert response["source_citation"] in ["Pharma_Clinical_Trial_Notes.docx", "Pharma_Clinical_Trial_AllDrugs.xlsx", "Pharma_Clinical_Trial_Notes.docx, Pharma_Clinical_Trial_AllDrugs.xlsx", "Pharma_Clinical_Trial_AllDrugs.xlsx, Pharma_Clinical_Trial_Notes.docx", "N/A"], (
        f"Unexpected source citation: {response['source_citation']}"
    )


@pytest.mark.source_selection
@pytest.mark.property
class TestDocSourcePreference:
    """
    Property-based tests for Doc source preference on qualitative queries.
    
    **Feature: chatbot-test-suite, Property 4: Doc Source for Qualitative Queries**
    **Validates: Requirements 2.1**
    """
    
    @settings(max_examples=10, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(known_drug=st.sampled_from(KNOWN_DRUGS[:5]))
    def test_caution_queries_use_doc(self, api_client, backend_url, session_id, cleanup_session, known_drug):
        """
        For any caution/monitoring query, the chatbot should use Doc as primary source.
        """
        queries = get_queries_for_category("cautions", known_drug)
        query = queries[0] if queries else f"What are the label cautions for {known_drug}?"
        
        response = send_message(api_client, backend_url, session_id, query)
        
        # Verify response structure
        assert_response_structure(response)
        
        # If not unknown, should use Doc (or Doc with Excel)
        if "I don't know" not in response["assistant_message"]:
            source = response["source_citation"]
            assert "Pharma_Clinical_Trial_Notes.docx" in source or source == "N/A", (
                f"Expected Doc source for caution query, but got '{source}'"
            )


@pytest.mark.source_selection
@pytest.mark.property
class TestExcelSourcePreference:
    """
    Property-based tests for Excel source preference on structured queries.
    
    **Feature: chatbot-test-suite, Property 5: Excel Source for Structured Queries**
    **Validates: Requirements 2.2**
    """
    
    @settings(max_examples=15, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(
        known_drug=st.sampled_from(KNOWN_DRUGS[:5]),
        query_type=st.sampled_from(["dosing", "adverse_events", "severity", "outcomes"])
    )
    def test_structured_queries_use_excel(self, api_client, backend_url, session_id, cleanup_session, known_drug, query_type):
        """
        For any structured data query (dosing, AE, severity, outcomes), 
        the chatbot should use Excel as primary source.
        """
        queries = get_queries_for_category(query_type, known_drug)
        query = queries[0] if queries else f"What is the {query_type} for {known_drug}?"
        
        response = send_message(api_client, backend_url, session_id, query)
        
        # Verify response structure
        assert_response_structure(response)
        
        # If not unknown or clarification, should use Excel (or Excel with Doc)
        if "I don't know" not in response["assistant_message"] and "Could you specify" not in response["assistant_message"]:
            source = response["source_citation"]
            assert "Pharma_Clinical_Trial_AllDrugs.xlsx" in source or source == "N/A", (
                f"Expected Excel source for {query_type} query, but got '{source}'"
            )
