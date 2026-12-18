-- =====================================================================
-- CONSULTA COMPLETA DE LEADS (base CNPJ da Receita Federal, SQLite)
-- Uma linha por estabelecimento, com todas as informações e os códigos
-- já trocados pelas descrições. Depois é só apagar as colunas que não
-- precisar.
--
-- Tabelas usadas: estabelecimento, empresa, simples,
--                 cnaes, municipios, naturezas, motivos, paises,
--                 qualificacoes
-- Todos os JOINs são LEFT JOIN: se faltar uma descrição ou o registro
-- do Simples, a linha do estabelecimento continua aparecendo.
-- =====================================================================

SELECT
    -- ---------- IDENTIFICAÇÃO ----------
    e.cnpj_basico || e.cnpj_ordem || e.cnpj_dv           AS CNPJ,
    CASE e.identificador_matriz_filial
        WHEN '1' THEN 'Matriz'
        WHEN '2' THEN 'Filial'
        ELSE e.identificador_matriz_filial
    END                                                  AS "Matriz/Filial",
    emp.razao_social                                     AS "Razão Social",
    e.nome_fantasia                                      AS "Nome Fantasia",

    -- ---------- SITUAÇÃO CADASTRAL ----------
    CASE e.situacao_cadastral
        WHEN '01' THEN 'Nula'
        WHEN '02' THEN 'Ativa'
        WHEN '03' THEN 'Suspensa'
        WHEN '04' THEN 'Inapta'
        WHEN '08' THEN 'Baixada'
        ELSE e.situacao_cadastral
    END                                                  AS "Situação Cadastral",
    e.data_inicio_atividade                              AS "Data Início Atividades", -- formato AAAAMMDD

    -- ---------- ATIVIDADE ECONÔMICA ----------
    e.cnae_fiscal_principal                              AS 'Cod. CNAE',
    cn.descricao                                         AS 'CNAE Principal',
    e.cnae_fiscal_secundaria                             AS 'CNAEs Secundários', -- lista separada por vírgula

    -- ---------- ENDEREÇO ----------
    e.tipo_logradouro || e.logradouro                    AS 'Logradouro',
    e.numero                                             AS 'Nº',
    e.complemento                                        AS 'Complemento',
    e.bairro                                             AS 'Bairro',
    e.cep                                                AS 'CEP',
    e.uf                                                 AS 'UF',
    e.municipio                                          AS 'Cod',
    mu.descricao                                         AS 'Município',
    pa.descricao                                         AS 'País',

    -- ---------- CONTATO ----------
    e.ddd_1 || e.telefone_1                              AS 'Telefone',
    e.ddd_2 || e.telefone_2                              AS 'Telefone2',
    e.ddd_fax || e.fax                                   AS 'Fax',
    e.correio_eletronico                                 AS 'E-mail',

    -- ---------- DADOS DA EMPRESA ----------
    nat.descricao                                        AS 'Natureza Jurídica',
    qua.descricao                                        AS 'Qualificação responsável',
    emp.capital_social                                   AS 'Capital Social', -- texto, decimal com vírgula
    CASE emp.porte_empresa
        WHEN '00' THEN 'Não informado'
        WHEN '01' THEN 'Microempresa'
        WHEN '03' THEN 'Empresa de pequeno porte'
        WHEN '05' THEN 'Demais'
        ELSE emp.porte_empresa
    END                                                  AS Porte,

    -- ---------- SIMPLES NACIONAL / MEI ----------
    s.opcao_simples                                      AS Simples,
    s.data_opcao_simples                                 AS 'Data opção Simples',
    s.data_exclusao_simples                              AS 'Data exclusão Simples',
    s.opcao_mei                                          AS 'MEI',
    s.data_opcao_mei                                     AS 'Data opção MEI',
    s.data_exclusao_mei                                  AS 'Data exlusão MEI'

    -- ---------- SÓCIOS EM UMA ÚNICA COLUNA (opcional) ----------
    -- Tire o "-- " das três linhas abaixo (a vírgula já está na primeira)
    -- para trazer os nomes dos sócios na mesma linha, separados por " | ".
    -- ,(SELECT group_concat(so.nome_socio, ' | ')
    --     FROM socios so
    --    WHERE so.cnpj_basico = e.cnpj_basico)            AS 'Sócios'

FROM estabelecimento e
LEFT JOIN empresa       emp ON emp.cnpj_basico = e.cnpj_basico
LEFT JOIN simples       s   ON s.cnpj_basico   = e.cnpj_basico
LEFT JOIN cnaes         cn  ON cn.codigo       = e.cnae_fiscal_principal
LEFT JOIN municipios    mu  ON mu.codigo       = e.municipio
LEFT JOIN naturezas     nat ON nat.codigo      = emp.natureza_juridica
LEFT JOIN qualificacoes qua ON qua.codigo      = emp.qualificacao_responsavel
LEFT JOIN motivos       mot ON mot.codigo      = e.motivo_situacao_cadastral
LEFT JOIN paises        pa  ON pa.codigo       = e.pais

-- ---------- FILTROS ----------
-- Troque os valores ou apague o que não quiser. Quando for chamado pelo
-- Python, esses valores viram parâmetros (?), nunca texto colado.
WHERE e.situacao_cadastral = '02'
  AND e.uf = 'GO'
  AND e.data_inicio_atividade >= '20261201'
-- AND (e.telefone_1 <> '' OR e.correio_eletronico <> '')
-- Exemplos de filtro por ramo (CNAE começa com 56 = alimentação):
-- AND e.cnae_fiscal_principal LIKE '56%'
-- Só MEI / sem MEI:
-- AND s.opcao_mei = 'S'
-- AND (s.opcao_mei IS NULL OR s.opcao_mei <> 'S')

ORDER BY e.data_inicio_atividade DESC;
--LIMIT 15000


-- =====================================================================
-- SÓCIOS (arquivo separado, ligado pelo cnpj_basico)
-- Não vai na mesma consulta porque uma empresa pode ter vários sócios e
-- o JOIN repetiria a empresa uma vez por sócio.
-- =====================================================================

-- SELECT
--     so.cnpj_basico,
--     CASE so.identificador_socio
--         WHEN '1' THEN 'Pessoa jurídica'
--        WHEN '2' THEN 'Pessoa física'
--         WHEN '3' THEN 'Estrangeiro'
--         ELSE so.identificador_socio
--     END                                       AS tipo_socio,
--     so.nome_socio,
--     so.cnpj_cpf_socio,                        -- CPF vem parcialmente mascarado
--    so.qualificacao_socio                     AS qualificacao_socio_cod,
--     qs.descricao                              AS qualificacao_socio,
--     so.data_entrada_sociedade,
--     so.pais                                   AS pais_cod,
--     pa.descricao                              AS pais,
--     so.representante_legal,
--    so.nome_representante,
--     so.qualificacao_representante_legal       AS qualificacao_representante_cod,
--     qr.descricao                              AS qualificacao_representante,
--     CASE so.faixa_etaria
--         WHEN '1' THEN '0 a 12 anos'
--         WHEN '2' THEN '13 a 20 anos'
--         WHEN '3' THEN '21 a 30 anos'
--         WHEN '4' THEN '31 a 40 anos'
--         WHEN '5' THEN '41 a 50 anos'
--         WHEN '6' THEN '51 a 60 anos'
--         WHEN '7' THEN '61 a 70 anos'
--         WHEN '8' THEN '71 a 80 anos'
--         WHEN '9' THEN 'Mais de 80 anos'
--         WHEN '0' THEN 'Não se aplica'
--        ELSE so.faixa_etaria
--     END                                       AS faixa_etaria
-- FROM socios so
-- LEFT JOIN qualificacoes qs ON qs.codigo = so.qualificacao_socio
-- LEFT JOIN qualificacoes qr ON qr.codigo = so.qualificacao_representante_legal
-- LEFT JOIN paises        pa ON pa.codigo = so.pais
-- WHERE so.cnpj_basico IN (/* cnpj_basico das empresas da lista */);


-- =====================================================================
-- ÍNDICE PARA OS FILTROS (rodar uma vez; demora e ocupa alguns GB)
-- Sem ele, cada consulta varre a tabela inteira de estabelecimentos.
-- =====================================================================
-- CREATE INDEX IF NOT EXISTS idx_est_filtro
--     ON estabelecimento(situacao_cadastral, uf, data_inicio_atividade);
-- ANALYZE