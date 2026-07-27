# Deploy FreelaPro — VPS Hostinger + domínio vercelrh.store

## Dados do seu servidor

| Item | Valor |
|------|--------|
| IP | `187.124.11.110` |
| Hostname | `srv1815070.hstgr.cloud` |
| Domínio | `vercelrh.store` |
| GitHub | https://github.com/FredFernandesReis/Freelas |

---

## 1) DNS do domínio (painel onde comprou o domínio)

Crie estes registros apontando para a VPS:

| Tipo | Nome | Valor | TTL |
|------|------|-------|-----|
| **A** | `@` | `187.124.11.110` | 300 |
| **A** | `www` | `187.124.11.110` | 300 |

Aguarde 5–30 minutos e teste: `ping vercelrh.store`

---

## 2) Subir o código no GitHub (no seu PC)

No PowerShell, na pasta do projeto:

```powershell
cd "C:\Users\Frede\OneDrive\Área de Trabalho\FREELAS"
git init
git add .
git commit -m "FreelaPro: marketplace de freelas BH"
git branch -M main
git remote add origin https://github.com/FredFernandesReis/Freelas.git
git push -u origin main
```

Se pedir login, use um **Personal Access Token** do GitHub (não a senha da conta).

---

## 3) Conectar na VPS

No PowerShell ou terminal:

```bash
ssh root@187.124.11.110
```

(Use o usuário/senha que a Hostinger passou. Pode ser `root` ou outro.)

---

## 4) Preparar o servidor (cole bloco a bloco)

```bash
apt update && apt upgrade -y
apt install -y python3 python3-venv python3-pip nginx git certbot python3-certbot-nginx redis-server
```

```bash
adduser --disabled-password --gecos "" freelapro
mkdir -p /var/www/freelapro
chown freelapro:freelapro /var/www/freelapro
```

```bash
sudo -u freelapro -i
cd /var/www/freelapro
git clone https://github.com/FredFernandesReis/Freelas.git .
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install gunicorn
```

---

## 5) Arquivo `.env` de produção

```bash
nano /var/www/freelapro/.env
```

Cole (ajuste a senha do admin depois):

```env
SECRET_KEY=troque-por-uma-chave-longa-aleatoria
DEBUG=False
ALLOWED_HOSTS=vercelrh.store,www.vercelrh.store,187.124.11.110
CSRF_TRUSTED_ORIGINS=https://vercelrh.store,https://www.vercelrh.store

USE_SQLITE=True
USE_INMEMORY_CHANNELS=True

MP_PLAN_PRICE=7.99
MP_PLAN_CURRENCY=BRL
PAYMENT_MODE=pix_manual
PIX_KEY=31982435468
PIX_KEY_TYPE=telefone
PIX_OWNER_NAME=Frederico Fernandes
WHATSAPP_NUMBER=5531986427264

SITE_URL=https://vercelrh.store
DEFAULT_FROM_EMAIL=FreelaPro <noreply@vercelrh.store>
```

Salve: `Ctrl+O` Enter, saia: `Ctrl+X`

```bash
python manage.py migrate
python manage.py seed_categories
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

(Crie o admin com e-mail e senha fortes.)

```bash
exit
```

---

## 6) Gunicorn (serviço systemd)

```bash
nano /etc/systemd/system/freelapro.service
```

Cole:

```ini
[Unit]
Description=FreelaPro Gunicorn
After=network.target

[Service]
User=freelapro
Group=freelapro
WorkingDirectory=/var/www/freelapro
Environment="PATH=/var/www/freelapro/venv/bin"
ExecStart=/var/www/freelapro/venv/bin/gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 3
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload
systemctl enable --now freelapro
systemctl status freelapro
```

---

## 7) Nginx + domínio

```bash
nano /etc/nginx/sites-available/freelapro
```

Cole:

```nginx
server {
    listen 80;
    server_name vercelrh.store www.vercelrh.store;

    client_max_body_size 20M;

    location /static/ {
        alias /var/www/freelapro/staticfiles/;
    }

    location /media/ {
        alias /var/www/freelapro/media/;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

```bash
ln -sf /etc/nginx/sites-available/freelapro /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx
```

---

## 8) HTTPS (SSL grátis)

Com o DNS já apontando:

```bash
certbot --nginx -d vercelrh.store -d www.vercelrh.store
```

Siga as perguntas (e-mail, aceite). No final o site abre em:

**https://vercelrh.store**

---

## 9) Firewall (se UFW estiver ativo)

```bash
ufw allow OpenSSH
ufw allow 'Nginx Full'
ufw enable
```

---

## Atualizar o site depois

```bash
ssh root@187.124.11.110
sudo -u freelapro -i
cd /var/www/freelapro
source venv/bin/activate
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
exit
systemctl restart freelapro
```

---

## Checklist rápido

1. [ ] DNS A `@` e `www` → `187.124.11.110`
2. [ ] Código no GitHub
3. [ ] Clone + venv + `.env` na VPS
4. [ ] migrate + collectstatic + superuser
5. [ ] Gunicorn rodando
6. [ ] Nginx configurado
7. [ ] Certbot SSL
8. [ ] Testar https://vercelrh.store

---

## Liberar PIX na prática

1. Cliente paga e manda comprovante no WhatsApp  
2. Você entra em **https://vercelrh.store/painel/estatisticas/** (como admin)  
3. Clica em **Pagamento concluído**
