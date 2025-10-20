#!/bin/bash

# Install dependencies
pip install -r requirements.txt

# Collect static files
cd "cricket bboking"
python manage.py collectstatic --noinput

# Run migrations
python manage.py migrate

cd ..