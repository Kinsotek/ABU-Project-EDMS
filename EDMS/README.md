# Electronic Document Management System (EDMS)

A Django-based web application for secure document storage, management, and retrieval.

## Project Structure

```
edms/
├── edms/                   # Main Django project directory
│   ├── __init__.py
│   ├── settings.py         # Django settings with dev/prod configurations
│   ├── urls.py            # Main URL configuration
│   ├── wsgi.py            # WSGI configuration
│   └── asgi.py            # ASGI configuration
├── users/                  # User management app
│   ├── models.py          # CustomUser and UserProfile models
│   ├── admin.py           # Admin interface configuration
│   └── ...
├── documents/              # Document management app
├── search/                 # Search functionality app
├── static/                 # Static files (CSS, JS, images)
├── media/                  # User uploaded files
├── templates/              # Django templates
├── logs/                   # Application logs
├── manage.py              # Django management script
├── requirements.txt       # Python dependencies
└── .env.example          # Environment variables template
```

## Setup Instructions

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Environment Configuration**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Database Setup**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

4. **Create Superuser**
   ```bash
   python manage.py createsuperuser
   ```

5. **Run Development Server**
   ```bash
   python manage.py runserver
   ```

## Features

- Custom user model with department and role fields
- Role-based access control
- Document upload and management
- Full-text search with Elasticsearch
- Responsive web interface with TailwindCSS
- RESTful API with Django REST Framework
- Redis caching for performance
- Comprehensive audit logging

## Configuration

The application supports both development and production configurations:

- **Development**: Uses SQLite database by default
- **Production**: Configured for PostgreSQL, Redis, and Elasticsearch

Environment variables can be configured in the `.env` file based on `.env.example`.

## Requirements

- Python 3.8+
- Django 4.2+
- PostgreSQL (production)
- Redis (caching and sessions)
- Elasticsearch (search functionality)