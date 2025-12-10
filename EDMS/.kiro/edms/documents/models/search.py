from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import json

User = get_user_model()


class SavedSearch(models.Model):
    """
    Model to store user's saved search queries and filters for quick access.
    """
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='saved_searches'
    )
    name = models.CharField(
        max_length=100,
        help_text="User-friendly name for the saved search"
    )
    search_params = models.JSONField(
        help_text="Dictionary containing search query and filter parameters"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'documents_saved_search'
        unique_together = ['user', 'name']
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.name}"
    
    @property
    def search_url(self):
        """
        Generate URL with search parameters for this saved search.
        """
        if not self.search_params:
            return '/documents/search/'
        
        params = []
        for key, value in self.search_params.items():
            if value:
                params.append(f"{key}={value}")
        
        if params:
            return f"/documents/search/?{'&'.join(params)}"
        return '/documents/search/'
    
    @property
    def query_summary(self):
        """
        Generate a human-readable summary of the search parameters.
        """
        if not self.search_params:
            return "Empty search"
        
        summary_parts = []
        
        if self.search_params.get('q'):
            summary_parts.append(f"Query: '{self.search_params['q']}'")
        
        if self.search_params.get('category'):
            summary_parts.append(f"Category: {self.search_params['category']}")
        
        if self.search_params.get('file_type'):
            summary_parts.append(f"Type: {self.search_params['file_type'].upper()}")
        
        if self.search_params.get('tags'):
            summary_parts.append(f"Tags: {self.search_params['tags']}")
        
        if self.search_params.get('date_from') or self.search_params.get('date_to'):
            date_range = []
            if self.search_params.get('date_from'):
                date_range.append(f"from {self.search_params['date_from']}")
            if self.search_params.get('date_to'):
                date_range.append(f"to {self.search_params['date_to']}")
            summary_parts.append(f"Date: {' '.join(date_range)}")
        
        return "; ".join(summary_parts) if summary_parts else "All documents"


class SearchHistory(models.Model):
    """
    Model to track user's search history for analytics and quick access to recent searches.
    """
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='search_history'
    )
    query = models.CharField(
        max_length=500,
        help_text="The search query entered by the user"
    )
    filters = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional filters applied with the search"
    )
    results_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of results returned for this search"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'documents_search_history'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['query']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.query[:50]}"
    
    @property
    def search_url(self):
        """
        Generate URL to repeat this search.
        """
        params = [f"q={self.query}"]
        
        if self.filters:
            for key, value in self.filters.items():
                if value:
                    params.append(f"{key}={value}")
        
        return f"/documents/search/?{'&'.join(params)}"
    
    def save(self, *args, **kwargs):
        # Limit search history to last 100 entries per user
        if not self.pk:  # Only on creation
            # Delete oldest entries if user has more than 100
            user_history_count = SearchHistory.objects.filter(user=self.user).count()
            if user_history_count >= 100:
                oldest_entries = SearchHistory.objects.filter(
                    user=self.user
                ).order_by('created_at')[:(user_history_count - 99)]
                SearchHistory.objects.filter(
                    id__in=[entry.id for entry in oldest_entries]
                ).delete()
        
        super().save(*args, **kwargs)


class SearchAnalytics(models.Model):
    """
    Model to store search analytics and popular search terms for system optimization.
    """
    query = models.CharField(
        max_length=500,
        db_index=True,
        help_text="The search query"
    )
    search_count = models.PositiveIntegerField(
        default=1,
        help_text="Number of times this query has been searched"
    )
    avg_results_count = models.FloatField(
        default=0.0,
        help_text="Average number of results returned for this query"
    )
    last_searched = models.DateTimeField(auto_now=True)
    first_searched = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'documents_search_analytics'
        ordering = ['-search_count', '-last_searched']
        indexes = [
            models.Index(fields=['query']),
            models.Index(fields=['-search_count']),
            models.Index(fields=['-last_searched']),
        ]
    
    def __str__(self):
        return f"{self.query[:50]} ({self.search_count} searches)"
    
    @classmethod
    def record_search(cls, query, results_count):
        """
        Record a search query for analytics purposes.
        """
        if not query or len(query.strip()) < 2:
            return
        
        query = query.strip().lower()
        
        analytics, created = cls.objects.get_or_create(
            query=query,
            defaults={
                'search_count': 1,
                'avg_results_count': float(results_count)
            }
        )
        
        if not created:
            # Update existing record
            analytics.search_count += 1
            # Calculate new average
            analytics.avg_results_count = (
                (analytics.avg_results_count * (analytics.search_count - 1) + results_count) /
                analytics.search_count
            )
            analytics.save(update_fields=['search_count', 'avg_results_count', 'last_searched'])
    
    @classmethod
    def get_popular_searches(cls, limit=10):
        """
        Get the most popular search queries.
        """
        return cls.objects.order_by('-search_count')[:limit]
    
    @classmethod
    def get_recent_searches(cls, limit=10):
        """
        Get the most recent search queries.
        """
        return cls.objects.order_by('-last_searched')[:limit]


class SearchSuggestion(models.Model):
    """
    Model to store custom search suggestions for auto-complete functionality.
    """
    suggestion = models.CharField(
        max_length=200,
        unique=True,
        db_index=True,
        help_text="The suggestion text"
    )
    category = models.CharField(
        max_length=50,
        choices=[
            ('query', 'Search Query'),
            ('tag', 'Tag'),
            ('category', 'Category'),
            ('author', 'Author'),
            ('custom', 'Custom'),
        ],
        default='custom',
        help_text="Type of suggestion"
    )
    priority = models.PositiveIntegerField(
        default=0,
        help_text="Higher priority suggestions appear first"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this suggestion is active"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'documents_search_suggestion'
        ordering = ['-priority', 'suggestion']
        indexes = [
            models.Index(fields=['suggestion']),
            models.Index(fields=['-priority']),
            models.Index(fields=['category', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.suggestion} ({self.category})"
    
    @classmethod
    def get_suggestions(cls, query, limit=10):
        """
        Get suggestions that match the given query.
        """
        if not query or len(query.strip()) < 2:
            return cls.objects.none()
        
        return cls.objects.filter(
            suggestion__icontains=query.strip(),
            is_active=True
        ).order_by('-priority', 'suggestion')[:limit]