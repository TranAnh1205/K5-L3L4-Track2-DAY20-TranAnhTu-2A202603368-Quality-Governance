CREATE OR REPLACE VIEW serving.orders_agent AS
SELECT o.order_id, c.region, o.status AS order_status, o.amount_vnd,
       CASE WHEN regexp_matches(c.email, '^[^@]+@.+$')
            THEN left(c.email, 1) || '***@' || substr(c.email, instr(c.email, '@') + 1)
            ELSE CAST(NULL AS VARCHAR) END AS masked_email,
       o.delivery_note AS delivery_note
FROM silver.orders o
JOIN customers c USING (customer_id)
