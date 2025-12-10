# Search Functionality

This EDMS application uses Django ORM-based search instead of Elasticsearch for better simplicity and local development.

## Features

- **Full-text search** using PostgreSQL full-text search (when available) or Django ORM icontains lookups
- **Faceted search** with filters for file types, categories, tags, uploaders, date ranges, and file sizes
- **Auto-complete suggestions** for documents, categories, tags, and users
- **Search analytics** using Django's database cache
- **Ranking and relevance** with custom scoring for recent documents and user content

## Setup

1. Create the database cache table:
```bash
python manage.py setup_search
```

2. Test the search functionality:
```bash
python manage.py test_search --query="your search term"
```

## Configuration

Search settings are configured in `settings.py`:

```python
SEARCH_SETTINGS = {
    'USE_POSTGRES_FTS': True,  # Use PostgreSQL full-text search if available
    'SEARCH_RESULTS_PER_PAGE': 20,
    'MAX_SEARCH_RESULTS': 1000,
    'ENABLE_SEARCH_ANALYTICS': True,
}
```

## Cache Configuration

The application uses Django's database cache for search analytics and facet caching:

```python
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
        'LOCATION': 'cache_table',
    }
}
```

## Search Endpoints

- `/search/` - Main search page
- `/search/documents/` - Document search API
- `/search/suggest/` - Auto-complete suggestions
- `/search/faceted/` - Faceted search with filters
- `/search/categories/` - Category search

## Performance

- Uses database indexes for optimal performance
- Caches facet data to reduce database queries
- PostgreSQL full-text search when available for better text matching
- Fallback to Django ORM icontains for SQLite or other databases

## Benefits over Elasticsearch

- **Simpler setup** - No external services required
- **Local development friendly** - Works with SQLite for development
- **Reduced complexity** - No need to maintain search indexes
- **Better consistency** - Data is always in sync with the database
- **Lower resource usage** - No additional memory or disk space for search indexes