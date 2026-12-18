import builtins
from time import sleep
import enum
import pymongo
import os
import random

from rich.console import Console
from rich.panel import Panel
from rich.columns import Columns
from rich.align import Align


TAILLE_EQUIPE = 3

NB_MEILLEURS_SCORES = 3

# _print = builtins.print


# def print(*args, **kwargs):
# _print(*args, **kwargs)
# sleep(0.5)


# Ouvrir DB

# BOUCLE INFINI
#   Faire choisir utilisateur
#     recuperer un choix valide (message, options, erreur)
#       tant que INFINI
#         Afficher les options
#         demander un choix
#         si choix est valid
#           renvoyer le choix
#         erreur()
#       Validite:
#         verifier que le choix est un entier
#         verifier que le choix est dans un interval

class Joueur:
    def __init__(self, name):
        self.name = name
        self.waves = 0
        self.actual_wave = 0

    def to_db_score(self):
        return {"pseudo": self.name, "vague": self.waves}


def afficher_score(joueur):
    print(f"Score de {joueur.name}: {joueur.waves}")


def creer_joueur(db):
    nom_joueur = recuperer_nom_valide(db)

    return Joueur(nom_joueur)


def recuperer_nom_valide(db):
    while True:
        nom = input("Entrez le nom du joueur: ")
        nom = nom.strip()
        if est_nom_valide(nom, db):
            return nom
        print("Nom invalide ou déjà utilisé, veuillez réessayer.")


def est_nom_valide(nom, db):
    if len(nom) < 3 or len(nom) > 20:
        return False
    if not est_nom_unique(nom, db):
        return False
    return True


def est_nom_unique(nom, db):
    if db["scores"].find_one({"pseudo": nom}):
        return False
    return True


#         Creer une equipe
#           recuperer perso depuis la DB
#           Boucle tant que l'equipe n'est pas complete
#             Afficher equipe
#             creer la liste des persos dispo (persos, team)
#             recuperer un choix valide (persos dispos)
#             Ajouter le perso choisi a l'equipe
def creer_equipe(db):
    persos_db = recuperer_persos_db(db)
    equipe = []
    while not est_equipe_complete(equipe):
        # afficher_equipe(equipe)
        persos_dispo = creer_liste_persos_dispo(persos_db, equipe)
        choix = recuperer_choix_perso(persos_dispo)
        equipe.append(persos_dispo[choix - 1])
    return equipe


def creer_liste_persos_dispo(persos_db, equipe):
    persos_dispo = persos_db.copy()
    for perso in equipe:
        if perso in persos_dispo:
            persos_dispo.remove(perso)
    return persos_dispo


def afficher_equipe(equipe):
    for i in range(TAILLE_EQUIPE):
        if i < len(equipe):
            print(f"{i + 1}. {creer_message_perso(equipe[i])}")
        else:
            print(f"{i + 1}. [Vide]")


def est_equipe_complete(equipe):
    return len(equipe) >= TAILLE_EQUIPE


#           EQUIPEMENTS ET OBJETS
#   Importer les objets depuis la DB (collection "objets")
#     chaque objet : nom, type (arme, armure, potion), bonus ATK, bonus DEF, bonus PV
#     Chaque personnage possede un emplacement arme et un emplacement armure (vides au depart)
#   Objets consommables (potions) :
#     Donner un inventaire au joueur (liste d'objets)
#     Au tour du joueur, proposer : Attaquer ou Utiliser un objet
#       choisir l'objet puis le membre de l'equipe qui le recoit
#       appliquer l'effet (ex : soigner de X PV sans depasser les PV max)
#       retirer l'objet de l'inventaire
#     Ajouter un evenement "message" pour l'affichage du tour
#   chance de gagner un objet aleatoire apres une vague gagnee
#              SOINS
#   Faire que les monstres lachent aléatoirement des potions de soin apres une vague gagnee
#   en fonction du monstre vaincu, le joueur peut recuperer une potion plus ou moins puissante
#   la potion est ajoutee a l'inventaire du joueur
#   elle est supprimee de l'inventaire si le personnage l'utilise ou si le joueur quitte la partie
def recuperer_persos_db(db):
    return list(db["personnages"].find())


def creer_message_perso(perso):
    return f"{recuperer_nom(perso)} - ATK : {perso['ATK']} - PV : {perso['PV']} - DEF : {perso['DEF']}"


def creer_message_persos(persos):
    message = "Choisissez un perso parmi les suivants:"
    return message


def recuperer_choix_perso(persos):
    message = creer_message_persos(persos)
    options_persos = [creer_message_perso(perso) for perso in persos]
    choix = recuperer_choix_valide(message, options_persos, message_erreur_choix)
    return choix


def recuperer_monstres_db(db):
    return list(db["ennemis"].find())


def recuperer_nom(entite):
    # Les personnages ont la cle "Personnage", les ennemis la cle "ennemi"
    return entite["Personnage"] if "Personnage" in entite else entite["ennemi"]


def est_entite_en_vie(entite):
    return entite["PV"] > 0


def est_equipe_en_vie(equipe):
    for membre in equipe:
        if est_entite_en_vie(membre):
            return True
    return False


def selectionner_monstre_aleatoire(monstres):
    return copier_entite(random.choice(monstres))


# lancer vague (equipe, monstre)
#   Boucle tant que monstre et equipe sont en vie
#     recuperer liste des membres de l'equipe en vie
#     equipe attaque monstre
#       Pour chaque membre de l'equipe en vie
#         attaque monstre
#     monstre attaque equipe
#       selectionner une cible
#       attaquer cible
#     afficher les evenements du tour
#       Afficher Etat des entites
#         Afficher equipe
#         Afficher Monstre
#       Affiche les evenements
#       Afficher Etat des entites
#   retourner est equipe en vie ?

def recuperer_membres_en_vie(equipe):
    membres_en_vie = []
    for membre in equipe:
        if est_entite_en_vie(membre):
            membres_en_vie.append(membre)
    return membres_en_vie


# APPARITION DES MONSTRES
#   en fonction de la vague, faire apparaitre un monstre plus ou moins fort
#   liste des monstres dans la DB : nom, PV, ATK, DEF, rarete (1 à 5)
#   toutes les x vagues, faire apparaitre un boss (rarete 5)
#   sinon, limite rarete 4

# APPARITION MULTIPLES
#   faire apparaitre plusieurs monstres par vague (2 ou 3)
#   faire apparaitre plusieurs monstres de rarete 1 ou 2
#   si vague de boss, faire apparaitre un seul monstre de rarete 5

# CHOIX DE LA CIBLE LORS D'UNE ATTAQUE
#   Aujourd'hui le monstre choisit une cible au hasard (choisir_cible_dans_equipe)
#   Pour le joueur, quand un membre de l'equipe attaque :
#     Recuperer la liste des cibles possibles (monstres en vie)
#     S'il n'y a qu'une seule cible, la selectionner automatiquement
#     Sinon, afficher la liste des cibles avec leurs PV
#       demander un choix valide (recuperer_choix_valide)
#       renvoyer la cible choisie
#   Appeler ce choix pour chaque membre en vie avant infliger_degats
#   Si plusieurs monstres par vague : la vague se termine quand tous sont morts
#   Option : permettre au monstre de cibler le membre le plus faible plutot qu'au hasard

def equipe_attaque_monstre(membres_en_vie, monstre):
    evenements = []
    for membre in membres_en_vie:
        if est_entite_en_vie(monstre):
            evenements.append({"message": infliger_degats(membre, monstre),
                               "team": copier_equipe(membres_en_vie), "monster": copier_entite(monstre)})
    return evenements


def choisir_cible_dans_equipe(equipe):
    return random.choice(equipe)


def infliger_degats(attaquant, cible):
    degats = max(attaquant["ATK"] - cible["DEF"], 1)
    cible["PV"] = max(cible["PV"] - degats, 0)
    return f"{recuperer_nom(attaquant)} inflige {degats} degats a {recuperer_nom(cible)}"


def copier_entite(entite):
    import copy
    return copy.deepcopy(entite)


def copier_equipe(equipe):
    return [copier_entite(membre) for membre in equipe]


def monstre_attaque_equipe(monstre, equipe):
    evenements = []
    if not est_entite_en_vie(monstre):
        return []
    membres_en_vie = recuperer_membres_en_vie(equipe)
    cible = choisir_cible_dans_equipe(membres_en_vie)
    evenements.append({"message": infliger_degats(monstre, cible),
                       "monster": copier_entite(monstre), "team": copier_equipe(equipe)})
    return evenements


OPTIONS_TOUR = [
    "Combat",
    "Objet",
    "Quitter"
]


def pause_entre_tours():
    input("Fin du tour, appuyez sur Entrée pour choisir l'action du prochain tour")


def recuperer_choix_tour():
    return recuperer_choix_valide("Que voulez-vous faire ?", OPTIONS_TOUR, message_erreur_choix)


def quitter_sans_sauvegarder():
    fermer_db()
    print("Fermeture du programme (partie non sauvegardee)")
    exit()


def jouer_tour_combat(joueur, equipe, monstre):
    evenements = []

    membres_en_vie = recuperer_membres_en_vie(equipe)

    evenements += equipe_attaque_monstre(membres_en_vie, monstre)
    evenements += monstre_attaque_equipe(monstre, equipe)

    afficher_evenements(joueur, evenements)


def lancer_vague(joueur, equipe, monstre):
    while est_entite_en_vie(monstre) and est_equipe_en_vie(equipe):
        choix = recuperer_choix_tour()

        if choix == 1:
            jouer_tour_combat(joueur, equipe, monstre)
            pause_entre_tours()
        elif choix == 2:
            # Objet : pas encore implemente, retour au choix des options
            pass
        elif choix == 3:
            quitter_sans_sauvegarder()

    return est_equipe_en_vie(equipe)


def creer_titre_tour(joueur):
    titre = f"Tour de {joueur.name} - Vague {joueur.actual_wave}"
    en_tete = Panel(
        Align.center(titre, style=f"bold blue"),
        border_style="blue"
    )
    return en_tete


def creer_texte_equipe(equipe):
    return "\n".join([f"{recuperer_nom(membre)} - PV: {membre['PV']}" for membre in equipe])


def creer_panneau_equipe(equipe):
    texte_equipe = creer_texte_equipe(equipe)
    col_equipe = Panel(texte_equipe, title="🟢 Equipe",
                     border_style="green", expand=True)
    return col_equipe


def creer_texte_monstre(monstre):
    return f"{recuperer_nom(monstre)} - PV: {monstre['PV']}"


def creer_panneau_monstre(monstre):
    texte_monstre = creer_texte_monstre(monstre)
    col_monstre = Panel(texte_monstre, title="🔴 Monstre",
                        border_style="red", expand=True)
    return col_monstre


console = Console()


def creer_panneau_infos(evenement):
    message = evenement["message"]
    panel = Panel(message, title="Infos", border_style="yellow", expand=True)
    return panel


def afficher_evenements(joueur, evenements):
    titre_tour = creer_titre_tour(joueur)
    for evenement in evenements:
        effacer_console()

        panneau_equipe = creer_panneau_equipe(evenement["team"])
        panneau_monstre = creer_panneau_monstre(evenement["monster"])
        panneau_infos = creer_panneau_infos(evenement)
        console.print(titre_tour)
        console.print(Columns([panneau_equipe, panneau_infos, panneau_monstre]))

        sleep(2)


def lancer_combat_a_mort(db, joueur, equipe):
    monstres = recuperer_monstres_db(db)
    joueur.actual_wave = 1
    while est_equipe_en_vie(equipe):
        monstre = selectionner_monstre_aleatoire(monstres)
        victoire = lancer_vague(joueur, equipe, monstre)
        if victoire:
            joueur.actual_wave += 1
    return joueur.actual_wave


def enregistrer_score(db, score):
    db.scores.insert_one(score)


def lancer_jeu(db):
    joueur = creer_joueur(db)

    while True:
        equipe = creer_equipe(db)
        waves = lancer_combat_a_mort(db, joueur, equipe)
        joueur.waves = waves
        afficher_score(joueur)
        afficher_leaderboard_joueur(db, joueur.to_db_score())
        if not rejouer():
            break
    enregistrer_score(db, joueur.to_db_score())


def rejouer():
    choix = recuperer_choix_valide("Voulez-vous rejouer ?\n1. Oui\n2. Non\nEntrez votre choix: ",
                                    ["1. Oui", "2. Non"], message_erreur_choix)
    return choix == 1


def effacer_console():
    # 'nt' correspond à Windows, 'posix' correspond à Linux et macOS
    os.system('cls' if os.name == 'nt' else 'clear')


# SAUVEGARDE ET REPRISE DE PARTIE (saves)
#   Ajouter une option "Reprendre une partie" dans MENU 
#   charger la collection "saves" depuis la DB
#   Que sauvegarder pour une partie :
#     pseudo du joueur
#     numero de la vague en cours (actual_wave)
#     equipe avec les PV actuels de chaque membre
#     equipement de chaque membre 
#     inventaire d'objets restants
#   Sauvegarder (db, joueur, equipe)
#     Construire un dictionnaire avec les infos ci-dessus
#     Si une save existe deja pour ce pseudo, la remplacer
#     Sinon, inserer une nouvelle save
#   Quand sauvegarder :
#     a la fin de chaque vague gagnee (dans lancer_combat_a_mort)
#     ou quand le joueur choisit de quitter en pleine partie
#   Reprendre (db)
#     Recuperer la liste des saves depuis la DB
#     Si aucune save, afficher un message et revenir au menu
#     Faire choisir une save au joueur (recuperer_choix_valide)
#     Reconstruire le Joueur (nom, vague) et l'equipe (PV, equipement)
#     Relancer la boucle de combat a partir de la vague sauvegardee



MENU = [
    "Lancer Jeu",
    "Afficher LeaderBoard",
    "Quitter"
]


def message_erreur_choix():
    print("Choix invalide, veuillez choisir une option valide")


def creer_message_menu():
    message = "Entrez votre choix: "
    return message


def recuperer_choix_valide(message, options, message_erreur):
    effacer_console()
    from InquirerPy import inquirer
    choix = inquirer.select(
        message=message,
        choices=options,
    ).execute()
    return options.index(choix) + 1


def est_choix_valide(choix, options):

    if not choix.isdigit():
        return False

    choix = int(choix)

    if choix < 1 or choix > len(options):
        return False

    return True


def recuperer_choix_menu():
    message = creer_message_menu()
    choix = recuperer_choix_valide(message, MENU, message_erreur_choix)
    return choix


client = pymongo.MongoClient(os.getenv("MONGO_URL"))


def connecter_db():
    db = client["bdd"]
    return db


def main():
    db = connecter_db()
    while True:
        choix = recuperer_choix_menu()
        lancer_processus(choix, db)


def fermer_db():
    client.close()


def lancer_processus(choix, db):
    if choix == 1:
        lancer_jeu(db)
    elif choix == 2:
        afficher_leaderboard(db)
    elif choix == 3:
        fermer_db()
        print("Fermeture du programme")
        exit()
    else:
        print("Choix invalide")


#     2 : Afficher LeaderBoard (DB)
#       Recuperer les scores
#       Trier les scores
#       Recuperer les 3 plus grands scores [-3:-1]
#       Afficher les scores
#         pour score dans scores
#           Afficher score


def trier_scores(liste_scores):
    scores = sorted(liste_scores, key=lambda x: x["vague"], reverse=True)
    return scores


def afficher_scores(scores):
    for score in scores:
        print(f"{score['pseudo']} : {score['vague']}")
    sleep(0.5)


def recuperer_meilleurs_scores(liste_scores):
    scores = trier_scores(liste_scores)
    return scores[:NB_MEILLEURS_SCORES]


def recuperer_scores_db(db):
    return list(db.scores.find())


def afficher_leaderboard(db):
    scores_db = recuperer_scores_db(db)
    scores = recuperer_meilleurs_scores(scores_db)
    afficher_scores(scores)


def afficher_leaderboard_joueur(db, joueur):
    scores_db = recuperer_scores_db(db)
    scores_db.append(joueur)
    scores = recuperer_meilleurs_scores(scores_db)
    afficher_scores(scores)


main()
