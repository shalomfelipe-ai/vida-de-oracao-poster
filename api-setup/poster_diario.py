#!/usr/bin/env python3
"""
Poster DIARIO do feed @felipebzr_ — versao NUVEM (GitHub Actions, BACKUP do PC).
Descobre a data de hoje, acha o post do dia no calendario, le a legenda do
LEGENDAS.md correspondente e publica via API (postar_instagram_api.publish).

Rodar via run_poster.bat (a tarefa do Windows chama esse .bat todo dia).
Nao republica se o dia ja foi postado (guarda em posted.json).
Depois de 14/07 nao ha conteudo aqui (o novo vem do programa de terca).
"""
import json
import re, sys, datetime, os
from pathlib import Path

HERE = Path(__file__).resolve().parent
INSTA = HERE.parent  # .../instagram
sys.path.insert(0, str(HERE))
from postar_instagram_api import publish, publish_reel, load_secrets, feed_ja_hoje  # noqa
try:
    from poster_santo import CAL_SANTO_DATES, santo_feed_ids_hoje  # santo do dia = peca EXTRA
except Exception:
    CAL_SANTO_DATES = set()
    def santo_feed_ids_hoje(_h):
        return []
try:
    from alerta_telegram import alertar_falha as _alerta_falha, alertar_sucesso as _alerta_ok
except Exception:
    def _alerta_falha(*a, **k):
        return False
    def _alerta_ok(*a, **k):
        return False


# data -> (lista de arquivos de imagem, pasta do lote, rotulo da secao no LEGENDAS.md)
CAL = {
    # ===== SETEMBRO Semana 11 - "Quando a oracao comeca a ir bem" (aprovado 31/08) =====
    "2026-09-21": (["d1_capa.png", "d1_s2.png", "d1_s3.png", "d1_s4.png"], "lote-set4-gula", "## 21/09 CARROSSEL GULA"),
    "2026-09-22": (["d2_post.png"], "lote-set4-gula", "## 22/09 INFOGRAFICO 3 FORMAS"),
    "2026-09-23": (["reel_setimas_moradas.mp4"], "lote-set4-gula", "## 23/09 REEL SETIMAS"),  # REEL (substitui card)
    "2026-09-24": (["d4_capa.png", "d4_s2.png", "d4_s3.png", "d4_s4.png"], "lote-set4-gula", "## 24/09 CARROSSEL CASTELO"),
    "2026-09-25": (["reel_olha_que_te_olha.mp4"], "lote-set4-gula", "## 25/09 REEL OLHA"),  # REEL (substitui card)
    "2026-09-26": (["d6_post.png"], "lote-set4-gula", "## 26/09 INFOGRAFICO GOSTO"),
    "2026-09-28": (["reel_quer_obras.mp4"], "lote-set4-gula", "## 28/09 REEL OBRAS"),  # REEL (substitui card)
    "2026-09-29": (["reel_tudo_e_bom.mp4"], "lote-set4-gula", "## 29/09 REEL TUDO E BOM"),  # REEL (substitui card)
    "2026-09-30": (["reel_mes_carmelita.mp4"], "lote-set4-gula", "## 30/09 REEL OUTUBRO"),  # REEL (substitui card)
    "2026-09-06": (["convite_novena_feed.png"], "lote-cta", "## NOVENA"),
    "2026-09-13": (["convite_site_feed.png"], "lote-cta", "## SITE"),
    "2026-09-20": (["convite_novena_feed_v2.png"], "lote-cta", "## NOVENA 2"),
    "2026-09-27": (["convite_site_feed_v2.png"], "lote-cta", "## SITE 2"),
    # ===== SETEMBRO Semana 1 - Castelo Interior (1a Morada) =====
    "2026-09-01": (["d1_capa.png", "d1_s2.png", "d1_s3.png", "d1_s4.png"], "lote-set1-castelo", "## 01/09 CARROSSEL"),
    "2026-09-02": (["reel_rezar_entrar.mp4"], "lote-set1-castelo", "## 02/09 REEL REZAR"),  # REEL (substitui card)
    "2026-09-03": (["d3_card.png"], "lote-set1-castelo", "## 03/09 CARD 1A MORADA"),
    "2026-09-04": (["reel_humildade.mp4"], "lote-set1-castelo", "## 04/09 REEL HUMILDADE"),  # REEL (substitui card)
    "2026-09-05": (["d5_card.png"], "lote-set1-castelo", "## 05/09 CARD RECAP"),
    # ===== SETEMBRO Semana 2 - Perseverar (2a/3a Moradas) =====
    "2026-09-07": (["d1_capa.png", "d1_s2.png", "d1_s3.png", "d1_s4.png"], "lote-set2-perseveranca", "## 07/09 CARROSSEL"),
    "2026-09-08": (["d2_card.png"], "lote-set2-perseveranca", "## 08/09 CARD MARIANO"),
    "2026-09-09": (["reel_seara.mp4"], "lote-set2-perseveranca", "## 09/09 REEL SEARA"),  # REEL
    "2026-09-10": (["d4_card.png"], "lote-set2-perseveranca", "## 10/09 CARD CONFORTO"),
    "2026-09-11": (["d5_card.png"], "lote-set2-perseveranca", "## 11/09 CARD ESTACIONOU"),
    "2026-09-12": (["reel_nao_perfeito.mp4"], "lote-set2-perseveranca", "## 12/09 REEL RECAP"),  # REEL
    # ===== SETEMBRO Semana 3 - 4a Morada =====
    "2026-09-14": (["d1_card.png"], "lote-set3-quarta-morada", "## 14/09 CARD CRUZ"),
    "2026-09-15": (["d2_card.png"], "lote-set3-quarta-morada", "## 15/09 CARD DORES"),
    "2026-09-16": (["reel_agua.mp4"], "lote-set3-quarta-morada", "## 16/09 REEL AGUA"),  # REEL
    "2026-09-17": (["d4_capa.png", "d4_s2.png", "d4_s3.png", "d4_s4.png"], "lote-set3-quarta-morada", "## 17/09 CARROSSEL"),
    "2026-09-18": (["reel_jardim.mp4"], "lote-set3-quarta-morada", "## 18/09 REEL JARDIM"),  # REEL
    "2026-09-19": (["d6_card.png"], "lote-set3-quarta-morada", "## 19/09 CARD QUIETUDE"),
    # ===== OUTUBRO - Mes de Santa Teresa de Avila =====
    "2026-10-01": (["d01_card.png"], "lote-outubro", "## 01/10 TERESINHA"),
    "2026-10-02": (["d02_card.png"], "lote-outubro", "## 02/10 ANJOS"),
    "2026-10-03": (["d03_card.png"], "lote-outubro", "## 03/10 TEASER"),
    "2026-10-04": (["d04_card.png"], "lote-outubro", "## 04/10 FRANCISCO"),
    "2026-10-05": (["d05_card.png"], "lote-outubro", "## 05/10 AMANHA"),
    "2026-10-06": (["d06_reel.mp4"], "lote-outubro", "## 06/10 REEL NOVENA"),
    "2026-10-07": (["d07_card.png"], "lote-outubro", "## 07/10 DIA2"),
    "2026-10-08": (["d08_capa.png", "d08_s2.png", "d08_s3.png", "d08_s4.png", "d08_s5.png"], "lote-outubro", "## 08/10 CARROSSEL"),
    "2026-10-09": (["d09_card.png"], "lote-outubro", "## 09/10 DIA4"),
    "2026-10-10": (["d10_card.png"], "lote-outubro", "## 10/10 DIA5"),
    "2026-10-11": (["d11_card.png"], "lote-outubro", "## 11/10 DIA6"),
    "2026-10-12": (["d12_card.png"], "lote-outubro", "## 12/10 DIA7"),
    "2026-10-13": (["d13_card.png"], "lote-outubro", "## 13/10 DIA8"),
    "2026-10-14": (["d14_card.png"], "lote-outubro", "## 14/10 VESPERA"),
    "2026-10-15": (["d15_card.png"], "lote-outubro", "## 15/10 FESTA"),
    "2026-10-16": (["d16_card.png"], "lote-outubro", "## 16/10 FRUTO1"),
    "2026-10-17": (["d17_card.png"], "lote-outubro", "## 17/10 FRUTO2"),
    "2026-10-18": (["d18_card.png"], "lote-outubro", "## 18/10 SITE"),
    "2026-10-19": (["d19_capa.png", "d19_s2.png", "d19_s3.png", "d19_s4.png"], "lote-outubro", "## 19/10 CARROSSEL VIVER"),
    "2026-10-20": (["d20_card.png"], "lote-outubro", "## 20/10 TRABALHO"),
    "2026-10-21": (["d21_card.png"], "lote-outubro", "## 21/10 METODO"),
    "2026-10-22": (["d22_card.png"], "lote-outubro", "## 22/10 HERANCA"),
    "2026-10-23": (["d23_card.png"], "lote-outubro", "## 23/10 POEMA"),
    "2026-10-24": (["d24_card.png"], "lote-outubro", "## 24/10 RECOMECAR"),
    "2026-10-25": (["d25_card.png"], "lote-outubro", "## 25/10 SITE"),
    "2026-10-26": (["d26_card.png"], "lote-outubro", "## 26/10 O QUE FICA"),
    "2026-10-27": (["d27_card.png"], "lote-outubro", "## 27/10 MUDA"),
    "2026-10-28": (["d28_card.png"], "lote-outubro", "## 28/10 NAO DESISTA"),
    "2026-10-29": (["d29_card.png"], "lote-outubro", "## 29/10 CONVITE"),
    "2026-10-30": (["d30_card.png"], "lote-outubro", "## 30/10 SANTOS"),
    "2026-10-31": (["d31_card.png"], "lote-outubro", "## 31/10 VESPERA SANTOS"),
    "2026-11-02": (["finados_feed.png"], "lote-finados-feed", "## 02/11 ORACAO SEM AGRADECIMENTO"),
    "2026-11-03": (["d1_capa.png", "d1_s2.png", "d1_s3.png", "d1_s4.png"], "lote-set1-corpo", "## CORPO CARROSSEL UNIDADE"),
    "2026-11-04": (["d2_post.png"], "lote-set1-corpo", "## CORPO INFOGRAFICO JEITOS"),
    "2026-11-05": (["d3_post.png"], "lote-set1-corpo", "## CORPO CARD DESCANSO"),
    "2026-11-06": (["d4_capa.png", "d4_s2.png", "d4_s3.png", "d4_s4.png"], "lote-set1-corpo", "## CORPO CARROSSEL JEJUM"),
    "2026-11-07": (["d5_post.png"], "lote-set1-corpo", "## CORPO CARD SONO"),
    "2026-11-08": (["d7_capa.png", "d7_s2.png", "d7_s3.png", "d7_s4.png"], "lote-set1-corpo", "## CORPO CARROSSEL ENCONTRO"),
    "2026-11-09": (["d6_post.png"], "lote-set1-corpo", "## CORPO INFOGRAFICO EU INTEIRO"),
    "2026-11-10": (["seg15_capa.png", "seg15_s2.png", "seg15_s3.png", "seg15_s4.png"], "lote-set3-amizade", "## AMIZADE CARROSSEL DEFINICAO"),
    "2026-11-11": (["ter16_post.png"], "lote-set3-amizade", "## AMIZADE INFOGRAFICO PARECE"),
    "2026-11-12": (["qua17_reel.mp4"], "lote-set3-amizade", "## AMIZADE REEL TEMPO"),
    "2026-11-13": (["qui18_capa.png", "qui18_s2.png", "qui18_s3.png", "qui18_s4.png"], "lote-set3-amizade", "## AMIZADE CARROSSEL EMPREGADO"),
    "2026-11-14": (["sex19_reel.mp4"], "lote-set3-amizade", "## AMIZADE REEL SILENCIO"),
    "2026-11-15": (["sab20_post.png"], "lote-set3-amizade", "## AMIZADE INFOGRAFICO CULTIVAR"),
    "2026-11-16": (["dom21_capa.png", "dom21_s2.png", "dom21_s3.png", "dom21_s4.png"], "lote-set3-amizade", "## AMIZADE CARROSSEL PRIMEIRO"),
    "2026-11-17": (["REEL-HABITOS-ACIDIA.mp4"], "lote-reels-infograficos", "## HABITOS REEL"),  # REEL (substitui infografico)
    "2026-11-18": (["n18_card.png"], "lote-set5-acidia-deus", "## ACIDIA CARD ENGANO"),
    "2026-11-19": (["n19_capa.png", "n19_s2.png", "n19_s3.png", "n19_s4.png"], "lote-set5-acidia-deus", "## ACIDIA CARROSSEL DECIDIR"),
    "2026-11-20": (["n20_card.png"], "lote-set5-acidia-deus", "## ACIDIA CARD ESCONDIDO"),
    "2026-11-21": (["f21_card_c.png"], "lote-feed-2111", "## ACIDIA CARD CURTIDA"),
    "2026-11-22": (["n22_card.png"], "lote-set5-acidia-deus", "## DEUS CARD CRISTO REI"),
    "2026-11-23": (["n23_capa.png", "n23_s2.png", "n23_s3.png", "n23_s4.png"], "lote-set5-acidia-deus", "## DEUS CARROSSEL ENERGIA"),
    "2026-11-24": (["n24_card.png"], "lote-set5-acidia-deus", "## DEUS CARD PAPAI NOEL"),
    "2026-11-25": (["REEL-IDOLO-MENTAL.mp4"], "lote-reels-infograficos", "## IDOLO REEL"),  # REEL (substitui infografico)
    "2026-11-26": (["n26_capa.png", "n26_s2.png", "n26_s3.png", "n26_s4.png"], "lote-set5-acidia-deus", "## DEUS CARROSSEL PEDRO"),
    "2026-11-27": (["n27_card.png"], "lote-set5-acidia-deus", "## DEUS CARD NUVEM"),
    "2026-11-28": (["n28_card.png"], "lote-set5-acidia-deus", "## ADVENTO CARD VESPERA"),
    "2026-11-29": (["n29_capa.png", "n29_s2.png", "n29_s3.png", "n29_s4.png"], "lote-set5-acidia-deus", "## ADVENTO CARROSSEL ESPERAR"),
    "2026-11-30": (["n30_card.png"], "lote-set5-acidia-deus", "## ADVENTO CARD ANDRE"),
    "2026-12-01": (["d01_capa.png","d01_s2.png","d01_s3.png","d01_s4.png"], "lote-dezembro-a", "## CADERNO CARROSSEL FRAGRANCIA"),
    "2026-12-02": (["d02_card.png"], "lote-dezembro-a", "## CADERNO CARD ESCREVE"),
    "2026-12-03": (["REEL-CADERNO-SEGREDO.mp4"], "lote-reels-infograficos", "## CADERNO REEL"),  # REEL (substitui infografico)
    "2026-12-04": (["d04_card.png"], "lote-dezembro-b", "## ADVENTO CARD RECOMECAR"),
    "2026-12-05": (["REEL-CINCO-MINUTOS.mp4"], "lote-reel-cinco-minutos", "## CINCO MINUTOS REEL"),  # REEL (substitui infografico)
    "2026-12-06": (["d06_capa.png", "d06_s2.png", "d06_s3.png", "d06_s4.png"], "lote-dezembro-b", "## ADVENTO CARROSSEL NICOLAU"),
    "2026-12-07": (["d07_card.png"], "lote-dezembro-b", "## MARIA CARD VESPERA"),
    "2026-12-08": (["d08_capa.png", "d08_s2.png", "d08_s3.png", "d08_s4.png"], "lote-dezembro-b", "## MARIA CARROSSEL IMACULADA"),
    "2026-12-09": (["d09_capa.png", "d09_s2.png", "d09_s3.png", "d09_s4.png"], "lote-dezembro-b", "## ADVENTO CARROSSEL ANTECIPA"),
    "2026-12-10": (["REEL-SECURA.mp4"], "lote-reels-infograficos", "## SECURA REEL"),  # REEL (substitui infografico)
    "2026-12-11": (["d11_card.png"], "lote-dezembro-b", "## FE CARD ESTUDAR"),
    "2026-12-12": (["d12_capa.png", "d12_s2.png", "d12_s3.png", "d12_s4.png"], "lote-dezembro-b", "## MARIA CARROSSEL GUADALUPE"),
    "2026-12-13": (["d13_capa.png", "d13_s2.png", "d13_s3.png", "d13_s4.png"], "lote-dezembro-b", "## ADVENTO CARROSSEL GAUDETE"),
    "2026-12-15": (["d15_capa.png", "d15_s2.png", "d15_s3.png", "d15_s4.png"], "lote-dezembro-b", "## NOITE ESCURA CARROSSEL"),
    "2026-12-14": (["joao_v_capa.png","joao_v_s2.png","joao_v_s3.png","joao_v_s4.png","joao_v_s5.png","joao_v_s6.png"], "lote-santo-joao-cruz", "## SANTO VIDA"),
    "2026-12-16": (["nat16_reel.mp4"], "lote-novena-natal", "## PREPARE DIA 1 HORA E LUGAR"),  # REEL Prepare o coracao
    "2026-12-17": (["nat17_capa.png", "nat17_s2.png", "nat17_s3.png", "nat17_s4.png"], "lote-novena-natal", "## PREPARE DIA 2 PRIMEIRO MINUTO"),  # CARROSSEL Prepare o coracao
    "2026-12-18": (["nat18_reel.mp4"], "lote-novena-natal", "## PREPARE DIA 3 DISTRACAO"),  # REEL Prepare o coracao
    "2026-12-19": (["nat19_capa.png", "nat19_s2.png", "nat19_s3.png", "nat19_s4.png"], "lote-novena-natal", "## PREPARE DIA 4 PALAVRA DO DIA"),  # CARROSSEL Prepare o coracao
    "2026-12-20": (["nat20_reel.mp4"], "lote-novena-natal", "## PREPARE DIA 5 SEM SENTIR NADA"),  # REEL Prepare o coracao
    "2026-12-21": (["nat21_capa.png", "nat21_s2.png", "nat21_s3.png", "nat21_s4.png"], "lote-novena-natal", "## PREPARE DIA 6 CORPO"),  # CARROSSEL Prepare o coracao
    "2026-12-22": (["nat22_reel.mp4"], "lote-novena-natal", "## PREPARE DIA 7 MAGNIFICAT"),  # REEL Prepare o coracao
    "2026-12-23": (["nat23_capa.png", "nat23_s2.png", "nat23_s3.png", "nat23_s4.png"], "lote-novena-natal", "## PREPARE DIA 8 O QUE INCOMODA"),  # CARROSSEL Prepare o coracao
    "2026-12-24": (["nat24_reel.mp4"], "lote-novena-natal", "## PREPARE DIA 9 DIA 26"),  # REEL Prepare o coracao
    # ===== Natal 25 a 30/12 (feed aprovado pelo Felipe em 15/12; 28 e 31 aguardam OK) =====
    "2026-12-25": (["d25_capa.png", "d25_s2.png", "d25_s3.png", "d25_s4.png"], "lote-natal-oitava", "## NATAL TERESINHA CARROSSEL"),
    "2026-12-26": (["d26_card.png"], "lote-natal-oitava", "## DEPOIS DA GRACA CARD"),
    "2026-12-27": (["d27_capa.png", "d27_s2.png", "d27_s3.png", "d27_s4.png"], "lote-natal-oitava", "## FILHOS PEQUENOS CARROSSEL"),
    "2026-12-29": (["d29_post.png"], "lote-natal-oitava", "## BALANCO DO ANO INFOGRAFICO"),
    "2026-12-30": (["d30_card.png"], "lote-natal-oitava", "## DETERMINADA DETERMINACAO CARD"),
    "2026-12-28": (["d28_reel.mp4"], "lote-natal-oitava", "## CACHOEIRA SANTOS INOCENTES"),  # REEL papel recortado (OK do Felipe 21/12)
    "2026-12-31": (["d31_reel.mp4"], "lote-natal-oitava", "## FLOR FIM DE ANO"),  # REEL papel recortado (OK do Felipe 21/12)
    # ===== A hora marcada 01-07/01/2027 (OK do Felipe 21/12) =====
    "2027-01-01": (["j01_card.png"], "lote-hora-marcada", "## MAE DE DEUS CARD"),
    "2027-01-02": (["j02_reel.mp4"], "lote-hora-marcada", "## SEGUNDA EU COMECO REEL"),
    "2027-01-03": (["j03_capa.png", "j03_s2.png", "j03_s3.png", "j03_s4.png"], "lote-hora-marcada", "## EPIFANIA CARROSSEL"),
    "2027-01-04": (["j04_capa.png", "j04_s2.png", "j04_s3.png"], "lote-hora-marcada", "## DIA NO PAPEL CARROSSEL"),
    "2027-01-05": (["j05_reel.mp4"], "lote-hora-marcada", "## COLHERZINHA DE OLEO REEL"),
    "2027-01-06": (["j06_reel.mp4"], "lote-hora-marcada", "## QUATRO VERDADES REEL"),
    "2027-01-07": (["j07_capa.png", "j07_s2.png", "j07_s3.png"], "lote-hora-marcada", "## CUMPLICE CARROSSEL"),
    # ===== Sentei pra rezar. E agora? 08-14/01/2027 (OK do Felipe 22/12) =====
    "2027-01-08": (["cinco_passos_reel.mp4"], "lote-cinco-passos", "## CINCO PASSOS REEL"),  # REEL no lugar do carrossel s08 (OK do Felipe 26/12)
    "2027-01-09": (["s09_reel.mp4"], "lote-sentei", "## EU NAO SEI REZAR REEL"),
    "2027-01-10": (["s10_card.png"], "lote-sentei", "## BATISMO DO SENHOR CARD"),
    "2027-01-11": (["s11_capa.png", "s11_s2.png", "s11_s3.png", "s11_s4.png", "s11_s5.png", "s11_s6.png"], "lote-sentei", "## QUATRO SALMOS CARROSSEL"),
    "2027-01-12": (["s12_reel.mp4"], "lote-sentei", "## RECONHECI PELOS PASSOS REEL"),
    "2027-01-13": (["s13_reel.mp4"], "lote-sentei", "## MANGUEIRA DOIS SABORES REEL"),
    "2027-01-14": (["s14_capa.png", "s14_s2.png", "s14_s3.png", "s14_s4.png", "s14_s5.png", "s14_s6.png"], "lote-sentei", "## A ORACAO MUDA DEUS CARROSSEL"),
    "2027-01-15": (["f15_reel.mp4"], "lote-fala-senhor", "## PRIMEIRO FALAR DEPOIS CALAR REEL"),
    "2027-01-16": (["f16_capa.png", "f16_s2.png", "f16_s3.png", "f16_s4.png", "f16_s5.png", "f16_s6.png"], "lote-fala-senhor", "## DENTRO DA BARCA CARROSSEL"),
    "2027-01-17": (["f17_card.png"], "lote-fala-senhor", "## MENINO SAMUEL CARD"),
    "2027-01-18": (["f18_reel.mp4"], "lote-fala-senhor", "## ELE VAI ME ENCONTRAR AQUI REEL"),
    "2027-01-19": (["f19_capa.png", "f19_s2.png", "f19_s3.png", "f19_s4.png", "f19_s5.png", "f19_s6.png"], "lote-fala-senhor", "## QUATRO JANELAS CARROSSEL"),
    "2027-01-20": (["f20_reel.mp4"], "lote-fala-senhor", "## SUBLINHADO VERMELHO REEL"),
    "2027-01-21": (["f21_capa.png", "f21_s2.png", "f21_s3.png", "f21_s4.png", "f21_s5.png", "f21_s6.png"], "lote-fala-senhor", "## JESUS ESCUTA PRIMEIRO CARROSSEL"),
    # ===== EXTRA feeds 29-30/07 (dias que estavam sem feed) =====
    "2026-07-29": (["06_jesus-eu-confio-em-vos.mp4"], "lote-reels-fundos", "REEL 06"),  # REEL (substitui card avulso)
    "2026-07-30": (["07_em-tuas-maos-pai.mp4"], "lote-reels-fundos", "REEL 07"),  # REEL (substitui card avulso)
    # ===== PONTE 01-03/08 (jaculatorias, bridge p/ agosto) =====
    "2026-08-01": (["p1_post.png"], "lote-ponte-ago", "PONTE 01/08"),
    "2026-08-02": (["p2_post.png"], "lote-ponte-ago", "PONTE 02/08"),
    "2026-08-03": (["p3_post.png"], "lote-ponte-ago", "PONTE 03/08"),
    # ===== AGOSTO (4 semanas tematicas geradas 07/07) =====
    "2026-08-04": (["d1_capa.png", "d1_s2.png", "d1_s3.png", "d1_s4.png"], "lote-ago1-palavra", "SEG 04/08"),
    "2026-08-05": (["d2_post.png"], "lote-ago1-palavra", "TER 05/08"),
    "2026-08-06": (["reel_jesus-inventado.mp4"], "lote-ago1-palavra", "QUA 06/08"),
    "2026-08-07": (["d4_capa.png", "d4_s2.png", "d4_s3.png", "d4_s4.png"], "lote-ago1-palavra", "QUI 07/08"),
    "2026-08-08": (["18_se-deus-e-por-nos.mp4"], "lote-reels-fundos", "REEL 18"),  # REEL (substitui card avulso)
    "2026-08-09": (["d6_post.png"], "lote-ago1-palavra", "SÁB 09/08"),
    "2026-08-10": (["d7_capa.png", "d7_s2.png", "d7_s3.png", "d7_s4.png"], "lote-ago1-palavra", "DOM 10/08"),
    "2026-08-11": (["d1_capa.png", "d1_s2.png", "d1_s3.png", "d1_s4.png"], "lote-ago2-transforma", "SEG 11/08"),
    "2026-08-12": (["reel_humildade-verdade.mp4"], "lote-ago2-transforma", "TER 12/08"),
    "2026-08-13": (["d3_post.png"], "lote-ago2-transforma", "QUA 13/08"),
    "2026-08-14": (["d4_capa.png", "d4_s2.png", "d4_s3.png", "d4_s4.png"], "lote-ago2-transforma", "QUI 14/08"),
    "2026-08-15": (["16_onde-nao-ha-amor.mp4"], "lote-reels-fundos", "REEL 16"),  # REEL (substitui card avulso)
    "2026-08-16": (["d6_post.png"], "lote-ago2-transforma", "SÁB 16/08"),
    "2026-08-17": (["d7_capa.png", "d7_s2.png", "d7_s3.png", "d7_s4.png"], "lote-ago2-transforma", "DOM 17/08"),
    "2026-08-18": (["d1_capa.png", "d1_s2.png", "d1_s3.png", "d1_s4.png"], "lote-ago3-fundo", "SEG 18/08"),
    "2026-08-19": (["d2_post.png"], "lote-ago3-fundo", "TER 19/08"),
    "2026-08-20": (["reel_castelo-1a-sala.mp4"], "lote-ago3-fundo", "QUA 20/08"),
    "2026-08-21": (["d4_capa.png", "d4_s2.png", "d4_s3.png", "d4_s4.png"], "lote-ago3-fundo", "QUI 21/08"),
    "2026-08-22": (["15_abandono-me-em-ti.mp4"], "lote-reels-fundos", "REEL 15"),  # REEL (substitui card avulso)
    "2026-08-23": (["d6_post.png"], "lote-ago3-fundo", "SÁB 23/08"),
    "2026-08-24": (["d7_capa.png", "d7_s2.png", "d7_s3.png", "d7_s4.png"], "lote-ago3-fundo", "DOM 24/08"),
    "2026-08-25": (["d1_capa.png", "d1_s2.png", "d1_s3.png", "d1_s4.png"], "lote-ago4-vida", "SEG 25/08"),
    "2026-08-26": (["reel_desemboca-na-missa.mp4"], "lote-ago4-vida", "TER 26/08"),
    "2026-08-27": (["d3_post.png"], "lote-ago4-vida", "QUA 27/08"),
    "2026-08-28": (["d4_capa.png", "d4_s2.png", "d4_s3.png", "d4_s4.png"], "lote-ago4-vida", "QUI 28/08"),
    "2026-08-29": (["23_chuva-de-rosas.mp4"], "lote-reels-fundos", "REEL 23"),  # REEL (substitui card avulso)
    "2026-08-30": (["d6_post.png"], "lote-ago4-vida", "SÁB 30/08"),
    "2026-08-31": (["d7_capa.png", "d7_s2.png", "d7_s3.png", "d7_s4.png"], "lote-ago4-vida", "DOM 31/08"),
    "2026-07-02": (["ter07_post_sono.png"], "lote-06-12-jul", "TER 07/07"),
    "2026-07-03": (["qua08_post_voltar.png"], "lote-06-12-jul", "QUA 08/07"),
    "2026-07-04": (["qui09_post1_capa.png", "qui09_post2.png", "qui09_post3.png", "qui09_post4.png"], "lote-06-12-jul", "QUI 09/07"),
    "2026-07-05": (["aprov_teresa_so_deus_basta.png"], "lote-frases-santo", "APROV 18 TERESA SO DEUS BASTA"),
    "2026-07-06": (["sab11_post_sinais.png"], "lote-06-12-jul", "SÁB 11/07"),
    "2026-07-07": (["dom12_post1_capa.png", "dom12_post2.png", "dom12_post3.png", "dom12_post4.png"], "lote-06-12-jul", "DOM 12/07"),
    "2026-07-08": (["seg13_post1_capa.png", "seg13_post2.png", "seg13_post3.png", "seg13_post4.png"], "lote-13-19-jul", "SEG 13/07"),
    "2026-07-09": (["aprov_joao_entardecer.png"], "lote-frases-santo", "APROV 15 JOAO ENTARDECER"),
    "2026-07-10": (["qua15_post1_capa.png", "qua15_post2.png", "qua15_post3.png", "qua15_post4.png"], "lote-13-19-jul", "QUA 15/07"),
    "2026-07-11": (["qui16_post_sede.png"], "lote-13-19-jul", "QUI 16/07"),
    "2026-07-12": (["aprov_teresinha_olhar.png"], "lote-frases-santo", "APROV 16 TERESINHA OLHAR"),
    "2026-07-13": (["sab18_post_refri.png"], "lote-13-19-jul", "SAB 18/07"),
    "2026-07-14": (["dom19_post1_capa.png", "dom19_post2.png", "dom19_post3.png", "dom19_post4.png"], "lote-13-19-jul", "DOM 19/07"),
    # --- Frases dos santos (APROVADAS pelo Felipe: arte final feita no ChatGPT) ---
    "2026-07-15": (["s1_capa.png", "s2.png", "s3.png", "s4.png", "s5.png", "s6.png", "s7.png", "s8.png"], "lote-carrossel-08", "Legenda do post"),  # CARROSSEL #8 distracao (grade 2/sem aprovada 11/07; bumpou APROV 17 JOAO ONDE AMOR)
    "2026-07-16": (["ter14_post_jaculatorias.png"], "lote-13-19-jul", "TER 14/07"),
    "2026-07-17": (["sex17_post_aguas.png"], "lote-13-19-jul", "SEX 17/07"),
    "2026-07-18": (["sex10_post_tristeza.png"], "lote-06-12-jul", "SEX 10/07"),
    "2026-07-19": (["s1_capa.png", "s2.png", "s3.png", "s4.png", "s5.png", "s6.png", "s7.png", "s8.png"], "lote-carrossel-14", "Legenda do post"),  # CARROSSEL #14 filho no colo (bumpou JAC 19 SEDE)
    "2026-07-20": (["jac_tusabes_drama.png"], "lote-frases-santo", "JAC 20 TU SABES"),
    # Slots 19-20/07 em aberto; as demais
    # frases aguardam arte aprovada. Nao agendadas p/ nao publicar versao nao aprovada.
    # "2026-07-19": (["frase05_joao.png"], "lote-frases-santo", "FRASE 05 19/07"),
    # "2026-07-20": (["frase06_teresinha.png"], "lote-frases-santo", "FRASE 06 20/07"),
    # --- Série Santos do Carmelo (arte + mini bio) ---
    "2026-07-21": (["teresa_final.png"], "serie-santos-carmelo", "STA TERESA 21/07"),
    "2026-07-22": (["madalena_card.png"], "lote-santo-madalena", "MADALENA 22/07"),  # SANTO DO DIA Maria Madalena (double exposure aprovado Felipe 22/07; empurrou carrossel #9 secura -> 23/07)
    "2026-07-23": (["s1_capa.png", "s2.png", "s3.png", "s4.png", "s5.png", "s6.png", "s7.png", "s8.png"], "lote-carrossel-09", "Legenda do post"),  # CARROSSEL #9 secura (movido de 22/07 pela Madalena)
    "2026-07-25": (["22_rezar-com-filho-no-colo.mp4"], "lote-reels-fundos", "REEL 22"),  # REEL (substitui card avulso)
    "2026-07-26": (["s1_capa.png", "s2.png", "s3.png", "s4.png", "s5.png", "s6.png", "s7.png", "s8.png"], "lote-carrossel-15", "Legenda do post"),  # CARROSSEL #15 microrrezas (bumpou JAC2 CORCA)
    "2026-07-28": (["21_seja-feita-a-vossa-vontade.mp4"], "lote-reels-fundos", "REEL 21"),  # REEL (substitui card avulso)
    "2026-07-24": (["joao_final.png"], "serie-santos-carmelo", "SAO JOAO 24/07"),
    "2026-07-27": (["teresinha_final.png"], "serie-santos-carmelo", "STA TERESINHA 27/07"),
    # --- Carrossel "Jaculatorias pra rezar o dia inteiro" (para guardar) ---
    "2026-07-31": (["carrossel/01_capa.png", "carrossel/02_confio.png", "carrossel/03_aumentai_fe.png", "carrossel/04_abba.png", "carrossel/05_espirito.png", "carrossel/06_mae.png", "carrossel/07_sao_jose.png", "carrossel/08_misericordia.png", "carrossel/09_tudo_bem.png", "carrossel/10_fim.png"], "lote-jaculatorias", "CARROSSEL JACULATORIAS"),
    # --- Reel animado Remotion (extra de novembro) ---
    "2026-11-01": (["reel_so_deus_basta.mp4"], "lote-reels-animados", "## 01/11 REEL SO DEUS BASTA"),  # REEL
}


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def extrair_legenda(lote, secao):
    """Le .../instagram/<lote>/LEGENDAS.md e extrai a legenda da secao dada."""
    md = (INSTA / lote / "LEGENDAS.md").read_text(encoding="utf-8")
    i = md.find(secao)
    if i < 0:
        raise RuntimeError(f"secao '{secao}' nao encontrada em {lote}/LEGENDAS.md")
    j = md.find("**Legenda:**", i)
    if j < 0:
        raise RuntimeError(f"'**Legenda:**' nao encontrada apos '{secao}'")
    start = j + len("**Legenda:**")
    ends = [x for x in (md.find("**Stories:**", start), md.find("\n---", start), md.find("\n## ", start)) if x != -1]
    end = min(ends) if ends else len(md)
    bruto = md[start:end].strip()
    # anotacoes internas do LEGENDAS.md NUNCA vao pro Instagram:
    # linhas de citacao (>) e linhas de marcacao (**Nota:**, **Obs:**) sao editoriais.
    limpas = []
    for linha in bruto.split("\n"):
        s = linha.strip()
        if s.startswith(">"):
            continue
        if re.match(r"^\*\*(nota|obs|observacao|observação|interno|lembrete)\b", s, re.I):
            continue
        limpas.append(linha)
    legenda = "\n".join(limpas).strip()
    legenda = re.sub(r"\n{3,}", "\n\n", legenda)
    if not legenda:
        raise RuntimeError(f"legenda vazia apos limpeza em {lote} / {secao}")
    return legenda


def registrar(status):
    log = HERE / "poster_log.txt"
    with open(log, "a", encoding="utf-8") as f:
        f.write(f"[{now()}] {status}\n")
    print(f"[{now()}] {status}")


def _load_state(p):
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        try:
            os.replace(p, p.with_suffix(".corrupto.bak"))
        except Exception:
            pass
        return {}


def _save_state(p, d):
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def ja_postado(data):
    return data in _load_state(HERE / "posted.json")


def marcar_postado(data, media_id):
    p = HERE / "posted.json"
    d = _load_state(p)
    d[data] = {"quando": now(), "media_id": media_id}
    _save_state(p, d)


def main():
    hoje = datetime.date.today().strftime("%Y-%m-%d")
    if hoje not in CAL:
        registrar(f"sem conteudo para hoje ({hoje}) — nada postado.")
        return
    if ja_postado(hoje):
        registrar(f"{hoje} ja foi postado antes — pulando (sem republicar).")
        return
    # BACKUP NA NUVEM: se o feed do dia ja esta no ar (o PC do Felipe postou,
    # ou foi manual), registra e sai. Se a checagem falhar, NAO posta (nunca duplicar).
    try:
        secrets = load_secrets()
        # Santo do dia e peca EXTRA da manha: nao pode bloquear o feed regular das 12h.
        # Nos dias com santo, so conta como "ja no ar" um feed publicado a partir das 11h BRT
        # (o regular), ignorando o reel do santo postado cedo; e desconsidera o id do santo.
        _so_apos = 11 if hoje in CAL_SANTO_DATES else None
        _excl = santo_feed_ids_hoje(hoje)
        if feed_ja_hoje(secrets["IG_USER_ID"], secrets["ACCESS_TOKEN"], hoje, so_apos_hora=_so_apos, excluir_ids=_excl):
            marcar_postado(hoje, "ja-no-ar (PC ou manual)")
            registrar(f"{hoje}: feed do dia ja esta no ar backup nao precisou agir.")
            return
    except Exception as e:
        registrar(f"AVISO {hoje}: checagem 'ja no ar' falhou ({repr(e)[:150]}) NAO posto para nao arriscar duplicata.")
        _alerta_falha(f"Feed {hoje} (checagem)", e)
        return
    imgs_rel, lote, secao = CAL[hoje]
    imgs = [str(INSTA / lote / n) for n in imgs_rel]
    faltando = [p for p in imgs if not Path(p).exists()]
    if faltando:
        registrar(f"ERRO {hoje}: imagens faltando: {faltando}")
        return
    try:
        legenda = extrair_legenda(lote, secao)
        eh_reel = len(imgs) == 1 and imgs[0].lower().endswith((".mp4", ".mov"))
        if eh_reel:
            media_id = publish_reel(secrets["IG_USER_ID"], imgs[0], legenda, secrets, share_to_feed=True)
        else:
            media_id = publish(secrets["IG_USER_ID"], imgs, legenda, secrets)
        marcar_postado(hoje, media_id)
        registrar(f"OK {hoje}: publicado ({len(imgs)} img) media_id={media_id}")
        _alerta_ok(f"Feed {hoje} ({secao})", media_id)
    except Exception as e:
        registrar(f"ERRO {hoje}: {repr(e)[:300]}")
        _alerta_falha(f"Feed {hoje}", e)


if __name__ == "__main__":
    main()
