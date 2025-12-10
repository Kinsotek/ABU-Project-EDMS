# Elasticsearch configuration for EDMS search functionality

# Elasticsearch DSL configuration
ELASTICSEARCH_DSL = {
    'default': {
        'hosts': [
            {
                'host': 'localhost',
                'port': 9200,
            }
        ],
        'timeout': 30,
        'max_retries': 3,
        'retry_on_timeout': True,
    },
}

# Elasticsearch index name
ELASTICSEARCH_INDEX_NAME = 'edms_documents'

# Search configuration
SEARCH_SETTINGS = {
    # Number of search results per page
    'RESULTS_PER_PAGE': 20,
    
    # Maximum number of search suggestions to return
    'MAX_SUGGESTIONS': 10,
    
    # Minimum query length for suggestions
    'MIN_SUGGESTION_LENGTH': 2,
    
    # Search timeout in seconds
    'SEARCH_TIMEOUT': 30,
    
    # Enable/disable real-time search
    'ENABLE_REAL_TIME_SEARCH': False,
    
    # Search history settings
    'MAX_SEARCH_HISTORY_PER_USER': 100,
    'SEARCH_HISTORY_CLEANUP_DAYS': 30,
    
    # Search analytics settings
    'ENABLE_SEARCH_ANALYTICS': True,
    'ANALYTICS_CLEANUP_DAYS': 90,
    
    # File content extraction settings
    'ENABLE_CONTENT_EXTRACTION': True,
    'MAX_CONTENT_LENGTH': 10000,  # Maximum characters to extract from files
    
    # Search highlighting settings
    'HIGHLIGHT_PRE_TAG': '<mark class="search-highlight">',
    'HIGHLIGHT_POST_TAG': '</mark>',
    'HIGHLIGHT_FRAGMENT_SIZE': 150,
    'MAX_HIGHLIGHT_FRAGMENTS': 3,
}

# Logging configuration for search
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'search_file': {
            'level': 'INFO',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': 'logs/search.log',
            'maxBytes': 10485760,  # 10MB
            'backupCount': 5,
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'documents.utils.search': {
            'handlers': ['search_file'],
            'level': 'INFO',
            'propagate': True,
        },
        'documents.views.search': {
            'handlers': ['search_file'],
            'level': 'INFO',
            'propagate': True,
        },
    },
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
}

# Cache configuration for search results - Using database cache instead of Redis
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
        'LOCATION': 'cache_table',
        'KEY_PREFIX': 'edms_search',
        'TIMEOUT': 300,  # 5 minutes default timeout
    }
}

# Search cache settings
SEARCH_CACHE_SETTINGS = {
    'CACHE_SEARCH_RESULTS': True,
    'SEARCH_RESULTS_TIMEOUT': 300,  # 5 minutes
    'CACHE_SUGGESTIONS': True,
    'SUGGESTIONS_TIMEOUT': 3600,  # 1 hour
    'CACHE_ANALYTICS': True,
    'ANALYTICS_TIMEOUT': 86400,  # 24 hours
}

# File type configurations for search
SEARCHABLE_FILE_TYPES = {
    'pdf': {
        'enabled': True,
        'content_extraction': True,
        'thumbnail_generation': True,
    },
    'doc': {
        'enabled': True,
        'content_extraction': True,
        'thumbnail_generation': False,
    },
    'docx': {
        'enabled': True,
        'content_extraction': True,
        'thumbnail_generation': False,
    },
    'txt': {
        'enabled': True,
        'content_extraction': True,
        'thumbnail_generation': False,
    },
    'xlsx': {
        'enabled': True,
        'content_extraction': False,
        'thumbnail_generation': False,
    },
    'pptx': {
        'enabled': True,
        'content_extraction': False,
        'thumbnail_generation': True,
    },
}

# Search permissions
SEARCH_PERMISSIONS = {
    # Allow users to save searches
    'ALLOW_SAVED_SEARCHES': True,
    
    # Maximum saved searches per user
    'MAX_SAVED_SEARCHES_PER_USER': 50,
    
    # Allow users to share saved searches
    'ALLOW_SHARED_SEARCHES': False,
    
    # Allow search analytics for regular users
    'ALLOW_USER_ANALYTICS': False,
    
    # Require authentication for search
    'REQUIRE_AUTHENTICATION': True,
}