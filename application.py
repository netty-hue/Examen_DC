import base64
import os
import time
import sqlite3
import unicodedata
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import seaborn as sns
from requests import get
from urllib.parse import urljoin
from bs4 import BeautifulSoup as bs

# ---------- à personnaliser ----------
LIEN_KOBO = 'https://ee.kobotoolbox.org/x/1Un1KcVt'
LIEN_GOOGLE = 'https://docs.google.com/forms/d/e/1FAIpQLSeXzgp9l6VF5zHjgokSXtLUnLqXZqaOO_ygd2qyxhrDczA8Jw/viewform'
# Couleurs des graphiques
COULEUR_1 = '#14213D'  # Bleu nuit (barres de gauche)
COULEUR_2 = '#14B8A6'  # Turquoise (barres de droite)

# Palette générale
PALETTE = [
    '#14213D',  # Bleu nuit
    '#2563EB',  # Bleu royal
    '#14B8A6',  # Turquoise
    '#F4F7FB'   # Blanc bleuté
]
# -------------------------------------

entete = {'User-Agent': 'Mozilla/5.0'}
st.set_page_config(page_title='MY BEST DATA APP')


# ---------- décor : fond, barre latérale, boutons ----------
def mettre_fond(image):
    if os.path.exists(image):
        with open(image, 'rb') as f:
            code = base64.b64encode(f.read()).decode()
        st.markdown(f'''<style>
        .stApp {{background-image: url("data:image/jpeg;base64,{code}");
                 background-size: cover; background-attachment: fixed;}}
        </style>''', unsafe_allow_html=True)


mettre_fond('fond.jpg')
st.markdown('''<style>
/* barre latérale : blanc bleuté, texte bleu nuit */
[data-testid="stSidebar"] {background-color: #F4F7FB;}
[data-testid="stSidebar"] * {color: #14213D;}
[data-testid="stSidebar"] label, [data-testid="stSidebar"] label p, [data-testid="stSidebar"] p,
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {color: #14213D !important;}
[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-baseweb="select"] > div > div {
    background-color: #FFFFFF !important; border-color: #cbd5e1 !important;}
[data-testid="stSidebar"] [data-baseweb="select"] * {color: #14213D !important;}
[data-testid="stSidebar"] [data-baseweb="select"] svg {fill: #14213D !important;}
/* barre du haut */
[data-testid="stHeader"] {background-color: rgba(20, 33, 61, 0.75);}
[data-testid="stHeader"] * {color: #F4F7FB;}
/* textes de la page */
.stApp, .stApp p, .stApp li, .stApp h2, .stApp h3, .stApp label {color: #F4F7FB;}
.stApp h1 {color: #F4F7FB; text-shadow: 1px 1px 8px rgba(0, 0, 0, 0.5);}
.stApp a {color: #14B8A6;}
/* boutons : bleu royal, survol turquoise */
.stButton > button, .stLinkButton > a {
    width: 100%; background-color: #2563EB; color: #F4F7FB; border: 1px solid #2563EB; border-radius: 10px;
    font-weight: 600;}
.stButton > button:hover, .stLinkButton > a:hover {
    background-color: #1d4fd8; color: #F4F7FB; border-color: #14B8A6;}
/* boutons de téléchargement : turquoise */
.stDownloadButton > button {
    width: 100%; background-color: #14B8A6; color: #14213D; border: 1px solid #14B8A6; border-radius: 10px;
    font-weight: 600;}
.stDownloadButton > button:hover {background-color: #2dd4c0; color: #14213D; border-color: #F4F7FB;}
</style>''', unsafe_allow_html=True)

st.markdown("<h1 style='text-align: center;'>MY BEST DATA APP</h1>", unsafe_allow_html=True)
st.markdown('''
This app performs webscraping of data from dakar-auto over multiples pages. And we can also download scraped data from the app directly without scraping them.
* **Python libraries:** base64, pandas, streamlit, requests, bs4
* **Data source:** [Expat-Dakar](https://www.expat-dakar.com/) -- [Dakar-Auto](https://dakar-auto.com/).
''')


# ---------- le scraping ----------
def texte(balise):
    return balise.text.strip() if balise else None


def lire_voitures(nb_pages):
    donnees = []
    for page in range(1, nb_pages + 1):
        reponse = get(f'https://www.gaaraas.com/fr/users/dakar-auto?page={page}', headers=entete)
        if reponse.status_code != 200:
            break
        annonces = bs(reponse.content, 'html.parser').find_all('a', 'common-ad-card')
        if annonces == []:
            break
        for a in annonces:
            donnees.append({'titre': texte(a.h4),
                            'prix': texte(a.select_one('.ad-vehicle-price .value')),
                            'kilometrage': texte(a.select_one('.ad-vehicle-mileage .value')),
                            'boite': texte(a.select_one('.transmission')),
                            'region': texte(a.select_one('.location'))})
    return pd.DataFrame(donnees)


def lire_motos(nb_pages):
    donnees = []
    for page in range(1, nb_pages + 1):
        reponse = get(f'https://dakar-auto.com/senegal/motos-and-scooters-3?page={page}', headers=entete)
        if reponse.status_code != 200:  # 404 : il n'y a plus de page
            break
        for c in bs(reponse.content, 'html.parser').find_all('div', 'listing-card'):
            donnees.append({'titre': ' '.join(c.h2.text.split()),
                            'type': c.h4.find(string=True).strip(),
                            'etat': texte(c.h4.small),
                            'prix': ' '.join(c.h3.text.split()),
                            'quartier': texte(c.select_one('.town-suburb')),
                            'ville': texte(c.select_one('.province')),
                            'ref': texte(c.select_one('.listing-card__attribute'))})
    return pd.DataFrame(donnees)


def lire_livres(nb_pages):
    donnees = []
    for page in range(1, nb_pages + 1):
        url = f'https://books.toscrape.com/catalogue/page-{page}.html'
        reponse = get(url, headers=entete)
        if reponse.status_code != 200:  # 404 : il n'y a plus de page
            break
        for livre in bs(reponse.content, 'html.parser').find_all('article', 'product_pod'):
            lien = urljoin(url, livre.h3.a['href'])
            for tentative in range(3):  # une coupure ne doit pas faire perdre un livre
                try:
                    fiche = bs(get(lien, headers=entete).content, 'html.parser')
                    cases = [td.text for td in fiche.find('table').find_all('td')]
                    donnees.append({'titre': fiche.h1.text,
                                    'prix': fiche.find('p', 'price_color').text,
                                    'stock': cases[5],
                                    'note': fiche.find('p', 'star-rating')['class'][1],
                                    'avis': cases[6],
                                    'categorie': fiche.find('ul', 'breadcrumb').find_all('a')[2].text,
                                    'taxe': cases[4]})
                    break
                except Exception:
                    time.sleep(1)
    return pd.DataFrame(donnees)


# ---------- affichage d'un tableau ----------
def montrer(df, nom):
    st.header('Display data dimension')
    st.write(f'Data dimension: {df.shape[0]} rows and {df.shape[1]} columns.')
    st.dataframe(df)
    st.download_button('Download data as CSV', df.to_csv(index=False).encode('utf-8-sig'), nom, 'text/csv')


def lire_table(table):
    connexion = sqlite3.connect('mes_donnees.db')
    try:
        df = pd.read_sql_query(f'SELECT * FROM {table}', connexion)
    except Exception:
        df = pd.DataFrame()  # table absente : le dashboard affichera un avertissement
    connexion.close()
    return df


def courbes(colonne, df, teinte, titre):
    fig, ax = plt.subplots(figsize=(6, 4))
    sns.lineplot(data=df, x='year', y='price', hue=teinte, palette=(PALETTE[:3] * 5)[:df[teinte].nunique()], ax=ax)
    ax.set_title(titre, fontsize=9)
    ax.tick_params(labelsize=7)
    fig.tight_layout()
    colonne.pyplot(fig)
    plt.close(fig)


def barres_serie(colonne, serie, titre, couleur):
    fig, ax = plt.subplots(figsize=(6, 4))
    sns.barplot(x=serie.index.astype(str), y=serie.values, color=couleur, ax=ax)
    ax.set_xlabel('')
    ax.set_title(titre, fontsize=9)
    ax.tick_params(labelsize=7, axis='x', rotation=30)
    ax.tick_params(labelsize=7, axis='y')
    fig.tight_layout()
    colonne.pyplot(fig)
    plt.close(fig)


def histo(colonne, serie, titre, couleur):
    fig, ax = plt.subplots(figsize=(6, 4))
    sns.histplot(serie, bins=20, color=couleur, ax=ax)
    ax.set_title(titre, fontsize=9)
    ax.tick_params(labelsize=7)
    fig.tight_layout()
    colonne.pyplot(fig)
    plt.close(fig)


MOIS = ['janvier', 'fevrier', 'mars', 'avril', 'mai', 'juin', 'juillet', 'aout',
        'septembre', 'octobre', 'novembre', 'decembre']


def rang_mois(mois):
    """Position du mois dans l'année, sans tenir compte des accents ni de la casse."""
    sans_accent = unicodedata.normalize('NFD', str(mois)).encode('ascii', 'ignore').decode().lower()
    return MOIS.index(sans_accent) if sans_accent in MOIS else 99


# ---------- menu ----------
st.sidebar.header('User Input Features')
pages = st.sidebar.selectbox('Pages indexes', list(range(1, 101)), index=1)
option = st.sidebar.selectbox('Options', ['Scrape data using beautifulSoup', 'Download scraped data',
                                          'Dashbord of the data', 'Evaluate the App'])

if option == 'Scrape data using beautifulSoup':
    _, milieu, _ = st.columns([1, 1.4, 1])
    with milieu:
        for nom, fonction, fichier in [('Vehicles data', lire_voitures, 'vehicles.csv'),
                                       ('Motocycle data', lire_motos, 'motocycles.csv'),
                                       ('Books data', lire_livres, 'books.csv')]:
            if st.button(nom):
                with st.spinner('Scraping in progress...'):
                    df = fonction(pages)
                if df.empty:
                    st.error('No data retrieved')
                else:
                    montrer(df, fichier)

elif option == 'Download scraped data':
    _, milieu, _ = st.columns([1, 1.4, 1])
    with milieu:
        for nom, fichier in [('Vehicles data', 'brut_voitures.csv'), ('Motocycles data', 'brut_motos.csv'),
                            ('Books data', 'brut_livres.csv'),
                            ('Weather bulletins data', 'climat_brut.csv')]:
            if st.button(nom):
                chemin = 'donnees/' + fichier
                if os.path.exists(chemin):
                    montrer(pd.read_csv(chemin), fichier)
                else:
                    st.warning(f'Missing file: {chemin} (add it to the donnees folder)')

elif option == 'Dashbord of the data':
    voitures = lire_table('voitures')
    motos = lire_table('motos')
    livres = lire_table('livres')
    climat = lire_table('climat')

    onglets = st.tabs(['Vehicles', 'Motocycles', 'Books', 'Weather bulletins'])

    # ----- véhicules -----
    with onglets[0]:
        if voitures.empty:
            st.warning('Table voitures absente de mes_donnees.db')
        else:
            a, b = st.columns(2)
            c, d = st.columns(2)
            barres_serie(a, voitures['brand'].value_counts().head(5), 'Les 5 marques de voitures les plus présentes', COULEUR_1)
            courbes(b, voitures, 'gearbox', "Prix des voitures selon l'année et la boîte de vitesses")
            barres_serie(c, voitures['gearbox'].value_counts(), 'Boîte de vitesses', COULEUR_2)
            histo(d, voitures['mileage'], 'Répartition du kilométrage', COULEUR_1)

    # ----- motos -----
    with onglets[1]:
        if motos.empty:
            st.warning('Table motos absente de mes_donnees.db')
        else:
            a, b = st.columns(2)
            c, d = st.columns(2)
            barres_serie(a, motos['brand'].value_counts().head(5), 'Les 5 marques de motos les plus présentes', COULEUR_1)
            courbes(b, motos.dropna(subset=['year']), 'state', "Prix des motos selon l'année et l'état")
            barres_serie(c, motos['type'].value_counts(), 'Motos ou scooters', COULEUR_2)
            barres_serie(d, motos['district'].value_counts().head(5), 'Les 5 quartiers les plus cités', COULEUR_1)

    # ----- livres -----
    with onglets[2]:
        if livres.empty:
            st.warning('Table livres absente de mes_donnees.db')
        else:
            a, b = st.columns(2)
            c, d = st.columns(2)
            barres_serie(a, livres['category'].value_counts().head(5), 'Les 5 catégories de livres les plus fréquentes', COULEUR_1)
            histo(b, livres['price'], 'Répartition des prix (£)', COULEUR_2)
            if 'note' in livres.columns:
                barres_serie(c, livres['note'].value_counts().sort_index(), 'Nombre de livres par note', COULEUR_1)
            else:
                barres_serie(c, livres.groupby('category')['price'].mean().nlargest(5).round(2), 'Prix moyen des 5 catégories les plus chères (£)', COULEUR_1)
            histo(d, livres['number_product'], 'Répartition du stock', COULEUR_2)

    # ----- bulletins climatologiques -----
    with onglets[3]:
        if climat.empty:
            st.warning('Table climat absente de mes_donnees.db (elle est créée par le notebook)')
        else:
            station = st.selectbox('Station', sorted(climat['station'].unique()))
            climat['rang'] = climat['month'].apply(rang_mois)
            climat = climat.sort_values(['year', 'rang'])
            climat['periode'] = climat['month'].str.capitalize() + ' ' + climat['year'].astype(str)
            une = climat[climat['station'] == station].set_index('periode')
            a, b = st.columns(2)
            c, d = st.columns(2)
            barres_serie(a, une['tmax_maxmax'], f'Température maximale à {station}', COULEUR_1)
            barres_serie(b, une['tmin_minmin'], f'Température minimale à {station}', COULEUR_2)
            barres_serie(c, climat.groupby('station')['tmax_maxmax'].max().nlargest(5), 'Les 5 records de chaleur', COULEUR_1)
            barres_serie(d, climat.groupby('station')['tmin_minmin'].min().nsmallest(5), 'Les 5 records de froid', COULEUR_2)

else:
    st.markdown("<h2 style='text-align: center;'>Give your Feedback</h2>", unsafe_allow_html=True)
    gauche, droite = st.columns(2)
    gauche.link_button('Kobo Evaluation Form', 'https://ee.kobotoolbox.org/x/1Un1KcVt')
    droite.link_button('Google Forms Evaluation', 'https://docs.google.com/forms/d/e/1FAIpQLSeXzgp9l6VF5zHjgokSXtLUnLqXZqaOO_ygd2qyxhrDczA8Jw/viewform')
