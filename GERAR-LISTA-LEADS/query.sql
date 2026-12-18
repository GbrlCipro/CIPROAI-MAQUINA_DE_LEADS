SELECT
  E.cnpj AS CNPJ,
  EMP.razao_social AS 'Razão Social',
  E.nome_fantasia AS 'Nome Fantasia',
  E.logradouro AS 'Rua',
  E.numero AS 'Nº',
  E.complemento AS 'Complemento',
  E.bairro AS 'Bairro',
  M.descricao AS 'Cidade',
  E.uf AS 'UF',
  E.ddd_1 AS 'DDD',
  E.telefone_1 AS 'Telefone',
  E.correio_eletronico AS 'E-mail',
  EMP.capital_social AS 'Capital Social',
  E.data_inicio_atividade AS 'Inicio Atividades',
  C.codigo AS 'CNAE',
  C.descricao AS 'Descrição'
FROM
  estabelecimento E
  INNER JOIN municipios M ON E.municipio = M.codigo
  INNER JOIN empresa EMP ON E.cnpj_basico = EMP.cnpj_basico
  INNER JOIN cnaes C ON E.cnae_fiscal_principal = C.codigo
WHERE
  E.municipio = '9571'
  AND E.situacao_cadastral = '02'
  AND E.data_inicio_atividade >= '20261201'
  ;