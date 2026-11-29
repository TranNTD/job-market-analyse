-- Stores every generated summary (audit trail)
CREATE TABLE IF NOT EXISTS report_summary (
    id             SERIAL PRIMARY KEY,
    created_at     TIMESTAMP NOT NULL DEFAULT now(),
    data_as_of     DATE,
    model          TEXT NOT NULL,
    prompt_version TEXT NOT NULL,
    summary_text   TEXT NOT NULL,
    needs_review   BOOLEAN NOT NULL DEFAULT false
);

-- The latest summary, ready for display in BIRT
CREATE OR REPLACE VIEW v_latest_summary AS
SELECT
    replace(summary_text, E'\n', '<br>')        AS summary_html,
    model,
    needs_review,
    to_char(created_at, 'DD.MM.YYYY HH24:MI')   AS created_text
FROM report_summary
ORDER BY created_at DESC
LIMIT 1;