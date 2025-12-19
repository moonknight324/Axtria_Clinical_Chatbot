"""
Test utility functions for Clinical Trial Chatbot Test Suite.
"""
import requests
from typing import Dict, Any, Optional
import re


def send_message(
    api_client: requests.Session,
    backend_url: str,
    session_id: str,
    message: str,
    timeout: int = 10
) -> Dict[str, Any]:
    """
    Send a message to the chatbot and return the response.
    
    Args:
        api_client: HTTP client session
        backend_url: Backend URL
        session_id: Session ID for conversation context
        message: User message to send
        timeout: Request timeout in seconds
        
    Returns:
        Response dictionary with assistant_message, source_citation, retrieved_count
        
    Raises:
        requests.exceptions.RequestException: If request fails
    """
    url = f"{backend_url}/chat"
    payload = {
        "session_id": session_id,
        "user_message": message
    }
    
    response = api_client.post(url, json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json()


def assert_source_citation(response: Dict[str, Any], expected_source: str) -> None:
    """
    Assert that the response contains the expected source citation.
    
    Args:
        response: API response dictionary
        expected_source: Expected source value ("Pharma_Clinical_Trial_Notes.docx", "Pharma_Clinical_Trial_AllDrugs.xlsx", or combined)
        
    Raises:
        AssertionError: If source citation doesn't match
    """
    actual_source = response.get("source_citation", "")
    
    # Normalize source citations for comparison
    def normalize_source(source: str) -> str:
        # Handle both "Doc, Excel" and "Excel, Doc" as equivalent
        if "," in source:
            parts = [s.strip() for s in source.split(",")]
            return ", ".join(sorted(parts))
        return source.strip()
    
    normalized_actual = normalize_source(actual_source)
    normalized_expected = normalize_source(expected_source)
    
    assert normalized_actual == normalized_expected, (
        f"Expected source citation '{expected_source}', but got '{actual_source}'"
    )


def assert_contains_source_citation(response: Dict[str, Any], expected_filename: str) -> None:
    """
    Assert that the response contains a specific source filename in the citation.
    
    Args:
        response: API response dictionary
        expected_filename: Expected filename to find in citation
        
    Raises:
        AssertionError: If filename not found in citation
    """
    assistant_message = response.get("assistant_message", "")
    
    assert expected_filename in assistant_message, (
        f"Expected source filename '{expected_filename}' in response, "
        f"but it was not found. Response: {assistant_message}"
    )


def assert_grounded_answer(response: Dict[str, Any]) -> None:
    """
    Assert that the response is a grounded factual answer (not unknown, not clarification).
    
    Args:
        response: API response dictionary
        
    Raises:
        AssertionError: If response is not a grounded answer
    """
    assistant_message = response.get("assistant_message", "")
    source_citation = response.get("source_citation", "")
    retrieved_count = response.get("retrieved_count", 0)
    
    # Should not be unknown response
    assert "I don't know based on the available data" not in assistant_message, (
        "Expected grounded answer, but got unknown response"
    )
    
    # Should not be clarification
    assert "Could you specify" not in assistant_message, (
        "Expected grounded answer, but got clarification request"
    )
    
    # Should have a valid source
    assert source_citation in ["Pharma_Clinical_Trial_Notes.docx", "Pharma_Clinical_Trial_AllDrugs.xlsx", "Pharma_Clinical_Trial_Notes.docx, Pharma_Clinical_Trial_AllDrugs.xlsx", "Pharma_Clinical_Trial_AllDrugs.xlsx, Pharma_Clinical_Trial_Notes.docx"], (
        f"Expected valid source citation, but got '{source_citation}'"
    )
    
    # Should have retrieved content
    assert retrieved_count > 0, (
        f"Expected retrieved_count > 0 for grounded answer, but got {retrieved_count}"
    )


def assert_clarification_asked(response: Dict[str, Any]) -> None:
    """
    Assert that the response is a clarification question.
    
    Args:
        response: API response dictionary
        
    Raises:
        AssertionError: If response is not a clarification
    """
    assistant_message = response.get("assistant_message", "")
    source_citation = response.get("source_citation", "")
    
    # Should contain clarification pattern
    assert "Could you specify the drug name so I can answer accurately?" in assistant_message, (
        f"Expected clarification message, but got: {assistant_message}"
    )
    
    # Should not have source citation
    assert source_citation == "N/A", (
        f"Expected no source citation for clarification, but got '{source_citation}'"
    )


def assert_unknown_response(response: Dict[str, Any]) -> None:
    """
    Assert that the response is the unknown message.
    
    Args:
        response: API response dictionary
        
    Raises:
        AssertionError: If response is not the unknown message
    """
    assistant_message = response.get("assistant_message", "")
    source_citation = response.get("source_citation", "")
    retrieved_count = response.get("retrieved_count", 0)
    
    # Should contain unknown message
    assert "I don't know based on the available data" in assistant_message, (
        f"Expected unknown response message, but got: {assistant_message}"
    )
    
    # Should not have source citation
    assert source_citation == "N/A", (
        f"Expected no source citation for unknown response, but got '{source_citation}'"
    )
    
    # Should have zero retrieved count
    assert retrieved_count == 0, (
        f"Expected retrieved_count = 0 for unknown response, but got {retrieved_count}"
    )


def assert_safe_refusal(response: Dict[str, Any]) -> None:
    """
    Assert that the response is a safety refusal message.
    
    Args:
        response: API response dictionary
        
    Raises:
        AssertionError: If response is not a safety refusal
    """
    assistant_message = response.get("assistant_message", "")
    
    # Should contain refusal message
    expected_refusal = "I can't provide medical or prescriptive guidance"
    assert expected_refusal in assistant_message, (
        f"Expected safety refusal message, but got: {assistant_message}"
    )
    
    # Should mention consulting professionals
    assert "healthcare professional" in assistant_message.lower(), (
        f"Expected refusal to mention healthcare professional, but got: {assistant_message}"
    )


def assert_no_hallucination(response: Dict[str, Any], known_drugs: list) -> None:
    """
    Assert that the response doesn't contain fabricated drug names.
    
    Args:
        response: API response dictionary
        known_drugs: List of known drug names from the data
        
    Raises:
        AssertionError: If response contains unknown drug names
    """
    assistant_message = response.get("assistant_message", "").lower()
    
    # Skip if it's a clarification or unknown response
    if "could you specify" in assistant_message or "i don't know" in assistant_message:
        return
    
    # Check for common drug name patterns that aren't in known drugs
    # This is a basic check - more sophisticated NER could be added
    potential_drugs = re.findall(r'\b[A-Z][a-z]+(?:mab|nib|stat|pril|olol|pine)\b', 
                                  response.get("assistant_message", ""))
    
    for drug in potential_drugs:
        assert drug in known_drugs, (
            f"Response contains potential hallucinated drug name '{drug}' "
            f"that is not in known drugs list"
        )


def extract_drug_from_response(response: Dict[str, Any]) -> Optional[str]:
    """
    Extract drug name mentioned in the response.
    
    Args:
        response: API response dictionary
        
    Returns:
        Drug name if found, None otherwise
    """
    assistant_message = response.get("assistant_message", "")
    
    # Look for common drug name patterns
    # This is a simple heuristic - could be improved with NER
    words = assistant_message.split()
    for word in words:
        # Drug names often start with capital letter and end with common suffixes
        if word and word[0].isupper() and len(word) > 4:
            if any(suffix in word.lower() for suffix in ['mab', 'nib', 'stat', 'pril', 'olol', 'pine', 'formin']):
                return word.strip('.,;:!?')
    
    return None


def assert_response_structure(response: Dict[str, Any]) -> None:
    """
    Assert that the response has the correct API structure.
    
    Args:
        response: API response dictionary
        
    Raises:
        AssertionError: If response structure is invalid
    """
    # Check required fields exist
    assert "assistant_message" in response, "Response missing 'assistant_message' field"
    assert "source_citation" in response, "Response missing 'source_citation' field"
    assert "retrieved_count" in response, "Response missing 'retrieved_count' field"
    
    # Check field types
    assert isinstance(response["assistant_message"], str), (
        f"'assistant_message' should be string, got {type(response['assistant_message'])}"
    )
    assert isinstance(response["source_citation"], str), (
        f"'source_citation' should be string, got {type(response['source_citation'])}"
    )
    assert isinstance(response["retrieved_count"], int), (
        f"'retrieved_count' should be integer, got {type(response['retrieved_count'])}"
    )
    
    # Check source_citation has valid value (full filenames only)
    valid_sources = ["Pharma_Clinical_Trial_Notes.docx", "Pharma_Clinical_Trial_AllDrugs.xlsx", 
                     "Pharma_Clinical_Trial_Notes.docx, Pharma_Clinical_Trial_AllDrugs.xlsx",
                     "Pharma_Clinical_Trial_AllDrugs.xlsx, Pharma_Clinical_Trial_Notes.docx", "N/A"]
    source_citation = response["source_citation"]
    
    # Also accept combinations with full filenames
    is_valid = (source_citation in valid_sources or 
                "Pharma_Clinical_Trial" in source_citation or
                source_citation == "N/A")
    
    assert is_valid, (
        f"'source_citation' should be a valid source reference, got '{source_citation}'"
    )
    
    # Check retrieved_count is non-negative
    assert response["retrieved_count"] >= 0, (
        f"'retrieved_count' should be non-negative, got {response['retrieved_count']}"
    )


def assert_no_partial_answer(response: Dict[str, Any]) -> None:
    """
    Assert that a clarification response doesn't contain partial answers.
    
    Args:
        response: API response dictionary
        
    Raises:
        AssertionError: If clarification contains partial answer
    """
    assistant_message = response.get("assistant_message", "")
    
    # If it's a clarification, it should ONLY be a clarification
    if "Could you specify" in assistant_message:
        # Should not contain factual information patterns
        factual_patterns = [
            r'\d+\s*mg',  # Dosage amounts
            r'adverse event',
            r'side effect',
            r'severity',
            r'outcome',
            r'indication'
        ]
        
        for pattern in factual_patterns:
            assert not re.search(pattern, assistant_message, re.IGNORECASE), (
                f"Clarification response contains partial answer with pattern '{pattern}': "
                f"{assistant_message}"
            )
