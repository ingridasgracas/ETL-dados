
import subprocess
import psycopg2
import pandas as pd


# 1. Baixar o arquivo Excel (simulado aqui como já existente)
# Suponha que o arquivo já esteja baixado em 'C:\Users\CVL
# 3. Executar o script de tratamento existente
treat_script = r'C:\Users\CVL\Desktop\ingrid_stuff\code\ETL-dados\etl\tratar_planilha.py'
subprocess.run(['python', treat_script], check=True)
print('Script de tratamento executado.')

# 4. Carregar o CSV tratado
treated_csv = r'C:\Users\CVL\Desktop\ingrid_stuff\code\ETL-dados\etl\planilha_etl_tratada.csv'
df = pd.read_csv(treated_csv)

# 5. Subir dados para o servidor PostgreSQL
conn = psycopg2.connect(
    host='localhost',
    dbname='ciclocarioca',
    user='ingrid',
    password='senha123',
    port=5432
)
cur = conn.cursor()

# Remover duplicatas existentes na tabela (executar apenas uma vez para limpar a tabela de duplicatas)
print("Removendo possíveis duplicatas existentes na tabela...")
cur.execute("""
WITH duplicados AS (
    SELECT cpf, MIN(ctid) as min_ctid
    FROM staging_inscricao
    WHERE cpf IS NOT NULL
    GROUP BY cpf
    HAVING COUNT(*) > 1
)
DELETE FROM staging_inscricao 
WHERE cpf IN (SELECT cpf FROM duplicados) 
AND ctid NOT IN (SELECT min_ctid FROM duplicados);
""")
removed_duplicates = cur.rowcount
print(f"Removidas {removed_duplicates} duplicatas existentes.")

# Adicionar coluna faixa_etaria se não existir
print("Verificando se a coluna faixa_etaria existe...")
try:
    cur.execute("""
    DO $$ 
    BEGIN 
        IF NOT EXISTS (
            SELECT 1 
            FROM information_schema.columns 
            WHERE table_name = 'staging_inscricao' AND column_name = 'faixa_etaria'
        ) THEN 
            ALTER TABLE staging_inscricao ADD COLUMN faixa_etaria VARCHAR(50); 
        END IF; 
    END $$;
    """)
    conn.commit()
    print("Coluna faixa_etaria verificada/adicionada com sucesso.")
except Exception as e:
    print(f"Erro ao verificar/adicionar coluna faixa_etaria: {e}")
    # Continuar mesmo se houver erro, pois a coluna pode já existir

# Atualizar os registros existentes com as faixas etárias
print("Atualizando faixas etárias para registros existentes...")
cur.execute("SELECT cpf, idade FROM staging_inscricao WHERE faixa_etaria IS NULL")
registros_para_atualizar = cur.fetchall()

if registros_para_atualizar:
    for registro in registros_para_atualizar:
        cpf_registro, idade_texto = registro
        
        # Extrair a idade numérica do campo "idade"
        if idade_texto and isinstance(idade_texto, str):
            idade_limpa = idade_texto.replace(' anos', '').strip()
            try:
                idade = int(idade_limpa)
                
                # Determinar a faixa etária
                if idade < 18:
                    faixa = "Menor de 18 anos"
                elif 18 <= idade <= 24:
                    faixa = "18 a 24 anos"
                elif 25 <= idade <= 34:
                    faixa = "25 a 34 anos"
                elif 35 <= idade <= 44:
                    faixa = "35 a 44 anos"
                elif 45 <= idade <= 59:
                    faixa = "45 a 59 anos"
                else:
                    faixa = "60 anos ou mais"
                
                # Atualizar o registro
                cur.execute(
                    "UPDATE staging_inscricao SET faixa_etaria = %s, idade = %s WHERE cpf = %s",
                    (faixa, f"{idade} anos", cpf_registro)
                )
            except (ValueError, TypeError):
                continue
    
    conn.commit()
    print(f"Atualizados {len(registros_para_atualizar)} registros com faixas etárias.")

# Obter CPFs existentes na tabela para evitar duplicações
print("Verificando registros existentes...")
cur.execute("SELECT cpf FROM staging_inscricao")
rows = cur.fetchall()
# Normalizar CPFs (remover espaços, pontuações, etc.)
existing_cpfs = set()
cpf_map = {}  # Mapeamento de CPF normalizado para CPF original
for row in rows:
    if row[0]:  # Evitar None
        # Normalizar CPF removendo caracteres não numéricos
        normalized_cpf = ''.join(c for c in row[0] if c.isdigit())
        existing_cpfs.add(normalized_cpf)
        cpf_map[normalized_cpf] = row[0]
print(f"Encontrados {len(existing_cpfs)} registros existentes.")

# Atualizar faixas etárias e idades dos registros existentes a partir do CSV
print("Atualizando dados existentes com as informações do CSV...")
updated_records = 0
for _, row in df.iterrows():
    cpf = row['CPF']
    normalized_cpf = ''.join(c for c in str(cpf) if c.isdigit())
    
    # Se o CPF já existe, atualizar as informações
    if normalized_cpf in existing_cpfs:
        original_cpf = cpf_map[normalized_cpf]
        faixa_etaria = row.get('Faixa Etária', None)
        idade_texto = str(row['Idade (somente números)'])
        
        # Atualizar apenas se tiver a faixa etária
        if faixa_etaria:
            try:
                # Extrair a parte numérica da idade para a coluna integer
                idade_limpa = idade_texto.replace(' anos', '').strip() if isinstance(idade_texto, str) else idade_texto
                try:
                    idade_numerica = int(idade_limpa) if idade_limpa and idade_limpa.lower() != 'nan' else None
                    cur.execute(
                        "UPDATE staging_inscricao SET faixa_etaria = %s, idade = %s WHERE cpf = %s",
                        (faixa_etaria, idade_numerica, original_cpf)
                    )
                    updated_records += 1
                except (ValueError, TypeError):
                    # Se não conseguir converter para inteiro, atualizar apenas a faixa etária
                    cur.execute(
                        "UPDATE staging_inscricao SET faixa_etaria = %s WHERE cpf = %s",
                        (faixa_etaria, original_cpf)
                    )
                    updated_records += 1
            except Exception as e:
                print(f"Erro ao atualizar registro com CPF {original_cpf}: {e}")

print(f"Atualizados {updated_records} registros com dados do CSV.")
conn.commit()

# 6. Popular tabela staging_inscricao apenas com os novos registros
new_records = 0
skipped_records = 0

for _, row in df.iterrows():
    # Verificar se o CPF já existe na tabela
    cpf = row['CPF']
    # Normalizar CPF para comparação
    normalized_cpf = ''.join(c for c in str(cpf) if c.isdigit())
    
    if normalized_cpf in existing_cpfs:
        skipped_records += 1
        continue  # Pular este registro, pois já existe
        
    # Processar idade 
    idade_texto = str(row['Idade (somente números)'])
    idade_com_anos = idade_texto  # Manter o formato "XX anos" para exibição
    
    # Extrair o número para operações e conversão
    idade_limpa = idade_texto.replace(' anos', '').strip() if isinstance(idade_texto, str) else idade_texto
    
    # Tentar converter para inteiro para o banco de dados
    try:
        idade_final = int(idade_limpa) if idade_limpa and idade_limpa.lower() != 'nan' else None
    except (ValueError, TypeError):
        # Se não for possível converter para inteiro, usar None
        idade_final = None
        
    # Obter a faixa etária diretamente do CSV tratado
    faixa_etaria = row.get('Faixa Etária', None)
    
    # Inserir apenas os novos registros na tabela
    try:
        cur.execute(
            """
            INSERT INTO staging_inscricao 
            (nome, cpf, "Email", telefone, data_inscricao, status, idade, "Escolaridade", bairro, faixa_etaria) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                row['Nome'], 
                cpf, 
                row['E-mail'],
                row['Telefone'],
                row['Data de Inscrição'],
                row['Status'],
                f"{idade_final} anos" if idade_final is not None else None,  # Adicionar "anos" após o número
                row['Escolaridade (Ensino Fundamental, Ensino Médio, Ensino Superior, etc)'],
                row['Bairro'],
                faixa_etaria
            )
        )
    except Exception as e:
        # Se a coluna faixa_etaria ainda não existir, fazer inserção sem ela
        print(f"Erro ao inserir com faixa etária: {e}")
        cur.execute(
            """
            INSERT INTO staging_inscricao 
            (nome, cpf, "Email", telefone, data_inscricao, status, idade, "Escolaridade", bairro) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                row['Nome'], 
                cpf, 
                row['E-mail'],
                row['Telefone'],
                row['Data de Inscrição'],
                row['Status'],
                f"{idade_final} anos" if idade_final is not None else None,
                row['Escolaridade (Ensino Fundamental, Ensino Médio, Ensino Superior, etc)'],
                row['Bairro']
            )
        )
    new_records += 1
    
print(f"Registros novos: {new_records}, Registros ignorados (já existentes): {skipped_records}")
conn.commit()

# Verificar quantos registros existem no total agora
cur.execute("SELECT COUNT(*) FROM staging_inscricao")
total_count = cur.fetchone()[0]
print(f"Total de registros na tabela: {total_count}")

cur.close()
conn.close()
print('Pipeline ETL concluído com sucesso.')

# 7. Atualizar Looker (opcional, depende da integração)
# Exemplo: requests.post('URL_DO_WEBHOOK_LOOKER')
print('Pipeline ETL finalizado.')
