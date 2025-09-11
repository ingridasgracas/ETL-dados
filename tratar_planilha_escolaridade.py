import pandas as pd

# Caminho do arquivo de entrada
input_path = './planilha_teste_etl.xlsx'
output_path = './planilha_teste_etl_tratada.xlsx'

# Carregar o arquivo Excel
df = pd.read_excel(input_path)

# Função para padronizar o campo Escolaridade
def padronizar_escolaridade(valor):
    if pd.isnull(valor):
        return None
    valor = str(valor).strip().lower()
    if 'fundamental' in valor:
        return 'Ensino Fundamental'
    elif 'médio' in valor or 'medio' in valor:
        return 'Ensino Médio'
    elif 'superior' in valor:
        return 'Ensino Superior'
    else:
        return valor.title()

# Verifica se a coluna existe e aplica a padronização
colunas_possiveis = ['Escolaridade', 'escolaridade']
col_escolaridade = next((col for col in colunas_possiveis if col in df.columns), None)
if col_escolaridade:
    df[col_escolaridade] = df[col_escolaridade].apply(padronizar_escolaridade)
else:
    print('Coluna Escolaridade não encontrada.')

# Salvar o arquivo tratado
df.to_excel(output_path, index=False)
print(f'Arquivo tratado salvo em: {output_path}')
