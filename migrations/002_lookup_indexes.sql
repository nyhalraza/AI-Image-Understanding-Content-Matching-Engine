CREATE INDEX IF NOT EXISTS image_subject ON images(json_extract(metadata, '$.subject'));
CREATE INDEX IF NOT EXISTS ranked_suggestions ON suggestions(post, accepted DESC, score DESC, image);
CREATE INDEX IF NOT EXISTS calls_by_job ON calls(job, target);
