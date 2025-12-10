from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import json

User = get_user_model()


class SavedSearch(models.Model):
    """
    Model for saving user search queries and filters for later use.
    """
    
    name = models.CharField(
        max_length=100,
        help_text="User-defined name for the saved search"
    )
    
    description = models.TextField(
        blank=True,
        help_text="Optional description of the saved search"
    )
    
    query = models.TextField(
        blank=True,
        help_text="Search query string"
    )
    
    filters = models.JSONField(
        default=dict,
        help_text="Search filters as JSON"
    )
    
    sort_by = models.CharField(
        max_length=50,
        default='relevance',
        help_text="Sort field"
    )
    
    sort_order = models.CharField(
        max_length=10,
        default='desc',
        choices=[('asc', 'Ascending'), ('desc', 'Descending')],
        help_text="Sort order"
    )
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='saved_searches',
        help_text="User who saved this search"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this search was saved"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="When this search was last updated"
    )
    
    is_public = models.BooleanField(
        default=False,
        help_text="Whether this search is visible to other users"
    )
    
    class Meta:
        db_table = 'search_saved_search'
        verbose_name = 'Saved Search'
        verbose_name_plural = 'Saved Searches'
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['user', '-updated_at']),
            models.Index(fields=['is_public', '-updated_at']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'name'],
                name='unique_user_search_name'
            )
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.name}"
    
    def get_filters_display(self):
        """Return a human-readable representation of the filters."""
        if not self.filters:
            return "No filters"
        
        display_parts = []
        for key, value in self.filters.items():
            if isinstance(value, list) and value:
                display_parts.append(f"{key}: {', '.join(map(str, value))}")
            elif value:
                display_parts.append(f"{key}: {value}")
        
        return "; ".join(display_parts) if display_parts else "No filters"


class SearchHistory(models.Model):
    """
    Model for tracking user search history and analytics.
    """
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='search_history',
        help_text="User who performed the search"
    )
    
    query = models.TextField(
        help_text="Search query string"
    )
    
    filters = models.JSONField(
        default=dict,
        help_text="Search filters as JSON"
    )
    
    results_count = models.PositiveIntegerField(
        help_text="Number of results returned"
    )
    
    response_time = models.FloatField(
        help_text="Search response time in milliseconds"
    )
    
    clicked_results = models.JSONField(
        default=list,
        help_text="List of document IDs that were clicked from results"
    )
    
    timestamp = models.DateTimeField(
        auto_now_add=True,
        help_text="When the search was performed"
    )
    
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP address of the user"
    )
    
    user_agent = models.TextField(
        blank=True,
        help_text="User agent string"
    )
    
    class Meta:
        db_table = 'search_history'
        verbose_name = 'Search History'
        verbose_name_plural = 'Search History'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['query', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.query[:50]} ({self.timestamp})"
    
    def get_filters_display(self):
        """Return a human-readable representation of the filters."""
        if not self.filters:
            return "No filters"
        
        display_parts = []
        for key, value in self.filters.items():
            if isinstance(value, list) and value:
                display_parts.append(f"{key}: {', '.join(map(str, value))}")
            elif value:
                display_parts.append(f"{key}: {value}")
        
        return "; ".join(display_parts) if display_parts else "No filters"


class PopularSearch(models.Model):
    """
    Model for tracking popular search queries across all users.
    """
    
    query = models.CharField(
        max_length=500,
        unique=True,
        help_text="Search query string"
    )
    
    search_count = models.PositiveIntegerField(
        default=1,
        help_text="Number of times this query has been searched"
    )
    
    last_searched = models.DateTimeField(
        auto_now=True,
        help_text="When this query was last searched"
    )
    
    avg_results_count = models.FloatField(
        default=0,
        help_text="Average number of results for this query"
    )
    
    avg_response_time = models.FloatField(
        default=0,
        help_text="Average response time for this query in milliseconds"
    )
    
    class Meta:
        db_table = 'search_popular_search'
        verbose_name = 'Popular Search'
        verbose_name_plural = 'Popular Searches'
        ordering = ['-search_count', '-last_searched']
        indexes = [
            models.Index(fields=['-search_count']),
            models.Index(fields=['-last_searched']),
        ]
    
    def __str__(self):
        return f"{self.query} ({self.search_count} searches)"