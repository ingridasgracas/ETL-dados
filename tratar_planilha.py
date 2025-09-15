import pandas as pd
import os
import glob

# Caminho do arquivo de entrada e saída (relativo ao diretório do script)
base_dir = os.path.dirname(os.path.abspath(__file__))

# Tentar encontrar o arquivo independentemente de ter espaço antes do parêntese ou não
possible_file_patterns = [
    os.path.join(base_dir, 'inscricoes_curso_Sistema_Solar (1).csv'),
    os.path.join(base_dir, 'inscricoes_curso_Sistema_Solar(1).csv')
]

# Procurar arquivos que correspondam ao padrão
input_path = None
for pattern in possible_file_patterns:
    matching_files = glob.glob(pattern)
    if matching_files:
        input_path = matching_files[0]
        break

# Se ainda não encontrou, tentar encontrar qualquer arquivo com nome similar
if input_path is None:
    matching_files = glob.glob(os.path.join(base_dir, 'inscricoes_curso_Sistema_Solar*.csv'))
    if matching_files:
        input_path = matching_files[0]

# Definir caminho de saída
output_path = os.path.join(base_dir, 'planilha_etl_tratada.csv')

# Verificar se o arquivo de entrada existe
if input_path is None or not os.path.exists(input_path):
    print(f"Arquivo de entrada não encontrado. Verifique se existe algum arquivo CSV de inscrições na pasta {base_dir}")
    exit(1)
else:
    print(f"Usando arquivo de entrada: {input_path}")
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
    elif 'superior' in valor or 'graduação' in valor or 'graduacao' in valor or 'sup' in valor:
        return 'Ensino Superior'
    elif 'licenciatura' in valor or 'lic.' in valor:
        return 'Licenciatura'
    elif 'pós' in valor or 'pos' in valor or 'especialização' in valor or 'especializacao' in valor:
        return 'Pós-Graduação'
    elif 'mestrado' in valor or 'msc' in valor:
        return 'Mestrado'
    elif 'doutorado' in valor or 'phd' in valor:
        return 'Doutorado'
    elif 'concluindo em' in valor or 'concluindo' in valor:
        return 'Ensino Médio ou Superior Incompleto'
    elif 'concluindo es' in valor or 'concluindo' in valor:
        return 'Ensino Superior Incompleto'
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

# Função para classificar em faixa etária
def classificar_faixa_etaria(valor):
    if pd.isnull(valor): return None
    
    # Tenta converter para inteiro
    try:
        idade = int(str(valor).replace(' anos', '').strip())
    except (ValueError, TypeError):
        return "Não informada"
        
    # Classificação por faixa etária
    if idade < 18:
        return "Menor de 18 anos"
    elif idade >= 18 and idade <= 24:
        return "18 a 24 anos"
    elif idade >= 25 and idade <= 34:
        return "25 a 34 anos"
    elif idade >= 35 and idade <= 44:
        return "35 a 44 anos"
    elif idade >= 45 and idade <= 59:
        return "45 a 59 anos"
    else:
        return "60 anos ou mais"

# Verifica se a coluna de idade existe e aplica a padronização
col_idade = 'Idade (somente números)'
if col_idade in df.columns:
    # Padroniza o formato da idade
    df[col_idade] = df[col_idade].apply(padronizar_idade)
    
    # Adiciona nova coluna de faixa etária
    df['Faixa Etária'] = df[col_idade].apply(classificar_faixa_etaria)
else:
    print('Coluna Idade não encontrada.')

# Salvar o arquivo tratado como CSV
df.to_csv(output_path, index=False, encoding='utf-8')
print(f'Arquivo tratado salvo em: {output_path}')
