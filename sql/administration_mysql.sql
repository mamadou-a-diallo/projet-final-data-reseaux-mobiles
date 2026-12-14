-- Administration initiale de MySQL
-- Exécution avec le compte administrateur root

-- 1. Création de la base de données
CREATE DATABASE IF NOT EXISTS reseaux_mobiles_db;

-- 2. Création du compte dédié - ETL

-- Création d'un compte local destiné à l'exécution du pipeline ETL
-- IF NOT EXISTS évite une erreur si le compte existe déjà
-- RANDOM PASSWORD permet à MySQL de générer un mot de passe sécurisé
-- Si le compte existe déjà, son mot de passe et ses privilèges sont conservés

CREATE USER IF NOT EXISTS 'reseaux_mobiles_user'@'localhost'
IDENTIFIED BY RANDOM PASSWORD;

-- 3. Attribution des privilèges
GRANT CREATE, REFERENCES, INDEX, SELECT, INSERT, UPDATE, DELETE, ALTER
ON `reseaux\_mobiles\_db`.*
TO 'reseaux_mobiles_user'@'localhost';

-- 4. Vérification de la configuration
SHOW CREATE DATABASE reseaux_mobiles_db;

-- 5. Vérification des privilèges
SHOW GRANTS FOR 'reseaux_mobiles_user'@'localhost';


-- ----------------------------------------------------------------
-- Création du compte MySQL dédié à FastAPI
-- Application du principe du moindre privilège.
-- ----------------------------------------------------------------

-- Création du compte local avec génération automatique du mot de passe
CREATE USER 'reseaux_mobiles_api'@'localhost'
IDENTIFIED BY RANDOM PASSWORD;

-- Autorisation de lecture des trois tables sous-jacentes
GRANT SELECT ON reseaux_mobiles_db.geo_communes
TO 'reseaux_mobiles_api'@'localhost';

GRANT SELECT ON reseaux_mobiles_db.anfr_site
TO 'reseaux_mobiles_api'@'localhost';

GRANT SELECT ON reseaux_mobiles_db.arcep_qos
TO 'reseaux_mobiles_api'@'localhost';

-- Autorisation de lecture des trois vues d'exploitation
GRANT SELECT ON reseaux_mobiles_db.vue_kpi_communes
TO 'reseaux_mobiles_api'@'localhost';

GRANT SELECT ON reseaux_mobiles_db.vue_kpi_departements
TO 'reseaux_mobiles_api'@'localhost';

GRANT SELECT ON reseaux_mobiles_db.vue_sites_radio
TO 'reseaux_mobiles_api'@'localhost';

-- Vérification des privilèges accordés au nouveau compte
SHOW GRANTS FOR 'reseaux_mobiles_api'@'localhost';