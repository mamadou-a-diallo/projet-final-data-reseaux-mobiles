-- Administration initiale de MySQL
-- Exécution avec le compte administrateur root

-- 1. Création de la base de données
CREATE DATABASE IF NOT EXISTS reseaux_mobiles_db;

-- 2. Création du compte dédié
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