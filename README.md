# TurfBook — Multi-role (Admin, Owner, User)

- **Admin UI**: dashboard, Turf CRUD, Bulk Slots, Bookings
- **Owner UI**: dashboard, filterable bookings (date/turf), bulk slot creation for own turfs, edit turf details
- **User**: browse turfs, date-wise slot grid, book & pay (Test Pay)
- **Email OTP signup**

## Quickstart
```
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```
Load demo owners & turfs:
```
http://127.0.0.1:8000/seed/
# owner1 / owner1pass  (role=owner)
# owner2 / owner2pass  (role=owner)
```
Make an admin:
```
python manage.py createsuperuser
# Either set is_staff=True or in Django Admin set profile.role='admin'
```
