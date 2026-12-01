select distinct "CODGEO" from aaa_opendata_rechargeable_2026_09_30 order by "CODGEO" desc;
--résultat : 35210 lignes

select count(*) from aaa_opendata_rechargeable_2026_09_30;
--résultat : 773782

SELECT column_name
FROM information_schema.columns
WHERE table_schema = 'public'
  AND table_name = 'aaa_opendata_rechargeable_2026_09_30';

--doublons de "CODGEO", "DATE_ARRETE"

SELECT "CODGEO", "DATE_ARRETE", COUNT(*) AS nb_occurrences
FROM aaa_opendata_rechargeable_2026_09_30
GROUP BY "CODGEO", "DATE_ARRETE"
HAVING COUNT(*) > 1
ORDER BY nb_occurrences DESC, "CODGEO";

--résultat : 0 doublons

--
SELECT DISTINCT "DATE_ARRETE", COUNT(*) AS nb_lignes
FROM aaa_opendata_rechargeable_2026_09_30
GROUP BY "DATE_ARRETE"
ORDER BY "DATE_ARRETE";