SELECT
    e.cnpj_basico || e.cnpj_ordem || e.cnpj_dv AS CNPJ,
    TRIM(emp.razao_social)                     AS "Razão Social",
    TRIM(e.nome_fantasia)                      AS "Nome Fantasia",
    e.cnae_fiscal_principal                    AS CNAE,
    c.descricao                                AS "CNAE Descrição",
    m.descricao                                AS Cidade,
    CAST(REPLACE(TRIM(emp.capital_social), ',', '.') AS REAL) AS "Capital Social",
    emp.porte_empresa                          AS "Porte da Empresa",
    e.data_inicio_atividade                    AS "Início Atividades",

    TRIM(e.ddd_1)      AS DDD,
    TRIM(e.telefone_1) AS Telefone,
    TRIM(e.ddd_2)      AS DDD2,
    TRIM(e.telefone_2) AS Telefone2,

    -- classificação de cada telefone
    CASE
        WHEN LENGTH(TRIM(COALESCE(e.telefone_1,''))) = 0 THEN 'sem_telefone'
        WHEN LENGTH(TRIM(e.telefone_1)) = 9 AND SUBSTR(TRIM(e.telefone_1),1,1) = '9' THEN 'celular'
        WHEN LENGTH(TRIM(e.telefone_1)) = 8 AND SUBSTR(TRIM(e.telefone_1),1,1) IN ('6','7','8','9') THEN 'celular_8d'
        WHEN LENGTH(TRIM(e.telefone_1)) = 8 AND SUBSTR(TRIM(e.telefone_1),1,1) IN ('2','3','4','5') THEN 'fixo'
        ELSE 'outro'
    END AS tipo_tel1,
    CASE
        WHEN LENGTH(TRIM(COALESCE(e.telefone_2,''))) = 0 THEN 'sem_telefone'
        WHEN LENGTH(TRIM(e.telefone_2)) = 9 AND SUBSTR(TRIM(e.telefone_2),1,1) = '9' THEN 'celular'
        WHEN LENGTH(TRIM(e.telefone_2)) = 8 AND SUBSTR(TRIM(e.telefone_2),1,1) IN ('6','7','8','9') THEN 'celular_8d'
        WHEN LENGTH(TRIM(e.telefone_2)) = 8 AND SUBSTR(TRIM(e.telefone_2),1,1) IN ('2','3','4','5') THEN 'fixo'
        ELSE 'outro'
    END AS tipo_tel2,

    LOWER(TRIM(e.correio_eletronico)) AS "E-mail",

    (
        CASE
            WHEN CAST(REPLACE(TRIM(emp.capital_social), ',', '.') AS REAL) >= 500000 THEN 3
            WHEN CAST(REPLACE(TRIM(emp.capital_social), ',', '.') AS REAL) >= 150000 THEN 2
            WHEN CAST(REPLACE(TRIM(emp.capital_social), ',', '.') AS REAL) >= 50000  THEN 1
            ELSE 0
        END
        + CASE WHEN emp.porte_empresa = '05' THEN 2 ELSE 1 END
        + CASE WHEN e.correio_eletronico IS NOT NULL AND TRIM(e.correio_eletronico) <> '' THEN 1 ELSE 0 END
    ) AS Score

FROM estabelecimento e
JOIN municipios m   ON m.codigo = e.municipio
JOIN empresa emp    ON emp.cnpj_basico = e.cnpj_basico
LEFT JOIN simples s ON s.cnpj_basico = e.cnpj_basico
LEFT JOIN cnaes c   ON c.codigo = e.cnae_fiscal_principal

WHERE e.situacao_cadastral = '02'
  AND e.identificador_matriz_filial = '1'
  AND e.uf = 'GO'
  AND UPPER(TRIM(
      REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(
          m.descricao, 'Á','A'), 'É','E'), 'Í','I'), 'Ó','O'), 'Ú','U'), 'Ã','A')
  )) IN (
      'RIO VERDE','JATAI','MINEIROS','SANTA HELENA DE GOIAS',
      'ACREUNA','MONTIVIDIU','QUIRINOPOLIS'--,'GOIANIA'
  )
  AND COALESCE(s.opcao_mei, 'N') <> 'S'
  AND emp.natureza_juridica IN ('2062','2054','2232','2305')
  AND emp.porte_empresa IN ('03','05')
  AND LENGTH(TRIM(e.data_inicio_atividade)) = 8
  AND e.data_inicio_atividade <= strftime('%Y%m%d', 'now', '-2 years')
  AND SUBSTR(e.cnae_fiscal_principal, 1, 4) IN (
      '4711','4712','4713','4744','4741','4742','4731','4781','4782',
      '4930','5211','5611','5510','8610','8630','8650','8511','8512',
      '8520','8550','4120','4211','4399','1011','1012','1091','1093',
      '2392','2330','8011','8012','8121','7820','0161','4683'
  )
  -- precisa ter ao menos um telefone, de qualquer tipo
  AND (
        LENGTH(TRIM(COALESCE(e.telefone_1,''))) > 0
     OR LENGTH(TRIM(COALESCE(e.telefone_2,''))) > 0
  )

ORDER BY score DESC, capital_social DESC, e.data_inicio_atividade ASC;