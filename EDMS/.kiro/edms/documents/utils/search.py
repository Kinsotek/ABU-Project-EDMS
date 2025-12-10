from elasticsearch import Elasticsearch
from elasticsearch.exceptions import ConnectionError, NotFoundError
from django.conf import settings
from django.db.models import Q
import logging
from datetime import datetime
import json

from ..models import Document, SearchAnalytics

logger = logging.getLogger(__name__)


class ElasticsearchService:
    """
    Service class for handling Elasticsearch operations for document search.
    Provides full-text search, filtering, and suggestion capabilities.
    """
    
    def __init__(self):
        self.es = None
        self.index_name = getattr(settings, 'ELASTICSEARCH_INDEX_NAME', 'documents')
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Elasticsearch client with configuration from settings."""
        try:
            es_config = getattr(settings, 'ELASTICSEARCH_DSL', {})
            if es_config and 'default' in es_config:
                hosts = es_config['default'].get('hosts', ['localhost:9200'])
                self.es = Elasticsearch(
                    hosts=hosts,
                    timeout=30,
                    max_retries=3,
                    retry_on_timeout=True
                )
                # Test connection
                self.es.ping()
                logger.info("Elasticsearch connection established successfully")
            else:
                logger.warning("Elasticsearch configuration not found in settings")
        except Exception as e:
            logger.error(f"Failed to initialize Elasticsearch client: {e}")
            self.es = None
    
    def is_available(self):
        """Check if Elasticsearch is available and responsive."""
        if not self.es:
            return False
        try:
            return self.es.ping()
        except Exception:
            return False
    
    def create_index(self):
        """Create the documents index with proper mapping."""
        if not self.is_available():
            return False
        
        mapping = {
            "mappings": {
                "properties": {
                    "title": {
                        "type": "text",
                        "analyzer": "standard",
                        "fields": {
                            "keyword": {
                                "type": "keyword"
                            }
                        }
                    },
                    "description": {
                        "type": "text",
                        "analyzer": "standard"
                    },
                    "content": {
                        "type": "text",
                        "analyzer": "standard"
                    },
                    "file_name": {
                        "type": "text",
                        "analyzer": "standard",
                        "fields": {
                            "keyword": {
                                "type": "keyword"
                            }
                        }
                    },
                    "file_type": {
                        "type": "keyword"
                    },
                    "category_id": {
                        "type": "integer"
                    },
                    "category_name": {
                        "type": "keyword"
                    },
                    "tags": {
                        "type": "keyword"
                    },
                    "author_id": {
                        "type": "integer"
                    },
                    "author_name": {
                        "type": "keyword"
                    },
                    "created_at": {
                        "type": "date"
                    },
                    "updated_at": {
                        "type": "date"
                    },
                    "file_size": {
                        "type": "long"
                    },
                    "permissions": {
                        "type": "integer"
                    }
                }
            },
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
                "analysis": {
                    "analyzer": {
                        "custom_analyzer": {
                            "type": "custom",
                            "tokenizer": "standard",
                            "filter": ["lowercase", "stop", "snowball"]
                        }
                    }
                }
            }
        }
        
        try:
            if self.es.indices.exists(index=self.index_name):
                logger.info(f"Index {self.index_name} already exists")
                return True
            
            self.es.indices.create(index=self.index_name, body=mapping)
            logger.info(f"Created Elasticsearch index: {self.index_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to create Elasticsearch index: {e}")
            return False
    
    def index_document(self, document):
        """Index a single document in Elasticsearch."""
        if not self.is_available():
            return False
        
        try:
            doc_data = {
                "title": document.title or "",
                "description": document.description or "",
                "content": self._extract_content(document),
                "file_name": document.file.name if document.file else "",
                "file_type": document.file_type or "",
                "category_id": document.category.id if document.category else None,
                "category_name": document.category.name if document.category else "",
                "tags": [tag.name for tag in document.tags.all()],
                "author_id": document.uploaded_by.id,
                "author_name": document.uploaded_by.get_full_name() or document.uploaded_by.username,
                "created_at": document.created_at.isoformat(),
                "updated_at": document.updated_at.isoformat(),
                "file_size": document.file_size or 0,
                "permissions": [perm.user.id for perm in document.permissions.all()]
            }
            
            self.es.index(
                index=self.index_name,
                id=document.id,
                body=doc_data
            )
            logger.debug(f"Indexed document {document.id} in Elasticsearch")
            return True
        except Exception as e:
            logger.error(f"Failed to index document {document.id}: {e}")
            return False
    
    def delete_document(self, document_id):
        """Remove a document from Elasticsearch index."""
        if not self.is_available():
            return False
        
        try:
            self.es.delete(index=self.index_name, id=document_id)
            logger.debug(f"Deleted document {document_id} from Elasticsearch")
            return True
        except NotFoundError:
            logger.warning(f"Document {document_id} not found in Elasticsearch index")
            return True  # Consider it successful if already not there
        except Exception as e:
            logger.error(f"Failed to delete document {document_id}: {e}")
            return False
    
    def search_documents(self, query="", category_id="", file_type="", date_from="", 
                        date_to="", tags=None, author_id="", sort_by="relevance", 
                        user=None, page=1, per_page=20):
        """
        Perform advanced document search with filters.
        """
        if not self.is_available():
            raise Exception("Elasticsearch is not available")
        
        # Build the search query
        search_body = {
            "query": {
                "bool": {
                    "must": [],
                    "filter": []
                }
            },
            "highlight": {
                "fields": {
                    "title": {},
                    "description": {},
                    "content": {}
                },
                "pre_tags": ["<mark class='search-highlight'>"],
                "post_tags": ["</mark>"]
            },
            "from": (page - 1) * per_page,
            "size": per_page
        }
        
        # Add text query if provided
        if query:
            search_body["query"]["bool"]["must"].append({
                "multi_match": {
                    "query": query,
                    "fields": ["title^3", "description^2", "content", "file_name^2"],
                    "type": "best_fields",
                    "fuzziness": "AUTO"
                }
            })
        else:
            search_body["query"]["bool"]["must"].append({"match_all": {}})
        
        # Add filters
        if category_id:
            search_body["query"]["bool"]["filter"].append({
                "term": {"category_id": int(category_id)}
            })
        
        if file_type:
            search_body["query"]["bool"]["filter"].append({
                "term": {"file_type": file_type}
            })
        
        if date_from or date_to:
            date_range = {}
            if date_from:
                date_range["gte"] = date_from
            if date_to:
                date_range["lte"] = date_to
            
            search_body["query"]["bool"]["filter"].append({
                "range": {"created_at": date_range}
            })
        
        if tags:
            search_body["query"]["bool"]["filter"].append({
                "terms": {"tags": tags}
            })
        
        if author_id:
            search_body["query"]["bool"]["filter"].append({
                "term": {"author_id": int(author_id)}
            })
        
        # Add user permissions filter
        if user:
            search_body["query"]["bool"]["filter"].append({
                "bool": {
                    "should": [
                        {"terms": {"permissions": [user.id]}},
                        {"bool": {"must_not": {"exists": {"field": "permissions"}}}}
                    ]
                }
            })
        
        # Add sorting
        if sort_by == "date_desc":
            search_body["sort"] = [{"created_at": {"order": "desc"}}]
        elif sort_by == "date_asc":
            search_body["sort"] = [{"created_at": {"order": "asc"}}]
        elif sort_by == "title_asc":
            search_body["sort"] = [{"title.keyword": {"order": "asc"}}]
        elif sort_by == "title_desc":
            search_body["sort"] = [{"title.keyword": {"order": "desc"}}]
        # For relevance, let Elasticsearch handle the scoring
        
        try:
            response = self.es.search(index=self.index_name, body=search_body)
            
            # Record search analytics
            if query:
                SearchAnalytics.record_search(query, response['hits']['total']['value'])
            
            # Process results
            documents = []
            for hit in response['hits']['hits']:
                doc_data = hit['_source']
                doc_data['id'] = hit['_id']
                doc_data['score'] = hit['_score']
                
                # Add highlighted snippets
                if 'highlight' in hit:
                    snippets = []
                    for field, highlights in hit['highlight'].items():
                        snippets.extend(highlights)
                    doc_data['search_snippet'] = ' ... '.join(snippets[:2])
                
                documents.append(doc_data)
            
            return {
                'documents': documents,
                'total': response['hits']['total']['value'],
                'took': response['took']
            }
            
        except Exception as e:
            logger.error(f"Elasticsearch search failed: {e}")
            raise
    
    def get_suggestions(self, query, user=None, limit=10):
        """
        Get search suggestions based on indexed document data.
        """
        if not self.is_available() or len(query) < 2:
            return []
        
        suggestions = []
        
        try:
            # Get title suggestions
            title_suggest = {
                "suggest": {
                    "title_suggest": {
                        "prefix": query,
                        "completion": {
                            "field": "title.suggest",
                            "size": limit // 2
                        }
                    }
                }
            }
            
            # Get tag suggestions
            tag_suggest = {
                "aggs": {
                    "tag_suggestions": {
                        "terms": {
                            "field": "tags",
                            "include": f".*{query}.*",
                            "size": limit // 2
                        }
                    }
                }
            }
            
            # Combine and execute suggestions
            search_body = {
                "size": 0,
                "aggs": {
                    "tag_suggestions": {
                        "terms": {
                            "field": "tags",
                            "include": f".*{query.lower()}.*",
                            "size": limit
                        }
                    }
                }
            }
            
            if user:
                search_body["query"] = {
                    "bool": {
                        "filter": [
                            {
                                "bool": {
                                    "should": [
                                        {"terms": {"permissions": [user.id]}},
                                        {"bool": {"must_not": {"exists": {"field": "permissions"}}}}
                                    ]
                                }
                            }
                        ]
                    }
                }
            
            response = self.es.search(index=self.index_name, body=search_body)
            
            # Extract tag suggestions
            if 'aggregations' in response and 'tag_suggestions' in response['aggregations']:
                for bucket in response['aggregations']['tag_suggestions']['buckets']:
                    suggestions.append(bucket['key'])
            
            # Get title/content suggestions with a simple match query
            title_search = {
                "query": {
                    "bool": {
                        "must": [
                            {
                                "multi_match": {
                                    "query": query,
                                    "fields": ["title^2", "file_name"],
                                    "type": "phrase_prefix"
                                }
                            }
                        ]
                    }
                },
                "size": limit // 2,
                "_source": ["title", "file_name"]
            }
            
            if user:
                title_search["query"]["bool"]["filter"] = [
                    {
                        "bool": {
                            "should": [
                                {"terms": {"permissions": [user.id]}},
                                {"bool": {"must_not": {"exists": {"field": "permissions"}}}}
                            ]
                        }
                    }
                ]
            
            title_response = self.es.search(index=self.index_name, body=title_search)
            
            for hit in title_response['hits']['hits']:
                source = hit['_source']
                if source.get('title'):
                    suggestions.append(source['title'])
                elif source.get('file_name'):
                    suggestions.append(source['file_name'])
            
            # Remove duplicates and return
            return list(set(suggestions))[:limit]
            
        except Exception as e:
            logger.error(f"Failed to get Elasticsearch suggestions: {e}")
            return []
    
    def _extract_content(self, document):
        """
        Extract text content from document file for indexing.
        This is a placeholder - implement based on your file processing pipeline.
        """
        # This would typically use libraries like PyPDF2, python-docx, etc.
        # For now, return empty string as content extraction is complex
        return ""
    
    def bulk_index_documents(self, documents):
        """
        Index multiple documents in bulk for better performance.
        """
        if not self.is_available():
            return False
        
        try:
            actions = []
            for document in documents:
                doc_data = {
                    "title": document.title or "",
                    "description": document.description or "",
                    "content": self._extract_content(document),
                    "file_name": document.file.name if document.file else "",
                    "file_type": document.file_type or "",
                    "category_id": document.category.id if document.category else None,
                    "category_name": document.category.name if document.category else "",
                    "tags": [tag.name for tag in document.tags.all()],
                    "author_id": document.uploaded_by.id,
                    "author_name": document.uploaded_by.get_full_name() or document.uploaded_by.username,
                    "created_at": document.created_at.isoformat(),
                    "updated_at": document.updated_at.isoformat(),
                    "file_size": document.file_size or 0,
                    "permissions": [perm.user.id for perm in document.permissions.all()]
                }
                
                actions.append({
                    "_index": self.index_name,
                    "_id": document.id,
                    "_source": doc_data
                })
            
            from elasticsearch.helpers import bulk
            success, failed = bulk(self.es, actions)
            logger.info(f"Bulk indexed {success} documents, {len(failed)} failed")
            return True
            
        except Exception as e:
            logger.error(f"Bulk indexing failed: {e}")
            return False
    
    def reindex_all_documents(self):
        """
        Reindex all documents from the database.
        """
        if not self.is_available():
            return False
        
        try:
            # Delete existing index
            if self.es.indices.exists(index=self.index_name):
                self.es.indices.delete(index=self.index_name)
            
            # Create new index
            self.create_index()
            
            # Index all documents
            documents = Document.objects.filter(is_active=True).select_related(
                'category', 'uploaded_by'
            ).prefetch_related('tags', 'permissions')
            
            return self.bulk_index_documents(documents)
            
        except Exception as e:
            logger.error(f"Reindexing failed: {e}")
            return False