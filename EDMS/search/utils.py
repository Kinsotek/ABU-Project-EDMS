"""
Utility functions for search functionality.
Includes content extraction and search optimization helpers.
"""

import logging
import os
from typing import Optional, Dict, Any
from django.conf import settings

logger = logging.getLogger('edms.search')


class ContentExtractor:
    """
    Content extraction utility for different file types.
    Extracts text content from documents for search indexing.
    """
    
    def __init__(self):
        """Initialize the content extractor."""
        self.supported_types = {
            'pdf': self._extract_pdf_content,
            'doc': self._extract_doc_content,
            'docx': self._extract_docx_content,
            'txt': self._extract_txt_content,
        }
    
    def extract_content(self, file_path: str, file_type: str) -> str:
        """
        Extract text content from a file.
        
        Args:
            file_path: Path to the file
            file_type: Type of the file (pdf, doc, docx, txt, etc.)
            
        Returns:
            Extracted text content as string
        """
        try:
            if not os.path.exists(file_path):
                logger.warning(f"File not found: {file_path}")
                return ""
            
            extractor = self.supported_types.get(file_type.lower())
            if not extractor:
                logger.info(f"No content extractor for file type: {file_type}")
                return ""
            
            content = extractor(file_path)
            logger.info(f"Extracted {len(content)} characters from {file_path}")
            return content
            
        except Exception as e:
            logger.error(f"Error extracting content from {file_path}: {e}")
            return ""
    
    def _extract_pdf_content(self, file_path: str) -> str:
        """
        Extract text content from PDF files.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Extracted text content
        """
        try:
            # TODO: Implement PDF content extraction
            # This would use libraries like PyPDF2, pdfplumber, or pymupdf
            # For now, return placeholder
            logger.info(f"PDF content extraction not yet implemented for {file_path}")
            return ""
            
        except Exception as e:
            logger.error(f"Error extracting PDF content: {e}")
            return ""
    
    def _extract_doc_content(self, file_path: str) -> str:
        """
        Extract text content from DOC files.
        
        Args:
            file_path: Path to the DOC file
            
        Returns:
            Extracted text content
        """
        try:
            # TODO: Implement DOC content extraction
            # This would use libraries like python-docx or antiword
            logger.info(f"DOC content extraction not yet implemented for {file_path}")
            return ""
            
        except Exception as e:
            logger.error(f"Error extracting DOC content: {e}")
            return ""
    
    def _extract_docx_content(self, file_path: str) -> str:
        """
        Extract text content from DOCX files.
        
        Args:
            file_path: Path to the DOCX file
            
        Returns:
            Extracted text content
        """
        try:
            # TODO: Implement DOCX content extraction
            # This would use python-docx library
            logger.info(f"DOCX content extraction not yet implemented for {file_path}")
            return ""
            
        except Exception as e:
            logger.error(f"Error extracting DOCX content: {e}")
            return ""
    
    def _extract_txt_content(self, file_path: str) -> str:
        """
        Extract text content from TXT files.
        
        Args:
            file_path: Path to the TXT file
            
        Returns:
            Extracted text content
        """
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                content = file.read()
                # Limit content size to prevent index bloat
                max_content_size = getattr(settings, 'SEARCH_MAX_CONTENT_SIZE', 50000)
                if len(content) > max_content_size:
                    content = content[:max_content_size] + "... [truncated]"
                return content
                
        except Exception as e:
            logger.error(f"Error extracting TXT content: {e}")
            return ""


class SearchQueryBuilder:
    """
    Helper class for building complex Elasticsearch queries.
    """
    
    @staticmethod
    def build_faceted_query(base_query: str, facets: Dict[str, Any]) -> Dict[str, Any]:
        """
        Build a faceted search query with aggregations.
        
        Args:
            base_query: Base search query string
            facets: Dictionary of facet configurations
            
        Returns:
            Elasticsearch query dictionary
        """
        query = {
            "query": {
                "bool": {
                    "must": []
                }
            },
            "aggs": {}
        }
        
        # Add base query
        if base_query:
            query["query"]["bool"]["must"].append({
                "multi_match": {
                    "query": base_query,
                    "fields": ["title^3", "description^2", "content", "original_filename^2"]
                }
            })
        else:
            query["query"] = {"match_all": {}}
        
        # Add facet aggregations
        for facet_name, facet_config in facets.items():
            if facet_config.get("type") == "terms":
                query["aggs"][facet_name] = {
                    "terms": {
                        "field": facet_config["field"],
                        "size": facet_config.get("size", 10)
                    }
                }
            elif facet_config.get("type") == "date_histogram":
                query["aggs"][facet_name] = {
                    "date_histogram": {
                        "field": facet_config["field"],
                        "calendar_interval": facet_config.get("interval", "month")
                    }
                }
        
        return query
    
    @staticmethod
    def build_suggestion_query(text: str, field: str = "title.suggest") -> Dict[str, Any]:
        """
        Build a suggestion query for auto-complete.
        
        Args:
            text: Text to get suggestions for
            field: Field to use for suggestions
            
        Returns:
            Elasticsearch suggestion query
        """
        return {
            "suggest": {
                "text": text,
                "completion": {
                    "field": field,
                    "size": 10,
                    "skip_duplicates": True
                }
            }
        }


class SearchAnalytics:
    """
    Helper class for search analytics and performance monitoring.
    """
    
    @staticmethod
    def log_search_query(user_id: int, query: str, results_count: int, response_time: float):
        """
        Log search query for analytics.
        
        Args:
            user_id: ID of the user performing the search
            query: Search query string
            results_count: Number of results returned
            response_time: Query response time in milliseconds
        """
        try:
            # TODO: Implement search analytics logging
            # This could store search queries in a separate model or external service
            logger.info(
                f"Search query - User: {user_id}, Query: '{query}', "
                f"Results: {results_count}, Time: {response_time}ms"
            )
        except Exception as e:
            logger.error(f"Error logging search query: {e}")
    
    @staticmethod
    def get_popular_searches(limit: int = 10) -> list:
        """
        Get popular search queries.
        
        Args:
            limit: Number of popular searches to return
            
        Returns:
            List of popular search queries
        """
        try:
            # TODO: Implement popular searches retrieval
            # This would analyze logged search queries
            return []
        except Exception as e:
            logger.error(f"Error getting popular searches: {e}")
            return []


# Global content extractor instance
content_extractor = ContentExtractor()