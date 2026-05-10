# Guide d'Intégration Frontend - Gestion des Utilisateurs (VoteLedger)

Ce document récapitule les points d'entrée (endpoints), les rôles et les structures de données pour la gestion des utilisateurs.

## 1. Rôles Disponibles
- `ADMIN` : Administrateur principal (peut gérer les Présidents).
- `PRESIDENT` : Président de Centre (peut gérer ses Agents).
- `AGENT` : Agent Électoral (consultation uniquement ou actions spécifiques PV).

## 2. Authentification
**POST** `/api/auth/login/`
- **Requête** : `{ "email": "...", "password": "..." }`
- **Réponse** (Success) : 
  ```json
  {
    "access": "...",
    "refresh": "...",
    "user": {
      "id": 1,
      "email": "admin@exemple.ml",
      "first_name": "...",
      "last_name": "...",
      "role": "ADMIN",
      "is_admin": true,
      "is_active": true
    }
  }
  ```
- **Usage** : Utilisez le champ `user.role` (ADMIN, PRESIDENT, AGENT) pour rediriger l'utilisateur vers son tableau de bord respectif.

## 3. Gestion des Présidents (Par l'Admin)
**Base URL** : `/api/admin/presidents/`

- **Lister** : `GET /api/admin/presidents/`
- **Créer** : `POST /api/admin/presidents/`
  - **Data** : `{ "email": "...", "first_name": "...", "last_name": "..." }`
  - *Note : Un mot de passe temporaire est généré et envoyé par email.*
- **Modifier** : `PATCH /api/admin/presidents/{id}/`
- **Désactiver/Activer** : `POST /api/admin/presidents/{id}/toggle-active/`
- **Réinitialiser MDP** : `POST /api/admin/presidents/{id}/reset-password/`
  - *Génère un nouveau MDP et l'envoie par email.*

## 4. Gestion des Agents (Par le Président)
**Base URL** : `/api/president/agents/`

- **Lister** : `GET /api/president/agents/` (Retourne uniquement les agents créés par le président connecté)
- **Créer** : `POST /api/president/agents/`
  - **Data** : 
    ```json
    {
      "email": "agent@exemple.ml",
      "first_name": "...",
      "last_name": "...",
      "telephone": "+22388888888",
      "bureau_vote": "Bureau A"
    }
    ```
- **Modifier** : `PATCH /api/president/agents/{id}/`
- **Désactiver/Activer** : `POST /api/president/agents/{id}/toggle-active/`
- **Réinitialiser MDP** : `POST /api/president/agents/{id}/reset-password/`

## 5. Profil Utilisateur
**GET** `/api/users/me/`
- Retourne les infos de l'utilisateur connecté.

## 6. Mot de Passe
- **Changer son MDP** (Connecté) : `POST /api/users/change-password/`
  - **Data** : `{ "old_password": "...", "new_password": "..." }`
- **Mot de passe oublié** :
  1. `POST /api/auth/password-reset/` -> `{ "email": "..." }`
  2. `POST /api/auth/password-reset/confirm/` -> `{ "uid": "...", "token": "...", "new_password": "..." }`

## 7. Gestion des Candidats (Admin)
**Base URL** : `/api/candidates/`

- **Lister les Candidats** : `GET /api/candidates/` (Tous les candidats)
- **Lister les Candidats ACTIFS** : `GET /api/candidates/active/` (Uniquement ceux activés, idéal pour les formulaires)
- **Ajouter un Candidat** : `POST /api/candidates/` (Admin uniquement)
  - **Data** : `{ "nom_complet": "..." }`
- **Modifier un Candidat** : `PATCH /api/candidates/{id}/` (Admin uniquement)
- **Activer/Désactiver** : `POST /api/candidates/{id}/toggle-active/` (Admin uniquement)

## 8. Gestion des Procès-Verbaux (PVs)
**Base URL** : `/api/pvs/`

- **Lister les PVs** : `GET /api/pvs/`
  - **Agents** : Reçoivent uniquement leurs propres PVs.
  - **Présidents** : Reçoivent les PVs de leurs agents associés.
- **Soumettre un PV** (Agent) : `POST /api/pvs/`
  - **Data** (Multipart/Form-data) :
    - `numero_pv` : "..."
    - `commune`, `region`, `date_vote`, `heure_ouverture`, `heure_fermeture`
    - `nombre_inscrits`, `nombre_votants`, `bulletins_nuls`
    - `resultats` : `{"Nom du Candidat Actif": 100, ...}`
    - `fichier_pv` : Fichier image/pdf
  - *Note : `agent` et `bureau_vote` sont auto-remplis. Les noms des candidats dans `resultats` doivent correspondre à des candidats actifs system-wide.*
- **Détails d'un PV** : `GET /api/pvs/{id}/`
- **Valider un PV** (Président) : `POST /api/pvs/{id}/validate/`
  - Change le statut de `SOUMIS` à `VALIDE`.
- **Rejeter un PV** (Président) : `POST /api/pvs/{id}/reject/`
  - Change le statut de `SOUMIS` à `REJETE`.

### Statuts des PVs
- `SOUMIS` : PV envoyé par l'agent, en attente de validation par le président.
- `VALIDE` : PV vérifié et validé par le président.
- `REJETE` : PV invalidé par le président (nécessite correction ou signalement).
