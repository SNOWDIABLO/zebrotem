# Zébrotem : jeu de société à imprimer (PLA noir et PLA blanc, sans supports). Règles : voir la fiche ou le README du jeu.
# 18 blocs qui s'empilent en totems : sous chaque bloc un trou (rond, carré ou triangle), dessus un plot.
# Le corps du bloc a la forme de son trou. Un bloc ne se pose que si son trou a la forme du plot du dessous.
#   python -P modeles/zebrotem.py              -> tous les STL dans stl/ + le contrôle des emboîtements
#   python -P modeles/zebrotem.py --verifier   -> le contrôle seul (aucun fichier écrit)
# Licence MIT, SnowDiablo.
import argparse
import math
from pathlib import Path

import cadquery as cq
import numpy as np

SORTIE = Path(__file__).resolve().parent.parent / "stl"
FORMES = "RCT"                       # rond, carré, triangle
NOMS = {"R": "rond", "C": "carre", "T": "triangle"}

# --- Emboîtement (toutes les cotes sont choisies ; le jeu est à confirmer avec les 3 blocs d'essai) ---
JEU = 0.35          # mm par côté entre plot et trou : large, pour qu'un enfant de 5 ans empile sans forcer
PLOT_H = 5.0        # hauteur du plot (25 couches)
PLOT_CHANF = 1.2    # chanfrein en haut du plot : il guide l'entrée
TROU_DROIT = 4.0    # le trou a des murs droits sur 4 mm (c'est eux qui tiennent le plot)...
TROU_TOIT = 2.6     # ...puis un toit à 45° sur 2,6 mm : le pont du plafond fait 14,7 mm au plus, et il reste
                    # 1,6 mm d'air au-dessus du plot si le pont pend un peu
BAS_CHANF = 0.6     # chanfrein de la base et de l'entrée du trou : absorbe la « patte d'éléphant »
# plots : demi-taille (rayon, demi-côté, rayon du cercle inscrit) et rayon des coins
PLOT = {"R": (9.1, 0.0), "C": (7.8, 1.5), "T": (6.5, 1.5)}

# --- Blocs ---
CORPS_H = 15.0      # hauteur d'un étage (75 couches)
CORPS = {"R": (17.0, 0.0), "C": (15.5, 5.0), "T": (12.7, 6.0)}   # Ø 34, carré de 31, triangle de 44 de côté
HAUT_CONGE = 1.0    # arête du dessus arrondie
GRAV = 0.8          # profondeur du visage gravé sur la face avant (-Y)
OEIL = 5.4          # largeur d'un œil (il a la forme du plot du bloc)
OEIL_X, OEIL_Z = 6.3, 9.7
BOUCHE_R, BOUCHE_EP, BOUCHE_Z, BOUCHE_ANGLE = 7.0, 2.0, 4.6, 40.0   # sourire : arc de rayon 7, épais de 2, bas de l'arc à z=4,6

# --- Socle (les 3 plots de départ) et flocons (les points) ---
SOCLE_R = 62.0      # disque Ø 124
SOCLE_EP = 4.0
SOCLE_PLOTS_R = 34.0   # les 3 plots sur un cercle de rayon 34 : 58,9 mm entre deux totems
FLOCON_D = 42.0     # jeton de victoire : 38 mm pour passer dans un trou rond, le gabarit « petites pièces » fait Ø 31,7 (grossi le 20/12, jouet d'enfant)
FLOCON_EP = 4.0
FLOCON_BRAS = 9.0   # bras plus larges = plus solides (un bras cassé ferait une petite pièce)
NB_FLOCONS = 13     # 4 joueurs : 3 + 3 + 3 + 4

# --- Boîte ronde : le socle lui sert de couvercle (posé sur un rebord, tenu par son poids) ---
BOITE_JEU = 0.5     # autour du socle : large, un cylindre fin peut sortir un peu ovale
BOITE_MUR = 1.65    # 4 traits de buse qui se touchent (à 1,4 : 2 parois et un comblement ; à 1,8 : 4 traits et un fil de comblement)
BOITE_FOND = 1.2
BOITE_DEDANS_H = 61.0   # 6 piles de 3 blocs, même mal emboîtées (60 mm), et les 13 flocons (52 mm) au milieu
REBORD = 3.0        # anneau à 45° sous le couvercle : s'imprime sans support
REBORD_NEZ = 0.8    # son bord intérieur est droit sur 0,8 mm : pas de lame fine là où passent les doigts
PRISE_R, PRISE_P = 10.0, 7.0   # 2 encoches rondes (rayon 10, profondes de 7) dans le haut du mur : un doigt passe sous le couvercle
RANGE_R = 41.0      # les 6 piles sont rangées sur un cercle de ce rayon

# --- Plateaux d'impression ---
PAS = 40.0          # écart entre deux blocs sur le plateau (3,6 mm libres au plus serré)
ESSAI = (("R", "C"), ("C", "T"), ("T", "R"))   # 3 vrais blocs qui testent les 3 formes d'emboîtement
ESSAI_BLANC = ("T", "T")   # 1 bloc blanc imprimé seul : en jeu, un bloc noir se pose toujours sur un blanc (autre filament)


def prisme(forme, taille, coin, haut):
    """Prisme droit posé sur z=0. taille = rayon (R), demi-côté (C) ou rayon du cercle inscrit (T).
    Le triangle a un côté plat vers l'avant (-Y) et une pointe vers l'arrière."""
    w = cq.Workplane("XY")
    if forme == "R":
        return w.circle(taille).extrude(haut)
    if forme == "C":
        p = w.rect(2 * taille, 2 * taille).extrude(haut)
    else:
        pts = [(2 * taille * math.cos(math.radians(a)), 2 * taille * math.sin(math.radians(a))) for a in (90, 210, 330)]
        p = w.polyline(pts).close().extrude(haut)
    return p.edges("|Z").fillet(coin) if coin > 0 else p


def profil(forme, taille, coin, z):
    """Le contour fermé d'un prisme, à la hauteur z."""
    return prisme(forme, taille, coin, 1.0).faces(">Z").wires().val().translate((0, 0, z - 1.0))


def plot(forme, z=0.0):
    """Plot droit, puis rétréci de PLOT_CHANF sur le haut (pente à 45° qui guide l'entrée).
    Les coins gardent leur rayon jusqu'en haut : avec un simple chanfrein il ne restait que 0,3 mm de rayon."""
    t, c = PLOT[forme]
    bas = prisme(forme, t, c, PLOT_H - PLOT_CHANF)
    haut = cq.Solid.makeLoft([profil(forme, t, c, PLOT_H - PLOT_CHANF), profil(forme, t - PLOT_CHANF, c, PLOT_H)], True)
    return bas.union(cq.Workplane(obj=haut)).translate((0, 0, z))


def trou(forme):
    """Le creux sous un bloc : murs droits, puis toit à 45° fait de marches d'une couche (0,2 mm), comme à l'impression."""
    t, c = PLOT[forme]
    creux = prisme(forme, t + JEU, c + JEU, TROU_DROIT)
    for k in range(1, round(TROU_TOIT / 0.2) + 1):
        r = c + JEU - 0.2 * k
        creux = creux.union(prisme(forme, t + JEU - 0.2 * k, r if r >= 0.3 else 0, 0.2).translate((0, 0, TROU_DROIT + 0.2 * (k - 1))))
    return creux


def visage(forme_corps, forme_plot):
    """Yeux (de la forme du plot) et bouche, gravés de GRAV sur la face avant."""
    t, c = CORPS[forme_corps]
    peau = prisme(forme_corps, t, c, CORPS_H).cut(prisme(forme_corps, t - GRAV, max(c - GRAV, 0), CORPS_H))
    plan = cq.Workplane("XZ")           # la normale de ce plan est -Y : on extrude vers l'arrière avec une valeur négative
    outils = None
    for sx in (-1, 1):
        w = plan.center(sx * OEIL_X, OEIL_Z)
        if forme_plot == "R":
            o = w.circle(OEIL / 2)
        elif forme_plot == "C":
            o = w.rect(OEIL * 0.9, OEIL * 0.9)
        else:
            r = OEIL * 0.62
            o = w.polyline([(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)) - 0.4) for a in (90, 210, 330)]).close()
        o = o.extrude(-40)              # de y=0 vers y=+40 ... on recentre ensuite sur l'avant
        outils = o if outils is None else outils.union(o)
    zc = BOUCHE_Z + BOUCHE_R                # centre de l'arc du sourire

    def pt(r, ang):
        return (r * math.sin(math.radians(ang)), zc - r * math.cos(math.radians(ang)))
    r1, r2 = BOUCHE_R - BOUCHE_EP / 2, BOUCHE_R + BOUCHE_EP / 2
    sourire = (plan.moveTo(*pt(r2, -BOUCHE_ANGLE)).threePointArc(pt(r2, 0), pt(r2, BOUCHE_ANGLE))
               .lineTo(*pt(r1, BOUCHE_ANGLE)).threePointArc(pt(r1, 0), pt(r1, -BOUCHE_ANGLE)).close())
    outils = outils.union(sourire.extrude(-40))
    outils = outils.translate((0, -40, 0))   # l'outil couvre y de -40 à 0 : la moitié avant seulement
    return outils.intersect(peau)


def bloc(forme_trou, forme_plot):
    """Un bloc : corps de la forme de son trou, plot dessus, visage devant."""
    t, c = CORPS[forme_trou]
    b = prisme(forme_trou, t, c, CORPS_H).faces(">Z").edges().fillet(HAUT_CONGE)
    b = b.cut(trou(forme_trou))
    b = b.faces("<Z").edges().chamfer(BAS_CHANF)       # le tour de la base et l'entrée du trou
    b = b.cut(visage(forme_trou, forme_plot))
    return b.union(plot(forme_plot, CORPS_H))


def socle():
    s = cq.Workplane("XY").circle(SOCLE_R).extrude(SOCLE_EP)
    s = s.faces(">Z").edges().fillet(HAUT_CONGE).faces("<Z").edges().chamfer(BAS_CHANF)
    for f, (x, y) in zip(FORMES, places_socle()):
        s = s.union(plot(f, SOCLE_EP).translate((x, y, 0)))
    return s


def places_socle():
    return [(SOCLE_PLOTS_R * math.cos(math.radians(a)), SOCLE_PLOTS_R * math.sin(math.radians(a))) for a in (90, 210, 330)]


def flocon():
    """Jeton de victoire : étoile à 6 bras ronds, épaisse, sans pointe."""
    r = FLOCON_D / 2
    f = cq.Workplane("XY").circle(r * 0.62).extrude(FLOCON_EP)
    for i in range(3):
        f = f.union(cq.Workplane("XY").slot2D(FLOCON_D, FLOCON_BRAS, 60 * i).extrude(FLOCON_EP))
    f = f.edges("|Z").fillet(1.2)
    return f.faces(">Z").edges().chamfer(0.6).faces("<Z").edges().chamfer(BAS_CHANF)


def boite():
    ri = SOCLE_R + BOITE_JEU
    re = ri + BOITE_MUR
    zl = BOITE_FOND + BOITE_DEDANS_H            # dessus du rebord = dessous du couvercle
    h = zl + SOCLE_EP                           # le couvercle arrive à ras du bord
    b = cq.Workplane("XY").circle(re).extrude(h).faces("<Z").edges().chamfer(BAS_CHANF)
    b = b.cut(cq.Workplane("XY").workplane(offset=BOITE_FOND).circle(ri).extrude(h))
    rebord = (cq.Workplane("XZ").polyline([(ri, zl - REBORD - REBORD_NEZ), (ri - REBORD, zl - REBORD_NEZ), (ri - REBORD, zl), (ri, zl)])
              .close().revolve(360, (0, 0, 0), (0, 1, 0)))
    b = b.union(rebord).faces(">Z").edges().chamfer(0.4)
    # les 2 encoches : un rond couché en travers du mur, évasé de 0,5 mm à 45° sur les deux faces du mur (pas d'arête vive)
    ev, d = 0.5, BOITE_MUR / 2 - 0.5
    r = PRISE_R
    outil = (cq.Workplane("XY").polyline([(-9, 0), (-9, r + ev), (-d - ev, r + ev), (-d, r), (d, r), (d + ev, r + ev), (9, r + ev), (9, 0)])
             .close().revolve(360, (0, 0, 0), (1, 0, 0)))
    for s in (-1, 1):
        b = b.cut(outil.translate((s * (ri + BOITE_MUR / 2), 0, h + PRISE_R - PRISE_P)))
    return b


def grille(pieces, colonnes, pas_x, pas_y=None, origine=(0.0, 0.0)):
    """Pièces rangées en grille (le coin haut gauche de la grille est à l'origine), chacune déplacée, pas fusionnée."""
    pas_y = pas_y or pas_x
    return [p.translate((origine[0] + (k % colonnes) * pas_x, origine[1] - (k // colonnes) * pas_y, 0))
            for k, p in enumerate(pieces)]


def ensemble(pieces):
    """Plusieurs pièces séparées dans un seul fichier, recentré sur l'origine."""
    c = cq.Compound.makeCompound([p.val() if isinstance(p, cq.Workplane) else p for p in pieces])
    bb = c.BoundingBox()
    return c.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, 0))


def rangement(blocs):
    """Tout le jeu rangé dans la boîte : 6 piles de 3 blocs autour, les flocons au milieu. Rend (pièces, boîte)."""
    # un ordre où chaque bloc s'emboîte sur celui du dessous, par piles de 3
    piles = [[("R", "R"), ("R", "C"), ("C", "C")], [("C", "T"), ("T", "T"), ("T", "R")], [("R", "T"), ("T", "C"), ("C", "R")]] * 2
    pieces = []
    for k, pile in enumerate(piles):
        a = math.radians(60 * k)
        for etage, cle in enumerate(pile):
            pieces.append(blocs[cle].translate((RANGE_R * math.cos(a), RANGE_R * math.sin(a), BOITE_FOND + etage * CORPS_H)))
    f = flocon()
    pieces += [f.translate((0, 0, BOITE_FOND + k * FLOCON_EP)) for k in range(NB_FLOCONS)]
    return pieces


# ---------- Contrôle des emboîtements, par le calcul ----------
def contour(forme, taille, coin, n=720):
    """Points du contour d'un profil (convexe)."""
    if forme == "R":
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        return np.c_[taille * np.cos(a), taille * np.sin(a)]
    if forme == "C":
        coins = [(taille - coin) * np.array(s) for s in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    else:
        coins = [2 * (taille - coin) * np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) for a in (90, 210, 330)]
    a = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    cercle = np.c_[np.cos(a), np.sin(a)] * coin
    return np.concatenate([c + cercle for c in coins])   # l'enveloppe convexe de ces points = le profil arrondi


def marge(plot_f, trou_f, pas_angle=1.0):
    """Jeu par côté le plus grand qu'on puisse trouver en tournant et en déplaçant le plot dans le trou.
    Positif : le plot entre (avec ce jeu). Négatif : il ne peut pas entrer, il manque ce nombre de mm."""
    dirs = np.linspace(0, 2 * np.pi, 360, endpoint=False)
    N = np.c_[np.cos(dirs), np.sin(dirs)]
    tt, ct = PLOT[trou_f]
    h_trou = (contour(trou_f, tt + JEU, ct + JEU) @ N.T).max(0)
    tp, cp = PLOT[plot_f]
    P = contour(plot_f, tp, cp)
    g = np.linspace(-3, 3, 61)
    T = np.array([(x, y) for x in g for y in g])
    mieux = -1e9
    for ang in np.arange(0, 120 if plot_f != "C" else 90, pas_angle):
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        h_plot = ((P @ np.array([[c, s], [-s, c]])) @ N.T).max(0)
        libre = (h_trou - h_plot)[None, :] - T @ N.T      # pour chaque déplacement, le jeu dans chaque direction
        mieux = max(mieux, libre.min(1).max())
    return mieux


def verifier():
    ok = True
    print("Emboîtements (jeu par côté, mm) : le plot en ligne, le trou en colonne")
    print("            " + "".join(f"trou {NOMS[t]:10s}" for t in FORMES))
    for p in FORMES:
        cases = []
        for t in FORMES:
            m = marge(p, t)
            bon = (m > 0.2) if p == t else (m < -0.6)
            ok &= bon
            cases.append(f"{m:+5.2f} {'entre' if m > 0 else 'bloque':7s}{'' if bon else ' !!'}")
        print(f"plot {NOMS[p]:8s}" + "   ".join(cases))
    # le plot tient-il sur chaque corps, et reste-t-il de la matière autour du trou ?
    for c in FORMES:
        tc, cc = CORPS[c]
        dedans = min(marge_dans(p, c) for p in FORMES)
        mur = (tc - PLOT[c][0] - JEU)
        print(f"corps {NOMS[c]:8s}: mur autour du trou {mur:.1f} mm, bord libre autour du plus gros plot {dedans:.1f} mm")
        ok &= mur >= 4 and dedans >= 2
    d = SOCLE_PLOTS_R * math.sqrt(3)
    large = max(np.linalg.norm(contour(f, *CORPS[f]), axis=1).max() for f in FORMES)
    print(f"socle : {d:.1f} mm entre deux plots, le bloc le plus large dépasse de {large:.1f} mm de son axe : "
          f"{d - 2 * large:.1f} mm libres entre deux totems, {SOCLE_R - SOCLE_PLOTS_R - large:.1f} mm jusqu'au bord")
    ok &= d - 2 * large >= 15
    for f in FORMES:
        t = PLOT[f][0] + JEU - TROU_TOIT
        pont = {"R": 2 * t, "C": 2 * t, "T": 2 * math.sqrt(3) * t}[f]
        print(f"trou {NOMS[f]:8s}: pont du plafond {pont:.1f} mm, air au-dessus du plot {TROU_DROIT + TROU_TOIT - PLOT_H:.1f} mm, "
              f"jeu le plus faible entre le toit et le chanfrein du plot {JEU - (PLOT_H - TROU_DROIT) + PLOT_CHANF:.2f} mm")
        ok &= pont <= 15.0
    print(f"un étage = {CORPS_H:.0f} mm ; totem fini (4 étages sur le socle) = {SOCLE_EP + 4 * CORPS_H + PLOT_H:.0f} mm de haut")
    # les vraies pièces posées les unes sur les autres : aucun volume ne doit se recouper
    blocs = {(t, p): bloc(t, p) for t in FORMES for p in FORMES}
    pire = 0.0
    for (t, p), b in blocs.items():
        dessus = blocs[(p, "R")].translate((0, 0, CORPS_H))
        pire = max(pire, b.intersect(dessus).val().Volume())
    s = socle()
    for f, (x, y) in zip(FORMES, places_socle()):
        pire = max(pire, s.intersect(blocs[(f, f)].translate((x, y, SOCLE_EP))).val().Volume())
    print(f"blocs empilés (9 cas) et blocs sur le socle (3 cas) : volume en conflit {pire:.3f} mm3")
    ok &= pire < 0.01
    bo = boite()
    couvercle = s.translate((0, 0, BOITE_FOND + BOITE_DEDANS_H))
    v1 = bo.intersect(couvercle).val().Volume()
    range_ = rangement(blocs)
    v2 = sum(bo.intersect(p).val().Volume() + couvercle.intersect(p).val().Volume() for p in range_)
    v3 = 0.0
    for i in range(0, 18, 3):                    # piles voisines (le bas de chaque pile suffit : même contour sur la hauteur)
        for j in range(i + 3, 18, 3):
            for a in range_[i:i + 3]:
                for b in range_[j:j + 3]:
                    v3 += a.intersect(b).val().Volume()
    v3 += sum(range_[18].intersect(b).val().Volume() for b in range_[:18])
    haut = max(p.val().BoundingBox().zmax for p in range_)
    print(f"boîte : couvercle {v1:.3f} mm3, jeu rangé contre la boîte et le couvercle {v2:.3f} mm3, piles entre elles {v3:.3f} mm3 ; "
          f"le rangement monte à {haut:.1f} mm, le couvercle est à {BOITE_FOND + BOITE_DEDANS_H:.1f} mm")
    ok &= max(v1, v2, v3) < 0.01
    pile = 3 * CORPS_H + PLOT_H + 2 * PLOT_H        # 3 blocs dont aucun n'est emboîté : chacun reste perché sur le plot du dessous
    print(f"boîte : une pile de 3 blocs mal emboîtés monte à {pile:.0f} mm pour {BOITE_DEDANS_H:.0f} mm de place ; "
          f"le couvercle porte sur {SOCLE_R - (SOCLE_R + BOITE_JEU - REBORD):.1f} mm de rebord tout autour")
    ok &= pile <= BOITE_DEDANS_H
    print("CONTRÔLE :", "tout est bon" if ok else "À REVOIR")
    return ok


def marge_dans(plot_f, corps_f):
    """Distance minimale entre le bord du plot et le bord du corps qui le porte (plot centré, même sens)."""
    dirs = np.linspace(0, 2 * np.pi, 360, endpoint=False)
    N = np.c_[np.cos(dirs), np.sin(dirs)]
    return ((contour(corps_f, *CORPS[corps_f]) @ N.T).max(0) - (contour(plot_f, *PLOT[plot_f]) @ N.T).max(0)).min()


def scene(blocs):
    """Le jeu en cours de partie, pour l'image : pièces noires d'un côté, blanches de l'autre."""
    noir, blanc = [socle()], []
    totems = [[("R", "C", "N"), ("C", "T", "B"), ("T", "R", "N"), ("R", "T", "B")],     # derrière : 4 étages, il est gagné
              [("C", "C", "B"), ("C", "R", "N")],
              [("T", "T", "N"), ("T", "C", "B"), ("C", "C", "N")]]
    for (x, y), totem in zip(places_socle(), totems):
        for k, (t, p, c) in enumerate(totem):
            (noir if c == "N" else blanc).append(blocs[(t, p)].translate((x, y, SOCLE_EP + k * CORPS_H)))
    devant = [(("R", "R", "B"), (-30, -104)), (("T", "R", "B"), (14, -108)),      # les blocs d'un joueur
              (("R", "R", "N"), (100, -62)), (("C", "T", "N"), (118, -22)),       # ceux d'un autre
              (("R", "T", "N"), (-112, -40)), (("T", "T", "B"), (-116, 6))]       # et du troisième
    for (t, p, c), (x, y) in devant:
        (noir if c == "N" else blanc).append(blocs[(t, p)].translate((x, y, 0)))
    f = flocon()
    for k, (x, y) in enumerate([(62, -112), (62, -112), (150, -78), (-150, -84)]):   # les flocons déjà gagnés
        z = FLOCON_EP if k == 1 else 0
        blanc.append(f.translate((x, y, z)))
    blanc.append(boite().translate((150, 110, 0)))                                 # la boîte sert de pioche
    for (t, p, c), (x, y, z) in [(("T", "C", "N"), (128, 110, BOITE_FOND)), (("R", "C", "B"), (172, 122, BOITE_FOND)),
                                 (("C", "R", "B"), (160, 84, BOITE_FOND))]:
        (noir if c == "N" else blanc).append(blocs[(t, p)].translate((x, y, z)))
    return noir, blanc


def exporter(forme, nom, dossier=SORTIE):
    forme = ensemble([forme]) if isinstance(forme, cq.Workplane) else forme
    dossier.mkdir(parents=True, exist_ok=True)
    cq.exporters.export(forme, str(dossier / f"{nom}.stl"), tolerance=0.03, angularTolerance=0.1)
    pts = np.array([(v.x, v.y, v.z) for v in forme.tessellate(0.03, 0.1)[0]])   # la taille vraie, mesurée sur le maillage
    dx, dy, dz = pts.max(0) - pts.min(0)                                       # (la boîte englobante d'OCC déborde sur les plots)
    print(f"{nom}: {dx:.1f} x {dy:.1f} x {dz:.1f} mm, {sum(x.Volume() for x in forme.Solids()) / 1000:.1f} cm3, "
          f"solides={len(forme.Solids())}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verifier", action="store_true", help="le contrôle seul")
    ap.add_argument("--seul", help="refaire une seule pièce : socle, flocon, boite, ou un bloc comme bloc_rond_carre (trou_plot)")
    ap.add_argument("--images", action="store_true", help="écrire aussi les pièces posées pour les images (sorties/zebrotem_scene/)")
    a = ap.parse_args()
    blocs = {(t, p): bloc(t, p) for t in FORMES for p in FORMES}
    if a.seul:
        cles = {f"bloc_{NOMS[t]}_{NOMS[p]}": b for (t, p), b in blocs.items()}
        cles.update(socle=socle(), flocon=flocon(), boite=boite())
        exporter(cles[a.seul], f"zebrotem_{a.seul}")
        raise SystemExit(0)
    bon = verifier()
    if a.verifier:
        raise SystemExit(0 if bon else 1)
    # 1) essai d'ajustement : 3 vrais blocs, à imprimer en noir d'abord (rond>carré, carré>triangle, triangle>rond)
    exporter(ensemble(grille([blocs[k] for k in ESSAI], 3, PAS)), "zebrotem_essai_x3")
    # 2) plateau noir : les 6 autres blocs + le socle
    reste = [b for k, b in blocs.items() if k not in ESSAI]
    exporter(ensemble(grille(reste, 3, PAS) + [socle().translate((PAS, PAS / 2 + 6 + SOCLE_R + 18, 0))]), "zebrotem_plateau_noir")
    # 3) essai blanc : 1 bloc, pour essayer le PLA blanc sur les blocs noirs avant le grand plateau
    exporter(blocs[ESSAI_BLANC], "zebrotem_essai_blanc")
    # 4) plateau blanc : les 8 autres blocs + les 13 flocons (5 mm entre deux flocons)
    flocons = grille([flocon()] * NB_FLOCONS, 5, FLOCON_D + 5, FLOCON_D * 0.866 + 5, origine=(PAS - 2 * (FLOCON_D + 5), -2 * PAS - 37))
    exporter(ensemble(grille([b for k, b in blocs.items() if k != ESSAI_BLANC], 3, PAS) + flocons), "zebrotem_plateau_blanc")
    # 5) la boîte (blanche), dont le socle est le couvercle
    exporter(boite(), "zebrotem_boite")
    if a.images:
        dossier = SORTIE.parent / "sorties" / "zebrotem_scene"
        noir, blanc = scene(blocs)
        exporter(cq.Compound.makeCompound([p.val() for p in noir]), "scene_noir", dossier)
        exporter(cq.Compound.makeCompound([p.val() for p in blanc]), "scene_blanc", dossier)
        rg = rangement(blocs)
        exporter(cq.Compound.makeCompound([p.val() for k, p in enumerate(rg[:18]) if k // 9 == 0]), "range_noir", dossier)
        exporter(cq.Compound.makeCompound([p.val() for k, p in enumerate(rg) if k >= 9] + [boite().val()]), "range_blanc", dossier)
        for (t, p), b in blocs.items():
            exporter(b, f"bloc_{NOMS[t]}_{NOMS[p]}", dossier)
        exporter(socle(), "socle", dossier)
        exporter(flocon(), "flocon", dossier)
        exporter(ensemble([boite(), socle().translate((0, 0, BOITE_FOND + BOITE_DEDANS_H + 30))]), "boite_couvercle", dossier)
