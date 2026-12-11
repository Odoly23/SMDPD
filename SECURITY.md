# Seguransa SPBD-PLP

Dokumentu ne'e rezume proteksaun iha sistema, buat ne'ebé testa ona, konfigurasaun produksaun, operasaun (backup, xave, insidente) no limitasaun ne'ebé loos. Hatene vulnerabilidade? Haruka relatóriu **privadu** ba Admin sistema (la publika iha issue públiku). Se `SECURITY_CONTACT` define, kontaktu mós hatudu iha `/.well-known/security.txt`.

## 1. Modelu ameasa no proteksaun

| Ameasa | Proteksaun | Tes |
|---|---|---|
| Aksesu la autorizadu | URL hotu (inklui admin Django) husi anónimu = redireciona ba login / 403 API; peran ho `allowed_users`; data tuir **área** (`membro_scope`, `alokasaun_scope`, `eventu_ba`, `anunsiu_ba`, entidade: `entitas_ba`) | `tests_audit` (URL × peran) |
| IDOR | ID iha URL = HMAC-SHA256 (`hashed`) **no** verifika área; objetu fora área = 404 | `tests_audit`, `membro/tests*` |
| Brute force / 'credential stuffing' | Lokdaun 5 tentativa sala/10 min (username+IP) **no** limite IP (30/10 min hotu username; kontador IP la hamoos bainhira login susesu); 2FA mós limitadu; log hotu | `tests_login_aman`, `tests_sesaun` |
| Roubu konta | Password ≥ 10 karakter + lokdaun, 2FA TOTP = **versaun 2** (kódigu prontu: segredu **enkriptadu**, QR code, kódigu rekuperasaun; defeitu **mate**), password **remata** (180 loron; Admin/Presidente/Sekretaria 90), troka obrigatóriu bainhira reset, sai husi aparelhu hotu, 2FA obrigatóriu ba peran sensitivu (versaun 2, se `DJANGO_2FA_AKTIVU` no `DJANGO_2FA_WAJIBA`) | `tests_login_aman`, `tests_kripto`, `tests_sesaun` |
| Sesaun roubadu | Sesaun idle **20 min** (sensitivu) / 60 min; tempu **absolutu** 8 oras / 12 oras; sesaun **ligadu ba browser** (cookie roubadu la funsiona iha browser seluk); cookie `Max-Age` eksplísitu, `HttpOnly`, `Secure`, `SameSite=Lax`, prefiksu `__Host-` iha produksaun; opsaun "komputadór públiku" | `tests_sesaun` |
| Login admin Django (bypass) | `/admin/login/` redirekta ba login sistema (lokdaun, 2FA, log); CSP admin separadu | `tests_csp` |
| XSS | Autoescape Django (la uza `|safe` ba input uzuáriu), **CSP strict** `script-src 'self'` (laiha script/handler inline), data JSON liu `json_script` | `XssTests`, `tests_csp` |
| CSRF | Token CSRF iha form hotu; POST deit; cookie CSRF 12 oras, `HttpOnly`, `Secure`, `SameSite` | `test_csrf_obrigatóriu` |
| Clickjacking / framing | `X-Frame-Options: DENY` + CSP `frame-ancestors 'none'` | `tests_csp` |
| SQL injection | ORM deit (la iha `raw()`/`extra()`); parâmetru filtru valida | bandit |
| CSV/formula injection | Esporta CSV hotu uza `CsvAman` (tau `'` iha oin `= + - @`) | `CsvInjectionTests` |
| Upload perigozu | JPG/PNG deit (verifika konteúdu), ≤ 2 MB, ≤ 8000 px/25 MP, **re-enkode** (hasai EXIF/GPS, polyglot la funsiona, redús tamañu), naran UUID; Excel: makro rejeita, ZIP boot demais rejeita, formula la ekzekuta | `tests_audit`, `tests_audit_log`, `tests_excel` |
| Fotu membru (dadus pesoál) | Rai iha `PRIVATE_MEDIA_ROOT` (la públiku); hatudu deit liu view ho login no área | `FotuUploadTests` |
| **Backup/restaura web** (Admin deit) | password re-konfirma, `RESTAURA`, kopia seguransa antes, validasaun file (.sql lee ho authorizer SQLite: la bele ATTACH/PRAGMA/trigger/view), tolak backup sein Admin, auditoria (`Backup Descarga/Restaura/sala`) | `tests_backup` |
| **Dadus sai barak** (esporta/imprime) | **Auditoria** (`AuditLog`: ema ida, saida, kuantu, IP, bainhira) no **limite 20/oras/uzuáriu** (CSV no kartaun); pájina Auditoria ba Admin no Presidente; esporta CSV/kartaun hotu **deit Sekretaria Orgaun + Sekretaria Nasionál**; Presidente Partidu hare rekap deit | `tests_audit_log` |
| Asaun sensitivu | Auditoria: importa membru/wilayah, reset password/2FA, kria/edita uzuáriu, data master, troka logo | `tests_audit_log` |
| Open redirect | `next` login valida host; redirect notifikasaun bloku `//`, `\`, `https:` | `RedirectSeguruTests` |
| Mass assignment | ModelForm ho `fields` eksplísitu | `test_mass_assignment...` |
| Konfigurasaun la seguru | `DEBUG` defeitu False; laiha xave defeitu iha produksaun; HTTPS redirect, HSTS, cookie Secure; header (CSP, CORP, COOP, Permissions-Policy, nosniff, Referrer-Policy); `no-store` ba pájina privadu; `check --deploy` ho avizu proprio (`spbd.W001-W004`) | `KonfigurasaunTests`, `tests_kripto`, CI |
| Segredu iha repo | `.env` la tama iha git; tes buka password/xave hardcoded; **gitleaks** iha CI | `test_laiha_xave_iha_repo` |
| Dependénsia | `pip-audit` (requirements no `requirements.lock`), **Dependabot** semana-semana, CodeQL | CI |
| Kódigu | `bandit` (la iha severidade médiu/aas), **CodeQL** (Python no JavaScript) | CI |
| Perda dadus | Backup enkriptadu (`deploy/backup.sh`), restaura ho verifikasaun SHA-256 (`deploy/restore.sh`) | tés manuál (bele halo iha lokál) |

CI (`.github/workflows/ci.yml`) hala'o gitleaks, `makemigrations --check`, tes, bandit, pip-audit no `check --deploy --fail-level WARNING` iha push hotu.

## 2. Konfigurasaun produksaun (`.env`)

| Variavel | Defeitu | Nota |
|---|---|---|
| `DJANGO_DEBUG` | `False` | **Nunka** `True` iha produksaun |
| `DJANGO_SECRET_KEY` | — (obrigatóriu) | aleatóriu ≥ 50 karakter |
| `DJANGO_2FA_AKTIVU` | `False` | **2FA = versaun 2.** `False` = login deit ho password, menu/pájina 2FA subar, dadus 2FA antigu mantein |
| `DJANGO_FIELD_KEY` | derivadu husi SECRET_KEY | Xave Fernet ba segredu 2FA (presiza bainhira 2FA aktivu). Gera: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. Rotasaun: `xaveFoun,xaveAntigu` |
| `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` | localhost | domíniu loos deit |
| `DJANGO_TRUST_PROXY` | `False` | `True` se hela iha nginx/PythonAnywhere ho HTTPS |
| `DJANGO_2FA_WAJIBA` | `False` | iha versaun 2: `True` = Admin, Presidente, Sekretaria **tenke** 2FA (la vale se `DJANGO_2FA_AKTIVU=False`) |
| `SESSION_IDLE_MINUTES` / `SESSION_IDLE_SENSITIVU_MINUTES` | 60 / 20 | tempu la uza |
| `SESSION_ABSOLUTU_ORA` / `SESSION_ABSOLUTU_SENSITIVU_ORA` | 12 / 8 | tempu maksimu sesaun |
| `SESSION_IKATAN_BROWSER` | `True` | sesaun ligadu ba tipu browser |
| `SESSION_TUTUP_BROWSER` | `False` | `True` = sesaun mate bainhira taka browser (sein `Max-Age`) |
| `CSRF_COOKIE_ORA` | 12 | umur cookie CSRF |
| `PASSWORD_MAX_LORON` / `PASSWORD_MAX_SENSITIVU_LORON` | 180 / 90 | 0 = la uza |
| `LOGIN_MAKSIMU_IP` | 30 | tentativa sala husi IP ida iha 10 min |
| `ESPORTA_MAKSIMU_ORA` | 20 | esporta CSV + imprime kartaun/oras/uzuáriu (0 = la limita) |
| `DJANGO_CSP` | `enforce` | `report-only` ba testa; `off` la rekomenda |
| `DJANGO_COOKIE_HOST_PREFIX` | `True` | prefiksu `__Host-` (presiza HTTPS) |
| `DJANGO_ADMIN_URL` | `admin/` | muda ba naran rahasia |
| `SECURITY_CONTACT` | — | email/URL ba `/.well-known/security.txt` |

## 3. Lista antes lansa

1. `.env` kompletu (tabela leten); `python manage.py check --deploy` **limpu** (la iha avizu `spbd.W00x`).
2. HTTPS obrigatóriu. Servidór web sirve deit `/static/` no `/media/` (logo orgaun). **Nunka** esponde `private_media/`, `backups/`, `.env`, `db.sqlite3`.
3. Database produksaun: MySQL ka PostgreSQL ho uzuáriu DB minimu privilejiu.
4. Admin: troka password inisial. **Versaun 1 la iha 2FA**: uza password naruk no úniku (≥ 12 karakter, la fahe) ba Admin, Presidente no Sekretaria; aktiva 2FA iha versaun 2.
5. Backup: `deploy/backup.sh` ho `deploy/cron.example` + `clearsessions`; rai kopia balun iha fatin seluk; **tés restaura** molok lansa.
6. Monitoring: uptime ba `/healthz`; revee **Log Login** no **Auditoria** regulár.
7. Revee lei protesaun dadus pesoál (dadus membru partidu = sensitivu): konsentimentu, polítika privasidade, prazu rai dadus.
8. Pen test independente molok lansa boot.

## 4. Operasaun

- **Backup**: `BACKUP_PASSPHRASE_FILE=/etc/spbd/backup.pass deploy/backup.sh` (AES-256 + PBKDF2, SHA-256, retensaun 30). Frase backup rai **separadu** husi kopia. **Restaura**: para aplikasaun, `deploy/restore.sh file.enc`, depois `python manage.py check`.
- **Sesaun**: `python manage.py clearsessions` kada loron (cron).
- **Rotasaun xave 2FA**: tau xave foun uluk (`DJANGO_FIELD_KEY=foun,antigu`), re-rai segredu (`python manage.py shell` → `for t in Totp.objects.all(): t.save()`), depois hasai xave antigu.
- **Troka `SECRET_KEY`**: ID hashed iha URL sira antigu la valido (bookmark) no sesaun mate. Se la define `DJANGO_FIELD_KEY`, segredu 2FA mós la bele dekripta (uzuáriu tenke re-konfigura 2FA) — nune'e define xave rasik.
- **Konta suspeita**: Admin desativa uzuáriu (`Edita Uzuáriu`) no reset 2FA/password (log iha **Auditoria**); "Sai husi aparelhu hotu" hamoos sesaun.
- **Insidente (dadus bocor)**: (1) tau sistema offline/troka password hotu; (2) rai log (`LoginLog`, `AuditLog`, log servidór); (3) identifika dadus afetadu husi **Auditoria**; (4) rotasaun `SECRET_KEY`, `DJANGO_FIELD_KEY`, password DB; (5) hatene autoridade no membru afetadu tuir lei; (6) hakerek post-mortem.

## 5. Limitasaun ne'ebé loos

- Seidauk iha penetration test independente; seidauk iha WAF/proteksaun DDoS (uza Cloudflare/nginx rate limit se presiza).
- **2FA la aktivu iha versaun 1** (desizaun produtu: uzuáriu barak seidauk hatene 2FA). Proteksaun konta depende ba password + lokdaun (username+IP no IP), password remata 90/180 loron, idle 20/60 min, sesaun ligadu ba browser, auditoria. Risku: password roubadu = konta lakon. Aktiva 2FA iha versaun 2 (passkey/WebAuthn mós ideia diak).
- Backup enkriptadu ho AES-CBC (openssl) + SHA-256; la autentikadu kompletu (AES-GCM). Uza `age`/`gpg` se presiza.
- Limite sesaun/idle verifika bainhira pedidu to'o servidór; pájina ne'ebé loke iha browser la taka automátiku iha ekran.
- `style-src 'unsafe-inline'` presiza ba atributu `style=` iha template (laiha script inline).
- Iha hosting hamutuk (ez. PythonAnywhere akun gratuita) rekursu limitadu: uza ba teste, la ba dadus real boot.
