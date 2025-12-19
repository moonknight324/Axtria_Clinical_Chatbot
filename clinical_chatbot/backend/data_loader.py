"""
Data loader module for parsing DOCX and Excel files.
"""
import pandas as pd
from docx import Document
from pathlib import Path
from typing import List, Dict, Any


class DataLoader:
    def __init__(self, docx_path: str, excel_path: str):
        self.docx_path = Path(docx_path)
        self.excel_path = Path(excel_path)
        self.doc_chunks: List[str] = []
        self.excel_df: pd.DataFrame = None
        
    def load_docx(self) -> List[str]:
        """Load and chunk the DOCX file into text segments, including tables."""
        doc = Document(self.docx_path)
        full_text = []
        current_chunk = []
        
        # Process paragraphs
        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            
            # Create chunks based on section headers or paragraph breaks
            if text.endswith(':') or text.startswith('-'):
                if current_chunk:
                    full_text.append(' '.join(current_chunk))
                    current_chunk = []
            current_chunk.append(text)
        
        if current_chunk:
            full_text.append(' '.join(current_chunk))
        
        # Process tables
        for table in doc.tables:
            table_text = []
            for row in table.rows:
                row_text = ' | '.join([cell.text.strip() for cell in row.cells if cell.text.strip()])
                if row_text:
                    table_text.append(row_text)
            if table_text:
                full_text.append(' '.join(table_text))
        
        self.doc_chunks = [chunk for chunk in full_text if len(chunk) > 20]
        return self.doc_chunks
    
    def load_excel(self) -> pd.DataFrame:
        """Load the Excel file into a DataFrame."""
        self.excel_df = pd.read_excel(self.excel_path)
        # Normalize column names
        self.excel_df.columns = [col.lower().strip().replace(' ', '_') for col in self.excel_df.columns]
        return self.excel_df
    
    def get_drug_names(self) -> List[str]:
        """Get unique drug names from Excel."""
        if self.excel_df is None:
            self.load_excel()
        return self.excel_df['drug_name'].unique().tolist()
    
    def query_excel(self, drug_name: str = None, field: str = None) -> List[Dict[str, Any]]:
        """Query Excel data by drug name and/or field."""
        if self.excel_df is None:
            self.load_excel()
        
        df = self.excel_df
        if drug_name:
            df = df[df['drug_name'].str.lower() == drug_name.lower()]
        
        return df.to_dict('records')
    
    def get_doc_text(self) -> str:
        """Get full document text."""
        if not self.doc_chunks:
            self.load_docx()
        return '\n'.join(self.doc_chunks)
