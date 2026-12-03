-- Art & design events app: core schema (PostgreSQL + PostGIS)
-- All times are stored in UTC. Display in Asia/Tehran and Jalali on the client.

create extension if not exists postgis;
create extension if not exists pg_trgm;

create type event_type as enum (
  'exhibition', 'opening', 'talk', 'workshop', 'festival',
  'fair', 'open_call', 'competition', 'studio_visit', 'other'
);
create type event_status as enum ('scheduled', 'live', 'changed', 'cancelled', 'ended');
create type price_kind as enum ('free', 'paid', 'unknown');
create type review_state as enum ('auto_verified', 'needs_review', 'approved', 'rejected');

-- Top-level domains. `sort_order` drives the tab order in the app: design leads.
-- Every other domain is data-complete from day one but sits behind it.
create table domain (
  slug       text primary key,
  name_fa    text not null,
  name_en    text not null,
  sort_order smallint not null,
  featured   boolean not null default false
);
insert into domain (slug, name_fa, name_en, sort_order, featured) values
  ('design',      'دیزاین',       'Design',        1, true),
  ('visual_art',  'هنرهای تجسمی', 'Visual art',    2, false),
  ('photography', 'عکاسی',        'Photography',   3, false),
  ('music',       'موسیقی',       'Music',         4, false),
  ('theater',     'تئاتر',        'Theatre',       5, false);

-- Discipline tree. `domain` lets us start with design and add more later
-- by inserting rows, without a schema change.
create table discipline (
  id        serial primary key,
  slug      text unique not null,
  parent_id int references discipline(id),
  domain    text not null references domain(slug),
  name_fa   text not null,
  name_en   text not null,
  active    boolean not null default false
);

create table venue (
  id            uuid primary key default gen_random_uuid(),
  name_fa       text,                 -- may be missing while only a transliteration is known
  name_en       text,
  address_fa    text,
  address_en    text,
  geo           geography(point, 4326),
  phone         text,
  website       text,
  opening_hours jsonb,                -- {"sat": ["14:00","20:00"], ...}
  status        text not null default 'active',  -- active | temporarily_closed | closed
  status_note   text,
  created_at    timestamptz not null default now(),
  check (name_fa is not null or name_en is not null)
);
create index venue_name_trgm on venue using gin (name_fa gin_trgm_ops);

create table organizer (
  id      uuid primary key default gen_random_uuid(),
  name_fa text not null,
  name_en text,
  website text,
  venue_id uuid references venue(id)
);

create table person (
  id      uuid primary key default gen_random_uuid(),
  name_fa text not null,
  name_en text,
  role    text                        -- designer | artist | architect | curator | speaker
);

create table event (
  id               uuid primary key default gen_random_uuid(),
  type             event_type not null,
  status           event_status not null default 'scheduled',
  title_fa         text,              -- null while only an English title is known
  title_en         text,
  description_fa   text,
  description_en   text,
  starts_at        timestamptz,       -- null when a source only says "until ..."
  ends_at          timestamptz,
  opening_at       timestamptz,       -- opening reception, if any
  daily_hours      jsonb,             -- {"from":"14:00","to":"20:00"}
  closed_weekdays  smallint[],        -- 0 = Saturday ... 6 = Friday
  venue_id         uuid references venue(id),
  organizer_id     uuid references organizer(id),
  price            price_kind not null default 'unknown',
  price_note       text,
  source_url       text not null,     -- where a person can verify the event
  cover_image_url  text,
  confidence       real not null default 0 check (confidence between 0 and 1),
  review           review_state not null default 'needs_review',
  last_checked_at  timestamptz,
  created_at       timestamptz not null default now(),
  updated_at       timestamptz not null default now(),
  domain           text not null default 'design' references domain(slug),
  check (starts_at is not null or ends_at is not null),
  check (title_fa is not null or title_en is not null)
);
create index event_time   on event (starts_at, ends_at);
create index event_status on event (status) where status <> 'ended';
create index event_title_trgm on event using gin (title_fa gin_trgm_ops);

create table event_discipline (
  event_id      uuid references event(id) on delete cascade,
  discipline_id int  references discipline(id),
  primary key (event_id, discipline_id)
);

create table event_person (
  event_id  uuid references event(id) on delete cascade,
  person_id uuid references person(id),
  role      text,                     -- artist | curator | speaker | participant
  primary key (event_id, person_id, role)
);

-- Provenance: every fact keeps the evidence it came from.
create table source_record (
  id          uuid primary key default gen_random_uuid(),
  event_id    uuid references event(id) on delete cascade,
  tier        smallint not null check (tier between 1 and 5),
  url         text,
  fetched_at  timestamptz not null default now(),
  raw_text    text,
  extracted   jsonb,                  -- structured output of the extraction step
  field_confidence jsonb,             -- {"starts_at": 0.9, "venue": 0.7, ...}
  model       text
);

-- Gallery and user submissions wait here for review.
create table submission (
  id           uuid primary key default gen_random_uuid(),
  kind         text not null,         -- 'gallery' | 'user_suggestion' | 'poster_upload'
  payload      jsonb not null,
  contact      text,
  state        review_state not null default 'needs_review',
  created_at   timestamptz not null default now()
);

create table app_user (
  id         uuid primary key default gen_random_uuid(),
  locale     text not null default 'fa' check (locale in ('fa', 'en')),
  email      text unique,
  created_at timestamptz not null default now()
);

create table saved_event (
  user_id  uuid references app_user(id) on delete cascade,
  event_id uuid references event(id) on delete cascade,
  seen     boolean not null default false,   -- "I went" (phase 2)
  primary key (user_id, event_id)
);

create table reminder (
  id        uuid primary key default gen_random_uuid(),
  user_id   uuid references app_user(id) on delete cascade,
  event_id  uuid references event(id) on delete cascade,
  fire_at   timestamptz not null,
  channel   text not null default 'web_push',  -- web_push | telegram | email
  sent_at   timestamptz
);

-- Phase 2: open calls, residencies, competitions.
create table opportunity (
  id          uuid primary key default gen_random_uuid(),
  title_fa    text not null,
  title_en    text,
  deadline_at timestamptz,
  source_url  text not null,
  organizer_id uuid references organizer(id),
  review      review_state not null default 'needs_review'
);
