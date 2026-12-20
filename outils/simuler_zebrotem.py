# Teste les règles du jeu Zébrotem en jouant des milliers de parties (rien à imprimer, juste du calcul).
# Mesure : durée d'une partie (en tours), avantage du premier joueur, tours sans pose, blocages, parties sans fin,
# et ce que gagne un joueur qui réfléchit face à des joueurs qui posent sans calculer.
# Usage : python -P outils/simuler_zebrotem.py            (les règles retenues, 2, 3 et 4 joueurs)
#         python -P outils/simuler_zebrotem.py --explorer (les variantes essayées avant de choisir)
# Licence MIT, SnowDiablo.
import argparse
import random
from itertools import product

FORMES = "RCT"            # rond, carré, triangle
SECONDES_PAR_TOUR = (15, 20)  # estimation, pas mesuré : un enfant pioche, choisit, pose

# Les règles retenues (fiches/zebrotem.md)
RETENU = {
    "main": 3,            # blocs devant soi au moment de jouer (2 entre deux tours)
    "etages": 4,          # le 4e étage finit le totem
    "but": 4,             # flocons pour gagner
    "zebre": True,        # pas deux blocs de la même couleur l'un sur l'autre
    "pioche": "avant",    # on pioche au début de son tour ("apres" : à la fin)
    "passe": "les2",      # si rien ne va : rendre un bloc ET retirer le haut d'un totem
                          # ("rend" : rendre un bloc seulement ; "retire" : retirer seulement)
}


def jeu_de_blocs():
    """Chaque bloc = (forme du trou, forme du plot, couleur) : 9 combinaisons x noir et blanc = 18 blocs."""
    return [(b, t, c) for b, t in product(FORMES, FORMES) for c in "NB"]


class Partie:
    def __init__(self, joueurs, regles, rng, bonus=None):
        """joueurs : liste de stratégies. bonus : blocs en plus par joueur (aide au plus jeune)."""
        self.r, self.rng, self.n, self.strat = regles, rng, len(joueurs), joueurs
        self.taille = [regles["main"] + b for b in (bonus or [0] * self.n)]
        self.pioche = jeu_de_blocs()
        rng.shuffle(self.pioche)
        self.totems = [[] for _ in FORMES]      # un totem par plot du socle
        debut = 1 if regles["pioche"] == "avant" else 0
        self.mains = [[self.pioche.pop() for _ in range(t - debut)] for t in self.taille]
        self.points = [0] * self.n
        self.tours = self.sans_pose = self.blocages = self.pioche_vide = 0

    def va(self, bloc, i):
        t = self.totems[i]
        if not t:                                # sur le socle : la forme seulement
            return bloc[0] == FORMES[i]
        return bloc[0] == t[-1][1] and not (self.r["zebre"] and bloc[2] == t[-1][2])

    def coups(self, j):
        return [(k, i) for k, b in enumerate(self.mains[j]) for i in range(3) if self.va(b, i)]

    def choisir(self, j, coups):
        s = self.strat[j]
        if s == "hasard":                        # pose n'importe quel bloc qui va, même sans voir qu'il peut gagner
            return self.rng.choice(coups)
        finit = [c for c in coups if len(self.totems[c[1]]) == self.r["etages"] - 1]
        if finit:                                # "gagne" et "malin" finissent un totem dès qu'ils le peuvent
            return self.rng.choice(finit)
        if s == "gagne":
            return self.rng.choice(coups)
        # "malin" : ne pas préparer un totem pour le joueur suivant (ses blocs sont visibles)
        suivant = self.mains[(j + 1) % self.n]

        def danger(c):
            k, i = c
            if len(self.totems[i]) != self.r["etages"] - 2:
                return 0
            b = self.mains[j][k]
            return sum(1 for x in suivant if x[0] == b[1] and not (self.r["zebre"] and x[2] == b[2]))
        mini = min(danger(c) for c in coups)
        return self.rng.choice([c for c in coups if danger(c) == mini])

    def completer(self, j):
        while len(self.mains[j]) < self.taille[j] and self.pioche:
            self.mains[j].append(self.pioche.pop(self.rng.randrange(len(self.pioche))))

    def jouer(self, max_tours=3000):
        j, passes, r = 0, 0, self.r
        while self.tours < max_tours:
            self.tours += 1
            if r["pioche"] == "avant":
                self.completer(j)
            coups = self.coups(j)
            if coups:
                passes = 0
                k, i = self.choisir(j, coups)
                self.totems[i].append(self.mains[j].pop(k))
                if len(self.totems[i]) == r["etages"]:
                    self.points[j] += 1
                    self.pioche += self.totems[i]
                    self.totems[i] = []
                    if self.points[j] == r["but"]:
                        return j
            else:
                self.sans_pose += 1
                passes += 1
                if r["passe"] in ("rend", "les2") and self.mains[j]:
                    self.pioche.append(self.mains[j].pop(self.rng.randrange(len(self.mains[j]))))
                pleins = [i for i in range(3) if self.totems[i]]
                if r["passe"] in ("retire", "les2") and pleins:
                    # le malin retire sur le plus haut totem (pour ne pas l'offrir), les autres au hasard
                    i = max(pleins, key=lambda x: len(self.totems[x])) if self.strat[j] == "malin" else self.rng.choice(pleins)
                    self.pioche.append(self.totems[i].pop())
                elif r["passe"] == "rend" and passes >= self.n:
                    # règle de secours de la variante "rend" : tout le monde a passé, on démonte le plus haut totem
                    self.blocages += 1
                    passes = 0
                    i = max(range(3), key=lambda x: len(self.totems[x]))
                    self.pioche += self.totems[i]
                    self.totems[i] = []
            if r["pioche"] == "apres":
                self.completer(j)
            if not self.pioche:
                self.pioche_vide += 1
            j = (j + 1) % self.n
        return None


def mesurer(joueurs, regles, parties=20000, graine=1, bonus=None):
    rng = random.Random(graine)
    gains, tours, sans, bloc, vide, infinies = [0] * len(joueurs), [], 0, 0, 0, 0
    for _ in range(parties):
        p = Partie(joueurs, regles, rng, bonus)
        g = p.jouer()
        if g is None:
            infinies += 1
        else:
            gains[g] += 1
        tours.append(p.tours); sans += p.sans_pose; bloc += p.blocages; vide += p.pioche_vide
    tours.sort()
    tot = sum(tours)
    moy = tot / parties
    return {"gains": [round(100 * g / parties, 1) for g in gains], "tours": round(moy, 1),
            "t10": tours[parties // 10], "t90": tours[parties * 9 // 10], "tmax": tours[-1],
            "minutes": tuple(round(moy * s / 60) for s in SECONDES_PAR_TOUR),
            "sans_pose": round(100 * sans / tot, 1), "blocages": round(bloc / parties, 3),
            "pioche_vide": round(100 * vide / tot, 1), "sans_fin": infinies}


def ligne(titre, d):
    print(f"{titre:44s} gains % {str(d['gains']):26s} tours {d['tours']:5.1f} (1 partie sur 10 sous {d['t10']}, 9 sur 10 sous {d['t90']}, "
          f"max {d['tmax']}) soit {d['minutes'][0]} à {d['minutes'][1]} min ; tours sans pose {d['sans_pose']} % ; "
          f"blocages par partie {d['blocages']} ; pioche vide {d['pioche_vide']} % des tours ; parties sans fin {d['sans_fin']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--explorer", action="store_true")
    ap.add_argument("--parties", type=int, default=20000)
    a = ap.parse_args()
    G, M, H = "gagne", "malin", "hasard"
    if a.explorer:
        n = min(a.parties, 6000)
        for titre, change in (("retenu", {}), ("pioche à la fin du tour", {"pioche": "apres"}),
                              ("passe = rendre un bloc seulement", {"passe": "rend"}),
                              ("passe = retirer un étage seulement", {"passe": "retire"}),
                              ("sans la règle du zèbre", {"zebre": False}),
                              ("premier à 3 flocons", {"but": 3}), ("premier à 5 flocons", {"but": 5}),
                              ("totems de 3 étages", {"etages": 3}), ("totems de 5 étages", {"etages": 5}),
                              ("4 blocs au lieu de 3", {"main": 4})):
            r = dict(RETENU, **change)
            print(f"--- {titre} {change}")
            for js in ([G] * 2, [G] * 3, [G] * 4, [M, G, G], [M] * 4):
                ligne("  " + "/".join(js), mesurer(js, r, n))
    else:
        r = RETENU
        print("Règles retenues :", r)
        for nom, s in (("finit un totem s'il peut", G), ("malins", M), ("au hasard", H)):
            for n in (2, 3, 4):
                ligne(f"{n} joueurs, tous {nom}", mesurer([s] * n, r, a.parties))
        print("Un joueur qui réfléchit (malin) contre des joueurs qui posent sans calculer :")
        ligne("3 j : malin, puis 2 'finit s'il peut'", mesurer([M, G, G], r, a.parties))
        ligne("3 j : 2 malins, puis 1 'finit s'il peut'", mesurer([M, M, G], r, a.parties))
        ligne("3 j : malin, hasard, 'finit s'il peut'", mesurer([M, H, G], r, a.parties))
        print("Aide au plus jeune : il garde 1 bloc de plus (placé juste après le malin) :")
        ligne("3 j : malin, jeune +1 bloc, 'finit'", mesurer([M, G, G], r, a.parties, bonus=[0, 1, 0]))
        ligne("3 j : 2 malins, jeune +1 bloc", mesurer([M, M, G], r, a.parties, bonus=[0, 0, 1]))
        ligne("3 j : tous pareils, un a +1 bloc", mesurer([G, G, G], r, a.parties, bonus=[0, 1, 0]))
        ligne("2 j : malin contre jeune +1 bloc", mesurer([M, G], r, a.parties, bonus=[0, 1]))
