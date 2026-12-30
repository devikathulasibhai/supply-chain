-- DR-07 (spec tasks/work/OV-04/DR-07/spec.md §5): one row per decision on a suggestion.
-- No name, IP address or other identity is stored (intent OQ-03).
CREATE TABLE decisions (
    id               INTEGER PRIMARY KEY,
    suggestion_id    TEXT NOT NULL UNIQUE,
    investigation_id TEXT NOT NULL,
    order_id         TEXT NOT NULL,
    data_date        TEXT NOT NULL,
    action           TEXT NOT NULL CHECK (action IN ('check_payment', 'contact_seller',
                                                     'trace_parcel', 'warn_customer', 'no_action')),
    suggested_text   TEXT NOT NULL,
    final_text       TEXT NOT NULL,
    decision         TEXT NOT NULL CHECK (decision IN ('approved', 'edited', 'rejected')),
    decided_at       TEXT NOT NULL,
    figures          TEXT NOT NULL
);
