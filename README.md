# Zyppo — Online Taxi Booking Web App

A full-stack Django taxi booking platform with real-time GPS tracking, Razorpay payments, and a brutalist SaaS landing page.

---

## Tech Stack

- **Backend:** Django 5.2 + Django Channels (WebSocket)
- **Frontend:** Bootstrap 5, Leaflet.js, Anton + Satoshi typography
- **Database:** SQLite (dev) / PostgreSQL (production)
- **Real-time:** Daphne ASGI + Redis channel layers
- **Payments:** Razorpay sandbox
- **Maps:** Leaflet.js + OpenStreetMap + Nominatim geocoding
- **Static files:** WhiteNoise

---

## Features

- Role-based accounts — Rider, Driver, Admin
- Map-based ride booking with live fare estimation
- Nearest driver matching via Haversine formula
- Real-time driver GPS tracking via WebSocket
- Razorpay + cash payments with printable receipts
- Driver reviews and ratings
- Admin panel — driver approval, live rides map, revenue report

---

## Local Setup

### 1. Clone the repo

```bash
git clone https://github.com/saidongre/zyppo.git
cd zyppo
```

### 2. Create and activate virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in:

```
SECRET_KEY=your-secret-key-here
DEBUG=True
RAZORPAY_KEY_ID=your-razorpay-key-id
RAZORPAY_KEY_SECRET=your-razorpay-key-secret
```

### 5. Run migrations

```bash
python manage.py migrate
```

### 6. Create a superuser (admin)

```bash
python manage.py createsuperuser
```

### 7. Collect static files

```bash
python manage.py collectstatic --noinput
```

### 8. Start the server

```bash
python manage.py runserver
```

Visit **http://127.0.0.1:8000/**

---

## Key URLs

| URL | Description |
|-----|-------------|
| `/` | Landing page |
| `/auth/register/` | Register as rider or driver |
| `/auth/login/` | Login |
| `/auth/dashboard/` | Role-based dashboard |
| `/rides/book/` | Book a ride (map) |
| `/rides/<id>/track/` | Live ride tracking |
| `/rides/history/` | Ride history |
| `/payments/pay/<id>/` | Pay for a ride |
| `/payments/receipt/<id>/` | View/print receipt |
| `/reviews/submit/<id>/` | Leave a review |
| `/admin-panel/drivers/` | Manage drivers (admin) |
| `/admin-panel/rides/live/` | Live rides map (admin) |
| `/admin-panel/revenue/` | Revenue report (admin) |
| `/admin/` | Django admin panel |

---

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Django secret key | — |
| `DEBUG` | Debug mode | `True` |
| `USE_POSTGRES` | Switch to PostgreSQL | `False` |
| `USE_REDIS` | Use Redis for channels | `False` |
| `RAZORPAY_KEY_ID` | Razorpay key ID | — |
| `RAZORPAY_KEY_SECRET` | Razorpay secret | — |
| `BASE_FARE` | Base fare in ₹ | `30` |
| `PER_KM_RATE` | Per-km rate in ₹ | `12` |

---

## Project Structure

```
zyppo/
├── apps/
│   ├── accounts/     # CustomUser, DriverProfile, auth views
│   ├── rides/        # Ride model, booking, tracking, WebSocket consumer
│   ├── payments/     # Payment model, Razorpay integration
│   ├── reviews/      # Review model, rating views
│   └── drivers/      # Driver availability toggle
├── templates/        # All HTML templates
├── static/           # CSS and JS assets
├── taxi_booking/     # Django project settings, URLs, ASGI
├── .env.example      # Environment variable template
├── requirements.txt  # Python dependencies
└── manage.py
```

---

## Production Checklist

- [ ] Set `DEBUG=False` in `.env`
- [ ] Set `ALLOWED_HOSTS` to your domain
- [ ] Generate a strong `SECRET_KEY`
- [ ] Set `USE_POSTGRES=True` and configure `DB_*` variables
- [ ] Set `USE_REDIS=True` and run Redis server
- [ ] Switch Razorpay keys to live (production) keys
- [ ] Run `python manage.py collectstatic`
- [ ] Configure HTTPS / SSL certificate

---

## License

MIT
