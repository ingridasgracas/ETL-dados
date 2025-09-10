
# 📑 Documentação Técnica – Pipeline de Carga  
**Projeto:** Ciclo Carioca  
**Banco:** PostgreSQL  
**Ferramenta de modelagem/execução:** DBeaver  

---

## 1. Objetivo
Descrever o fluxo de integração dos dados do **CSV de inscrições** para as tabelas dimensionais e fato no modelo estrela do banco **ciclocarioca**.

---

## 2. Estrutura de Tabelas

### 2.1. Tabela de Staging
```sql
CREATE TABLE public.staging_inscricao (
    nome              VARCHAR(255) NULL,
    cpf               VARCHAR(11) NULL,
    telefone          VARCHAR(20) NULL,
    status            VARCHAR(50) NULL,
    motivo            VARCHAR(255) NULL,
    bairro            VARCHAR(100) NULL,
    "Email"           VARCHAR(50) NULL,
    observacoes_adm   VARCHAR(50) NULL,
    idade             INT4 NULL,
    "Escolaridade"    VARCHAR(128) NULL,
    data_inscricao    VARCHAR(50) NULL,
    nome_curso        VARCHAR(255) NULL,
    nome_orgao        VARCHAR(255) NULL,
    data_inscricao_date DATE NULL,
    -- Colunas de referência para facilitar os joins
    curso_id          INT4 NULL,
    orgao_id          INT4 NULL,
    inscrito_id       INT4 NULL,
    data_id           INT4 NULL
);
```

> Função: Área temporária de staging para receber o **CSV bruto** antes de transformação e carga no modelo dimensional.

---

### 2.2. Tabelas Dimensionais
- **diminscrito**: dados pessoais do inscrito  
- **dimcurso**: catálogo de cursos  
- **dimorgao**: órgãos responsáveis  
- **dimdata**: calendário de referência  

Exemplo (**diminscrito**):
```sql
CREATE TABLE public.diminscrito (
    inscrito_id    SERIAL PRIMARY KEY,
    cpf            VARCHAR(11) UNIQUE NOT NULL,
    nome           VARCHAR(255),
    email          VARCHAR(50),
    telefone       VARCHAR(20),
    escolaridade   VARCHAR(128),
    bairro         VARCHAR(100)
);
```

---

### 2.3. Tabela Fato
```sql
CREATE TABLE public.fatoinscricaocurso (
    inscricao_id      SERIAL PRIMARY KEY,
    curso_id          INT4 NOT NULL REFERENCES dimcurso(curso_id),
    orgao_id          INT4 NOT NULL REFERENCES dimorgao(orgao_id),
    inscrito_id       INT4 NOT NULL REFERENCES diminscrito(inscrito_id),
    data_id           INT4 NOT NULL REFERENCES dimdata(data_id),
    status            VARCHAR(50),
    motivo            VARCHAR(255),
    observacoes_adm   VARCHAR(255)
);
```

---

## 3. Processo ETL

### 3.1. Carga de Staging
Importar o **CSV** diretamente para a tabela `staging_inscricao` (via `COPY` ou ferramenta gráfica do DBeaver).

---

### 3.2. População das Dimensões

**diminscrito**
```sql
INSERT INTO diminscrito (cpf, nome, email, telefone, escolaridade, bairro)
SELECT DISTINCT s.cpf, s.nome, s."Email", s.telefone, s."Escolaridade", s.bairro
FROM staging_inscricao s
ON CONFLICT (cpf) DO NOTHING;
```

**dimcurso**
```sql
INSERT INTO dimcurso (nome_curso)
SELECT DISTINCT s.nome_curso
FROM staging_inscricao s
ON CONFLICT (nome_curso) DO NOTHING;
```

**dimorgao**
```sql
INSERT INTO dimorgao (nome_orgao)
SELECT DISTINCT s.nome_orgao
FROM staging_inscricao s
ON CONFLICT (nome_orgao) DO NOTHING;
```

**dimdata**
```sql
INSERT INTO dimdata (dia, mes, ano)
SELECT DISTINCT 
    EXTRACT(DAY FROM s.data_inscricao_date)::INT,
    EXTRACT(MONTH FROM s.data_inscricao_date)::INT,
    EXTRACT(YEAR FROM s.data_inscricao_date)::INT
FROM staging_inscricao s
WHERE s.data_inscricao_date IS NOT NULL
ON CONFLICT DO NOTHING;
```

---

### 3.3. Atualização dos IDs de Referência na Staging
```sql
UPDATE staging_inscricao s
SET curso_id = c.curso_id
FROM dimcurso c
WHERE c.nome_curso = s.nome_curso;

UPDATE staging_inscricao s
SET orgao_id = o.orgao_id
FROM dimorgao o
WHERE o.nome_orgao = s.nome_orgao;

UPDATE staging_inscricao s
SET inscrito_id = i.inscrito_id
FROM diminscrito i
WHERE i.cpf = s.cpf;

UPDATE staging_inscricao s
SET data_id = d.data_id
FROM dimdata d
WHERE d.dia = EXTRACT(DAY FROM s.data_inscricao_date)
  AND d.mes = EXTRACT(MONTH FROM s.data_inscricao_date)
  AND d.ano = EXTRACT(YEAR FROM s.data_inscricao_date);
```

---

### 3.4. Carga da Fato
```sql
INSERT INTO fatoinscricaocurso (
    curso_id, orgao_id, inscrito_id, data_id, status, motivo, observacoes_adm
)
SELECT 
    s.curso_id, 
    s.orgao_id, 
    s.inscrito_id, 
    s.data_id,
    s.status, 
    s.motivo, 
    s.observacoes_adm
FROM staging_inscricao s
WHERE s.curso_id IS NOT NULL 
  AND s.orgao_id IS NOT NULL
  AND s.inscrito_id IS NOT NULL
  AND s.data_id IS NOT NULL;
```

---

## 4. Benefícios do Modelo
- As **dimensões são populadas automaticamente** sem duplicação.  
- A staging mantém os **IDs já resolvidos**, simplificando a carga na fato.  
- O processo pode ser **automatizado em scripts SQL** ou orquestrado por ferramenta ETL.  
