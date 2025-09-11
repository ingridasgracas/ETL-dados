import pandas as pd
import os

# Caminho do arquivo de entrada e saída (relativo ao diretório do script)
base_dir = os.path.dirname(os.path.abspath(__file__))
input_path = os.path.join(base_dir, 'planilha_etl.csv')
output_path = os.path.join(base_dir, 'planilha_etl_tratada.csv')

# Carregar o arquivo CSV
df = pd.read_csv(input_path, sep=',', encoding='utf-8')

# Função para padronizar o campo Escolaridade
def padronizar_escolaridade(valor):
    if pd.isnull(valor): return None
    valor = str(valor).strip().lower()
    
    # Padronizar categorias de educação
    if 'fundamental' in valor:
        return 'Ensino Fundamental'
    elif 'médio' in valor or 'medio' in valor or '2 grau' in valor:
        return 'Ensino Médio'
    elif 'superior' in valor or 'graduação' in valor or 'graduacao' in valor:
        return 'Ensino Superior'
    elif 'licenciatura' in valor:
        return 'Licenciatura'
    elif 'pós' in valor or 'pos' in valor or 'especialização' in valor or 'especializacao' in valor:
        return 'Pós-Graduação'
    elif 'mestrado' in valor or 'msc' in valor:
        return 'Mestrado'
    elif 'doutorado' in valor or 'phd' in valor:
        return 'Doutorado'
    else:
        return valor.title()

# Verifica se a coluna existe e aplica a padronização
colunas_possiveis = ['Escolaridade (Ensino Fundamental, Ensino Médio, Ensino Superior, etc)']
col_escolaridade = next((col for col in colunas_possiveis if col in df.columns), None)
if col_escolaridade:
    df[col_escolaridade] = df[col_escolaridade].apply(padronizar_escolaridade)
else:
    print('Coluna Escolaridade não encontrada.')

# Função para padronizar o campo Idade adicionando "anos" após o número
def padronizar_idade(valor):
    if pd.isnull(valor): return None
    return f"{valor} anos"

# Verifica se a coluna de idade existe e aplica a padronização
col_idade = 'Idade (somente números)'
if col_idade in df.columns:
    df[col_idade] = df[col_idade].apply(padronizar_idade)
else:
    print('Coluna Idade não encontrada.')

# Salvar o arquivo tratado como CSV
df.to_csv(output_path, index=False, encoding='utf-8')
print(f'Arquivo tratado salvo em: {output_path}')
