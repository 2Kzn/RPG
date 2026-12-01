#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A MALDIÇÃO DA ESTRADA CINZENTA - RPG em janela (Tkinter) - COM NARRADOR DE VOZ

Como jogar:
  - Tela cheia: o jogo abre em tela cheia. F11 alterna tela cheia/janela; Esc sai da tela cheia.
  - Narrador: a voz lê a história. Tecla N (ou clique em 'Narrador') liga/desliga.
  - Menu: setas ← → (ou clique) para escolher o herói; Enter / "Pressione start" para começar.
  - Jogo: clique nos botões ou use as teclas 1, 2, 3, 4. Enter/Espaço/clique pulam a digitação do texto.
  - Combate: dado de 1 a 6. 1-3 = você perde a rodada (o inimigo ataca). 4-6 = você acerta.
"""
import os
import re
import shutil
import subprocess
import sys
import threading
import types
import tkinter as tk
import random

W, H = 1000, 650
S = 0.7  # escala do menu (a arte foi desenhada em 1424x924)

F_TITLE = ("Courier New", 26, "bold")
F_TXT = ("Courier New", 13, "bold")
F_BTN = ("Courier New", 11, "bold")
F_HUD = ("Courier New", 11, "bold")
F_BIG = ("Courier New", 34, "bold")

SKIN = "#f0b27a"
GOLD = "#f0c040"
DARK = "#1a1a2a"

# ----------------------------------------------------------------------------
# Desenho "pixel art" por retângulos / polígonos
#   ("r",x,y,w,h,cor)  ("o",x,y,w,h,cor)  ("p",[(x,y),...],cor)
#   ("l",x1,y1,x2,y2,larg,cor)  ("s",[(x,y),...],larg,cor)  (linha suave)
# ----------------------------------------------------------------------------
def ops_draw(cv, ops, ax, ay, k, tag):
    for op in ops:
        t = op[0]
        if t in ("r", "o"):
            _, x, y, w, h, c = op
            f = cv.create_rectangle if t == "r" else cv.create_oval
            f(ax + x * k, ay + y * k, ax + (x + w) * k, ay + (y + h) * k,
              fill=c, outline="", tags=tag)
        elif t == "p":
            pts = []
            for x, y in op[1]:
                pts += [ax + x * k, ay + y * k]
            cv.create_polygon(pts, fill=op[2], outline="", tags=tag)
        elif t == "l":
            _, x1, y1, x2, y2, w, c = op
            cv.create_line(ax + x1 * k, ay + y1 * k, ax + x2 * k, ay + y2 * k,
                           width=max(1, w * k), fill=c, tags=tag)
        elif t == "s":
            pts = []
            for x, y in op[1]:
                pts += [ax + x * k, ay + y * k]
            cv.create_line(pts, width=max(1, op[2] * k), fill=op[3], smooth=True, tags=tag)


SPR_GUERREIRO = [
    ("r", 141, 668, 152, 12, "#0d0b1e"),
    ("r", 177, 588, 40, 60, "#4a3a6a"), ("r", 225, 588, 40, 60, "#4a3a6a"),
    ("r", 169, 648, 48, 28, "#3a2a2a"), ("r", 225, 648, 48, 28, "#3a2a2a"),
    ("r", 137, 448, 150, 124, "#9aa0ae"),
    ("r", 133, 436, 48, 48, "#c8ccd8"), ("r", 261, 436, 32, 48, "#c8ccd8"),
    ("r", 205, 476, 24, 44, "#d83a3a"),
    ("r", 165, 568, 104, 20, "#6b4a2a"), ("r", 207, 572, 20, 12, GOLD),
    ("r", 147, 564, 18, 26, SKIN),
    ("r", 173, 324, 88, 60, "#c8ccd8"), ("r", 205, 288, 24, 36, "#d83a3a"),
    ("r", 181, 384, 72, 52, SKIN), ("r", 211, 384, 12, 28, "#c8ccd8"),
    ("r", 193, 392, 16, 12, DARK), ("r", 225, 392, 16, 12, DARK),
    ("r", 285, 336, 16, 212, "#f4f4ff"), ("p", [(285, 336), (301, 336), (293, 308)], "#f4f4ff"),
    ("r", 269, 548, 48, 16, GOLD), ("r", 285, 564, 16, 36, "#6b4a2a"),
    ("r", 82, 489, 66, 110, GOLD), ("r", 89, 496, 52, 96, "#2a6fd0"),
    ("r", 93, 532, 44, 12, GOLD), ("r", 109, 504, 12, 80, GOLD),
]

SPR_ARQUEIRO = [
    ("r", 487, 668, 152, 12, "#0d0b1e"),
    ("r", 527, 580, 24, 70, "#6b4a2a"), ("r", 575, 580, 24, 70, "#6b4a2a"),
    ("r", 523, 644, 36, 32, "#4a3220"), ("r", 567, 644, 36, 32, "#4a3220"),
    ("r", 519, 440, 112, 124, "#3fae6a"),
    ("r", 519, 556, 112, 24, "#6b4a2a"), ("r", 555, 558, 16, 12, GOLD),
    ("r", 511, 312, 104, 128, "#2e8b57"), ("r", 553, 440, 20, 60, "#2e8b57"),
    ("r", 535, 360, 72, 60, SKIN),
    ("r", 545, 380, 10, 10, DARK), ("r", 571, 380, 10, 10, DARK),
    ("s", [(460, 322), (412, 490), (460, 660)], 7, "#8a5a2a"),
    ("l", 459, 324, 459, 660, 2, "#e8e8f0"),
    ("r", 467, 464, 52, 28, "#3fae6a"),
    ("r", 419, 474, 112, 12, "#d8c8a0"),
    ("p", [(403, 478), (427, 462), (427, 490)], "#a0a4b0"),
    ("r", 447, 462, 20, 28, SKIN), ("r", 607, 540, 24, 28, SKIN),
]

SPR_LADINO = [
    ("r", 801, 668, 152, 12, "#0d0b1e"),
    ("r", 833, 556, 88, 88, "#251c33"),
    ("r", 837, 644, 36, 32, "#15101f"), ("r", 881, 644, 36, 32, "#15101f"),
    ("r", 817, 440, 120, 116, "#5b3f90"),
    ("r", 801, 484, 28, 60, "#4a2f78"), ("r", 929, 484, 28, 60, "#4a2f78"),
    ("l", 838, 446, 914, 552, 16, "#8a5a2a"),
    ("r", 869, 558, 16, 12, GOLD),
    ("p", [(833, 308), (921, 308), (929, 440), (825, 440)], "#4a2f78"),
    ("r", 849, 364, 56, 32, SKIN), ("r", 849, 396, 56, 36, DARK),
    ("r", 857, 372, 14, 12, GOLD), ("r", 883, 372, 14, 12, GOLD),
    ("r", 789, 436, 12, 104, "#f4f4ff"), ("p", [(789, 436), (801, 436), (795, 420)], "#f4f4ff"),
    ("r", 781, 540, 28, 10, GOLD), ("r", 789, 550, 12, 24, SKIN),
    ("r", 953, 436, 12, 104, "#f4f4ff"), ("p", [(953, 436), (965, 436), (959, 420)], "#f4f4ff"),
    ("r", 945, 540, 28, 10, GOLD), ("r", 953, 550, 12, 24, SKIN),
]

SPR_MAGO = [
    ("r", 1123, 668, 152, 12, "#0d0b1e"),
    ("p", [(1147, 432), (1251, 432), (1275, 652), (1123, 652)], "#5a4ae0"),
    ("r", 1193, 540, 12, 112, "#3a2aa0"),
    ("r", 1147, 520, 104, 16, "#e09a3a"),
    ("r", 1111, 468, 60, 26, "#5a4ae0"), ("r", 1227, 468, 72, 26, "#5a4ae0"),
    ("r", 1087, 464, 24, 32, SKIN), ("r", 1295, 466, 20, 32, SKIN),
    ("r", 1123, 652, 152, 16, GOLD),
    ("r", 1299, 282, 12, 398, "#8a5a2a"),
    ("o", 1275, 222, 60, 60, "#7fd8ff"), ("o", 1285, 231, 20, 20, "#ffffff"),
    ("r", 1171, 368, 56, 48, SKIN),
    ("r", 1181, 388, 10, 10, DARK), ("r", 1207, 388, 10, 10, DARK),
    ("p", [(1171, 412), (1227, 412), (1199, 484)], "#f0f0f0"),
    ("r", 1131, 348, 136, 20, "#4a3ad0"),
    ("p", [(1160, 348), (1238, 348), (1226, 208), (1205, 230)], "#4a3ad0"),
    ("r", 1163, 328, 72, 20, GOLD), ("r", 1193, 288, 12, 12, GOLD),
    ("o", 1057, 422, 36, 36, "#ff7a30"), ("o", 1067, 432, 16, 16, GOLD),
]

CLASSES = {
    "Guerreiro": dict(ox=69, col="#d83a3a", txt="#ff7070", hp=120, bars=(0.90, 0.42, "#2f6fd8"),
                      item="Espada Flamejante", bonus=8, ops=SPR_GUERREIRO),
    "Arqueiro": dict(ox=399, col="#35a864", txt="#6fe0a0", hp=100, bars=(0.62, 0.88, "#35a864"),
                     item="Veneno Mortal", bonus=6, ops=SPR_ARQUEIRO),
    "Ladino": dict(ox=729, col="#9a6be0", txt="#c0a0ff", hp=95, bars=(0.71, 0.84, "#9a6be0"),
                   item="Adaga Sombria", bonus=6, ops=SPR_LADINO),
    "Mago": dict(ox=1059, col="#3a8cff", txt="#90c8ff", hp=90, bars=(0.40, 0.95, "#3a8cff"),
                 item="Cajado de Gelo", bonus=7, ops=SPR_MAGO),
}
NAMES = list(CLASSES)

STARS = [(112, 73), (252, 118), (413, 66), (553, 108), (693, 62), (873, 113), (993, 70),
         (1153, 105), (1293, 66), (153, 837), (1273, 849), (40, 480), (1380, 500)]

# ----------------------------------------------------------------------------
# Inimigos (desenhados numa grade ~100x110)
# ----------------------------------------------------------------------------
ENEMIES = {
    "bandido": dict(
        name="Bandido", hp=25, dmg=8, loot=10, k=2.0, w=100,
        intro="Um Bandido surge de terreno elevado, arco em punho. Ele não vai deixar você passar!",
        drop="Entre os pertences do Bandido você encontra mapas roubados, chaves de uma masmorra e 10 moedas.",
        ops=[("r", 32, 82, 14, 26, "#3a2a1a"), ("r", 54, 82, 14, 26, "#3a2a1a"),
             ("r", 25, 44, 50, 40, "#6a5030"), ("r", 25, 70, 50, 6, "#2a1a0a"),
             ("r", 12, 46, 13, 30, "#5a4228"), ("r", 75, 46, 13, 30, "#5a4228"),
             ("r", 30, 8, 40, 38, "#4a3a2a"), ("r", 38, 20, 24, 14, SKIN),
             ("r", 38, 30, 24, 12, "#8a2a2a"),
             ("r", 42, 24, 5, 4, "#111111"), ("r", 54, 24, 5, 4, "#111111"),
             ("s", [(88, 30), (96, 60), (88, 90)], 3, "#8a5a2a"),
             ("l", 88, 30, 88, 90, 1, "#dddddd")]),
    "serpente": dict(
        name="Serpente Gigante", hp=40, dmg=12, loot=10, k=2.0, w=100,
        intro="Uma Serpente Gigante desce das colunas partidas, sibilando. Ela vai tentar esmagar você!",
        drop="Entre os restos da serpente brilham algumas moedas antigas (+10).",
        ops=[("o", 15, 78, 70, 28, "#2f7a3a"), ("o", 25, 58, 55, 26, "#3a8a44"),
             ("r", 50, 22, 20, 48, "#3a8a44"), ("o", 36, 4, 40, 24, "#4aa855"),
             ("r", 44, 11, 6, 6, "#f0e040"), ("r", 62, 11, 6, 6, "#f0e040"),
             ("r", 56, 28, 3, 12, "#d83a3a"), ("r", 28, 66, 40, 4, "#2a6a30")]),
    "gigante": dict(
        name="Gigante", hp=60, dmg=16, loot=15, k=2.0, w=110,
        intro="O Gigante arranca um pedaço da montanha e o arremessa na sua direção!",
        drop="Preso ao cinto do Gigante há uma bolsa com 15 moedas.",
        ops=[("r", 30, 82, 18, 26, "#5a4028"), ("r", 52, 82, 18, 26, "#5a4028"),
             ("r", 20, 34, 60, 50, "#8a6a4a"),
             ("r", 4, 36, 16, 44, "#a07a5a"), ("r", 80, 36, 16, 44, "#a07a5a"),
             ("r", 34, 6, 32, 28, "#b08a62"),
             ("r", 40, 16, 6, 5, "#111111"), ("r", 54, 16, 6, 5, "#111111"),
             ("r", 42, 26, 16, 4, "#5a2a1a"),
             ("r", 92, 10, 10, 60, "#5a3a1a"), ("r", 86, 0, 22, 22, "#6a4a2a")]),
    "dragao": dict(
        name="Dragão", hp=70, dmg=20, loot=0, k=2.0, w=130,
        intro="O Dragão ergue o pescoço, arrogante. Dica: a vaidade dele pode ser sua arma (use a Lisonja).",
        drop="",
        ops=[("p", [(10, 95), (40, 70), (40, 90)], "#8a1f1f"),
             ("p", [(45, 50), (20, 5), (60, 35), (75, 0), (95, 45)], "#6a1a2a"),
             ("r", 30, 45, 60, 45, "#b02a2a"), ("r", 45, 60, 30, 30, "#e0a050"),
             ("r", 34, 88, 18, 20, "#8a1f1f"), ("r", 68, 88, 18, 20, "#8a1f1f"),
             ("r", 70, 28, 18, 30, "#b02a2a"),
             ("r", 80, 18, 42, 28, "#c83a3a"), ("r", 110, 28, 18, 16, "#c83a3a"),
             ("p", [(88, 18), (94, 2), (100, 18)], "#f0e0b0"),
             ("r", 100, 24, 7, 6, GOLD), ("r", 114, 42, 3, 4, "#ffffff")]),
}

# ----------------------------------------------------------------------------
# Cenários (região 1000x260)
# ----------------------------------------------------------------------------
def _trees(xs, col):
    out = []
    for x in xs:
        out += [("r", x, 90, 14, 120, col), ("l", x + 7, 130, x - 35, 85, 6, col),
                ("l", x + 7, 115, x + 45, 70, 6, col)]
    return out


def _stalac(col):
    return [("p", [(x, 0), (x + 60, 0), (x + 30, 40 + (x % 7) * 8)], col) for x in range(0, 1000, 90)]


THEMES = {
    "estrada": ("#23232f", [("o", 800, 30, 50, 50, "#cfcfe0"), ("r", 0, 190, 1000, 70, "#3a2f26")]
                + _trees([100, 330, 700, 890], "#2a1f18")
                + [("r", 470, 175, 40, 10, "#5a3a1a"), ("p", [(478, 175), (490, 135), (502, 175)], "#ff7a30"),
                   ("p", [(484, 175), (490, 152), (497, 175)], GOLD)]),
    "caverna": ("#100e18", [("r", 0, 200, 1000, 60, "#201c28")] + _stalac("#2a2634")
                + [("r", 440, 165, 90, 45, "#6b4a2a"), ("r", 440, 165, 90, 10, "#8a5a2a"),
                   ("r", 480, 172, 10, 14, GOLD), ("r", 150, 195, 30, 6, "#d8d4c0"), ("r", 700, 200, 40, 6, "#d8d4c0")]),
    "clareira": ("#34404a", [("r", 0, 195, 1000, 65, "#2e3a2a")]
                 + [("o", x, 50, 120, 130, "#1f3a25") for x in (30, 200, 760, 880)]
                 + [("r", 420, 150, 160, 50, "#5a3a1a"), ("o", 430, 185, 44, 44, "#3a2410"),
                    ("o", 526, 185, 44, 44, "#3a2410"), ("l", 503, 70, 503, 100, 2, "#222222"),
                    ("r", 495, 100, 16, 22, GOLD)]),
    "templo": ("#2b3038", [("r", 0, 200, 1000, 60, "#3a3d42")]
               + [("r", x, 60, 50, 150, "#6a6e78") for x in (120, 300, 700)]
               + [("r", x - 8, 50, 66, 14, "#8a8e98") for x in (120, 300, 700)]
               + [("r", 880, 130, 50, 80, "#6a6e78"), ("r", 0, 175, 1000, 35, "#3c424c")]),
    "montanha": ("#3a1f1f", [("p", [(0, 200), (150, 60), (320, 200)], "#241414"),
                             ("p", [(250, 200), (480, 30), (700, 200)], "#2c1818"),
                             ("p", [(600, 200), (820, 70), (1000, 200)], "#241414"),
                             ("r", 0, 215, 1000, 45, "#120a0a"), ("r", 150, 195, 700, 20, "#4a4040")]),
    "covil": ("#2a0f0a", [("r", 0, 190, 1000, 70, "#3a1a10")]
              + [("o", x, 170, 160, 70, GOLD) for x in (20, 220, 700, 840)]
              + [("o", 100, 150, 120, 60, "#d8a830"), ("o", 760, 150, 130, 60, "#d8a830")]),
    "vitoria": ("#8aa0c0", [("p", [(500, 0), (380, 260), (620, 260)], "#f6e08a"), ("o", 450, 10, 100, 100, "#fff3b0"),
                            ("r", 0, 200, 1000, 60, "#2a3a2a")]),
    "derrota": ("#120505", [("r", 0, 200, 1000, 60, "#2a0a0a"), ("r", 490, 90, 20, 120, "#555555"),
                            ("r", 460, 120, 80, 18, "#555555")]
                + [("o", x, 60 + (x % 5) * 25, 6, 6, "#ff7a30") for x in range(60, 1000, 110)]),
}

# ----------------------------------------------------------------------------
# Textos da história
# ----------------------------------------------------------------------------
T = {
    "road1": "O vento frio corta a sua pele enquanto você caminha pela lama da Estrada Cinzenta. Acima de você, "
             "o céu não passa de um véu morto de nuvens escuras; ao redor, apenas árvores retorcidas e o silêncio "
             "de um reino abandonado.\n\nPerto de uma fogueira quase apagada, uma figura encapuzada ergue o rosto "
             "pálido na sua direção. É um Viajante, com as roupas rasgadas e o olhar cansado.",
    "viajante": "Viajante: \"Então você também veio atrás da maldição...\" ele diz, com a voz rouca. \"Nas montanhas "
                "ao norte, um Dragão guarda o tesouro que mergulhou estas terras na escuridão. Mas subir até lá de "
                "mãos vazias é suicídio. Entre primeiro na caverna logo à frente: os antigos esconderam um baú lá "
                "dentro. Depois, siga pelas ruínas do templo... se tiver coragem.\"",
    "cave1": "Você atravessa a fenda nas rochas. O cheiro de mofo e ferro toma conta do ar, e o som de gotas d'água "
             "ecoando na escuridão faz cada passo parecer um aviso. Ossos antigos estalam sob suas botas, mas "
             "felizmente nada parece estar vivo aqui embaixo, apenas o silêncio pesado da morte.\n\nNo fundo da "
             "caverna, semioculto por pedras e teias de aranha, você avista um baú antigo reforçado com ferro.",
    "chest": {
        "Guerreiro": "Você ergue uma ESPADA FLAMEJANTE, cuja lâmina arde em brasas vivas mesmo no frio da caverna.\n"
                     "(Bônus: +8 de dano e dano dobrado contra a Serpente Gigante, que teme o fogo.)",
        "Mago": "Você segura um CAJADO DE GELO, gelado ao toque, fazendo o ar ao redor congelar em pequenos cristais.\n"
                "(Bônus: +7 de dano e +10 contra o Gigante, vulnerável a ilusões e magias mentais.)",
        "Arqueiro": "Você encontra um frasco escuro e banha suas flechas com VENENO MORTAL, vendo o líquido verde "
                    "escorrer pelas pontas.\n(Bônus: +6 de dano e o inimigo atingido sofre -3 de vida por rodada.)",
        "Ladino": "Você desliza para a bainha uma ADAGA SOMBRIA, tão escura que parece engolir a pouca luz ao redor.\n"
                  "(Bônus: +6 de dano e ataques críticos tirando 5 ou 6 no dado.)",
    },
    "merc1": "Você finalmente deixa a escuridão da caverna para trás e respira o ar frio da clareira. Pendurada em uma "
             "carroça velha, uma lanterna balança ao vento. Sentado sobre um caixote, um homem de sorriso torto "
             "observa o novo equipamento em suas mãos.\n\nComerciante: \"Ora, ora... então os boatos sobre o baú da "
             "caverna eram verdadeiros. Mas vai precisar de mais do que isso pra sobreviver ao que vem adiante. Dê "
             "uma olhada no que eu tenho, antes que vire comida de monstro!\"",
    "temple": "Seguindo a trilha indicada, você chega ao que restou de um antigo templo. Colunas partidas erguem-se "
              "como dentes quebrados na névoa, e estátuas sem rosto parecem observar cada movimento seu.\n\nNão há "
              "como contornar as ruínas: o único caminho para as montanhas passa pelo salão principal. Ao pisar nas "
              "pedras cobertas de musgo, você sente o chão vibrar e percebe que algo nas sombras acabou de notar a "
              "sua presença. É hora de testar o que você encontrou na caverna.",
    "after1": "Com o inimigo caído entre os escombros, você encontra uma passagem estreita atrás do altar destruído, "
              "revelando uma escadaria de pedra que sobe em direção às montanhas.",
    "mountain": "Quanto mais alto você sobe, mais forte o vento sopra, trazendo cinzas quentes que queimam seus olhos. "
                "Você agora caminha por um desfiladeiro estreito, com um abismo sem fim à sua esquerda e paredões "
                "negros à sua direita.\n\nBloqueando a única ponte de pedra está uma silhueta colossal. Um Gigante "
                "ergue sua clava pesada, fazendo as rochas tremerem a cada passo.",
    "after2": "O colosso tomba com um estrondo que ecoa por todo o vale, abrindo caminho até a entrada colossal no "
              "topo do pico.",
    "lair": "Você entra em uma caverna imensa, sufocante pelo calor e pelo cheiro de enxofre. Montanhas de ouro "
            "cobertas de fuligem cercam armaduras derretidas de heróis que tentaram, e falharam, antes de você.\n\n"
            "No centro de tudo, duas fendas douradas se abrem na escuridão. O Dragão ergue o pescoço escamoso, "
            "soltando uma lufada de fumaça que ilumina as paredes. A arrogância transborda em cada movimento da "
            "fera antes mesmo de abrir as asas.",
    "win": "FINAL: VITÓRIA\n\nCom um último golpe, a fera colossal desaba sobre o próprio ouro, fazendo a montanha "
           "inteira tremer. Você caminha até o centro do tesouro e ergue a relíquia amaldiçoada. Lá fora, pela "
           "primeira vez em anos, as nuvens negras se partem, e um único raio de sol corta a escuridão do reino.",
    "lose": "FINAL: DERROTA\n\nSuas forças se esgotam e sua arma cai no chão de pedra. A última coisa que você vê é o "
            "brilho dourado dos olhos da fera antes que as chamas consumam tudo... e mais um nome seja esquecido na "
            "escuridão.",
}

SHOP = {
    "cura": ("Poção de Cura", 15, "Beba o gosto amargo disto, e suas feridas se fecham por completo assim que "
                                  "derrubar seu inimigo (cura total após vencer, se estiver ferido)."),
    "resist": ("Poção de Resistência", 10, "Quando a sorte te abandonar no dado, isso endurece sua pele o bastante "
                                            "para suportar o golpe (reduz o dano à metade, uma vez)."),
    "escudo": ("Escudo", 10, "Velho, mas firme. Se a sorte falhar, ele segura todo o impacto por você... mas vai "
                             "virar pedaços na hora (anula um golpe)."),
}


# ----------------------------------------------------------------------------
class ScaledCanvas(tk.Canvas):
    # Canvas que desenha numa área lógica de 1000x650 e ajusta tudo (posições, fontes e
    # espessuras) para PREENCHER a tela inteira, seja qual for o tamanho do monitor.
    def __init__(self, master, **kw):
        super().__init__(master, **kw)
        self.fx = self.fy = 1.0
        self.meta = {}
        self.bind("<Configure>", self._on_configure)

    @staticmethod
    def _flat(args):
        if len(args) == 1 and isinstance(args[0], (list, tuple)):
            return list(args[0])
        return list(args)

    @staticmethod
    def _fnt(font, f):
        return (font[0], max(1, int(round(font[1] * f)))) + tuple(font[2:])

    def _scaled_create(self, base, args, kw, is_text=False):
        kw = dict(kw)
        meta = {}
        fm = min(self.fx, self.fy)
        if "width" in kw:
            meta["w"] = kw["width"]
            kw["width"] = int(round(kw["width"] * self.fx)) if is_text else max(1, kw["width"] * fm)
        if "font" in kw:
            meta["font"] = kw["font"]
            kw["font"] = self._fnt(kw["font"], fm)
        coords = [v * self.fx if i % 2 == 0 else v * self.fy
                  for i, v in enumerate(self._flat(args))]
        item = base(*coords, **kw)
        if meta:
            self.meta[item] = meta
        return item

    def create_rectangle(self, *a, **k):
        return self._scaled_create(super().create_rectangle, a, k)

    def create_oval(self, *a, **k):
        return self._scaled_create(super().create_oval, a, k)

    def create_line(self, *a, **k):
        return self._scaled_create(super().create_line, a, k)

    def create_polygon(self, *a, **k):
        return self._scaled_create(super().create_polygon, a, k)

    def create_text(self, *a, **k):
        return self._scaled_create(super().create_text, a, k, True)

    def delete(self, *tags):
        if "all" in tags:
            self.meta.clear()
        super().delete(*tags)

    def logical(self, x, y):
        return x / self.fx, y / self.fy

    def _on_configure(self, ev):
        if ev.width < 50 or ev.height < 50:
            return
        nfx, nfy = ev.width / W, ev.height / H
        if abs(nfx - self.fx) < 1e-6 and abs(nfy - self.fy) < 1e-6:
            return
        nfm = min(nfx, nfy)
        for item in self.find_all():
            c = self.coords(item)
            if not c:
                continue
            new = [v / self.fx * nfx if i % 2 == 0 else v / self.fy * nfy
                   for i, v in enumerate(c)]
            self.coords(item, *new)
            m = self.meta.get(item)
            if m:
                cfg = {}
                if "font" in m:
                    cfg["font"] = self._fnt(m["font"], nfm)
                if "w" in m:
                    cfg["width"] = int(round(m["w"] * nfx)) if self.type(item) == "text" else max(1, m["w"] * nfm)
                if cfg:
                    self.itemconfig(item, **cfg)
        self.fx, self.fy = nfx, nfy


class Narrator:
    # Narrador por voz: usa o sintetizador do próprio sistema, sem instalar bibliotecas.
    #   Windows: PowerShell + System.Speech | macOS: comando "say" | Linux: espeak-ng / espeak / spd-say
    def __init__(self):
        self.proc = None
        self.gen = 0
        self.backend = self._detect()

    def _detect(self):
        if sys.platform.startswith("win"):
            return "sapi" if shutil.which("powershell") else None
        if sys.platform == "darwin":
            return "say" if shutil.which("say") else None
        for exe in ("espeak-ng", "espeak", "spd-say"):
            if shutil.which(exe):
                return exe
        return None

    def _cmds(self, text):
        b = self.backend
        if b == "say":
            return [["say", "-v", "Luciana", "-r", "175", text], ["say", "-r", "175", text]]
        if b in ("espeak-ng", "espeak"):
            return [[b, "-v", "pt-br", "-s", "150", text]]
        if b == "spd-say":
            return [["spd-say", "-w", "-l", "pt", text]]
        if b == "sapi":
            ps = ("Add-Type -AssemblyName System.Speech;"
                  "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                  "try{$s.SelectVoiceByHints('NotSet','NotSet',0,[Globalization.CultureInfo]'pt-BR')}catch{};"
                  "$s.Rate=-1;$s.Speak($env:NARRADOR_TEXTO)")
            return [["powershell", "-NoProfile", "-Command", ps]]
        return []

    def speak(self, text):
        if not self.backend or not text:
            return
        self.stop()
        threading.Thread(target=self._run, args=(text, self.gen), daemon=True).start()

    def _run(self, text, gen):
        env = dict(os.environ, NARRADOR_TEXTO=text)
        flags = 0x08000000 if sys.platform.startswith("win") else 0  # sem janela de console
        for cmd in self._cmds(text):
            if gen != self.gen:
                return
            try:
                p = subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, creationflags=flags)
            except Exception:
                continue
            self.proc = p
            if gen != self.gen:
                p.terminate()
                return
            p.wait()
            if gen != self.gen or p.returncode == 0:
                return

    def stop(self):
        self.gen += 1
        p = self.proc
        if p is not None and p.poll() is None:
            try:
                p.terminate()
            except Exception:
                pass


class Game:
    def __init__(self, root):
        self.root = root
        root.title("A Maldição da Estrada Cinzenta - RPG")
        root.resizable(True, True)
        self.cv = ScaledCanvas(root, width=W, height=H, bg="#141414", highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self.fullscreen = True
        root.attributes("-fullscreen", True)
        root.bind("<F11>", self.toggle_fs)
        root.bind("<Escape>", self.exit_fs)
        self.jobs = []
        self.buttons = []
        self.typing = False
        self.state = "menu"
        self.sel = 0
        self.lastclick = -1
        self.blinkon = True
        self.narr = Narrator()
        self.narr_on = True
        self.cv.bind("<Button-1>", self.click)
        root.bind("<Key>", self.key)
        root.protocol("WM_DELETE_WINDOW", self.quit)
        self.menu()

    # ---------- infraestrutura ----------
    def after(self, ms, fn):
        self.jobs.append(self.root.after(ms, fn))

    def clear(self):
        for j in self.jobs:
            try:
                self.root.after_cancel(j)
            except Exception:
                pass
        self.jobs = []
        self.buttons = []
        self.typing = False
        self.narr.stop()
        self.cv.delete("all")

    def button(self, x, y, w, h, text, cb, color=GOLD):
        on = cb is not None
        self.cv.create_rectangle(x, y, x + w, y + h, fill="#2c2858" if on else "#1a1836",
                                 outline=color if on else "#444444", width=2, tags="btn")
        self.cv.create_text(x + w / 2, y + h / 2, text=text, fill=color if on else "#666666",
                            font=F_BTN, width=w - 14, justify="center", tags="btn")
        self.buttons.append((x, y, x + w, y + h, cb))

    def choice_row(self, choices):
        n = len(choices)
        gap = 10
        bw = (W - 60 - gap * (n - 1)) / n
        for i, (lab, cb) in enumerate(choices):
            self.button(30 + i * (bw + gap), 545, bw, 70, f"{i + 1}. {lab}", cb)

    # ---------- narrador ----------
    def speak(self, text):
        if not self.narr_on:
            return
        t = re.sub(r"\([^)]*\)", " ", text, flags=re.S)
        t = t.replace("FINAL:", "Final:").replace("\n", " ").replace("...", ", ")
        t = re.sub(r"\s+", " ", t).strip()
        self.narr.speak(t)

    def toggle_narr(self):
        self.narr_on = not self.narr_on
        if not self.narr_on:
            self.narr.stop()
        if self.state == "menu":
            self.draw_menu()
        else:
            self.draw_narr_toggle()

    def draw_narr_toggle(self):
        cv = self.cv
        cv.delete("narr")
        if self.narr.backend is None:
            txt, col = "Narrador: sem voz", "#6a6690"
        elif self.narr_on:
            txt, col = "Narrador: ON (N)", GOLD
        else:
            txt, col = "Narrador: OFF (N)", "#8a86b0"
        cv.create_rectangle(850, 8, 990, 28, fill="#2c2858", outline=col, tags="narr")
        cv.create_text(920, 18, text=txt, fill=col, font=("Courier New", 9, "bold"), tags="narr")
        cv.create_text(W - 42, 524, anchor="se", text="NARRADOR" if (self.narr_on and self.narr.backend) else "NARRADOR (texto)",
                       fill=col, font=("Courier New", 9, "bold"), tags="narr")

    def quit(self):
        self.narr.stop()
        self.root.destroy()

    def toggle_fs(self, e=None):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)
        if not self.fullscreen:
            self.root.geometry(f"{W}x{H}")

    def exit_fs(self, e=None):
        if self.fullscreen:
            self.toggle_fs()

    # ---------- entrada ----------
    def click(self, e):
        lx, ly = self.cv.logical(e.x, e.y)
        e = types.SimpleNamespace(x=lx, y=ly)
        if self.state != "menu" and 850 <= e.x <= 990 and 6 <= e.y <= 30:
            self.toggle_narr()
            return
        if self.state == "menu":
            for i, n in enumerate(NAMES):
                x = CLASSES[n]["ox"] * S
                if x <= e.x <= x + 296 * S and 141 * S <= e.y <= 807 * S:
                    if self.lastclick == i:
                        self.start_game()
                        return
                    self.sel = i
                    self.lastclick = i
                    self.draw_menu()
                    self.speak(n)
                    return
            if 815 * S < e.y < H:
                self.start_game()
            return
        if self.typing:
            self.finish_typing()
            return
        for (x0, y0, x1, y1, cb) in self.buttons:
            if x0 <= e.x <= x1 and y0 <= e.y <= y1 and cb:
                cb()
                return

    def key(self, e):
        k = e.keysym
        if k in ("n", "N"):
            self.toggle_narr()
            return
        if self.state == "menu":
            if k == "Left":
                self.sel = (self.sel - 1) % 4
                self.lastclick = self.sel
                self.draw_menu()
                self.speak(NAMES[self.sel])
            elif k == "Right":
                self.sel = (self.sel + 1) % 4
                self.lastclick = self.sel
                self.draw_menu()
                self.speak(NAMES[self.sel])
            elif k in ("Return", "space"):
                self.start_game()
            return
        if self.typing:
            if k in ("Return", "space"):
                self.finish_typing()
            return
        if k.isdigit():
            i = int(k) - 1
            if 0 <= i < len(self.buttons) and self.buttons[i][4]:
                self.buttons[i][4]()
        elif k in ("Return", "space") and len(self.buttons) == 1 and self.buttons[0][4]:
            self.buttons[0][4]()

    # ---------- menu ----------
    def menu(self):
        self.clear()
        self.state = "menu"
        self.draw_menu()
        self.blink()
        self.speak("Escolha seu herói. Use as setas e pressione start.")

    def blink(self):
        if self.state != "menu":
            return
        self.blinkon = not self.blinkon
        self.cv.itemconfig("start", fill="#ff7a30" if self.blinkon else "#12102a")
        self.after(500, self.blink)

    def draw_menu(self):
        cv = self.cv
        cv.delete("all")
        cv.create_rectangle(0, 0, W, H, fill="#141414", outline="")
        cv.create_rectangle(31 * S, 31 * S, 1393 * S, 892 * S, fill="#12102a", outline="")
        for (x, y) in STARS:
            cv.create_rectangle(x * S, y * S, x * S + 3, y * S + 3, fill="white", outline="")
        cv.create_text(712 * S, 94 * S, text="Escolha seu herói", fill="#f7c93a", font=F_TITLE)
        for i, n in enumerate(NAMES):
            c = CLASSES[n]
            x = c["ox"]
            sel = (i == self.sel)
            cv.create_rectangle(x * S, 141 * S, (x + 296) * S, 807 * S, fill="#211e48",
                                outline=c["col"], width=6 if sel else 3)
            cv.create_rectangle((x + 9) * S, 676 * S, (x + 287) * S, 798 * S, fill="#2c2858", outline="")
            ops_draw(cv, c["ops"], 0, 0, S, "spr")
            cv.create_text((x + 148) * S, 727 * S, text=n, fill=c["txt"], font=("Courier New", 15, "bold"))
            hp, pw, pc = c["bars"]
            for yy, frac, col in ((756, hp, "#d83a3a"), (776, pw, pc)):
                cv.create_rectangle((x + 35) * S, yy * S, (x + 261) * S, (yy + 10) * S, fill="#38345a", outline="")
                cv.create_rectangle((x + 35) * S, yy * S, (x + 35 + 226 * frac) * S, (yy + 10) * S,
                                    fill=col, outline="")
            if sel:
                cv.create_rectangle((x - 8) * S, 133 * S, (x + 304) * S, 815 * S, outline="white", width=2)
                cv.create_text((x + 148) * S, 118 * S, text="▼", fill="white", font=("Courier New", 14, "bold"))
        cv.create_text(712 * S, 851 * S, text="Pressione start - 1P", fill="#ff7a30",
                       font=("Courier New", 15, "bold"), tags="start")
        if self.narr.backend is None:
            nota = "narrador de voz indisponível neste sistema (modo texto)"
        else:
            nota = "N = narrador " + ("ligado" if self.narr_on else "desligado")
        cv.create_text(W / 2, H - 8, text="← → escolher  |  Enter ou clique de novo para começar  |  F11 = tela cheia  |  " + nota,
                       fill="#6a6690", font=("Courier New", 9))

    # ---------- novo jogo ----------
    def start_game(self):
        self.cname = NAMES[self.sel]
        self.c = CLASSES[self.cname]
        self.maxhp = self.c["hp"]
        self.hp = self.maxhp
        self.coins = 40
        self.inv = dict(item=False, cura=0, resist=0, escudo=0)
        self.road1()

    # ---------- HUD / cenas ----------
    def inv_text(self):
        it = []
        if self.inv["item"]:
            it.append(self.c["item"])
        if self.inv["cura"]:
            it.append(f"Cura x{self.inv['cura']}")
        if self.inv["resist"]:
            it.append(f"Resist. x{self.inv['resist']}")
        if self.inv["escudo"]:
            it.append(f"Escudo x{self.inv['escudo']}")
        return "Itens: " + (" | ".join(it) if it else "nenhum")

    def hud(self):
        cv = self.cv
        cv.create_rectangle(0, 0, W, 70, fill="#0d0b1e", outline=self.c["col"], width=2)
        ops_draw(cv, self.c["ops"], 14 - self.c["ox"] * .12, 6 - 200 * .12, .12, "hud")
        cv.create_text(70, 8, anchor="nw", text=self.cname, fill=self.c["txt"], font=F_HUD)
        cv.create_rectangle(70, 32, 310, 46, fill="#38345a", outline="")
        cv.create_rectangle(70, 32, 70 + 240 * max(0, self.hp) / self.maxhp, 46, fill="#d83a3a", outline="")
        cv.create_text(190, 39, text=f"HP {max(0, self.hp)}/{self.maxhp}", fill="white", font=("Courier New", 9, "bold"))
        cv.create_text(330, 10, anchor="nw", text=f"Moedas: {self.coins}", fill=GOLD, font=F_HUD)
        cv.create_text(330, 36, anchor="nw", text=self.inv_text(), fill="#c8c4f0", font=F_HUD)

    def draw_bg(self, theme):
        sky, ops = THEMES[theme]
        self.cv.create_rectangle(0, 70, W, 330, fill=sky, outline="", tags="bg")
        ops_draw(self.cv, ops, 0, 70, 1, "bg")
        self.cv.create_rectangle(0, 70, W, 330, outline="#3a3560", width=2)

    def base(self, theme):
        self.clear()
        self.cv.create_rectangle(0, 0, W, H, fill="#12102a", outline="")
        self.draw_bg(theme)
        self.hud()
        self.cv.create_rectangle(30, 338, W - 30, 530, fill="#0d0b1e", outline=GOLD, width=2)
        self.draw_narr_toggle()

    def scene(self, theme, text, choices):
        self.base(theme)
        self.state = "scene"
        self.type_text(text, lambda: self.choice_row(choices))

    def type_text(self, text, then):
        self.full, self.pos, self.then, self.typing = text, 0, then, True
        self.speak(text)
        self.txt_id = self.cv.create_text(48, 348, anchor="nw", text="", fill="#e8e6ff",
                                          font=F_TXT, width=W - 100)
        self.tick()

    def tick(self):
        if not self.typing:
            return
        self.pos += 3
        self.cv.itemconfig(self.txt_id, text=self.full[:self.pos])
        if self.pos >= len(self.full):
            self.finish_typing()
        else:
            self.after(16, self.tick)

    def finish_typing(self):
        if not self.typing:
            return
        self.typing = False
        self.cv.itemconfig(self.txt_id, text=self.full)
        self.then()

    # ---------- história ----------
    def road1(self):
        self.scene("estrada", T["road1"], [("Continuar", self.road2)])

    def road2(self):
        self.scene("estrada", T["viajante"], [("Entrar na caverna", self.cave1)])

    def cave1(self):
        self.scene("caverna", T["cave1"], [("Forçar a tampa do baú", self.cave2)])

    def cave2(self):
        self.inv["item"] = True
        txt = "Ao forçar a tampa enferrujada, um brilho estranho ilumina o seu rosto...\n\n" + T["chest"][self.cname]
        self.scene("caverna", txt, [("Sair da caverna", self.clearing)])

    def clearing(self):
        self.scene("clareira", T["merc1"], [("Ver as mercadorias", lambda: self.shop(""))])

    def shop(self, msg):
        self.base("clareira")
        self.state = "scene"
        lines = []
        for key, (nm, price, quote) in SHOP.items():
            lines.append(f"{nm} ({price} moedas): \"{quote}\"")
        txt = "\n".join(lines) + f"\n\nSuas moedas: {self.coins}   {msg}"
        self.cv.create_text(48, 346, anchor="nw", text=txt, fill="#e8e6ff", font=("Courier New", 12, "bold"), width=W - 100)
        ch = []
        for key, (nm, price, _) in SHOP.items():
            ok = self.coins >= price
            ch.append((f"{nm} ({price})", (lambda k=key: self.buy(k)) if ok else None))
        ch.append(("Seguir viagem", self.temple))
        self.choice_row(ch)
        self.speak(msg if msg else "Dê uma olhada no que eu tenho. Poção de cura, poção de resistência e escudo.")

    def buy(self, key):
        nm, price, _ = SHOP[key]
        self.coins -= price
        self.inv[key] += 1
        self.shop(f"Comprou: {nm}!")

    def temple(self):
        self.scene("templo", T["temple"], [("Enfrentar a ameaça", self.fight1)])

    def fight1(self):
        self.combat(random.choice(["bandido", "serpente"]), "templo", self.after1)

    def after1(self):
        txt = self.en["drop"] + "\n\n" + T["after1"]
        self.scene("templo", txt, [("Subir a escadaria", self.mountain)])

    def mountain(self):
        self.scene("montanha", T["mountain"], [("Encarar o Gigante", self.fight2)])

    def fight2(self):
        self.combat("gigante", "montanha", self.after2)

    def after2(self):
        txt = self.en["drop"] + "\n\n" + T["after2"]
        self.scene("montanha", txt, [("Entrar na caverna do pico", self.lair)])

    def lair(self):
        self.scene("covil", T["lair"], [("Enfrentar o Dragão", self.fight3)])

    def fight3(self):
        self.combat("dragao", "covil", lambda: self.ending(True))

    def ending(self, win):
        self.base("vitoria" if win else "derrota")
        self.state = "scene"
        self.type_text(T["win" if win else "lose"],
                       lambda: self.choice_row([("Jogar novamente", self.menu), ("Sair", self.quit)]))

    # ---------- combate ----------
    def combat(self, key, theme, on_win):
        e = dict(ENEMIES[key])
        e["key"] = key
        e["max"] = e["hp"]
        e["psn"] = False
        self.en, self.theme, self.on_win = e, theme, on_win
        self.log = [e["intro"]]
        self.last = "?"
        self.lisonja_used = False
        self.render_combat()
        self.speak(e["intro"])

    def render_combat(self, end=None):
        cv = self.cv
        self.base(self.theme)
        self.state = "combat"
        k = .3
        ops_draw(cv, self.c["ops"], 90 - self.c["ox"] * k, 101, k, "spr")
        e = self.en
        ek = e["k"]
        ops_draw(cv, e["ops"], 650 - e["w"] / 2 * ek, 305 - 110 * ek, ek, "spr")
        cv.create_text(780, 86, anchor="w", text=e["name"], fill="#ff8080", font=F_HUD)
        cv.create_rectangle(780, 98, 965, 110, fill="#38345a", outline="")
        cv.create_rectangle(780, 98, 780 + 185 * max(0, e["hp"]) / e["max"], 110, fill="#d83a3a", outline="")
        cv.create_text(872, 124, text=f"{max(0, e['hp'])}/{e['max']}" + ("  (envenenado)" if e["psn"] else ""),
                       fill="white", font=("Courier New", 9, "bold"))
        cv.create_rectangle(320, 160, 400, 240, fill="#f4f4ff", outline=GOLD, width=3)
        cv.create_text(360, 200, text=str(self.last), fill="#12102a", font=F_BIG, tags="dice")
        cv.create_text(360, 256, text="D6: 1-3 perde | 4-6 acerta", fill="#d8d4f0", font=("Courier New", 9, "bold"))
        cv.create_text(48, 348, anchor="nw", text="\n".join(self.log[-6:]), fill="#e8e6ff",
                       font=("Courier New", 12, "bold"), width=W - 100)
        if end == "win":
            self.choice_row([("Continuar", self.on_win)])
        elif end == "lose":
            self.choice_row([("Continuar", lambda: self.ending(False))])
        else:
            ch = [("Rolar o dado (D6)", lambda: self.roll("atk"))]
            if e["key"] == "dragao":
                ch.append(("Lisonjear o Dragão (1x)", None if self.lisonja_used else (lambda: self.roll("lisonja"))))
            self.choice_row(ch)

    def roll(self, mode):
        self.cv.delete("btn")
        self.buttons = []
        self.state = "rolling"
        self.mode = mode
        self.frames = 0
        self.spin()

    def spin(self):
        self.frames += 1
        v = random.randint(1, 6)
        self.cv.itemconfig("dice", text=str(v))
        if self.frames < 10:
            self.after(70, self.spin)
        else:
            self.resolve(v)

    def player_attack(self, v, msgs):
        c, e, n = self.c, self.en, self.cname
        dmg = 10 + c["bonus"]
        extra = ""
        if n == "Guerreiro" and e["key"] == "serpente":
            dmg += c["bonus"]
            extra = " A serpente teme o fogo!"
        if n == "Mago" and e["key"] == "gigante":
            dmg += 10
            extra = " O gigante é confundido pelas ilusões!"
        if v == 6 or (n == "Ladino" and v == 5):
            dmg *= 2
            extra += " ACERTO CRÍTICO!"
        e["hp"] = max(0, e["hp"] - dmg)
        msgs.append(f"Você golpeia com {c['item']}: {dmg} de dano.{extra}")
        if n == "Arqueiro":
            e["psn"] = True

    def enemy_attack(self, msgs):
        e = self.en
        dmg = e["dmg"]
        if self.inv["escudo"] > 0:
            self.inv["escudo"] -= 1
            dmg = 0
            msgs.append(f"{e['name']} ataca, mas o Escudo segura todo o impacto... e se despedaça!")
        elif self.inv["resist"] > 0:
            self.inv["resist"] -= 1
            dmg //= 2
            msgs.append(f"{e['name']} ataca! A Poção de Resistência endurece sua pele: só {dmg} de dano.")
        else:
            msgs.append(f"{e['name']} ataca! Você perde {dmg} de vida.")
        self.hp = max(0, self.hp - dmg)

    def resolve(self, v):
        e = self.en
        self.last = v
        msgs = [f"Dado: {v}."]
        if self.mode == "lisonja":
            self.lisonja_used = True
            if v >= 4:
                e["hp"] = max(0, e["hp"] - 25)
                msgs.append("Sua lisonja funciona! O Dragão se distrai, vaidoso, e você o fere de surpresa (-25).")
            else:
                msgs.append("O Dragão não cai na sua conversa!")
                self.enemy_attack(msgs)
        elif v >= 4:
            self.player_attack(v, msgs)
        else:
            self.enemy_attack(msgs)
        if e["hp"] > 0 and e["psn"] and self.hp > 0:
            e["hp"] = max(0, e["hp"] - 3)
            msgs.append("O veneno corrói o inimigo (-3).")
        end = None
        if self.hp <= 0:
            msgs.append("Você caiu em combate...")
            end = "lose"
        elif e["hp"] <= 0:
            msgs.append(f"{e['name']} foi derrotado!")
            if self.inv["cura"] > 0 and self.hp <= self.maxhp * 0.6:
                self.inv["cura"] -= 1
                self.hp = self.maxhp
                msgs.append("Você bebe a Poção de Cura: toda a sua vida foi regenerada!")
            self.coins += e["loot"]
            end = "win"
        self.log = msgs
        self.render_combat(end)
        self.speak(" ".join(msgs))


def main():
    root = tk.Tk()
    Game(root)
    root.mainloop()


if __name__ == "__main__":
    main()
