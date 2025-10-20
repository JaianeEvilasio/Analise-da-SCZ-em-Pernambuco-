import pandas as pd
import matplotlib.pyplot as plt
import geopandas as gpd
import unicodedata

def padronizar_nome(nome):
    if pd.isna(nome):
        return ""
    nome = ''.join(
        c for c in unicodedata.normalize('NFD', nome)
        if unicodedata.category(c) != 'Mn'
    )
    return nome.strip().upper()

nascidos = pd.read_csv('nascidos_pe.csv', sep=';', quotechar='"')
scz = pd.read_csv('scz_pe.csv', sep=';', quotechar='"')
confirmados = pd.read_csv('casos_confirmados.csv', sep=';', quotechar='"')
nascidos.columns = nascidos.columns.str.strip()
scz.columns = scz.columns.str.strip()
confirmados.columns = confirmados.columns.str.strip()
confirmados = confirmados.iloc[:, :-1]

scz.replace('-', 0, inplace=True)
confirmados.replace('-', 0, inplace=True)

col_nome_nascidos = [c for c in nascidos.columns if 'Municipio' in c][0]
col_nome_scz = [c for c in scz.columns if 'Municipio de residencia' in c][0]
col_nome_conf = [c for c in confirmados.columns if 'Municipio de residencia' in c][0]
nascidos[col_nome_nascidos] = nascidos[col_nome_nascidos].apply(lambda x: padronizar_nome(str(x).split(' ', 1)[-1]))
scz[col_nome_scz] = scz[col_nome_scz].apply(lambda x: padronizar_nome(str(x).split(' ', 1)[-1]))
confirmados[col_nome_conf] = confirmados[col_nome_conf].apply(lambda x: padronizar_nome(str(x).split(' ', 1)[-1]))

anos = [str(ano) for ano in range(2015, 2025)]
for ano in anos:
    if ano in scz.columns:
        scz[ano] = pd.to_numeric(scz[ano], errors='coerce').fillna(0)
    if ano in nascidos.columns:
        nascidos[ano] = pd.to_numeric(nascidos[ano], errors='coerce').fillna(0)
anos_confirmados = [c for c in confirmados.columns if c.isdigit()]
for ano in anos_confirmados:
    confirmados[ano] = pd.to_numeric(confirmados[ano], errors='coerce').fillna(0)

taxas_df = pd.DataFrame()
taxas_df['Municipio'] = scz[col_nome_scz]
for ano in anos:
    if ano in scz.columns and ano in nascidos.columns:
        denominador = nascidos[ano].replace(0, pd.NA)
        taxas_df[ano] = ((scz[ano] / denominador) * 10000).round(2)

plt.rcParams.update({'font.size': 8})

anos_plot, maiores_taxas, municipios_taxa = [], [], []
for ano in anos:
    if ano in taxas_df.columns:
        maior = taxas_df[ano].max()
        municipio = taxas_df.loc[taxas_df[ano].idxmax(), 'Municipio']
        anos_plot.append(int(ano))
        maiores_taxas.append(maior)
        municipios_taxa.append(municipio)

plt.figure(figsize=(10,5))
plt.plot(anos_plot, maiores_taxas, marker='o')
for i, txt in enumerate(municipios_taxa):
    plt.annotate(txt, (anos_plot[i], maiores_taxas[i]), textcoords="offset points", xytext=(3,6), ha='center', fontsize=6)
plt.title('Municípios com maiores taxas anuais de notificações de casos suspeitos de SCZ', fontsize=10)
plt.xlabel('Ano', fontsize=8)
plt.ylabel('Taxa por 10.000 nascidos vivos', fontsize=8)
plt.xticks(anos_plot)
plt.grid(True)
plt.show()

anos_scz, maiores_casos, municipios_casos = [], [], []
for ano in anos:
    if ano in scz.columns:
        maior = scz[ano].max()
        municipio = scz.loc[scz[ano].idxmax(), col_nome_scz]
        anos_scz.append(int(ano))
        maiores_casos.append(maior)
        municipios_casos.append(municipio)

plt.figure(figsize=(10,5))
plt.bar(anos_scz, maiores_casos, color='green')
for i, txt in enumerate(municipios_casos):
    plt.text(anos_scz[i], maiores_casos[i]+0.5, txt, ha='center')
plt.title('Municípios com maiores notificações de suspeitas de SCZ por ano', fontsize=10)
plt.xlabel('Ano', fontsize=8)
plt.ylabel('Número de casos de suspeitas notificados', fontsize=8)
plt.xticks(anos_scz)
plt.show()

anos_conf_plot, maiores_confirmados, municipios_conf = [], [], []
anos_confirmadoss = ['2015','2016','2017','2018','2019']
for ano in anos_confirmadoss:
    maior = confirmados[ano].max()
    municipio = confirmados.loc[confirmados[ano].idxmax(), col_nome_conf]
    anos_conf_plot.append(int(ano))
    maiores_confirmados.append(maior)
    municipios_conf.append(municipio)

plt.figure(figsize=(10,5))
plt.bar(anos_conf_plot, maiores_confirmados, color='pink')
for i, txt in enumerate(municipios_conf):
    plt.text(anos_conf_plot[i], maiores_confirmados[i]+0.5, txt, ha='center')
plt.title('Municípios com os maiores números de casos de SCZ confirmados', fontsize=10)
plt.xlabel('Ano', fontsize=8)
plt.ylabel('Número de casos confirmados', fontsize=8)
plt.xticks(anos_conf_plot)
plt.show()

shapefile = "PE_Municipios_2024.shp"
mapa_pe = gpd.read_file(shapefile)
colunas_texto = [c for c in mapa_pe.columns if mapa_pe[c].dtype == 'object']
col_nome_shp = next((c for c in colunas_texto if any(x in c.lower() for x in ['nome', 'munic', 'municip', 'nm'])), None)
mapa_pe['NM_MUNICIP_PAD'] = mapa_pe[col_nome_shp].apply(padronizar_nome)
scz['MUNICIP_PAD'] = scz[col_nome_scz].apply(padronizar_nome)

for ano in anos:
    if ano in scz.columns:
        scz[ano] = pd.to_numeric(scz[ano], errors='coerce').fillna(0)
    else:
        scz[ano] = 0

scz['TOTAL_2015_2024'] = scz[anos].sum(axis=1)

mapa_casos = mapa_pe.merge(
    scz[['MUNICIP_PAD', 'TOTAL_2015_2024']],
    left_on='NM_MUNICIP_PAD', right_on='MUNICIP_PAD', how='left'
)
mapa_casos['TOTAL_2015_2024'] = mapa_casos['TOTAL_2015_2024'].fillna(0)

bins = [1, 5, 10, 20, 50, 100, mapa_casos['TOTAL_2015_2024'].max()]

fig, ax = plt.subplots(1, 1, figsize=(7, 6))
mapa_casos.plot(
    column='TOTAL_2015_2024',
    cmap='Reds',
    linewidth=0.5,
    ax=ax,
    edgecolor='0.7',
    legend=True,
    scheme='User_Defined',
    classification_kwds={'bins': bins}
)
ax.set_title('Número total de casos suspeitos de SCZ notificados no período 2015–2024', fontsize=12, pad=10)
ax.axis('off')

plt.show()

arquivo_etnia = 'etnia_mae.csv'
df_etnia = pd.read_csv(arquivo_etnia, sep=';', quotechar='"')
df_etnia.replace('-',0, inplace=True)

fig, ax = plt.subplots(figsize=(12, len(df_etnia)*0.3 + 1))
ax.axis('off')
ax.axis('tight')

table = ax.table(
    cellText=df_etnia.values,
    colLabels=df_etnia.columns,
    cellLoc='center',
    loc='center'
)
table.auto_set_font_size(False)
table.set_fontsize(8)
table.auto_set_column_width(col=list(range(len(df_etnia.columns))))

plt.title('Número de notificações de casos suspeitos de SCZ segundo a etnia da mãe', fontsize=12, pad=10)
plt.tight_layout()
plt.show()
