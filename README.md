# BookNJoy Project

A Django project for cricket turf booking built with HTMX, AlpineJS, and Tailwind CSS.

## Technology Stack

- **Django** - Backend framework
- **HTMX** - Dynamic HTML interactions
- **AlpineJS** - JavaScript functionality
- **Tailwind CSS** - Styling framework
- **Google Fonts** - Noto Sans & Momo Trust Display fonts
- **Material Icons** - Icon library from Google Fonts

## Setup Instructions

### 1. Create Virtual Environment

```bash
python -m venv venv
```

### 2. Activate Virtual Environment

**Windows:**
```bash
venv\Scripts\activate
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run Migrations

```bash
python manage.py migrate
```

### 5. Create Superuser (Optional)

```bash
python manage.py createsuperuser
```

### 6. Run Development Server

```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000/` in your browser.

## Project Structure

```
.
├── config/          # Django project settings
├── core/            # Main application
├── templates/       # HTML templates
├── static/          # Static files (CSS, JS, images)
├── media/           # User uploaded files
├── manage.py        # Django management script
├── requirements.txt # Python dependencies
└── PROJECT_RULES.md # Project constraints and rules
```

## Important Notes

- All project rules and constraints are documented in `PROJECT_RULES.md`
- Only use the approved technology stack (HTMX, AlpineJS, Tailwind, Django)
- Only use Google Fonts (Noto Sans & Momo Trust Display)
- Only use Material Icons from Google Fonts

## Development

The base template (`templates/base.html`) includes:
- Google Fonts (Noto Sans & Momo Trust Display)
- Material Icons
- Tailwind CSS (via CDN)
- HTMX (via CDN)
- AlpineJS (via CDN)

All templates should extend `base.html` to maintain consistency.

