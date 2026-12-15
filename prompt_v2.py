"""Few-shot SQL prompt. Examples use fictional tables unrelated to the benchmark."""
def prompt_v2(row, structure):
    return f"""You are a SQLite expert. Translate the request into one executable SQLite query.
Return only SQL starting with SELECT or WITH. No Markdown, explanation or comments.

Silently check before answering:
- Match every requested output and filter to an actual column of its table. Use exactly the listed spelling, including spaces. Use backticks for identifiers with spaces or punctuation and single quotes for text values.
- PK marks a primary key. An arrow shows a foreign key relationship. Use the fewest tables needed. Verify each alias and JOIN key against the schema.
- Preserve all conditions, dates, ties and ordering. Return only requested columns in the requested order. A named category is a value, not NULL.
- Use SQLite syntax: strftime('%Y', date_column) for ISO years, 1.0 * numerator / NULLIF(denominator, 0) for ratios. Avoid integer division.

Practice examples (fictional schema only):
bins(bin_id PK, zone, stock count)
Q: How many bins in zone East have no stock?
SQL: SELECT COUNT(*) FROM bins WHERE zone = 'East' AND `stock count` = 0;

orchards(id PK, name), harvest(orchard_id, kg, picked_on)
Q: Which orchard name had the largest total harvest by weight in 2021? Give one.
SQL: SELECT o.name FROM orchards AS o JOIN harvest AS h ON h.orchard_id = o.id WHERE strftime('%Y', h.picked_on) = '2021' GROUP BY o.id, o.name ORDER BY SUM(h.kg) DESC LIMIT 1;

Use ONLY the following schema for the real request:
{structure}

Evidence: {row.get('evidence') or 'None supplied'}
Question: {row['question']}
SQL:
"""
