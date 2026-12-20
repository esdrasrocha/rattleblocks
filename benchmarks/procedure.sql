-- Synthetic benchmark only. Input is compact uppercase ASCII with exact width.
-- pg_temp objects disappear with this session. No permanent table is touched.
CREATE FUNCTION pg_temp.document_ok(kind text, doc text)
RETURNS boolean LANGUAGE plpgsql IMMUTABLE STRICT AS $$
DECLARE
    pos int;
    weight int;
    total int;
    stage int;
    check_digit int;
    width int := CASE WHEN kind = 'cpf' THEN 11 ELSE 14 END;
BEGIN
    IF kind NOT IN ('cpf', 'cnpj') OR length(doc) <> width
       OR (kind = 'cpf' AND doc !~ '^[0-9]{11}$')
       OR (kind = 'cnpj' AND doc !~ '^[A-Z0-9]{12}[0-9]{2}$')
       OR doc = repeat(left(doc, 1), width) THEN
        RETURN false;
    END IF;
    FOR stage IN 1..2 LOOP
        weight := 2;
        total := 0;
        FOR pos IN REVERSE (width - 3 + stage)..1 LOOP
            total := total + weight * (ascii(substr(doc, pos, 1)) - 48);
            weight := CASE WHEN kind = 'cnpj' AND weight = 9 THEN 2 ELSE weight + 1 END;
        END LOOP;
        check_digit := ((10 * total) % 11) % 10;
        IF check_digit <> substr(doc, width - 2 + stage, 1)::int THEN
            RETURN false;
        END IF;
    END LOOP;
    RETURN true;
END;
$$;

CREATE PROCEDURE pg_temp.validate_batch(IN kind text, IN docs text[], INOUT flags boolean[])
LANGUAGE plpgsql AS $$
BEGIN
    SELECT array_agg(pg_temp.document_ok(kind, item) ORDER BY ordinal)
    INTO flags FROM unnest(docs) WITH ORDINALITY AS input(item, ordinal);
END;
$$;
