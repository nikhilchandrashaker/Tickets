-- name: kpi_summary
SELECT SUM(quantity) AS tickets_sold,
       ROUND(SUM(quantity*unit_price),0) AS revenue,
       ROUND(SUM(quantity*unit_price)/SUM(quantity),2) AS avg_ticket_price
FROM sales;

-- name: sell_through_by_game
WITH cap AS (SELECT SUM(capacity) AS total FROM sections),
g AS (SELECT game_id, SUM(quantity) AS sold, SUM(quantity*unit_price) AS revenue
      FROM sales GROUP BY game_id)
SELECT games.opponent, games.day, g.sold,
       ROUND(100.0*g.sold/cap.total,1) AS sell_through_pct,
       ROUND(g.revenue,0) AS revenue
FROM g JOIN games USING (game_id) CROSS JOIN cap
ORDER BY sell_through_pct DESC;

-- name: pricing_opportunities
-- High sell-through suggests testing a higher price; low suggests an offer.
WITH s AS (
  SELECT game_id, section_id, SUM(quantity) AS sold, AVG(unit_price) AS price
  FROM sales GROUP BY game_id, section_id)
SELECT games.opponent, sections.section_name, ROUND(s.price,2) AS price,
       ROUND(100.0*s.sold/sections.capacity,1) AS sell_through_pct,
       CASE WHEN 1.0*s.sold/sections.capacity >= 0.95 THEN 'Test higher price'
            WHEN 1.0*s.sold/sections.capacity < 0.70 THEN 'Target an offer'
            ELSE 'Hold' END AS recommendation
FROM s JOIN games USING (game_id) JOIN sections USING (section_id)
ORDER BY sell_through_pct DESC;

-- name: customer_segments
WITH c AS (
  SELECT customer_id, COUNT(DISTINCT game_id) AS games,
         SUM(quantity*unit_price) AS spend
  FROM sales GROUP BY customer_id),
t AS (
  SELECT *, CASE WHEN games >= 5 THEN 'Frequent (5+ games)'
                 WHEN games >= 2 THEN 'Repeat (2-4 games)'
                 ELSE 'Single game' END AS segment FROM c)
SELECT segment, COUNT(*) AS customers, ROUND(SUM(spend),0) AS revenue,
       ROUND(100.0*SUM(spend)/SUM(SUM(spend)) OVER (),1) AS revenue_share_pct
FROM t GROUP BY segment ORDER BY revenue DESC;

-- name: data_completeness
SELECT COUNT(*) AS customers,
       ROUND(100.0*COUNT(email)/COUNT(*),1) AS email_pct,
       ROUND(100.0*COUNT(zip_code)/COUNT(*),1) AS zip_pct
FROM customers;
