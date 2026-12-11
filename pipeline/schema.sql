PRAGMA foreign_keys=ON;
PRAGMA user_version=1;

-- Separate source documents from editorial entries; never erase source distinctions.
CREATE TABLE source_document (
  id INTEGER PRIMARY KEY,
  source_key TEXT NOT NULL,
  title TEXT NOT NULL,
  url TEXT NOT NULL,
  version_label TEXT NOT NULL,
  sha256 TEXT NOT NULL CHECK(length(sha256)=64),
  license_label TEXT NOT NULL,
  attribution TEXT NOT NULL,
  redistribution_status TEXT NOT NULL DEFAULT 'pending'
    CHECK(redistribution_status IN ('pending','allowed','excluded')),
  UNIQUE(source_key,sha256)
);
CREATE TABLE entry (
  id INTEGER PRIMARY KEY,
  lemma TEXT NOT NULL CHECK(length(trim(lemma))>0),
  search_key TEXT NOT NULL CHECK(length(search_key)>0),
  pos TEXT NOT NULL,
  homonym_label TEXT,
  paradigm TEXT,
  grammar_full TEXT,
  etymology TEXT,
  review_status TEXT NOT NULL DEFAULT 'imported'
    CHECK(review_status IN ('imported','draft','reviewed','rejected'))
);
CREATE INDEX entry_search_idx ON entry(search_key,pos);
CREATE TABLE entry_source (
  entry_id INTEGER NOT NULL REFERENCES entry(id) ON DELETE CASCADE,
  document_id INTEGER NOT NULL REFERENCES source_document(id),
  locator TEXT NOT NULL,
  PRIMARY KEY(entry_id,document_id,locator)
);
CREATE INDEX entry_source_locator_idx ON entry_source(document_id,locator);
CREATE TABLE sense (
  id INTEGER PRIMARY KEY,
  entry_id INTEGER NOT NULL REFERENCES entry(id) ON DELETE CASCADE,
  parent_id INTEGER,
  sort_order INTEGER NOT NULL CHECK(sort_order>=0),
  label TEXT,
  usage_label TEXT,
  review_status TEXT NOT NULL DEFAULT 'imported'
    CHECK(review_status IN ('imported','draft','reviewed','rejected')),
  UNIQUE(id,entry_id),
  CHECK(parent_id IS NULL OR parent_id<>id),
  FOREIGN KEY(parent_id,entry_id) REFERENCES sense(id,entry_id) ON DELETE CASCADE
);
CREATE UNIQUE INDEX sense_order_idx ON sense(entry_id,coalesce(parent_id,0),sort_order);
CREATE TABLE sense_text (
  id INTEGER PRIMARY KEY,
  sense_id INTEGER NOT NULL REFERENCES sense(id) ON DELETE CASCADE,
  lang TEXT NOT NULL,
  text TEXT NOT NULL CHECK(length(trim(text))>0),
  text_role TEXT NOT NULL CHECK(text_role IN ('source','translation','editorial')),
  review_status TEXT NOT NULL DEFAULT 'imported'
    CHECK(review_status IN ('imported','draft','reviewed','rejected')),
  document_id INTEGER REFERENCES source_document(id),
  locator TEXT,
  CHECK(text_role<>'source' OR (document_id IS NOT NULL AND locator IS NOT NULL)),
  CHECK(document_id IS NULL OR locator IS NOT NULL)
);
CREATE TABLE sense_source (
  sense_id INTEGER NOT NULL REFERENCES sense(id) ON DELETE CASCADE,
  document_id INTEGER NOT NULL REFERENCES source_document(id),
  locator TEXT NOT NULL,
  PRIMARY KEY(sense_id,document_id,locator)
);
CREATE TABLE example (
  id INTEGER PRIMARY KEY,
  sense_id INTEGER NOT NULL REFERENCES sense(id) ON DELETE CASCADE,
  latin_text TEXT NOT NULL CHECK(length(trim(latin_text))>0),
  italian_text TEXT,
  author TEXT,
  work TEXT,
  citation_locator TEXT,
  document_id INTEGER REFERENCES source_document(id),
  source_locator TEXT,
  review_status TEXT NOT NULL DEFAULT 'draft'
    CHECK(review_status IN ('imported','draft','reviewed','rejected')),
  CHECK(document_id IS NULL OR source_locator IS NOT NULL)
);
CREATE TABLE construction (
  id INTEGER PRIMARY KEY,
  entry_id INTEGER NOT NULL REFERENCES entry(id) ON DELETE CASCADE,
  sense_id INTEGER,
  construction_latin TEXT NOT NULL,
  explanation_it TEXT NOT NULL,
  FOREIGN KEY(sense_id,entry_id) REFERENCES sense(id,entry_id) ON DELETE CASCADE
);
CREATE TABLE form (
  id INTEGER PRIMARY KEY,
  entry_id INTEGER NOT NULL REFERENCES entry(id) ON DELETE CASCADE,
  surface TEXT NOT NULL,
  search_key TEXT NOT NULL,
  analysis_code TEXT NOT NULL,
  analysis_it TEXT NOT NULL,
  document_id INTEGER REFERENCES source_document(id),
  source_locator TEXT,
  CHECK(document_id IS NULL OR source_locator IS NOT NULL),
  UNIQUE(entry_id,surface,analysis_code)
);
CREATE INDEX form_search_idx ON form(search_key);
CREATE TABLE abbreviation (
  id INTEGER PRIMARY KEY,
  document_id INTEGER REFERENCES source_document(id),
  short_text TEXT NOT NULL,
  expansion_it TEXT NOT NULL
);
CREATE TABLE alias (
  entry_id INTEGER NOT NULL REFERENCES entry(id) ON DELETE CASCADE,
  surface TEXT NOT NULL,
  search_key TEXT NOT NULL,
  alias_type TEXT NOT NULL,
  PRIMARY KEY(entry_id,surface,alias_type)
);
CREATE INDEX alias_search_idx ON alias(search_key);
-- Release gating: all editorial material needs separate validation and source checks.
-- The staging database must never be directly distributed as the school dictionary.
