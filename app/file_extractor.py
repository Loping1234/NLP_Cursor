import os
import re
from typing import Dict, List, Tuple
import PyPDF2
from docx import Document
from PIL import Image
import pytesseract
from bs4 import BeautifulSoup
import numpy as np


class FileExtractor:
    """Extract text content from various file formats"""
    
    def __init__(self):
        self.supported_formats = {'.pdf', '.docx', '.txt', '.doc'}
    
    def extract_content(self, file_path: str) -> Dict:
        """
        Extract content from file and organize it page-wise and paragraph-wise
        
        Args:
            file_path: Path to the uploaded file
            
        Returns:
            Dictionary containing extracted content organized by pages and paragraphs
        """
        file_extension = os.path.splitext(file_path)[1].lower()
        
        if file_extension == '.pdf':
            return self._extract_pdf(file_path)
        elif file_extension in ['.docx', '.doc']:
            return self._extract_docx(file_path)
        elif file_extension == '.txt':
            return self._extract_txt(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_extension}")
    
    def _extract_pdf(self, file_path: str) -> Dict:
        """Extract text from PDF file page by page"""
        content = {
            'total_pages': 0,
            'pages': [],
            'full_text': '',
            'metadata': {}
        }
        
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                content['total_pages'] = len(pdf_reader.pages)
                content['metadata'] = self._extract_pdf_metadata(pdf_reader)
                
                for page_num, page in enumerate(pdf_reader.pages):
                    page_text = page.extract_text()
                    paragraphs = self._split_into_paragraphs(page_text)
                    
                    page_data = {
                        'page_number': page_num + 1,
                        'text': page_text,
                        'paragraphs': paragraphs,
                        'word_count': len(page_text.split()),
                        'char_count': len(page_text)
                    }
                    
                    content['pages'].append(page_data)
                    content['full_text'] += page_text + '\n'
                    
        except Exception as e:
            raise Exception(f"Error extracting PDF: {str(e)}")
        
        return content
    
    def _extract_docx(self, file_path: str) -> Dict:
        """Extract text from DOCX file"""
        content = {
            'total_pages': 1,  # DOCX doesn't have explicit pages
            'pages': [],
            'full_text': '',
            'metadata': {}
        }
        
        try:
            doc = Document(file_path)
            
            # Extract metadata
            content['metadata'] = {
                'author': doc.core_properties.author or 'Unknown',
                'created': str(doc.core_properties.created) if doc.core_properties.created else 'Unknown',
                'modified': str(doc.core_properties.modified) if doc.core_properties.modified else 'Unknown',
                'title': doc.core_properties.title or 'Untitled'
            }
            
            # Group paragraphs into logical pages (every 5-6 paragraphs)
            all_paragraphs = []
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    all_paragraphs.append(text)
            
            # Create logical pages
            paragraphs_per_page = 6
            page_num = 1
            
            for i in range(0, len(all_paragraphs), paragraphs_per_page):
                page_paragraphs = all_paragraphs[i:i + paragraphs_per_page]
                page_text = '\n\n'.join(page_paragraphs)
                
                page_data = {
                    'page_number': page_num,
                    'text': page_text,
                    'paragraphs': page_paragraphs,
                    'word_count': len(page_text.split()),
                    'char_count': len(page_text)
                }
                
                content['pages'].append(page_data)
                content['full_text'] += page_text + '\n\n'
                page_num += 1
            
            content['total_pages'] = len(content['pages'])
            
        except Exception as e:
            raise Exception(f"Error extracting DOCX: {str(e)}")
        
        return content
    
    def _extract_txt(self, file_path: str) -> Dict:
        """Extract text from TXT file"""
        content = {
            'total_pages': 1,
            'pages': [],
            'full_text': '',
            'metadata': {}
        }
        
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                text = file.read()
                
            # Split into logical pages based on line count
            lines = text.split('\n')
            lines_per_page = 50
            page_num = 1
            
            for i in range(0, len(lines), lines_per_page):
                page_lines = lines[i:i + lines_per_page]
                page_text = '\n'.join(page_lines)
                paragraphs = self._split_into_paragraphs(page_text)
                
                page_data = {
                    'page_number': page_num,
                    'text': page_text,
                    'paragraphs': paragraphs,
                    'word_count': len(page_text.split()),
                    'char_count': len(page_text)
                }
                
                content['pages'].append(page_data)
                content['full_text'] += page_text + '\n'
                page_num += 1
            
            content['total_pages'] = len(content['pages'])
            content['metadata'] = {
                'file_size': os.path.getsize(file_path),
                'encoding': 'utf-8'
            }
            
        except Exception as e:
            raise Exception(f"Error extracting TXT: {str(e)}")
        
        return content
    
    def _split_into_paragraphs(self, text: str) -> List[str]:
        """Split text into paragraphs based on newlines and sentence structure"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Split by double newlines first
        paragraphs = re.split(r'\n\s*\n', text)
        
        # Further split long paragraphs
        final_paragraphs = []
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
                
            # If paragraph is too long, split by sentences
            if len(para) > 500:
                sentences = re.split(r'(?<=[.!?])\s+', para)
                current_para = []
                current_length = 0
                
                for sentence in sentences:
                    if current_length + len(sentence) > 400:
                        if current_para:
                            final_paragraphs.append(' '.join(current_para))
                        current_para = [sentence]
                        current_length = len(sentence)
                    else:
                        current_para.append(sentence)
                        current_length += len(sentence)
                
                if current_para:
                    final_paragraphs.append(' '.join(current_para))
            else:
                final_paragraphs.append(para)
        
        return [p for p in final_paragraphs if p.strip()]
    
    def _extract_pdf_metadata(self, pdf_reader) -> Dict:
        """Extract metadata from PDF"""
        metadata = {}
        if pdf_reader.metadata:
            metadata = {
                'author': pdf_reader.metadata.get('/Author', 'Unknown'),
                'title': pdf_reader.metadata.get('/Title', 'Untitled'),
                'subject': pdf_reader.metadata.get('/Subject', ''),
                'creator': pdf_reader.metadata.get('/Creator', ''),
                'producer': pdf_reader.metadata.get('/Producer', ''),
                'creation_date': str(pdf_reader.metadata.get('/CreationDate', '')),
                'modification_date': str(pdf_reader.metadata.get('/ModDate', ''))
            }
        return metadata
    
    def get_summary_statistics(self, content: Dict) -> Dict:
        """Get summary statistics about the extracted content"""
        total_words = sum(page['word_count'] for page in content['pages'])
        total_chars = sum(page['char_count'] for page in content['pages'])
        total_paragraphs = sum(len(page['paragraphs']) for page in content['pages'])
        
        return {
            'total_pages': content['total_pages'],
            'total_words': total_words,
            'total_characters': total_chars,
            'total_paragraphs': total_paragraphs,
            'avg_words_per_page': total_words / content['total_pages'] if content['total_pages'] > 0 else 0,
            'avg_paragraphs_per_page': total_paragraphs / content['total_pages'] if content['total_pages'] > 0 else 0
        }