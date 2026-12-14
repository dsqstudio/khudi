-- Khudi Codex: local-first SQLite relationship, organisation, market, opportunity, and room-brief graph.
-- Pure Layer 1 schema (zero personal data).
-- Initialise in your profile brain: sqlite3 ~/.khudi/profiles/<name>/brain/codex.sqlite < packs/codex/schema.sql

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- 0. Per-DB metadata (stores per-DB cryptographic dnc_salt and schema metadata)
CREATE TABLE IF NOT EXISTS codex_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- 1. Entity kinds (6 core graph node types)
CREATE TABLE IF NOT EXISTS entity_kind (
    kind        TEXT PRIMARY KEY,
    id_prefix   TEXT NOT NULL,
    description TEXT NOT NULL
);

INSERT OR IGNORE INTO entity_kind (kind, id_prefix, description) VALUES
    ('person',      'p_',  'An individual you know, met, collaborate with, or hope to meet'),
    ('org',         'o_',  'A company, studio, community, university, or public institution'),
    ('market',      'm_',  'A domain, industry vertical, or thematic cluster'),
    ('opportunity', 'op_', 'A project, partnership, speaking slot, grant, or open door'),
    ('event_room',  'r_',  'A dinner, meetup, panel, conference, or recurring room'),
    ('target_list', 'tl_', 'A named curation or study list');

-- 2. Weighted relationship edge types (supports shortest-path warm intro queries)
CREATE TABLE IF NOT EXISTS edge_type (
    type        TEXT PRIMARY KEY,
    weight      REAL NOT NULL DEFAULT 1.0,
    description TEXT NOT NULL
);

INSERT OR IGNORE INTO edge_type (type, weight, description) VALUES
    ('knows',      1.0, 'Direct or second-degree acquaintance'),
    ('intro_path', 1.0, 'Observed warm introduction route between people'),
    ('colleague',  1.5, 'Worked or collaborated together directly'),
    ('mutual',     1.5, 'Shared mutual connection'),
    ('role_at',    2.0, 'Current or dated role at an organisation'),
    ('hosted_by',  2.0, 'Event or room hosted by a person or organisation'),
    ('attended',   2.0, 'Person attended or is confirmed for a room'),
    ('spoke_at',   2.5, 'Speaker or panellist at an event or room'),
    ('engaged',    2.5, 'Public engagement on shared work or discussion'),
    ('touches',    2.0, 'Opportunity touches an organisation, person, or market'),
    ('targets',    2.5, 'Opportunity aims at an organisation, person, or market'),
    ('in_market',  3.0, 'Organisation or person active in a market'),
    ('part_of',    2.5, 'Organisation unit or team belongs to a parent organisation'),
    ('member_of',  3.0, 'Entity belongs to a curated target list (bookkeeping only)');

-- 3. Unified graph nodes (person, org, and event_room mirror here via triggers)
CREATE TABLE IF NOT EXISTS entity (
    id          TEXT PRIMARY KEY,
    kind        TEXT NOT NULL REFERENCES entity_kind(kind),
    name        TEXT NOT NULL,
    slug        TEXT,
    attrs_json  TEXT NOT NULL DEFAULT '{}',
    room_kind   TEXT CHECK (room_kind IS NULL OR room_kind IN ('professional', 'culture', 'social', 'academic')),
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now')),
    deleted_at  TEXT
);
CREATE INDEX IF NOT EXISTS ix_entity_kind ON entity(kind);

INSERT OR IGNORE INTO entity (id, kind, name, slug, attrs_json)
VALUES ('e_self', 'person', 'Self', 'self', '{"self":true}');

-- 4. Organisations (with parent-org hierarchy and soft merge redirect)
CREATE TABLE IF NOT EXISTS org (
    id             TEXT PRIMARY KEY,
    name           TEXT NOT NULL,
    sector         TEXT,
    website        TEXT,
    parent_org_id  TEXT REFERENCES org(id),
    aliases_json   TEXT NOT NULL DEFAULT '[]',
    merged_into    TEXT,
    notes          TEXT,
    source_url     TEXT,
    deleted_at     TEXT
);

CREATE TRIGGER IF NOT EXISTS trg_org_ins AFTER INSERT ON org BEGIN
    INSERT OR IGNORE INTO entity (id, kind, name) VALUES (NEW.id, 'org', NEW.name);
END;
CREATE TRIGGER IF NOT EXISTS trg_org_upd AFTER UPDATE OF name, deleted_at ON org BEGIN
    UPDATE entity SET name = NEW.name, deleted_at = NEW.deleted_at, updated_at = datetime('now') WHERE id = NEW.id;
END;
CREATE TRIGGER IF NOT EXISTS trg_org_del AFTER DELETE ON org BEGIN
    DELETE FROM entity WHERE id = OLD.id;
END;

-- 5. People (strictly public/firsthand professional or warm personal context)
CREATE TABLE IF NOT EXISTS person (
    id                      TEXT PRIMARY KEY,
    name                    TEXT NOT NULL,
    slug                    TEXT,
    profile_url             TEXT,
    headline                TEXT,
    location                TEXT,
    tier                    TEXT,
    approachability         TEXT CHECK (approachability IS NULL OR approachability IN ('high', 'med', 'low')),
    approach_rationale      TEXT,
    verify_status           TEXT NOT NULL DEFAULT 'UNVERIFIED' CHECK (verify_status IN ('VERIFIED', 'UNVERIFIED', 'STALE')),
    warmth                  INTEGER NOT NULL DEFAULT 0, -- 0 cold · 1 met once · 2 warm · 3 close
    warmth_source           TEXT,
    email                   TEXT,
    notes                   TEXT,
    source_url              TEXT,
    merged_into             TEXT,
    created_at              TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at              TEXT NOT NULL DEFAULT (datetime('now')),
    deleted_at              TEXT
);
CREATE INDEX IF NOT EXISTS ix_person_slug ON person(slug);
CREATE INDEX IF NOT EXISTS ix_person_url ON person(profile_url);

CREATE TRIGGER IF NOT EXISTS trg_person_ins AFTER INSERT ON person BEGIN
    INSERT OR IGNORE INTO entity (id, kind, name, slug, created_at, updated_at)
    VALUES (NEW.id, 'person', NEW.name, NEW.slug, NEW.created_at, NEW.updated_at);
END;
CREATE TRIGGER IF NOT EXISTS trg_person_upd AFTER UPDATE OF name, slug, deleted_at ON person BEGIN
    UPDATE entity SET name = NEW.name, slug = NEW.slug, deleted_at = NEW.deleted_at, updated_at = datetime('now') WHERE id = NEW.id;
END;
CREATE TRIGGER IF NOT EXISTS trg_person_del AFTER DELETE ON person BEGIN
    DELETE FROM entity WHERE id = OLD.id;
END;

-- 6. Dated roles, aliases, and event rooms
CREATE TABLE IF NOT EXISTS role (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id   TEXT NOT NULL REFERENCES person(id) ON DELETE CASCADE,
    org_id      TEXT REFERENCES org(id) ON DELETE SET NULL,
    org_name    TEXT NOT NULL,
    title       TEXT NOT NULL,
    from_date   TEXT,
    to_date     TEXT,
    is_current  INTEGER NOT NULL DEFAULT 1,
    source_url  TEXT NOT NULL,
    confidence  TEXT NOT NULL DEFAULT 'confirmed' CHECK (confidence IN ('confirmed', 'inferred', 'candidate'))
);
CREATE INDEX IF NOT EXISTS ix_role_person ON role(person_id, is_current DESC);

CREATE TABLE IF NOT EXISTS alias (
    alias_key   TEXT PRIMARY KEY,
    entity_id   TEXT NOT NULL REFERENCES entity(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS event_room (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    starts_at   TEXT,
    location    TEXT,
    room_kind   TEXT CHECK (room_kind IS NULL OR room_kind IN ('professional', 'culture', 'social', 'academic')),
    door_status TEXT NOT NULL DEFAULT 'spotted' CHECK (door_status IN ('spotted', 'invited', 'tentative', 'booked', 'passed', 'declined', 'done')),
    url         TEXT,
    notes       TEXT,
    source_url  TEXT
);

CREATE TRIGGER IF NOT EXISTS trg_room_ins AFTER INSERT ON event_room BEGIN
    INSERT OR IGNORE INTO entity (id, kind, name, room_kind) VALUES (NEW.id, 'event_room', NEW.name, NEW.room_kind);
END;
CREATE TRIGGER IF NOT EXISTS trg_room_upd AFTER UPDATE OF name, room_kind ON event_room BEGIN
    UPDATE entity SET name = NEW.name, room_kind = NEW.room_kind, updated_at = datetime('now') WHERE id = NEW.id;
END;
CREATE TRIGGER IF NOT EXISTS trg_room_del AFTER DELETE ON event_room BEGIN
    DELETE FROM entity WHERE id = OLD.id;
END;

-- 7. Weighted edges & provenance-backed facts
CREATE TABLE IF NOT EXISTS edge (
    src_id       TEXT NOT NULL REFERENCES entity(id) ON DELETE CASCADE,
    dst_id       TEXT NOT NULL REFERENCES entity(id) ON DELETE CASCADE,
    edge_type    TEXT NOT NULL REFERENCES edge_type(type),
    degree       INTEGER NOT NULL DEFAULT 1,
    confidence   TEXT NOT NULL DEFAULT 'confirmed' CHECK (confidence IN ('confirmed', 'inferred', 'candidate')),
    attrs_json   TEXT NOT NULL DEFAULT '{}',
    source_url   TEXT NOT NULL,
    retrieved_at TEXT NOT NULL DEFAULT (datetime('now')),
    deleted_at   TEXT,
    PRIMARY KEY (src_id, dst_id, edge_type)
);

CREATE TABLE IF NOT EXISTS fact (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id    TEXT NOT NULL REFERENCES entity(id) ON DELETE CASCADE,
    field        TEXT NOT NULL,
    value        TEXT NOT NULL,
    source_url   TEXT NOT NULL,
    retrieved_at TEXT NOT NULL DEFAULT (datetime('now')),
    confidence   TEXT NOT NULL DEFAULT 'confirmed' CHECK (confidence IN ('confirmed', 'inferred', 'candidate')),
    origin       TEXT NOT NULL DEFAULT 'manual' -- manual | import | adapter
);
CREATE INDEX IF NOT EXISTS ix_fact_entity ON fact(entity_id, retrieved_at DESC);

-- 8. Signals, interactions (touches), pipeline, and explicit merge queue
CREATE TABLE IF NOT EXISTS signal (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id    TEXT NOT NULL REFERENCES entity(id) ON DELETE CASCADE,
    kind         TEXT NOT NULL, -- need | launch | talk | hiring | mutual_thread
    summary      TEXT NOT NULL,
    source_url   TEXT NOT NULL,
    observed_at  TEXT NOT NULL DEFAULT (date('now'))
);

CREATE TABLE IF NOT EXISTS touch (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id   TEXT NOT NULL REFERENCES person(id) ON DELETE CASCADE,
    touched_at  TEXT NOT NULL DEFAULT (date('now')),
    channel     TEXT NOT NULL, -- coffee | dinner | email | call | room | intro
    direction   TEXT NOT NULL DEFAULT 'two_way' CHECK (direction IN ('one_way', 'two_way')),
    summary     TEXT NOT NULL,
    next_step   TEXT,
    source_ref  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_touch_person ON touch(person_id, touched_at DESC);

CREATE TABLE IF NOT EXISTS proof (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id    TEXT REFERENCES entity(id) ON DELETE CASCADE,
    title        TEXT NOT NULL,
    proof_kind   TEXT NOT NULL DEFAULT 'link' CHECK (proof_kind IN ('link', 'screenshot', 'citation', 'artifact')),
    evidence_ref TEXT NOT NULL,
    verified     INTEGER NOT NULL DEFAULT 0 CHECK (verified IN (0, 1)),
    verified_by  TEXT,
    source_url   TEXT NOT NULL,
    notes        TEXT,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS ix_proof_entity ON proof(entity_id, verified DESC);

CREATE TABLE IF NOT EXISTS pipeline (
    entity_id    TEXT PRIMARY KEY REFERENCES entity(id) ON DELETE CASCADE,
    stage        TEXT NOT NULL DEFAULT 'catalogued', -- catalogued | warm | met | active | paused
    next_step    TEXT,
    due_date     TEXT,
    updated_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS pipeline_history (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id    TEXT NOT NULL REFERENCES entity(id) ON DELETE CASCADE,
    stage        TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'candidate' CHECK (status IN ('candidate', 'confirmed', 'rejected')),
    source_ref   TEXT NOT NULL,
    recorded_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS merge_queue (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    left_id      TEXT NOT NULL REFERENCES entity(id) ON DELETE CASCADE,
    right_id     TEXT NOT NULL REFERENCES entity(id) ON DELETE CASCADE,
    score        REAL NOT NULL,
    reason       TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'merged', 'dismissed')),
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

-- 9. Audit history + fail-closed DNC / forget suppression registry
CREATE TABLE IF NOT EXISTS history (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_kind  TEXT NOT NULL,
    entity_id    TEXT NOT NULL,
    op           TEXT NOT NULL,
    before_json  TEXT,
    after_json   TEXT,
    actor        TEXT NOT NULL,
    ts           TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS dnc_hash (
    key_sha256   TEXT PRIMARY KEY,
    reason_code  TEXT NOT NULL DEFAULT 'request',
    added_at     TEXT NOT NULL DEFAULT (datetime('now'))
);
