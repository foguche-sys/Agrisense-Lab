-- AgriSense Lab platform schema. Portable between SQLite and PostgreSQL.
-- {AUTOID} is replaced by "INTEGER PRIMARY KEY AUTOINCREMENT" (SQLite) or "BIGSERIAL PRIMARY KEY" (PostgreSQL).
-- Times are ISO-8601 UTC strings ("2026-11-08T06:20:00Z"), so they sort and compare the same in both databases.

CREATE TABLE IF NOT EXISTS orgs (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  kind TEXT NOT NULL,                  -- platform | client
  client_type TEXT,                    -- district | private | college | extension | school
  state TEXT,
  created_at TEXT NOT NULL,
  approved INTEGER NOT NULL DEFAULT 1,  -- 0 = signed up on the website, waiting for AgriSense staff to approve
  approved_at TEXT,
  suspended_at TEXT,                   -- set when AgriSense suspends the account (data kept)
  suspended_reason TEXT
);

CREATE TABLE IF NOT EXISTS schools (
  id TEXT PRIMARY KEY,
  org_id TEXT NOT NULL REFERENCES orgs(id),
  name TEXT NOT NULL,
  city TEXT,
  state TEXT,
  timezone TEXT NOT NULL DEFAULT 'America/Chicago',
  settings TEXT NOT NULL DEFAULT '{}',   -- JSON: retention, pump limits, sign-in options, units
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  email TEXT UNIQUE,                     -- staff and adults; students have none
  name TEXT NOT NULL,                    -- students: first name + last initial
  password_hash TEXT,
  picture_hash TEXT,                     -- students: two-picture password
  is_active INTEGER NOT NULL DEFAULT 1,
  must_change_password INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  last_login TEXT,
  failed_logins INTEGER NOT NULL DEFAULT 0,   -- wrong sign-in tries in a row
  locked_until TEXT,                      -- set after too many wrong tries (auth.LOCKOUT)
  totp_secret TEXT,                       -- AgriSense staff: authenticator-app key (two-step sign-in)
  totp_recovery TEXT,                     -- JSON list of hashed one-time recovery codes
  totp_last_step INTEGER                  -- last code time step used (blocks reusing a code)
);

CREATE TABLE IF NOT EXISTS memberships (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id),
  role TEXT NOT NULL,                    -- see agrisense/rbac.py ROLES
  org_id TEXT REFERENCES orgs(id),
  school_id TEXT REFERENCES schools(id),
  class_id TEXT,
  team_id TEXT,
  child_user_id TEXT,                    -- parent/guardian: which student
  expires_at TEXT,                       -- substitutes, observers
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_memberships_user ON memberships(user_id);

CREATE TABLE IF NOT EXISTS kits (
  id TEXT PRIMARY KEY,
  school_id TEXT NOT NULL REFERENCES schools(id),
  name TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS trays (
  id TEXT PRIMARY KEY,
  kit_id TEXT NOT NULL REFERENCES kits(id),
  letter TEXT NOT NULL,                  -- A..E
  soil TEXT NOT NULL,                    -- sandy | loam | clay | fertilized | salty
  label TEXT NOT NULL,
  crop TEXT                              -- see services/agronomy.py CROPS
);

CREATE TABLE IF NOT EXISTS classes (
  id TEXT PRIMARY KEY,
  school_id TEXT NOT NULL REFERENCES schools(id),
  name TEXT NOT NULL,
  code TEXT NOT NULL UNIQUE,             -- class code students type
  kit_id TEXT REFERENCES kits(id),
  sim_enabled INTEGER NOT NULL DEFAULT 0,
  sim_event TEXT,                        -- none | dry_spell | heat_wave
  sim_auto_approve INTEGER NOT NULL DEFAULT 0, -- 1: water requests in simulation go through without the teacher
  sim_started_at TEXT,                   -- when simulation was switched on
  sim_speed INTEGER NOT NULL DEFAULT 60, -- simulated minutes per real minute
  pump_requests_allowed INTEGER NOT NULL DEFAULT 1,
  controls_unlocked_until TEXT,          -- IoT Studio outputs usable until this time
  archived_at TEXT,                      -- set when a school archives the class (hidden, nothing deleted)
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS teams (
  id TEXT PRIMARY KEY,
  class_id TEXT NOT NULL REFERENCES classes(id),
  name TEXT NOT NULL,                    -- "Team 2"
  slug TEXT NOT NULL UNIQUE,             -- "p3-team-2" (MQTT/API user name)
  tray_id TEXT REFERENCES trays(id),
  key_hash TEXT,                         -- IoT Studio team key (hashed)
  key_hint TEXT,
  key_expires_at TEXT
);

CREATE TABLE IF NOT EXISTS devices (
  id TEXT PRIMARY KEY,
  serial TEXT NOT NULL UNIQUE,           -- printed on the QR label, e.g. ND-1B33
  kind TEXT NOT NULL,                    -- gateway | node | deck | pump | trainer
  claim_code TEXT NOT NULL,              -- one-time code on the label
  key_hash TEXT NOT NULL,                -- device API key (flashed in firmware)
  school_id TEXT REFERENCES schools(id), -- NULL = still in AgriSense inventory
  kit_id TEXT REFERENCES kits(id),
  tray_id TEXT REFERENCES trays(id),
  team_id TEXT REFERENCES teams(id),     -- Trainer Boards are assigned to a team
  name TEXT,
  status TEXT NOT NULL DEFAULT 'inventory', -- inventory | online | offline | retired
  firmware TEXT,
  rssi INTEGER,
  supply_v REAL,
  config TEXT NOT NULL DEFAULT '{}',     -- JSON: components on a Trainer
  last_seen TEXT,
  claimed_at TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS feeds (
  id TEXT PRIMARY KEY,
  key TEXT NOT NULL UNIQUE,              -- "kit-1a2b.tray-b.moisture" or "p3-team-2.pump"
  name TEXT NOT NULL,
  unit TEXT,
  kind TEXT NOT NULL,                    -- sensor | output | manual
  school_id TEXT REFERENCES schools(id),
  kit_id TEXT REFERENCES kits(id),
  tray_id TEXT REFERENCES trays(id),
  team_id TEXT REFERENCES teams(id),
  device_id TEXT REFERENCES devices(id),
  last_value TEXT,
  last_at TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS datapoints (
  id {AUTOID},
  feed_id TEXT NOT NULL REFERENCES feeds(id),
  value TEXT NOT NULL,
  num REAL,
  source TEXT,                           -- device | user:<id> | action:<id> | sim
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_datapoints_feed_time ON datapoints(feed_id, created_at);

CREATE TABLE IF NOT EXISTS commands (
  id {AUTOID},
  device_id TEXT NOT NULL REFERENCES devices(id),
  command TEXT NOT NULL,                 -- e.g. "RUN,60,B" | "STOP" | "SET,pump,ON,30"
  created_by TEXT,
  created_at TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  delivered_at TEXT
);

CREATE TABLE IF NOT EXISTS pump_requests (
  id TEXT PRIMARY KEY,
  class_id TEXT NOT NULL REFERENCES classes(id),
  team_id TEXT REFERENCES teams(id),
  tray_id TEXT NOT NULL REFERENCES trays(id),
  requested_by TEXT NOT NULL REFERENCES users(id),
  seconds INTEGER NOT NULL,
  reason TEXT,
  moisture_before REAL,
  prediction REAL,                       -- the team's predicted moisture after watering
  moisture_after REAL,                   -- what the probe read once the water soaked in
  checked_at TEXT,
  status TEXT NOT NULL,                  -- pending | approved | declined | stopped | done
  decided_by TEXT,
  decided_at TEXT,
  simulated INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS observations (
  id TEXT PRIMARY KEY,
  tray_id TEXT NOT NULL REFERENCES trays(id),
  team_id TEXT REFERENCES teams(id),
  user_id TEXT NOT NULL REFERENCES users(id),
  what TEXT NOT NULL,
  amount TEXT,
  note TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dashboards (
  id TEXT PRIMARY KEY,
  team_id TEXT NOT NULL REFERENCES teams(id),
  name TEXT NOT NULL,
  blocks TEXT NOT NULL DEFAULT '[]',     -- JSON list of {id,type,feed,title,options}
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS actions (
  id TEXT PRIMARY KEY,
  team_id TEXT NOT NULL REFERENCES teams(id),
  name TEXT NOT NULL,
  feed_key TEXT NOT NULL,
  op TEXT NOT NULL,                      -- lt | gt | eq
  threshold TEXT NOT NULL,
  effect TEXT NOT NULL,                  -- on | off | alert | beep
  target_feed TEXT,
  seconds INTEGER NOT NULL DEFAULT 20,
  rest_seconds INTEGER NOT NULL DEFAULT 120,
  start_hhmm TEXT NOT NULL DEFAULT '00:00',
  end_hhmm TEXT NOT NULL DEFAULT '23:59',
  enabled INTEGER NOT NULL DEFAULT 1,
  approved_by TEXT,                      -- pump actions need a teacher's OK once
  last_fired_at TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lessons (
  id TEXT PRIMARY KEY,
  code TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL,
  kind TEXT NOT NULL,                    -- lab | activity
  summary TEXT NOT NULL,
  duration TEXT NOT NULL,
  equipment TEXT NOT NULL,               -- bench | trainer | data | ai
  standards TEXT NOT NULL,               -- comma list
  parts TEXT NOT NULL DEFAULT '[]',      -- JSON list of part titles
  seq INTEGER                            -- display order (Starter-kit lessons first)
);

CREATE TABLE IF NOT EXISTS assignments (
  id TEXT PRIMARY KEY,
  class_id TEXT NOT NULL REFERENCES classes(id),
  lesson_id TEXT NOT NULL REFERENCES lessons(id),
  starts_on TEXT,
  due_on TEXT,
  data_source TEXT NOT NULL DEFAULT 'live',
  allow_pump INTEGER NOT NULL DEFAULT 1,
  points INTEGER NOT NULL DEFAULT 20,
  created_by TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS journals (
  id TEXT PRIMARY KEY,
  assignment_id TEXT NOT NULL REFERENCES assignments(id),
  team_id TEXT NOT NULL REFERENCES teams(id),
  claim TEXT, evidence TEXT, reasoning TEXT,
  data_table TEXT NOT NULL DEFAULT '[]', -- JSON rows
  status TEXT NOT NULL DEFAULT 'draft',  -- draft | submitted | returned | graded
  score INTEGER,
  feedback TEXT,
  graded_by TEXT,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS alerts (
  id TEXT PRIMARY KEY,
  school_id TEXT,
  class_id TEXT,
  device_id TEXT,
  kind TEXT NOT NULL,                    -- too_dry | sensor_fault | offline | tank_low | high_ec | no_flow | blocked
  message TEXT NOT NULL,
  created_at TEXT NOT NULL,
  resolved_at TEXT
);

CREATE TABLE IF NOT EXISTS plans (
  id TEXT PRIMARY KEY,
  code TEXT NOT NULL UNIQUE,             -- pilot | school | district
  name TEXT NOT NULL,
  price_cents INTEGER,                   -- NULL = set by quote
  period TEXT NOT NULL DEFAULT 'year',
  description TEXT
);

CREATE TABLE IF NOT EXISTS subscriptions (
  id TEXT PRIMARY KEY,
  org_id TEXT NOT NULL REFERENCES orgs(id),
  plan_id TEXT NOT NULL REFERENCES plans(id),
  licences INTEGER NOT NULL DEFAULT 1,
  status TEXT NOT NULL DEFAULT 'active',
  renews_on TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS invoices (
  id TEXT PRIMARY KEY,
  org_id TEXT NOT NULL REFERENCES orgs(id),
  number TEXT NOT NULL UNIQUE,           -- INV-1042 / Q-0311
  kind TEXT NOT NULL,                    -- quote | invoice
  lines TEXT NOT NULL DEFAULT '[]',      -- JSON [{desc, qty, unit_cents}]
  amount_cents INTEGER NOT NULL,
  status TEXT NOT NULL,                  -- draft | sent | accepted | due | paid | void
  po_number TEXT,
  paid_via TEXT,                         -- po | card | ach
  due_on TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS leads (
  id TEXT PRIMARY KEY,
  name TEXT, email TEXT, school TEXT, state TEXT, plan TEXT, kits INTEGER,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pilot_signups (     -- teachers asking to join the pilot (adults only; contact details, no student data)
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT,
  school TEXT NOT NULL, district TEXT, county TEXT, role TEXT,
  students INTEGER, interest TEXT, start_term TEXT, site TEXT, notes TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS privacy_agreements (
  id TEXT PRIMARY KEY,
  org_id TEXT NOT NULL REFERENCES orgs(id),
  version TEXT NOT NULL,
  status TEXT NOT NULL,                  -- not_started | sent | signed | countersigned
  signed_by TEXT,
  signed_at TEXT,
  countersigned_at TEXT
);

CREATE TABLE IF NOT EXISTS support_access (
  id TEXT PRIMARY KEY,
  school_id TEXT NOT NULL REFERENCES schools(id),
  ticket TEXT NOT NULL,
  granted_by TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
  id {AUTOID},
  org_id TEXT,
  school_id TEXT,
  user_id TEXT,
  action TEXT NOT NULL,
  detail TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_audit_school ON audit_log(school_id, created_at);
CREATE INDEX IF NOT EXISTS ix_audit_org ON audit_log(org_id, created_at);

-- AI Lab: predictions checked against what really happened, and saved model results
CREATE TABLE IF NOT EXISTS ai_predictions (
  id TEXT PRIMARY KEY,
  class_id TEXT NOT NULL REFERENCES classes(id),
  tray_id TEXT NOT NULL REFERENCES trays(id),
  team_id TEXT,
  user_id TEXT NOT NULL,
  created_at TEXT NOT NULL,
  moisture_now REAL, rate REAL, r2 REAL, refill REAL,
  predicted_hours REAL,                  -- the line's answer
  predicted_at TEXT,                     -- when the line says the refill point is reached
  student_hours REAL,                    -- the students' own guess first
  actual_at TEXT, error_hours REAL,      -- filled in by the check
  status TEXT NOT NULL DEFAULT 'open',   -- open | checked | watered | expired
  note TEXT
);

CREATE TABLE IF NOT EXISTS ai_results (
  id TEXT PRIMARY KEY,
  class_id TEXT NOT NULL REFERENCES classes(id),
  team_id TEXT,
  user_id TEXT NOT NULL,
  kind TEXT NOT NULL,                    -- leaf
  data TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL
);

-- Teacher training (professional learning)
CREATE TABLE IF NOT EXISTS pd_progress (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id),
  item TEXT NOT NULL,
  done_at TEXT NOT NULL,
  UNIQUE (user_id, item)
);

CREATE TABLE IF NOT EXISTS pd_awards (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id),
  level INTEGER NOT NULL,
  hours REAL NOT NULL,
  code TEXT NOT NULL UNIQUE,             -- printed on the certificate; anyone can verify it
  awarded_at TEXT NOT NULL,
  awarded_by TEXT,
  note TEXT,
  UNIQUE (user_id, level)
);

CREATE TABLE IF NOT EXISTS pd_projects (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id),
  title TEXT NOT NULL,
  summary TEXT NOT NULL,
  link TEXT,
  status TEXT NOT NULL DEFAULT 'submitted',  -- submitted | approved | returned
  submitted_at TEXT NOT NULL,
  reviewed_by TEXT, reviewed_at TEXT, feedback TEXT
);

-- Owner portal (Dec 2026): email outbox, password resets, client notes, renewals, shipments, usage, tickets, deletions
CREATE TABLE IF NOT EXISTS outbox (
  id {AUTOID},
  to_addr TEXT NOT NULL,
  subject TEXT NOT NULL,
  body TEXT,                             -- links with secrets are removed before saving
  kind TEXT,                             -- reset | renewal | alert | ticket | suspend | deletion
  status TEXT NOT NULL,                  -- sent | failed | not_configured | test
  provider TEXT,
  error TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS password_resets (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id),
  token_hash TEXT NOT NULL UNIQUE,
  expires_at TEXT NOT NULL,
  used_at TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS client_notes (
  id TEXT PRIMARY KEY,
  org_id TEXT NOT NULL REFERENCES orgs(id),
  user_id TEXT,
  kind TEXT NOT NULL,                    -- call | email | meeting | note
  body TEXT NOT NULL,
  contact_on TEXT NOT NULL,              -- the day it happened
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS renewal_reminders (
  id TEXT PRIMARY KEY,
  subscription_id TEXT NOT NULL,
  days INTEGER NOT NULL,                 -- 60 | 30 | 14 | 7 | 1 | 0 (manual)
  sent_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS shipments (
  id TEXT PRIMARY KEY,
  number TEXT NOT NULL UNIQUE,           -- SH-1001
  org_id TEXT NOT NULL REFERENCES orgs(id),
  school_id TEXT REFERENCES schools(id),
  carrier TEXT, tracking TEXT, shipped_on TEXT, note TEXT,
  created_by TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS shipment_items (
  id TEXT PRIMARY KEY,
  shipment_id TEXT NOT NULL REFERENCES shipments(id),
  device_id TEXT NOT NULL REFERENCES devices(id)
);
CREATE TABLE IF NOT EXISTS usage_daily (
  school_id TEXT NOT NULL,
  day TEXT NOT NULL,                     -- YYYY-MM-DD (UTC)
  signins INTEGER NOT NULL DEFAULT 0,
  lesson_views INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (school_id, day)
);
CREATE TABLE IF NOT EXISTS tickets (
  id TEXT PRIMARY KEY,
  number TEXT NOT NULL UNIQUE,           -- T-1001 (schools type this when they grant support access)
  org_id TEXT REFERENCES orgs(id),
  school_id TEXT REFERENCES schools(id),
  subject TEXT NOT NULL,
  contact_email TEXT,
  priority TEXT NOT NULL DEFAULT 'normal', -- low | normal | urgent
  status TEXT NOT NULL DEFAULT 'open',     -- open | waiting | closed
  assigned_to TEXT,
  created_by TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ticket_notes (
  id TEXT PRIMARY KEY,
  ticket_id TEXT NOT NULL REFERENCES tickets(id),
  user_id TEXT,
  body TEXT NOT NULL,
  emailed INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS deletions (     -- proof of each school data deletion (kept after the data is gone)
  id TEXT PRIMARY KEY,
  org_id TEXT,
  school_name TEXT NOT NULL,
  counts TEXT NOT NULL,                  -- JSON: what was removed
  requested_by TEXT,
  done_by TEXT,
  created_at TEXT NOT NULL
);
