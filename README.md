# VoteLedger Backend - Plateforme de Sécurisation des PV

VoteLedger est le moteur backend d'une solution de sécurisation électorale utilisant la blockchain Polygon pour garantir l'immuabilité des procès-verbaux (PV).

## 🚀 Fonctionnalités Clés
- **Gestion des PV** : Soumission, stockage et hachage cryptographique.
- **Ancrage Blockchain** : Enregistrement automatique du hash SHA-256 sur Polygon.
- **Authentification Sécurisée** : JWT (JSON Web Tokens) avec rotation des refresh tokens.
- **Gestion des Agents** : Commande CLI pour créer des comptes agents et administrateurs.

## 🛠️ Installation

### 1. Prérequis
- Python 3.9+
- MySQL Server
- Un compte Polygon (pour l'ancrage blockchain)

### 2. Configuration (`.env`)
Créez un fichier `.env` à la racine du projet backend et configurez les variables suivantes :

```env
# Base de données
DATABASE_NAME=voteledger_db
DATABASE_USER_NAME=votre_utilisateur
DATABASE_PASSWORD=votre_mot_de_passe
DATABASE_HOST=localhost
DATABASE_PORT=3306

# Sécurité Django
SECRET_KEY=votre_cle_secrete
DEBUG=True
FRONT_URL=http://localhost:5173

# Configuration Blockchain (Polygon)
BLOCKCHAIN_RPC_URL=https://polygon-rpc.com
BLOCKCHAIN_PRIVATE_KEY=votre_cle_privee
BLOCKCHAIN_CONTRACT_ADDRESS=0x...

# Email (SMTP)
EMAIL_HOST=votre_serveur_smtp
EMAIL_PORT=587
EMAIL_HOST_USER=votre_email
EMAIL_HOST_PASSWORD=votre_mot_de_passe
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=votre_email
```

### 3. Lancement
```bash
# Installation des dépendances
pip install -r requirements.txt

# Migrations de la base de données
python manage.py makemigrations
python manage.py migrate

# Création d'un agent initial
python manage.py create_agent mon_email@test.com mon_password --first_name Prénom --last_name Nom

# Lancement du serveur
python manage.py runserver
```

## 🔒 Sécurité Blockchain
Le système utilise le hachage **SHA-256** pour créer une empreinte numérique unique de chaque document. Cette empreinte est ensuite "ancrée" sur Polygon. 
- Si le fichier est modifié, son hash change.
- Le hash stocké sur la blockchain sert de preuve immuable.
- N'importe qui peut vérifier l'authenticité d'un PV en comparant son hash actuel avec celui de la blockchain.

## 📄 Documentation API
L'API est documentée dans le code et accessible via les endpoints `/api/pvs/` et `/api/auth/`.
Consultez le fichier `api_integration_guide.txt` (si disponible) pour plus de détails sur les structures JSON.
"# voteLedger_back" 
