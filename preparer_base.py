"""Nettoie les 3 CSV Web Scraper et construit mes_donnees.db avec le même schéma que le notebook
(tables livres, voitures, motos). La table climat vient du notebook (bulletins Google Drive)."""
import re, sqlite3
import pandas as pd

# ---------- LIVRES ----------
b = pd.read_csv('donnees/brut_livres.csv')
liv = pd.DataFrame()
liv['title'] = b['title']
liv['price'] = b['price_1'].str.extract(r'([\d.]+)')[0].astype(float)
liv['category'] = b['breadcrumbs_1'].apply(lambda s: [x for x in re.split(r'\s*\n\s*', str(s)) if x][2])
liv['instock'] = b['availability_1'].str.split('(').str[0].str.strip()
liv['number_product'] = b['availability_1'].str.extract(r'\((\d+)')[0].astype(int)
liv['description'] = b['product_description'].fillna('Non renseignée')

# ---------- VOITURES ----------
g = pd.read_csv('donnees/brut_voitures.csv')
v = pd.DataFrame({'title': g['titre'].str.replace('‒', '-'), 'price': g['prix'],
                  'mileage': g['kilometrage'], 'gearbox': g['boite_vitesse'], 'region': g['region']})
sans_annee = ~v['title'].str[:4].str.isnumeric().fillna(False).astype(bool)
v.loc[sans_annee, 'title'] = '0 ' + v['title']
v[['year', 'brand', 'model']] = v['title'].str.split(' ', n=2, expand=True)
land = v['brand'] == 'Land'
v.loc[land, 'brand'] = 'Land Rover'
v.loc[land, 'model'] = v['model'].str.replace('Rover ', '', n=1, regex=False)
for col in ['price', 'mileage']:
    ch = (v[col].astype(str).str.replace('CFA', '', regex=False).str.replace('km', '', regex=False)
          .str.replace(' ', '', regex=False).str.replace('\xa0', '', regex=False).str.strip())
    v[col] = pd.to_numeric(ch, errors='coerce')
v['year'] = v['year'].astype('int')
for col in ['year', 'mileage']:
    v[col] = v[col].replace(0, float('nan'))
for col in ['year', 'price', 'mileage']:
    v[col] = v[col].fillna(v[col].median()).astype('int')
v = v[['price', 'mileage', 'gearbox', 'region', 'year', 'brand', 'model']]

# ---------- MOTOS ----------
m = pd.read_csv('donnees/brut_motos.csv')
mo = pd.DataFrame()
mo['title'] = m['titre'].apply(lambda s: ' '.join(str(s).split()))
cat = m['categorie_etat'].apply(lambda s: str(s).split())
mo['type'] = cat.str[0]
mo['state'] = cat.str[1:].str.join(' ')
mo['price'] = m['prix']
mo['district'] = m['quartier']
mo['city'] = m['ville']
mo['ref'] = m['reference']
mo = mo.drop_duplicates(subset=['ref']).reset_index(drop=True)
mots = mo['title'].str.split()
mo['year'] = pd.to_numeric(mots.str[-1], errors='coerce').replace(0, float('nan'))
mo['brand'] = mots.str[0].str.upper()
mo['model'] = mots.str[1:-1].str.join(' ')
mo['price'] = pd.to_numeric(mo['price'].str.replace(r'\D', '', regex=True), errors='coerce')
mo.loc[mo['price'] < 50000, 'price'] = float('nan')
mediane_type = mo.groupby('type')['price'].transform('median')
mo['price'] = mo['price'].fillna(mediane_type).fillna(mo['price'].median()).astype('int')
mo['district'] = mo['district'].str.replace(',', '', regex=False).str.title()
mo = mo.drop(columns=['title'])

con = sqlite3.connect('mes_donnees.db')
liv.to_sql('livres', con, index=False, if_exists='replace')
v.to_sql('voitures', con, index=False, if_exists='replace')
mo.to_sql('motos', con, index=False, if_exists='replace')
for t in ['livres', 'voitures', 'motos']:
    print(t, pd.read_sql_query(f'SELECT COUNT(*) n FROM {t}', con)['n'][0], 'lignes')
con.close()
