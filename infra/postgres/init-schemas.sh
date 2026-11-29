#!/bin/bash
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    REVOKE CREATE ON SCHEMA public FROM PUBLIC;

    CREATE USER role_gauge WITH PASSWORD '${GAUGE_DB_PASS}';
    CREATE USER role_metrology WITH PASSWORD '${METRO_DB_PASS}';
    CREATE USER role_keycloak WITH PASSWORD '${KC_DB_PASS}';
    CREATE USER role_documenso WITH PASSWORD '${DOC_DB_PASS}';

    CREATE SCHEMA gauge_core AUTHORIZATION role_gauge;
    CREATE SCHEMA metrology_calc AUTHORIZATION role_metrology;
    CREATE SCHEMA audit_vault AUTHORIZATION role_metrology;
    CREATE SCHEMA keycloak_auth AUTHORIZATION role_keycloak;
    CREATE SCHEMA documenso_sign AUTHORIZATION role_documenso;

    ALTER ROLE role_gauge SET search_path TO gauge_core, public;
    ALTER ROLE role_metrology SET search_path TO metrology_calc, audit_vault, public;
    ALTER ROLE role_keycloak SET search_path TO keycloak_auth, public;
    ALTER ROLE role_documenso SET search_path TO documenso_sign, public;

    GRANT USAGE ON SCHEMA gauge_core TO role_metrology;
    GRANT USAGE ON SCHEMA metrology_calc TO role_gauge;
    GRANT SELECT ON ALL TABLES IN SCHEMA gauge_core TO role_metrology;
    GRANT SELECT ON ALL TABLES IN SCHEMA metrology_calc TO role_gauge;
    ALTER DEFAULT PRIVILEGES FOR ROLE role_gauge IN SCHEMA gauge_core GRANT SELECT ON TABLES TO role_metrology;
    ALTER DEFAULT PRIVILEGES FOR ROLE role_metrology IN SCHEMA metrology_calc GRANT SELECT ON TABLES TO role_gauge;

    CREATE TABLE audit_vault.compliance_audit_log (
        seq_id BIGSERIAL PRIMARY KEY,
        event_timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        actor_id VARCHAR(128) NOT NULL,
        actor_role VARCHAR(64) NOT NULL,
        service_source VARCHAR(64) NOT NULL,
        action_type VARCHAR(64) NOT NULL,
        entity_ref VARCHAR(128) NOT NULL,
        payload_json JSONB NOT NULL,
        prev_hash CHAR(64) NOT NULL,
        record_hash CHAR(64) NOT NULL
    );

    GRANT USAGE ON SCHEMA audit_vault TO role_gauge, role_metrology;
    GRANT INSERT, SELECT ON audit_vault.compliance_audit_log TO role_gauge, role_metrology;
    GRANT USAGE, SELECT ON SEQUENCE audit_vault.compliance_audit_log_seq_id_seq TO role_gauge, role_metrology;

    CREATE OR REPLACE FUNCTION audit_vault.block_audit_modification()
    RETURNS TRIGGER AS \$\$
    BEGIN
        RAISE EXCEPTION '21 CFR Part 11 Compliance Violation: UPDATE or DELETE is strictly prohibited on audit_vault.compliance_audit_log.';
    END;
    \$\$ LANGUAGE plpgsql;

    CREATE TRIGGER trg_immutable_audit
    BEFORE UPDATE OR DELETE ON audit_vault.compliance_audit_log
    FOR EACH ROW EXECUTE FUNCTION audit_vault.block_audit_modification();
EOSQL
