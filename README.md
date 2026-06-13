# StickerForge

Convertisseur universel de stickers : importe une image / GIF / vidéo (ou un
lien GIPHY/Tenor) et ré-encode aux specs exactes de **WhatsApp** ou **Telegram**.

## Pourquoi c'est construit comme ça

Il n'existe aucun format de sticker universel. StickerForge utilise une
architecture **hub-and-spoke** : tout passe par un format pivot (canvas RGBA
512×512), puis est ré-encodé pour la cible.

```
Source (upload / URL GIPHY-Tenor)
        │
        ▼
  [ MOTEUR ]  décode → canvas RGBA 512² → ré-encode (qualité/frames ajustées)
        │
        ▼
  Cible : WhatsApp (.webp + pack .zip)  ·  Telegram (.webp)  ·  fichier brut
```

> **Limite WhatsApp :** un pack ne peut entrer dans le tiroir natif de WhatsApp
> que via une **appli compagnon Android** (mécanisme officiel). Le service génère
> le pack `.zip` conforme ; l'appli Android l'installe. Telegram, lui, est
> entièrement pilotable côté serveur (bot).

## Composants

| Module | Rôle |
|---|---|
| `app/engine/` | Décodage, normalisation, ré-encodage, construction de pack |
| `app/api/` | Service FastAPI : UI web + endpoints `/convert` et `/pack` |
| `app/bot/` | Bot Telegram optionnel (hub universel, zéro install) |
| `tests/` | Test de bout en bout (smoke) avec stickers générés |

## Lancer en local (Windows)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Test de bout en bout (génère et valide des stickers)
.\.venv\Scripts\python.exe -m tests.smoke

# Service web -> http://localhost:8000
.\.venv\Scripts\python.exe -m uvicorn app.api.main:app --reload
```

## Endpoints

- `GET /` — interface web
- `GET /health` — état + cibles disponibles
- `POST /convert` — champs `target`, et `file` **ou** `url` → renvoie `sticker.webp`
- `POST /pack` — idem + `name`, `publisher` → renvoie `whatsapp_pack.zip`

Exemple :

```bash
curl -X POST http://localhost:8000/convert \
  -F target=whatsapp -F url="https://media.giphy.com/media/<id>/giphy.gif" \
  -o sticker.webp
```

## Déploiement Coolify

1. Pousse ce dépôt sur Git (GitHub/GitLab).
2. Dans Coolify : **New Resource → Docker Compose** (ou Dockerfile), pointe sur le dépôt.
3. Variables d'env (optionnelles) : `GIPHY_API_KEY`, `TENOR_API_KEY`.
4. Le service écoute sur `8000` ; Coolify gère le reverse-proxy + TLS.

Bot Telegram (optionnel) : définis `TELEGRAM_BOT_TOKEN` puis active le profil
`bot` (`docker compose --profile bot up -d`).

## Spécifications appliquées

| Cible | Dimensions | Statique | Animé | Tray |
|---|---|---|---|---|
| WhatsApp | 512×512 WebP | ≤100 Ko | ≤500 Ko, transparent | 96×96 PNG ≤50 Ko |
| Telegram | 512×512 WebP | ≤512 Ko | — | 100×100 |

## Légal

Beaucoup de stickers sont des œuvres protégées et les CGU de TikTok/Instagram/
Snapchat interdisent l'extraction automatisée. Réserve cet outil à un usage
personnel et aux contenus que tu as le droit de réutiliser (dont GIPHY/Tenor,
sous leurs conditions respectives).
