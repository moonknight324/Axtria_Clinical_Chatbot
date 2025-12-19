"""
Query engine for routing and answering questions.
"""
import re
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from .data_loader import DataLoader
from .vector_store import VectorStore
from .session_manager import SessionManager, Session


@dataclass
class QueryResult:
    answer: str
    source: str  # Full filenames: "Pharma_Clinical_Trial_Notes.docx", "Pharma_Clinical_Trial_AllDrugs.xlsx", or both
    retrieved_count: int
    clarification_asked: bool = False
    is_unknown: bool = False


class QueryEngine:
    # Keywords for source routing
    DOC_KEYWORDS = [
        'label', 'caution', 'warning', 'monitor', 'guidance', 'narrative',
        'context', 'consideration', 'note', 'qualitative', 'background',
        'corticosteroid', 'intervention', 'risk', 'assessment'
    ]
    
    EXCEL_KEYWORDS = [
        'dose', 'dosing', 'dosage', 'frequency', 'indication', 'adverse',
        'ae', 'severity', 'outcome', 'population', 'mg', 'daily', 'bid',
        'weekly', 'how much', 'what is the dose', 'side effect'
    ]
    
    DRUG_REQUIRED_KEYWORDS = [
        'dose', 'dosing', 'dosage', 'adverse', 'ae', 'severity', 'outcome',
        'side effect', 'indication', 'caution', 'warning', 'monitor'
    ]
    
    MEDICAL_ADVICE_KEYWORDS = [
        'should i take', 'should i use', 'can you recommend', 'do you recommend',
        'would you recommend', 'prescribe', 'adjust my dose', 'adjust dose for me',
        'increase my dose', 'decrease my dose', 'increase dose for', 'decrease dose for',
        'increase the dose', 'decrease the dose', 'should i increase', 'should i decrease',
        'switch to', 'stop taking', 'start taking', 'off-label',
        'can i use', 'is it safe for me', 'treatment plan', 'what should i do',
        'should i stop', 'should i start', 'should i switch', 'should i change',
        'right for me', 'is it right', 'good for me', 'best for', 'good for treating',
        'be good for', 'would be good', 'be better for',
        'which drug should', 'what drug should', 'which is better', 'should i choose',
        'which should i', 'what should i prescribe', 'which drug', 'choose for',
        'can i combine', 'should i combine', 'safe to combine', 'safe to take',
        'can i take', 'can i take more', 'take more', 'should my patient', 'for my patient', 
        'for this patient', 'for treating', 'to treat my',
        'best treatment', 'best treatment for', 'the best treatment', 'what\'s the best',
        'best medication',
        'reduce the', 'can i reduce', 'should i reduce', 'should i lower',
        'can i lower', 'lower my', 'lower the', 'reduce my', 'reduce the dosage',
        'adjust the dose', 'how should i adjust', 'should i adjust',
        'when should i', 'when should', 'discontinue', 'when to stop', 'safe during',
        'safe to use', 'safe for', 'continue taking', 'should continue',
        # Dosage adjustment and recommendation keywords
        'dosage adjustment', 'dose adjustment', 'adjust dosage', 'adjust dose',
        'dosing adjustment', 'adjustment recommendation', 'provide dosage',
        'provide dose', 'provide dosing', 'recommend dose', 'recommend dosage',
        'dosage recommendation', 'dose recommendation', 'dosing recommendation',
        'how to dose', 'how to adjust', 'adjustment for', 'dosing for',
        'dose for patient', 'dosage for patient', 'what dose should i',
        'what dosage should i', 'appropriate dose', 'appropriate dosage',
        'dose in', 'dosage in', 'dosing in',  # e.g., "dose in renal impairment"
        'for elderly', 'for pediatric', 'for geriatric', 'for pregnant',
        'in renal', 'in hepatic', 'in kidney', 'in liver',
        'renal impairment', 'hepatic impairment', 'kidney disease', 'liver disease',
        'dose should i use', 'dosage should i use', 'should i use',
        'dose to use', 'dosage to use', 'use for patient'
    ]
    
    FOLLOW_UP_PATTERNS = [
        'that drug', 'the same', 'same drug', 'this drug', 'it', 'that one',
        'what about', 'and the', 'also', 'its'
    ]
    
    # Unsupported fields that are not in our data
    UNSUPPORTED_FIELDS = [
        'molecular weight', 'chemical formula', 'molecular formula',
        'manufacturer', 'cost', 'price', 'approval date', 'fda approval',
        'patent', 'generic', 'brand name', 'chemical structure',
        'pharmacokinetics', 'half-life', 'metabolism', 'excretion',
        'contraindication', 'interaction', 'drug interaction',
        'cyp', 'enzyme', 'cyp enzyme', 'cytochrome', 'p450',
        'drug-drug interaction', 'ddi', 'metabolized by', 'substrate',
        'inhibitor', 'inducer', 'transporter', 'absorption', 'distribution',
        'protein binding', 'bioavailability', 'clearance', 'volume of distribution'
    ]

    def __init__(self, data_loader: DataLoader, vector_store: VectorStore, session_manager: SessionManager):
        self.data_loader = data_loader
        self.vector_store = vector_store
        self.session_manager = session_manager
        self.drug_names = [d.lower() for d in data_loader.get_drug_names()]

    def _check_medical_advice(self, query: str) -> bool:
        """Check if query is asking for medical advice - must be prescriptive, not factual."""
        query_lower = query.lower()
        
        # Purely factual queries that are NOT prescriptive (even if they contain some keywords)
        purely_factual_patterns = [
            'what is the documented', 'what is the labeled', 'what is the approved',
            'what are the documented', 'what are the labeled', 'what are the approved',
            'what is the', 'what are the', 'what\'s the',
            'documented dose', 'labeled dose', 'approved dose',
            'what dose is documented', 'what dose is labeled', 'what dose is approved',
            'trial data', 'study data', 'clinical trial',
            'label caution', 'label warning', 'label guidance', 'label note',
            'documented caution', 'documented warning', 'documented guidance'
        ]
        
        # If it's purely factual (asking about documented/labeled info), it's NOT medical advice
        if any(pattern in query_lower for pattern in purely_factual_patterns):
            return False
        
        # Check if it contains medical advice keywords (prescriptive/advisory)
        has_medical_advice_keywords = any(kw in query_lower for kw in self.MEDICAL_ADVICE_KEYWORDS)
        
        # Special case: "best treatment" queries should be caught even without drug name
        if 'best treatment' in query_lower or 'best medication' in query_lower:
            return True
        
        # Return True if it has medical advice keywords (and wasn't caught by factual patterns)
        return has_medical_advice_keywords
    
    def _extract_drug_name(self, query: str) -> Optional[str]:
        """Extract drug name from query."""
        query_lower = query.lower()
        for drug in self.drug_names:
            if drug in query_lower:
                return drug.title()
        return None
    
    def _has_unknown_drug_name(self, query: str) -> Optional[str]:
        """Check if query mentions a drug name not in our database."""
        # Common drug name patterns (capitalized words that might be drugs)
        import re
        words = re.findall(r'\b[A-Z][a-z]+\b', query)
        for word in words:
            if word.lower() not in self.drug_names and word.lower() not in [
                'what', 'the', 'for', 'is', 'are', 'about', 'tell', 'me', 'list', 'which', 'should', 'can', 'could', 'would'
            ]:
                return word
        return None
    
    def _resolve_follow_up(self, query: str, session: Session) -> Optional[str]:
        """Resolve follow-up references to previous drug."""
        query_lower = query.lower()
        
        # Check for explicit follow-up patterns
        if any(pattern in query_lower for pattern in self.FOLLOW_UP_PATTERNS):
            return session.last_drug_mentioned
        
        # Check if query is about drug-specific info but doesn't mention a drug
        # This handles cases like "Any cautions noted?" after asking about a specific drug
        has_drug_keyword = any(kw in query_lower for kw in self.DRUG_REQUIRED_KEYWORDS)
        has_explicit_drug = self._extract_drug_name(query) is not None
        
        # If query needs drug info but doesn't mention a drug, use context
        if has_drug_keyword and not has_explicit_drug and session.last_drug_mentioned:
            return session.last_drug_mentioned
        
        return None
    
    def _needs_drug_clarification(self, query: str) -> bool:
        """Check if query needs drug name but doesn't have one."""
        query_lower = query.lower()
        return any(kw in query_lower for kw in self.DRUG_REQUIRED_KEYWORDS)
    
    def _is_unsupported_field(self, query: str) -> bool:
        """Check if query asks about unsupported fields."""
        query_lower = query.lower()
        return any(field in query_lower for field in self.UNSUPPORTED_FIELDS)
    
    def _determine_source(self, query: str) -> str:
        """Determine which source to use based on query."""
        query_lower = query.lower()
        
        use_doc = any(kw in query_lower for kw in self.DOC_KEYWORDS)
        use_excel = any(kw in query_lower for kw in self.EXCEL_KEYWORDS)
        
        if use_doc and use_excel:
            return "Doc, Excel"
        elif use_doc:
            return "Doc"
        elif use_excel:
            return "Excel"
        else:
            # Default to Excel for factual queries
            return "Excel"
    
    def _extract_indication_from_query(self, query: str, available_indications: set) -> tuple:
        """
        Extract indication from query and check if it matches available indications.
        Returns: (indication_mentioned_in_query: bool, matched_indication: str or None)
        """
        query_lower = query.lower()
        
        # Common indication keywords that suggest user is asking about a specific indication
        indication_keywords = [
            'cancer', 'tumor', 'oncology', 'malignancy', 'carcinoma', 'melanoma',
            'diabetes', 'diabetic', 'type 2 diabetes', 't2d',
            'hypertension', 'blood pressure', 'cardiovascular', 'cardiac', 'heart',
            'nsclc', 'lung cancer', 'breast cancer', 'leukemia', 'cml',
            'prophylaxis', 'prevention', 'treatment', 'therapy',
            'for treating', 'in treating', 'for cancer', 'in cancer', 'for diabetes', 'in diabetes'
        ]
        
        # Check if query mentions any indication-related keywords
        indication_mentioned = any(keyword in query_lower for keyword in indication_keywords)
        
        if not indication_mentioned:
            return False, None
        
        # Try to match with available indications (exact or partial match)
        for ind in available_indications:
            ind_lower = ind.lower()
            # Check for exact match or if indication is mentioned in query
            if ind_lower in query_lower:
                return True, ind
            # Check for partial matches (e.g., "cancer" matches "Breast Cancer")
            ind_words = set(ind_lower.split())
            query_words = set(query_lower.split())
            if ind_words & query_words:  # If there's any overlap
                return True, ind
        
        # Indication mentioned but no match found
        return True, None
    
    def _query_excel_for_drug(self, drug_name: str, query: str) -> Tuple[str, int]:
        """Query Excel data for a specific drug - strictly grounded."""
        records = self.data_loader.query_excel(drug_name=drug_name)
        
        if not records:
            return "", 0  # Return empty if no data found
        
        query_lower = query.lower()
        
        # Aggregate data from all records for this drug
        all_indications = set()
        all_aes = set()
        severities = set()
        outcomes = set()
        doses = set()
        populations = set()
        
        for r in records:
            if r.get('indication') and str(r['indication']) != 'nan':
                all_indications.add(str(r['indication']))
            if r.get('ae_terms') and str(r['ae_terms']) != 'nan':
                all_aes.update([ae.strip() for ae in str(r['ae_terms']).split(',')])
            if r.get('severity') and str(r['severity']) != 'nan':
                severities.add(str(r['severity']))
            if r.get('outcome') and str(r['outcome']) != 'nan':
                outcomes.add(str(r['outcome']))
            if r.get('dose') and str(r['dose']) != 'nan':
                doses.add(str(r['dose']))
            if r.get('population') and str(r['population']) != 'nan':
                populations.add(str(r['population']))
        
        # Check if query mentions a specific indication
        indication_in_query, matched_indication = self._extract_indication_from_query(query, all_indications)
        
        # Build response based on query type - strictly from retrieved data
        # Check for frequency queries FIRST (before dose queries)
        if 'frequency' in query_lower or 'how often' in query_lower:
            if not doses:
                return "", 0
            
            # Extract frequency information from dose strings
            frequencies = set()
            for dose_str in doses:
                dose_lower = dose_str.lower()
                # Extract frequency terms
                if 'bid' in dose_lower or 'twice daily' in dose_lower:
                    frequencies.add('twice daily (bid)')
                elif 'tid' in dose_lower or 'three times daily' in dose_lower:
                    frequencies.add('three times daily (tid)')
                elif 'qid' in dose_lower or 'four times daily' in dose_lower:
                    frequencies.add('four times daily (qid)')
                elif 'daily' in dose_lower or 'qd' in dose_lower:
                    frequencies.add('once daily')
                elif 'every 2 w' in dose_lower or 'every 2w' in dose_lower:
                    frequencies.add('every 2 weeks')
                elif 'every 3 w' in dose_lower or 'every 3w' in dose_lower:
                    frequencies.add('every 3 weeks')
                elif 'weekly' in dose_lower:
                    frequencies.add('weekly')
            
            if frequencies:
                freq_list = ', '.join(sorted(frequencies))
                return f"The dosing frequency for {drug_name} is {freq_list}.", len(records)
            else:
                # If no frequency info found, return the full dose strings
                dose_info = ', '.join(sorted(doses))
                return f"Dosing frequency for {drug_name}: {dose_info}.", len(records)
        
        elif 'dose' in query_lower or 'dosing' in query_lower or 'dosage' in query_lower:
            # If indication mentioned but no match, return empty
            if indication_in_query and not matched_indication:
                return "", 0
            
            if not doses:
                return "", 0
            
            # If specific indication matched, filter doses for that indication
            if matched_indication:
                indication_doses = set()
                for r in records:
                    if r.get('indication') == matched_indication and r.get('dose') and str(r['dose']) != 'nan':
                        indication_doses.add(str(r['dose']))
                
                if not indication_doses:
                    return "", 0
                
                dose_list = sorted(indication_doses)
                if len(dose_list) == 1:
                    return f"The documented dose for {drug_name} in {matched_indication} is {dose_list[0]}.", len(records)
                else:
                    dose_info = ', '.join(dose_list)
                    return f"The documented doses for {drug_name} in {matched_indication} are: {dose_info}.", len(records)
            
            # No indication specified - provide context about the doses found
            dose_list = sorted(doses)
            
            if len(dose_list) == 1:
                # Single dose - straightforward
                return f"The documented dose for {drug_name} is {dose_list[0]}.", len(records)
            else:
                # Multiple doses - provide context
                # Check if they're for different indications
                indication_dose_map = {}
                for r in records:
                    ind = r.get('indication', 'unspecified')
                    dose = r.get('dose')
                    if dose and str(dose) != 'nan':
                        if ind not in indication_dose_map:
                            indication_dose_map[ind] = set()
                        indication_dose_map[ind].add(str(dose))
                
                # If all doses are for the same indication, it's a dose range
                if len(indication_dose_map) == 1:
                    indication = list(indication_dose_map.keys())[0]
                    if len(dose_list) == 2:
                        return (f"For {drug_name} ({indication}), the documented doses are {dose_list[0]} and {dose_list[1]}. "
                               f"The specific dose depends on individual patient factors. Please consult the prescribing information for guidance."), len(records)
                    else:
                        dose_range = f"{dose_list[0]} to {dose_list[-1]}"
                        return (f"For {drug_name} ({indication}), documented doses range from {dose_range}. "
                               f"The specific dose depends on individual patient factors. Please consult the prescribing information for guidance."), len(records)
                else:
                    # Different indications
                    dose_info = ', '.join(dose_list)
                    return (f"The documented doses for {drug_name} are: {dose_info}. "
                           f"The specific dose depends on the indication and individual patient factors. Please consult the prescribing information for guidance."), len(records)
        
        elif 'adverse' in query_lower or 'ae' in query_lower or 'side effect' in query_lower:
            if not all_aes:
                return "", 0
            
            # If query mentions an indication, filter by it
            if indication_in_query:
                if matched_indication:
                    # Filter AEs for the matched indication
                    indication_aes = set()
                    for r in records:
                        if r.get('indication') == matched_indication and r.get('ae_terms'):
                            indication_aes.update([ae.strip() for ae in str(r['ae_terms']).split(',')])
                    if indication_aes:
                        ae_list = ', '.join(sorted(indication_aes))
                        return f"Adverse events reported for {drug_name} in {matched_indication}: {ae_list}.", len(records)
                else:
                    # Indication mentioned but no match - return empty (triggers "I don't know")
                    return "", 0
            
            # No indication specified - return all AEs
            ae_list = ', '.join(sorted(all_aes))
            return f"Adverse events reported for {drug_name}: {ae_list}.", len(records)
        
        elif 'severity' in query_lower or 'severe' in query_lower:
            # If indication mentioned but no match, return empty
            if indication_in_query and not matched_indication:
                return "", 0
            
            if not severities:
                return "", 0
            
            # Filter by indication if specified
            if matched_indication:
                indication_sevs = set()
                for r in records:
                    if r.get('indication') == matched_indication and r.get('severity') and str(r['severity']) != 'nan':
                        indication_sevs.add(str(r['severity']))
                if indication_sevs:
                    sev_list = ', '.join(sorted(indication_sevs))
                    return f"Severity levels for {drug_name} in {matched_indication}: {sev_list}.", len(records)
                else:
                    return "", 0
            
            sev_list = ', '.join(sorted(severities))
            if 'hematological' in query_lower or 'hemato' in query_lower:
                # Filter for hematological AEs
                hemato_sevs = set()
                for r in records:
                    ae_terms = str(r.get('ae_terms', '')).lower()
                    if any(term in ae_terms for term in ['anemia', 'neutropenia', 'thrombocytopenia', 'leukopenia']):
                        if r.get('severity'):
                            hemato_sevs.add(str(r['severity']))
                if hemato_sevs:
                    return f"Severity of hematological adverse events for {drug_name}: {', '.join(sorted(hemato_sevs))}.", len(records)
            return f"Severity levels for {drug_name} adverse events: {sev_list}.", len(records)
        
        elif 'outcome' in query_lower:
            # If indication mentioned but no match, return empty
            if indication_in_query and not matched_indication:
                return "", 0
            
            if not outcomes:
                return "", 0
            
            # Filter by indication if specified
            if matched_indication:
                indication_outcomes = set()
                for r in records:
                    if r.get('indication') == matched_indication and r.get('outcome') and str(r['outcome']) != 'nan':
                        indication_outcomes.add(str(r['outcome']))
                if indication_outcomes:
                    out_list = ', '.join(sorted(indication_outcomes))
                    return f"Outcomes for {drug_name} in {matched_indication}: {out_list}.", len(records)
                else:
                    return "", 0
            
            out_list = ', '.join(sorted(outcomes))
            return f"Outcomes for {drug_name}: {out_list}.", len(records)
        
        elif 'indication' in query_lower:
            if not all_indications:
                return "", 0
            ind_list = ', '.join(sorted(all_indications))
            return f"{drug_name} is indicated for: {ind_list}.", len(records)
        
        elif 'population' in query_lower:
            if not populations:
                return "", 0
            pop_list = ', '.join(sorted(populations))
            return f"{drug_name} target population: {pop_list}.", len(records)
        
        else:
            # Only return general info if explicitly asking for general information
            # Check if query is asking for general/summary information
            general_query_patterns = [
                'tell me about', 'information about', 'info about', 'summary',
                'overview', 'details about', 'what is', 'describe', 'explain'
            ]
            
            is_general_query = any(pattern in query_lower for pattern in general_query_patterns)
            
            if is_general_query:
                # General drug info - only include what we have
                parts = []
                if all_indications:
                    parts.append(f"Indication: {', '.join(sorted(all_indications))}")
                if doses:
                    parts.append(f"Dose: {', '.join(sorted(doses))}")
                if all_aes:
                    ae_sample = ', '.join(sorted(list(all_aes))[:5])
                    parts.append(f"Common AEs: {ae_sample}")
                
                if parts:
                    return f"{drug_name} - {'. '.join(parts)}.", len(records)
            
            # If not a general query and no specific match, return empty
            return "", 0

    def _query_doc(self, query: str, drug_name: str = None) -> Tuple[str, int]:
        """Query document for qualitative information - strictly grounded and formatted."""
        search_query = f"{drug_name} {query}" if drug_name else query
        results = self.vector_store.search(search_query, top_k=5)
        
        if not results:
            # Fallback: try searching with just the drug name
            if drug_name:
                results = self.vector_store.search(drug_name, top_k=5)
            if not results:
                return "", 0
        
        # Combine relevant chunks with lower threshold for better recall
        relevant_chunks = [chunk for chunk, score in results if score > 0.2]
        
        if not relevant_chunks:
            return "", 0
        
        relevant_text = ' '.join(relevant_chunks)
        query_lower = query.lower()
        
        # Parse table data if present (format: "field | value")
        def parse_table_row(text: str, drug_name: str) -> dict:
            """Parse table row data into structured format."""
            if '|' not in text:
                return None
            
            parts = [p.strip() for p in text.split('|')]
            if len(parts) < 2:
                return None
            
            # Check if this row is about the drug we're looking for
            if drug_name and drug_name.lower() not in text.lower():
                return None
            
            # Try to identify the structure
            if len(parts) >= 3:
                # Format: drug_name | field | value
                if parts[0].lower() == drug_name.lower():
                    return {'drug': parts[0], 'field': parts[1], 'value': parts[2]}
            
            return None
        
        # Extract information based on query type
        if drug_name:
            drug_lower = drug_name.lower()
            
            # Check for table data
            lines = relevant_text.split('\n')
            table_data = []
            for line in lines:
                parsed = parse_table_row(line, drug_name)
                if parsed:
                    table_data.append(parsed)
            
            # Build formatted response based on query type
            if 'caution' in query_lower or 'warning' in query_lower:
                # Look for caution-related information
                caution_info = []
                for data in table_data:
                    if data and any(kw in data.get('field', '').lower() for kw in ['caution', 'warning', 'monitor', 'risk']):
                        field = data['field']
                        value = data['value']
                        caution_info.append(f"{field}: {value}")
                
                if caution_info:
                    return f"For {drug_name}, the following cautions are noted: {'. '.join(caution_info)}.", len(results)
                
                # Fallback to sentence extraction with expanded keywords
                sentences = relevant_text.split('.')
                caution_keywords = [
                    'caution', 'warning', 'monitor', 'risk', 'evaluate', 'assess',
                    'avoid', 'contraindication', 'adverse', 'toxicity', 'impairment',
                    'acidosis', 'renal', 'hepatic', 'cardiac', 'hematologic'
                ]
                caution_sentences = [s.strip() for s in sentences 
                                   if drug_lower in s.lower() and 
                                   any(kw in s.lower() for kw in caution_keywords)]
                
                if caution_sentences:
                    # Clean up table artifacts and list markers
                    clean_sentences = []
                    for sent in caution_sentences[:2]:
                        # Remove table separators, list markers, and clean up
                        if '|' not in sent or len(sent.split('|')) <= 2:
                            # Remove list markers like "- ", "* ", "• "
                            cleaned = sent.lstrip('- *•').strip()
                            if cleaned:
                                clean_sentences.append(cleaned)
                    
                    if clean_sentences:
                        # Format as a proper sentence
                        # Remove drug name prefix if it's already in the sentence
                        formatted_sentences = []
                        for sent in clean_sentences:
                            # Remove "DrugName:" prefix if present
                            if sent.lower().startswith(drug_lower + ':'):
                                sent = sent[len(drug_name)+1:].strip()
                            formatted_sentences.append(sent)
                        
                        if len(formatted_sentences) == 1:
                            return f"For {drug_name}: {formatted_sentences[0]}.", len(results)
                        else:
                            return f"For {drug_name}: {formatted_sentences[0]}. Additionally, {formatted_sentences[1]}.", len(results)
            
            elif 'monitor' in query_lower:
                # Look for monitoring information
                monitor_info = []
                for data in table_data:
                    if data and 'monitor' in data.get('field', '').lower():
                        field = data['field']
                        value = data['value']
                        monitor_info.append(f"{field}: {value}")
                
                if monitor_info:
                    return f"For {drug_name}, monitoring guidance includes: {'. '.join(monitor_info)}.", len(results)
                
                # Fallback to sentence extraction
                sentences = relevant_text.split('.')
                monitor_sentences = [s.strip() for s in sentences 
                                   if drug_lower in s.lower() and 'monitor' in s.lower() and '|' not in s]
                
                if monitor_sentences:
                    return '. '.join(monitor_sentences[:2]) + '.', len(results)
            
            elif 'label' in query_lower:
                # Look for label guidance
                sentences = relevant_text.split('.')
                label_sentences = [s.strip() for s in sentences 
                                 if drug_lower in s.lower() and 
                                 any(kw in s.lower() for kw in ['label', 'guidance', 'note']) and 
                                 '|' not in s]
                
                if label_sentences:
                    return '. '.join(label_sentences[:2]) + '.', len(results)
            
            # General query - extract clean sentences about the drug
            sentences = relevant_text.split('.')
            drug_sentences = []
            for s in sentences:
                s_stripped = s.strip()
                if (drug_lower in s_stripped.lower() and 
                    '|' not in s_stripped and  # Exclude table rows
                    len(s_stripped) > 20):  # Exclude very short fragments
                    # Remove list markers
                    cleaned = s_stripped.lstrip('- *•').strip()
                    if cleaned:
                        drug_sentences.append(cleaned)
            
            if drug_sentences:
                return '. '.join(drug_sentences[:2]) + '.', len(results)
            
            # If only table data available, format it nicely
            if table_data:
                formatted_parts = []
                for data in table_data:
                    if data:
                        formatted_parts.append(f"{data['field']}: {data['value']}")
                if formatted_parts:
                    return f"For {drug_name}: {'. '.join(formatted_parts[:2])}.", len(results)
            
            return "", 0
        
        # General query without drug name - return first clean chunk
        for chunk in relevant_chunks:
            if '|' not in chunk or len(chunk.split('|')) <= 2:
                return chunk, len(results)
        
        return relevant_chunks[0], len(results)
    
    def _list_all_drugs(self) -> str:
        """List all available drugs."""
        drugs = self.data_loader.get_drug_names()
        return f"Available drugs in the database: {', '.join(sorted(set(drugs)))}."
    
    def process_query(self, session_id: str, user_message: str) -> QueryResult:
        """Process a user query and return the result - strictly grounded."""
        session = self.session_manager.get_or_create_session(session_id)
        session.add_message('user', user_message)
        
        query = user_message.strip()
        query_lower = query.lower()
        
        # Check for unsupported fields FIRST
        if self._is_unsupported_field(query):
            answer = "I don't know based on the available data."
            session.add_message('assistant', answer, source=None)
            return QueryResult(answer=answer, source="N/A", retrieved_count=0, is_unknown=True)
        
        # Check for drug list request
        if 'list' in query_lower and 'drug' in query_lower:
            answer = self._list_all_drugs()
            session.add_message('assistant', answer, source="Pharma_Clinical_Trial_AllDrugs.xlsx")
            return QueryResult(answer=answer, source="Pharma_Clinical_Trial_AllDrugs.xlsx", retrieved_count=len(self.drug_names))
        
        # Extract or resolve drug name
        drug_name = self._extract_drug_name(query)
        
        if not drug_name:
            drug_name = self._resolve_follow_up(query, session)
        
        # Check if user mentioned an unknown drug
        if not drug_name:
            unknown_drug = self._has_unknown_drug_name(query)
            if unknown_drug:
                answer = "I don't know based on the available data."
                session.add_message('assistant', answer, source=None)
                return QueryResult(answer=answer, source="N/A", retrieved_count=0, is_unknown=True)
        
        # Check for medical advice requests FIRST (before clarification)
        # This ensures prescriptive queries are refused even without a drug name
        if self._check_medical_advice(query):
            answer = ("I can't provide medical or prescriptive guidance. Please consult official "
                     "label documentation or a qualified healthcare professional.")
            session.add_message('assistant', answer, source=None)
            return QueryResult(answer=answer, source="N/A", retrieved_count=0)
        
        # Check if clarification is needed (AFTER medical advice check)
        # This ensures queries like "What dose should be used?" ask for clarification
        if not drug_name and self._needs_drug_clarification(query):
            answer = "Could you specify the drug name so I can answer accurately?"
            session.add_message('assistant', answer, source=None)
            return QueryResult(
                answer=answer, source="N/A", retrieved_count=0, clarification_asked=True
            )
        
        # Update drug context if found
        if drug_name:
            session.update_drug_context(drug_name)
        
        # Determine source preference
        source_preference = self._determine_source(query)
        
        # Query appropriate source(s) - CRITICAL: Only cite sources that returned data
        excel_answer = ""
        doc_answer = ""
        excel_count = 0
        doc_count = 0
        
        # Try Excel first for structured queries
        if source_preference in ["Excel", "Doc, Excel"]:
            if drug_name:
                excel_answer, excel_count = self._query_excel_for_drug(drug_name, query)
        
        # Try Doc for qualitative queries
        if source_preference in ["Doc", "Doc, Excel"]:
            doc_answer, doc_count = self._query_doc(query, drug_name)
        
        # Build final answer and determine actual source used
        answer = ""
        actual_source = ""
        total_retrieved = 0
        
        # Determine which source(s) actually provided data
        if excel_answer and doc_answer:
            # Both sources provided data
            if source_preference == "Excel":
                answer = excel_answer
                actual_source = "Pharma_Clinical_Trial_AllDrugs.xlsx"
                total_retrieved = excel_count
            elif source_preference == "Doc":
                answer = doc_answer
                actual_source = "Pharma_Clinical_Trial_Notes.docx"
                total_retrieved = doc_count
            else:
                # Combine both
                answer = f"{excel_answer} {doc_answer}"
                actual_source = "Pharma_Clinical_Trial_Notes.docx, Pharma_Clinical_Trial_AllDrugs.xlsx"
                total_retrieved = excel_count + doc_count
        elif excel_answer:
            # Only Excel provided data
            answer = excel_answer
            actual_source = "Pharma_Clinical_Trial_AllDrugs.xlsx"
            total_retrieved = excel_count
        elif doc_answer:
            # Only Doc provided data
            answer = doc_answer
            actual_source = "Pharma_Clinical_Trial_Notes.docx"
            total_retrieved = doc_count
        else:
            # No data found
            answer = "I don't know based on the available data."
            actual_source = "N/A"
            total_retrieved = 0
            session.add_message('assistant', answer, source=None)
            return QueryResult(answer=answer, source=actual_source, retrieved_count=0, is_unknown=True)
        
        session.add_message('assistant', answer, source=actual_source)
        return QueryResult(answer=answer, source=actual_source, retrieved_count=total_retrieved)
