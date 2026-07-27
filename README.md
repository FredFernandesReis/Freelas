# FreelaPro

Marketplace de freelas em **Belo Horizonte** — serviços por **diária**, contato no WhatsApp e assinatura via PIX.

## Stack

Python 3.13 · Django 5 · Bootstrap 5 · SQLite/PostgreSQL · Gunicorn · Nginx

## Local

```bash
python -m venv venv
# Windows: .\venv\Scripts\Activate.ps1
source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_categories
python manage.py createsuperuser
python manage.py runserver
```

## Produção (VPS)

Veja o guia completo em **[DEPLOY.md](DEPLOY.md)**  
Domínio: `vercelrh.store` · VPS: `187.124.11.110`
