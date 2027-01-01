# SPBD-PLP

Sistema Plataforma Base de Dadus Partidu Libertasaun Popular (SPBD-PLP). Aplikasaun web Django ho interface Tetun.

## Estrutura partidu

| Nivel | Pozisaun |
|---|---|
| **Nasionál** | Presidente, Vice 1–4, Sekretaria, Membru |
| **Departamentu** (iha Estrutura Nasionál) | Presidente Departamentu, Koordenador, Vice 1–4, Membru |
| **Munisipal**, **Postu Administrativu**, **Suku**, **Aldeia** | Koordenador, Vice 1–4, Sekretaria, Membru |
| **Orgaun/Movimentu** (ez. SEE) | Presidente, Vice 1–8, Sekretaria, Koordenador, Membru. Orgaun/movimentu mós bele iha **departamentu** rasik no **filiál iha munisipiu** (pozisaun orgaun + munisipiu) |

Pozisaun hotu (liu Membru) ida de'it ba unidade ida ho estatutu ativu. Konfigurasaun iha `membro/models.py` (`POZISAUN_POR_NIVEL`).

## Peran uzuáriu (`config/roles.py`)

| Peran | Área | Direitu |
|---|---|---|
| Admin | — | Jere uzuáriu, data master (munisipiu, postu, suku, aldeia, departamentu, orgaun/movimentu), historia. La hare data membru. |
| Presidente Nasionál (Presidente Partidu) | Nasionál | **Rekapitulasaun deit**: total, grafik, mapa, Painel Struktura, Anunsiu/Eventu. **La bele** hare lista/naran/detallu membru, esporta, aprova ka edita |
| Sekretaria Nasionál | Nasionál | Hare hotu, **input/edita no esporta** membru (CSV, kartaun), aloka pozisaun iha nivel hotu |
| Presidente Departamentu | Departamentu ida | Hare membru departamentu, aloka pozisaun iha departamentu rasik |
| Koordenador Departamentu | Departamentu ida | Hare membru departamentu |
| Koordenador Munisipal / Postu Administrativu / Suku / Aldeia | Área rasik | Input, edita no hare membru iha área rasik |
| Presidente Orgaun/Movimentu | Orgaun/Movimentu ida | **Aprova/rejeita/hamoos** membru orgaun rasik deit, hare membru orgaun, aloka pozisaun iha orgaun no nia departamentu, kria login ba Vice/Sekretaria/Koordenador |
| Sekretaria Orgaun/Movimentu | Orgaun/Movimentu ida | **Input, edita no esporta** membru orgaun rasik |
| Koordenador Orgaun/Movimentu | Orgaun/Movimentu ida | Input, edita no hare membru orgaun rasik (la esporta) |
| Vice Orgaun/Movimentu | Orgaun/Movimentu ida | Hare membru orgaun rasik |

Membru foun ka edita sei hetan estatutu *Pendente* to'o **Presidente Orgaun/Movimentu** (husi orgaun membru nian) aprova. Membru **tenke iha orgaun/movimentu** (obrigatóriu iha formuláriu no Excel). Presidente Orgaun simu notifikasaun, no koordenador simu notifikasaun bainhira aprovadu ka rejeitadu.

## Login ba pozisaun (membru ordináriu la login)

Membru ordináriu **la iha login**. Deit pozisaun ne'ebé iha ona peran bele hetan konta: Presidente/Sekretaria Nasionál (konta nasionál kria husi Admin iha menu Uzuáriu), Presidente/Koordenador Departamentu, Koordenador Munisipal/Postu/Suku/Aldeia no Presidente/Vice/Sekretaria/Koordenador Orgaun/Movimentu. Iha **Struktura** → botaun **Kria** (login) bainhira membru aprovadu no ativu; username = nu. eleitoral, password aleatóriu hatudu dala ida deit. Konta sai ativu/la ativu automátiku tuir pozisaun (hamoos pozisaun ka membru falesidu → konta desativa). Presidente Orgaun la bele kria login ba Presidente Orgaun (Presidente Nasionál mak halo); deit Presidente Nasionál bele kria login nasionál.

## Importa Database SEE-PLP (Excel) no Rekursu Intelektual

```bash
python manage.py import_see /dalan/Database_SEE-PLP_2026.xlsx --dry-run   # haree rezultadu no avizu deit
python manage.py import_see /dalan/Database_SEE-PLP_2026.xlsx             # membru foun = Pendente (uza --aprova atu Aprovadu)
```

- Aba **Form Responses 1** = fonte prinsipál: membru, departamentu, pozisaun (Presidente, Vice 1–8, Koordenador, Membru) no estrutura (nasionál ka munisipiu). Naran pozisaun no departamentu ne'ebé la hanesan (ex. *Vise 3*, *Vice Koordenador II*, *Asunto/Asuntu Finansas*) hetan normaliza; pozisaun ida ne'ebé okupadu ona sai *Membru* no avizu hatudu iha relatóriu.
- Aba **Sheet1** (formulariu rekursu intelektual): naran iha aba ne'e la hanesan ho liña dadus nian, nune'e liña *hatán* ba membru liu husi nu. telemovel (ka email, ka área+nivel úniku); ne'ebé la hatán la importa no hatudu iha avizu.
- Membru bele la iha nu. eleitoral/data moris/área: marka **!** (dadus seidauk kompletu) no formuláriu edita obriga kompleta.
- Seguru atu la'o dala barak; la sobu-hakerek dadus ne'ebé edita ona. **File Excel ho dadus pesoál la tama iha repositóriu.**

**Relatoriu → Rekursu** (`/report/rekursu/`) = formulariu *Baze de Dadus ba Rekursus Intelektuais* (Orgaun Konsultivu/SEE): lista alfabétika ho Area Estudu, Nivel, Esperensia, Kontribuisaun, Munisipiu Orijin/Rezidensia, Nu. Kontaktu no Email, bele **imprime** (A4 landscape, títulu no assinatura bele edita molok imprime) no **esporta CSV**. Títulu no sede orgaun hanesan iha Data Master → Orgaun/Movimentu.

## Importa Wilayah no Membru husi Excel

File prontu iha `docs/import/`: `Wilayah_Timor-Leste_DM31-2026.xlsx` (14 munisipiu, 71 postu, 472 suku, 2250 aldeia) no `Modelu_Importa_Membru.xlsx`.

**Wilayah** (Admin): *Data Master > Munisipiu/Postu/Suku/Aldeia > Importa Wilayah (Excel)*, ka `python manage.py import_wilayah file.xlsx [--dry-run]`.
Folha `Munisipiu`, `Postu`, `Suku`, `Aldeia`. Seguru atu la'o dala barak (tuir kódigu); "Descarga Excel" fo wilayah agora atu edita no importa fali.

**Membru** (Sekretaria, koordenador): *Lista Membru > Importa Membru > Modelu Excel*. Folha `Membru` (liña 1 = títulu koluna);
`aldeia_code` ka naran `munisipiu/postu/suku/aldeia`; `nu_eleitoral`, `nu_bi`, `telefone` formatu teks. Maksimu 5000 linha iha web.
Ba file boot: `python manage.py import_membru file.xlsx [--dry-run] [--aprova] [--user admin]`. Membru foun hetan estatutu *Pendente*.
Linha hotu tenke loos; se iha erru ida, laiha buat ida mak rai. Dadus pesoál membru LA tama iha repositóriu.

## Fitur ba partidu boot

- **Anunsiu** (`/anunsiu/`): komunikadu husi lideransa ba PLP tomak, munisipiu, orgaun/movimentu ka departamentu. Kria: Presidente/Sekretaria Nasionál (hotu), Presidente Orgaun, Presidente Departamentu no Koordenador Munisipal (unidade rasik). Uzuáriu iha audiens simu notifikasaun; anunsiu hatudu iha Varanda; bele marka *importante* no iha data validu.
- **Eventu no Prezensa** (`/eventu/`): reuniaun, formasaun, kongresu, kampaña. Área eventu = área ema ne'ebé kria; eventu nasionál hare hotu. **Foti prezensa** ho lista (buka + paginasaun, Prezente/Lisensa/Falta, tanda hotu), **prezensa rápidu** ho nu. eleitoral, esporta CSV; istória prezensa hatudu iha detalha membru.
- **Backup no Restaura** (Admin deit, menu *Backup*, `/user/backup/`): descarga database ho formatu **.json** (Django dumpdata) ka **.sql** (SQLite/MySQL) no restaura husi .json (.sql: SQLite). Presiza password Admin; restaura presiza hakerek `RESTAURA`, halo kopia seguransa automátiku iha `private_media/backups/` (rai 5 ikus), tolak file ne'ebé la iha konta Admin ka la mai husi sistema. Fotu membru la inklui (uza `deploy/backup.sh`).
- **Importa Orgaun/Departamentu** (Admin deit, Data Master → Orgaun/Movimentu ka Departamentu): Excel ho folha `Orgaun` no `Departamentu`, ho *Verifika deit*; wilayah iha Data Master → Munisipiu..Aldeia.
- **Kualidade Dadus** (`/report/kualidade/`): persentajen dadus kompletu tuir kampu/munisipiu/orgaun, lista membru ne'ebé falta dadus no **deteta duplikadu** (naran hanesan/parese, nu. telemovel/BI hanesan). Presidente/Sekretaria Nasionál bele **hamutuk** membru duplikadu (pozisaun, prezensa, historia no login tama ba membru ne'ebé mantein).
- **Aniversariu** (`/report/aniversariu/`) no widget iha Varanda; grafik **rejistu foun 12 fulan ikus**.
- **Seguransa**: password foun (husi Admin ka husi "Kria login") tenke troka bainhira login; tentativa login sala limitadu (5 dala / 10 minutu ba username + IP).

## Login seguru

| Proteksaun | Detallu |
|---|---|
| Password | minimu 10 karakter, la bele komún/numéricu deit; password foun (husi Admin ka "Kria login") **tenke troka** iha login uluk |
| Lokdaun | 5 tentativa sala iha 10 minutu ba kombinasaun *username + IP* → bloku 10 minutu. Rai iha **database** (seguru ba worker barak) |
| **2FA (TOTP)** — *versaun 2* | **La aktivu iha versaun 1** (login deit ho password; menu/pájina 2FA subar; kódigu mantein). Aktiva ho `DJANGO_2FA_AKTIVU=True`. Aplikasaun authenticator (Google/Microsoft Authenticator, Authy, FreeOTP) liu husi menu *Seguransa (2FA)*. Kódigu ida uza dala ida deit (anti-replay), ho 8 **kódigu rekuperasaun**. Obrigatóriu ba Admin/Presidente/Sekretaria Nasionál se `DJANGO_2FA_WAJIBA=True` |
| Log login | Admin hare **Log Login** (susesu, sala, bloku, 2FA sala, sai, reset ho IP no browser). Uzuáriu hare "Login molok ne'e" iha menu konta |
| Sesaun | sai automátiku (`SESSION_IDLE_MINUTES`) no bainhira taka browser; cookie HttpOnly + SameSite; **Sai husi aparelhu hotu**; troka password hamoos sesaun seluk |
| Admin | **Reset password** (password temporáriu dala ida deit) no **Reset 2FA** ba uzuáriu ne'ebé perde telemovel; la bele reset ba an rasik |
| Header/HTTPS | `X-Frame-Options`, `nosniff`, `Referrer-Policy`, `Permissions-Policy`, `Cache-Control: no-store` ba pájina privadu; iha produksaun: HTTPS redirect, HSTS, cookie `Secure`; URL admin Django bele muda |

(Versaun 2) Aplikasaun *authenticator*: eskaneia **QR code** ka tau xave manuál iha pájina 2FA. Segredu 2FA rai **enkriptadu** iha database (`DJANGO_FIELD_KEY`). Se uza proxy/nginx ho HTTPS, define `DJANGO_TRUST_PROXY=True` atu IP loos no HTTPS hetan rekoñese. Verifika konfigurasaun ho `DJANGO_DEBUG=False python manage.py check --deploy`.

## Seguransa kódigu

Audit seguransa tomak (otorizasaun hotu-hotu URL, XSS, CSV injection, upload, fotu privadu, redirect, CSRF, konfigurasaun) iha `config/tests_audit.py`, `bandit`/`pip-audit` iha CI. Detallu, lista produksaun no limitasaun: **[SECURITY.md](SECURITY.md)**. `DEBUG` defeitu **la aktivu**: ba dezenvolvimentu kopia `.env.example` ba `.env` (`DJANGO_DEBUG=True`). Fotu membru rai iha `private_media/` (la públiku) no hatudu liu view ho login no área.

## Fitur seluk

- **Kartaun Membru** (ID card imprime), **Importa CSV** (verifika uluk, rai tudu ka laiha), esporta CSV.
- Menu Struktura hatudu deit nivel relevante ba peran; tabela membru sai kartu iha telemovel; modal konfirmasaun; alerta otomátiku; botaun fila ba leten.

## Logo entidade iha navbar

Orgaun/Movimentu ida-ida bele iha **logo** rasik (**Admin deit** bele troka iha Data Master → Orgaun/Movimentu, JPG/PNG to'o 2 MB; peran seluk, inklui Presidente Orgaun, la bele). Bainhira peran orgaun/movimentu (ka departamentu husi orgaun) login, navbar hatudu nia logo no topbar hatudu naran orgaun/movimentu. Struktura Nasionál (no peran seluk) hatudu logo PLP. Orgaun/movimentu sein logo hatudu logo PLP.

## NPP — Nomeasaun (app `npp`)

Pozisaun ida-ida (`Alokasaun`) iha: **Numeru Despacho**, **Anexu Despacho (PDF)**, data hahu/termina, **Xavi**, no razaun terminasaun.
- **Despacho PDF**: rai iha storage privadu (la iha URL públiku), valida konteúdu `%PDF-` no maksimu 5 MB; hare liu husi botaun Despacho ho kontrolu área.
- **Xavi/Loke** (ikon kadeadu): pozisaun xavi la bele edita/hamoos; bele **Termina** ho data no razaun (pozisaun sai *Termina Ona*, historia mantein, konta login sinkroniza/desativa).
- **Detallu** (ikon matan): informasaun pesoál + pozisaun & kolokasaun + despacho.
- **Kria login opsionál**: iha formuláriu aloka foun, hili *Kria konta login* atu kria konta ho grupu peran (Presidente Departamentu/Orgaun, Koordenador, etc.) hamutuk; se la hili, laiha konta. Konta nasionál kria husi Admin deit.

## Painel Struktura

Menu **Struktura → Painel** hatudu total membru ba **Entidade** (Orgaun/Movimentu no Struktura), lista **Orgaun/Movimentu** ida-ida (ho paginasaun) no total ba nivel **Struktura** (Nasionál, Departamentu, Munisipal, Postu Administrativu, Suku, Aldeia). `seed_inisial` rejista orgaun/movimentu ne'ebé hatudu iha painel; Admin bele aumenta seluk iha Data Master.

## Mapa Timor-Leste

Halaman **Grafik** hatudu mapa Timor-Leste (Highcharts Maps, lokal iha `main/static/main/js_custom/`) ho total membru tuir munisipiu. Data husi API `report/api/mapa/munisipiu/` ([[xave, total], ...]) tuir área uzuáriu. Munisipiu ida-ida iha *Xave Mapa* (`hckey`, ez. `tl-dl` ba Dili) ne'ebé bele edita iha Data Master → Munisipiu. Atauro seidauk iha iha mapa.

## Dadus wilayah

Munisipiu, Postu Administrativu, Suku no Aldeia foti husi repositóriu **SMKRE** (Diploma Ministerial 31/2026): 14 munisipiu, 71 postu, 472 suku no 2.250 aldeia. File CSV iha `custom/data/`. Importa ho:

```bash
python manage.py import_wilayah --dry-run   # haree deit
python manage.py import_wilayah             # seguru atu la'o dala barak (tuir kódigu)
```

`seed_inisial` mós vota komando ne'e. Munisipiu ne'ebé iha ona sei uza fali tuir naran no atualiza kódigu.

## Apps

- `Core` — projetu Django (settings, urls)
- `config` — peran, dekorador, utilitáriu, permisaun área, seed
- `custom` — data master (Munisipiu → Postu → Suku → Aldeia, Departamentu, Orgaun/Movimentu)
- `membro` — membru, historia mudansa, aprovasaun; modelu `Alokasaun` rai iha ne'e
- `npp` — Nomeasaun: pozisaun iha struktura (painel, lista, despacho PDF, xavi, termina, login opsionál); URL `/npp/`
- `user` — uzuáriu no área ida-ida (`UserScope`)
- `notif` — notifikasaun
- `report` — relatoriu, grafik no API
- `main` — layout, login, dashboard, static (tema Bootstrapious)

## Instala

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # DJANGO_DEBUG=True (dev); iha produksaun: DEBUG=False + DJANGO_SECRET_KEY
python manage.py migrate
python manage.py seed_inisial # peran, wilayah Timor-Leste, orgaun/movimentu, user admin
python manage.py runserver
```

`seed_inisial` kria user `admin`. Se `ADMIN_PASSWORD` mamuk iha `.env`, password aleatóriu sei hatudu ida de'it.

Tuir ida ne'e, tama ho `admin` no rejista postu/suku/aldeia, departamentu no orgaun/movimentu, depois kria uzuáriu ba peran ida-ida.

Database default: SQLite. Ba MySQL, define `DB_ENGINE=mysql` no variavel `DB_*` iha `.env` (instala `mysqlclient`).

## Deploy (produksaun)

Servidór Linux ho Python 3.11+ (testa ho 3.13). Passu sira:

```bash
git clone https://github.com/Odoly23/SMDPD.git && cd SMDPD
python -m venv venv && source venv/bin/activate
pip install -r requirements.lock          # versaun pinned (ka requirements.txt); inklui gunicorn no whitenoise
cp .env.example .env                     # edita nilai sira iha okos
```

`.env` minimu ba produksaun:

```ini
DJANGO_SECRET_KEY=<string aleatóriu naruk: python -c "import secrets; print(secrets.token_urlsafe(50))">
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=sistema.ezemplu.tl
DJANGO_CSRF_TRUSTED_ORIGINS=https://sistema.ezemplu.tl
DJANGO_TRUST_PROXY=True                  # se hela hodi nginx/Caddy ho HTTPS
ADMIN_PASSWORD=<password inisial admin>
# 2FA la aktivu iha versaun 1. Versaun 2: DJANGO_2FA_AKTIVU=True no DJANGO_2FA_WAJIBA=True
```

Aplika no hatudu:

```bash
python manage.py migrate
python manage.py seed_inisial            # peran, wilayah, orgaun/movimentu (inklui MODAC), user admin
python manage.py collectstatic --noinput # CSS/JS (hatudu husi WhiteNoise)
python manage.py check --deploy          # tenke la iha peringatan boot (kontaktu hosi HSTS preload opsionál)
gunicorn Core.wsgi:application --bind 127.0.0.1:8000 --workers 3
```

Ezemplu `systemd` (`/etc/systemd/system/spbd-plp.service`):

```ini
[Service]
User=www-data
WorkingDirectory=/opt/SMDPD
ExecStart=/opt/SMDPD/venv/bin/gunicorn Core.wsgi:application --bind 127.0.0.1:8000 --workers 3
Restart=always
[Install]
WantedBy=multi-user.target
```

Ezemplu `nginx` (HTTPS ho Let's Encrypt/certbot):

```nginx
server {
    listen 443 ssl;
    server_name sistema.ezemplu.tl;
    client_max_body_size 8m;                       # upload fotu/logo
    location / { proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host; proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $remote_addr; }
}
```

Nota importante:
- **Backup**: kopia regular ba database (`db.sqlite3` ka MySQL), pasta `private_media/` (fotu membru, la públiku) no `media/` (logo orgaun). Teste restaura mós.
- **Ho nginx fo `/media/` rasik** bele define `DJANGO_SERVE_MEDIA=False`. Fotu membru *la* iha `/media/`: hatudu de'it liu husi login no área uzuáriu.
- Atualiza: `git pull && pip install -r requirements.lock && python manage.py migrate && python manage.py collectstatic --noinput`, depois restart servisu.
- **Backup enkriptadu** (database + fotu + logo): `deploy/backup.sh`, restaura ho `deploy/restore.sh`; cron + `clearsessions` iha `deploy/cron.example`. Seguransa kompletu (sesaun, cookie, CSP, auditoria, xave): `SECURITY.md`.
- Ba MySQL: define `DB_ENGINE=mysql` no `DB_*`, instala `mysqlclient`.
- Seguransa kompletu: `SECURITY.md`.

## Teste

```bash
python manage.py test
```

## Nota

- Lista membru uza paginasaun server-side (25 per pájina) no esporta CSV tuir filtru no área uzuáriu.
- Tema visuál: layout topbar + navbar + sidebar mobile (`layout.css`), komponen Bootstrapious (`style.default.css`) + `main.css`. Kór tuir logo PLP: verde, kuning no azul.

## Uzuáriu foun (Admin)

Iha menu Uzuáriu → Aumenta: se **username** husik mamuk, sistema uza **naran dahuluk** (Joao Silva → `joao`; se iha ona → `joao2`). Se **password** husik mamuk, uza password inisiál husi `.env` (`PASSWORD_INISIAL`, la rai iha kódigu tanba repozitóriu públiku) no uzuáriu **tenke troka** bainhira login dahuluk. Se `PASSWORD_INISIAL` mamuk, Admin tenke hakerek password.
