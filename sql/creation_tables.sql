-- Création des tables MySQL
-- Projet : Analyse territoriale des réseaux mobiles
-- Les tables existantes sont conservées grâce à IF NOT EXISTS.
-- Le moteur InnoDB permet la gestion transactionnelle et l'intégrité référentielle.


-- 1. Table référentielle des communes
-- Table parent contenant les caractéristiques administratives,
-- démographiques et géographiques des communes.

CREATE TABLE IF NOT EXISTS geo_communes (

    -- Identification et rattachement administratif des communes
    code_insee CHAR(5) NOT NULL,
    nom_commune VARCHAR(100) NOT NULL,
    code_departement CHAR(2) NOT NULL,
    nom_departement VARCHAR(50) NOT NULL,
    code_region CHAR(2) NOT NULL,
    nom_region VARCHAR(50) NOT NULL,

    -- Données démographiques et géographiques
    population INT UNSIGNED NOT NULL,
    surface_km2 DECIMAL(10,4) NOT NULL,

    -- Clé primaire : identification unique de chaque commune
    PRIMARY KEY (code_insee),

    -- Contrainte de validité : superficie strictement positive
    CONSTRAINT chk_geo_surface
        CHECK (surface_km2 > 0)

) ENGINE = InnoDB;


-- 2. Table des installations radio ANFR
-- Table enfant contenant les caractéristiques techniques,
-- administratives et géographiques des installations radio.

CREATE TABLE IF NOT EXISTS anfr_site (

    -- Attributs des installations radio
    operateur VARCHAR(32) NOT NULL,
    id_support INT UNSIGNED NOT NULL,
    techno_frequence VARCHAR(20) NOT NULL,
    date_mise_service DATE NOT NULL,
    code_departement CHAR(2) NOT NULL,
    code_insee CHAR(5) NOT NULL,
    generation CHAR(2) NOT NULL,
    id_station_anfr CHAR(10) NOT NULL,
    code_postal CHAR(5) NOT NULL,
    statut_operationnel VARCHAR(40) NOT NULL,
    latitude DOUBLE NOT NULL,
    longitude DOUBLE NOT NULL,
    statut_coherence_spatiale VARCHAR(40) NOT NULL,

    -- Clé primaire composite : identification unique d'une installation
    -- selon le support, la station ANFR et la technologie/fréquence
    PRIMARY KEY (id_support, id_station_anfr, techno_frequence),

    -- Index : optimisation des jointures avec le référentiel communal
    INDEX idx_anfr_code_insee (code_insee),

    -- Clé étrangère : rattachement obligatoire à une commune existante
    -- RESTRICT interdit la suppression ou la modification d'un code INSEE référencé
    CONSTRAINT fk_anfr_commune
        FOREIGN KEY (code_insee)
        REFERENCES geo_communes (code_insee)
        ON DELETE RESTRICT
        ON UPDATE RESTRICT,

    -- Contraintes de validité des données

    -- Limitation aux quatre opérateurs mobiles étudiés
    CONSTRAINT chk_anfr_operateur
        CHECK (operateur IN (
            'ORANGE', 'SFR', 'BOUYGUES TELECOM', 'FREE MOBILE'
        )),

    -- Limitation aux générations de réseaux autorisées
    CONSTRAINT chk_anfr_generation
        CHECK (generation IN ('2G', '3G', '4G', '5G')),

    -- Vérification du format du code postal : cinq chiffres
    CONSTRAINT chk_anfr_code_postal
        CHECK (code_postal REGEXP '^[0-9]{5}$'),

    -- Conservation des statuts opérationnels retenus
    CONSTRAINT chk_anfr_statut_operationnel
        CHECK (statut_operationnel IN (
            'En service', 'Techniquement opérationnel'
        )),

    -- Vérification des bornes géographiques du périmètre métropolitain
    CONSTRAINT chk_anfr_latitude
        CHECK (latitude BETWEEN 41 AND 52),

    CONSTRAINT chk_anfr_longitude
        CHECK (longitude BETWEEN -6 AND 10),

    -- Vérification des modalités issues du contrôle de cohérence spatiale
    CONSTRAINT chk_anfr_coherence_spatiale
        CHECK (statut_coherence_spatiale IN (
            'Concordant',
            'Micro-écart',
            'Écart intermédiaire',
            'Écart majeur',
            'Aucune commune identifiée'
        ))

) ENGINE = InnoDB;


-- 3. Table des mesures QoS ARCEP
-- Table enfant contenant les mesures de qualité de service,
-- les conditions de mesure et leur localisation géographique.

CREATE TABLE IF NOT EXISTS arcep_qos (

    -- Attributs des mesures QoS
    -- NULL autorisé pour les mesures et identifiants réseau non renseignés
    debit_dl DECIMAL(13,9) NULL,
    debit_ul DECIMAL(13,9) NULL,
    date_mesure DATE NOT NULL,
    heure_mesure TIME NOT NULL,
    code_insee CHAR(5) NOT NULL,
    code_departement CHAR(2) NOT NULL,
    latitude DECIMAL(8,6) NOT NULL,
    longitude DECIMAL(9,6) NOT NULL,
    mcc CHAR(3) NULL,
    mnc CHAR(2) NULL,
    operateur VARCHAR(32) NOT NULL,
    protocole VARCHAR(16) NOT NULL,
    rsrp DECIMAL(5,2) NULL,
    rsrq DECIMAL(5,2) NULL,
    situation VARCHAR(16) NOT NULL,
    zone VARCHAR(20) NOT NULL,
    statut_coherence_spatiale VARCHAR(40) NOT NULL,

    -- Clé primaire composite : identification unique d'une mesure
    -- selon l'opérateur, le protocole, la date, l'heure et les coordonnées
    PRIMARY KEY (
        operateur, protocole, date_mesure,
        heure_mesure, latitude, longitude
    ),

    -- Index : optimisation des jointures avec le référentiel communal
    INDEX idx_arcep_code_insee (code_insee),

    -- Clé étrangère : rattachement obligatoire à une commune existante
    -- RESTRICT interdit la suppression ou la modification d'un code INSEE référencé
    CONSTRAINT fk_arcep_commune
        FOREIGN KEY (code_insee)
        REFERENCES geo_communes (code_insee)
        ON DELETE RESTRICT
        ON UPDATE RESTRICT,

    -- Contraintes de validité des données

    -- Limitation aux quatre opérateurs mobiles étudiés
    CONSTRAINT chk_arcep_operateur
        CHECK (operateur IN (
            'ORANGE', 'SFR', 'BOUYGUES TELECOM', 'FREE MOBILE'
        )),

    -- Vérification des protocoles de mesure autorisés
    CONSTRAINT chk_arcep_protocole
        CHECK (protocole IN (
            'DOWNLOAD', 'UPLOAD', 'WEB', 'STREAM', 'LATENCY'
        )),

    -- Vérification des situations de mesure autorisées
    CONSTRAINT chk_arcep_situation
        CHECK (situation IN ('INDOOR', 'OUTDOOR', 'INCAR')),

    -- Vérification des catégories de zones géographiques
    CONSTRAINT chk_arcep_zone
        CHECK (zone IN (
            'DENSE', 'INTERMEDIAIRE', 'RURALE', 'TOURISTIQUE'
        )),

    -- Vérification des bornes géographiques du périmètre métropolitain
    CONSTRAINT chk_arcep_latitude
        CHECK (latitude BETWEEN 41 AND 52),

    CONSTRAINT chk_arcep_longitude
        CHECK (longitude BETWEEN -6 AND 10),

    -- Vérification de l'heure de mesure sur une journée de 24 heures
    CONSTRAINT chk_arcep_heure
        CHECK (heure_mesure BETWEEN '00:00:00' AND '23:59:59'),

    -- Vérification des débits descendant et montant : valeurs non négatives
    CONSTRAINT chk_arcep_debit_dl
        CHECK (debit_dl >= 0),

    CONSTRAINT chk_arcep_debit_ul
        CHECK (debit_ul >= 0),

    -- Vérification du domaine de validité du RSRP en dBm
    CONSTRAINT chk_arcep_rsrp
        CHECK (rsrp BETWEEN -156 AND -31),

    -- Vérification du domaine de validité du RSRQ en dB
    CONSTRAINT chk_arcep_rsrq
        CHECK (rsrq BETWEEN -43 AND 20),

    -- Vérification du format du Mobile Country Code : trois chiffres
    CONSTRAINT chk_arcep_mcc
        CHECK (mcc REGEXP '^[0-9]{3}$'),

    -- Vérification du format du Mobile Network Code : deux chiffres
    CONSTRAINT chk_arcep_mnc
        CHECK (mnc REGEXP '^[0-9]{2}$'),

    -- Vérification des modalités issues du contrôle de cohérence spatiale
    CONSTRAINT chk_arcep_coherence_spatiale
        CHECK (statut_coherence_spatiale IN (
            'Concordant',
            'Micro-écart',
            'Écart intermédiaire',
            'Écart majeur',
            'Aucune commune identifiée'
        ))

) ENGINE = InnoDB;