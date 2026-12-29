#!/usr/bin/env python3
"""
Poster de STORIES do @felipebzr_ via API (media_type=STORIES).
Versao NUVEM (GitHub Actions, BACKUP do PC). Recebe o slot: 'manha' (story1) ou 'tarde' (story2).
Publica o story-imagem do dia. Nossos stories tem a pergunta na arte e a
interacao vem por resposta na DM (a API nao poe figurinha nativa, e nao usamos).

Uso (as tarefas do Windows chamam):
    python poster_stories.py manha
    python poster_stories.py tarde
"""
import sys, json, datetime, os, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
INSTA = HERE.parent
sys.path.insert(0, str(HERE))
from postar_instagram_api import container_com_fallback, _get, _post, wait_ready, load_secrets, stories_hoje_brt, stories_hoje_ids_brt  # noqa
from postar_instagram_api import host_github, hosts_chain, _erro_de_download  # noqa  (story em video)
try:
    from poster_santo import CAL_SANTO_DATES, santo_story_ids_hoje  # santo do dia = peca EXTRA
except Exception:
    CAL_SANTO_DATES = set()
    def santo_story_ids_hoje(_h):
        return []
try:
    from alerta_telegram import alertar_falha as _alerta_falha, alertar_sucesso as _alerta_ok
except Exception:
    def _alerta_falha(*a, **k):
        return False
    def _alerta_ok(*a, **k):
        return False


# data -> (story_manha, story_tarde, lote)
CAL_S = {
    # ===== SETEMBRO domingos de CTA (stories, aprovado 31/08) =====
    "2026-09-06": ("dom06_story1.png", "cta_novena_story.png", "lote-cta"),
    "2026-09-13": ("dom13_story1.png", "cta_site_story.png", "lote-cta"),
    # ===== SETEMBRO Semana 11 (stories 20 a 30/09, aprovado 31/08) =====
    "2026-09-20": ("dom20_story1.png", "dom20_story2.png", "lote-set4-gula"),
    "2026-09-21": ("d1_story1.png", "d1_story2.png", "lote-set4-gula"),
    "2026-09-22": ("d2_story1.png", "d2_story2.png", "lote-set4-gula"),
    "2026-09-23": ("d3_story1.png", "d3_story2.png", "lote-set4-gula"),
    "2026-09-24": ("d4_story1.png", "d4_story2.png", "lote-set4-gula"),
    "2026-09-25": ("d5_story1.png", "d5_story2.png", "lote-set4-gula"),
    "2026-09-26": ("d6_story1.png", "d6_story2.png", "lote-set4-gula"),
    "2026-09-27": ("dom27_story1.png", "dom27_story2.png", "lote-set4-gula"),
    "2026-09-28": ("p1_story1.png", "p1_story2.png", "lote-set4-gula"),
    "2026-09-29": ("p2_story1.png", "p2_story2.png", "lote-set4-gula"),
    "2026-09-30": ("p3_story1.png", "p3_story2.png", "lote-set4-gula"),
    # ===== PONTE 01-03/08 (stories jaculatoria manha) =====
    "2026-08-01": ("p1_story.png", "lote-extra/s11.png", "lote-ponte-ago"),
    "2026-08-02": ("p2_story.png", "lote-extra/s12.png", "lote-ponte-ago"),
    "2026-08-03": ("p3_story.png", "lote-extra/s13.png", "lote-ponte-ago"),
    # ===== AGOSTO (stories das 4 semanas tematicas) =====
    "2026-08-04": ("d1_story1.png", "d1_story2.png", "lote-ago1-palavra"),
    "2026-08-05": ("d2_story1.png", "d2_story2.png", "lote-ago1-palavra"),
    "2026-08-06": ("d3_story1.png", "d3_story2.png", "lote-ago1-palavra"),
    "2026-08-07": ("d4_story1.png", "d4_story2.png", "lote-ago1-palavra"),
    "2026-08-08": ("d5_story1.png", "d5_story2.png", "lote-ago1-palavra"),
    "2026-08-09": ("d6_story1.png", "d6_story2.png", "lote-ago1-palavra"),
    "2026-08-10": ("d7_story1.png", "d7_story2.png", "lote-ago1-palavra"),
    "2026-08-11": ("d1_story1.png", "d1_story2.png", "lote-ago2-transforma"),
    "2026-08-12": ("d2_story1.png", "d2_story2.png", "lote-ago2-transforma"),
    "2026-08-13": ("d3_story1.png", "d3_story2.png", "lote-ago2-transforma"),
    "2026-08-14": ("d4_story1.png", "d4_story2.png", "lote-ago2-transforma"),
    "2026-08-15": ("d5_story1.png", "d5_story2.png", "lote-ago2-transforma"),
    "2026-08-16": ("d6_story1.png", "d6_story2.png", "lote-ago2-transforma"),
    "2026-08-17": ("d7_story1.png", "d7_story2.png", "lote-ago2-transforma"),
    "2026-08-18": ("d1_story1.png", "d1_story2.png", "lote-ago3-fundo"),
    "2026-08-19": ("d2_story1.png", "d2_story2.png", "lote-ago3-fundo"),
    "2026-08-20": ("d3_story1.png", "d3_story2.png", "lote-ago3-fundo"),
    "2026-08-21": ("d4_story1.png", "d4_story2.png", "lote-ago3-fundo"),
    "2026-08-22": ("d5_story1.png", "d5_story2.png", "lote-ago3-fundo"),
    "2026-08-23": ("d6_story2.png", "d6_story1.png", "lote-ago3-fundo"),  # swap: manha standalone; tarde (offender) cita infografico
    "2026-08-24": ("d7_story1.png", "d7_story2.png", "lote-ago3-fundo"),
    "2026-08-25": ("d1_story1.png", "d1_story2.png", "lote-ago4-vida"),
    "2026-08-26": ("d2_story1.png", "d2_story2.png", "lote-ago4-vida"),
    "2026-08-27": ("d3_story1.png", "d3_story2.png", "lote-ago4-vida"),  # d3_story1 refeito self-contained (sem tease "4 passos"); ordem natural
    "2026-08-28": ("d4_story1.png", "d4_story2.png", "lote-ago4-vida"),
    "2026-08-29": ("d5_story1.png", "d5_story2.png", "lote-ago4-vida"),
    "2026-08-30": ("d6_story2.png", "d6_story1.png", "lote-ago4-vida"),  # swap: manha standalone; tarde (offender) cita infografico
    "2026-08-31": ("d7_story1.png", "d7_story2.png", "lote-ago4-vida"),
    # ===== SETEMBRO Semana 1 (stories) =====
    "2026-09-01": ("d1_story1.png", "d1_story2.png", "lote-set1-castelo"),
    "2026-09-02": ("d2_story1.png", "d2_story2.png", "lote-set1-castelo"),
    "2026-09-03": ("d3_story1.png", "d3_story2.png", "lote-set1-castelo"),
    "2026-09-04": ("d4_story1.png", "d4_story2.png", "lote-set1-castelo"),
    "2026-09-05": ("d5_story1.png", "d5_story2.png", "lote-set1-castelo"),
    # ===== SETEMBRO Semana 2 (stories) =====
    "2026-09-07": ("d1_story1.png", "d1_story2.png", "lote-set2-perseveranca"),
    "2026-09-08": ("d2_story1.png", "d2_story2.png", "lote-set2-perseveranca"),
    "2026-09-09": ("d3_story1.png", "d3_story2.png", "lote-set2-perseveranca"),
    "2026-09-10": ("d4_story1.png", "d4_story2.png", "lote-set2-perseveranca"),
    "2026-09-11": ("d5_story1.png", "d5_story2.png", "lote-set2-perseveranca"),
    "2026-09-12": ("d6_story1.png", "d6_story2.png", "lote-set2-perseveranca"),
    # ===== SETEMBRO Semana 3 (stories) =====
    "2026-09-14": ("d1_story1.png", "d1_story2.png", "lote-set3-quarta-morada"),
    "2026-09-15": ("d2_story1.png", "d2_story2.png", "lote-set3-quarta-morada"),
    "2026-09-16": ("d3_story1.png", "d3_story2.png", "lote-set3-quarta-morada"),
    "2026-09-17": ("d4_story1.png", "d4_story2.png", "lote-set3-quarta-morada"),
    "2026-09-18": ("d5_story1.png", "d5_story2.png", "lote-set3-quarta-morada"),
    "2026-09-19": ("d6_story1.png", "d6_story2.png", "lote-set3-quarta-morada"),
    # ===== OUTUBRO - Mes de Santa Teresa de Avila (stories 2/dia) =====
    "2026-10-01": ("d01_story1.png", "d01_story2.png", "lote-outubro"),
    "2026-10-02": ("d02_story1.png", "d02_story2.png", "lote-outubro"),
    "2026-10-03": ("d03_story1.png", "d03_story2.png", "lote-outubro"),
    "2026-10-04": ("d04_story1.png", "d04_story2.png", "lote-outubro"),
    "2026-10-05": ("d05_story1.png", "d05_story2.png", "lote-outubro"),
    "2026-10-06": ("d06_story1.png", "d06_story2.png", "lote-outubro"),
    "2026-10-07": ("d07_story1.png", "d07_story2.png", "lote-outubro"),
    "2026-10-08": ("d08_story1.png", "d08_story2.png", "lote-outubro"),
    "2026-10-09": ("d09_story1.png", "d09_story2.png", "lote-outubro"),
    "2026-10-10": ("d10_story1.png", "d10_story2.png", "lote-outubro"),
    "2026-10-11": ("d11_story1.png", "d11_story2.png", "lote-outubro"),
    "2026-10-12": ("d12_story1_MARIANO.png", "d12_story2_MARIANO.png", "lote-outubro"),
    "2026-10-13": ("d13_story1.png", "d13_story2.png", "lote-outubro"),
    "2026-10-14": ("d14_story1.png", "d14_story2.png", "lote-outubro"),
    "2026-10-15": ("d15_story1.png", "d15_story2.png", "lote-outubro"),
    "2026-10-16": ("d16_story1.png", "d16_story2.png", "lote-outubro"),
    "2026-10-17": ("d17_story1.png", "lote-teresa-stories/t01_17-10_esc_monsieur_muralha_story.mp4", "lote-outubro"),
    "2026-10-18": ("d18_story1.png", "d18_story2.png", "lote-outubro"),
    "2026-10-19": ("d19_story1.png", "lote-teresa-stories/t02_19-10_esc_monsieur_muralha_story.mp4", "lote-outubro"),
    "2026-10-20": ("d20_story1.png", "d20_story2.png", "lote-outubro"),
    "2026-10-21": ("d21_story1.png", "lote-teresa-stories/t03_21-10_esc_monsieur_muralha_story.mp4", "lote-outubro"),
    "2026-10-22": ("d22_story1.png", "d22_story2.png", "lote-outubro"),
    "2026-10-23": ("d23_story1.png", "lote-teresa-stories/t04_23-10_esc_monsieur_muralha_story.mp4", "lote-outubro"),
    "2026-10-24": ("d24_story1.png", "d24_story2.png", "lote-outubro"),
    "2026-10-25": ("d25_story1.png", "lote-teresa-stories/t05_25-10_esc_monsieur_muralha_story.mp4", "lote-outubro"),
    "2026-10-26": ("d26_story1.png", "d26_story2.png", "lote-outubro"),
    "2026-10-27": ("d27_story1.png", "lote-teresa-stories/t06_27-10_esc_monsieur_muralha_story.mp4", "lote-outubro"),
    "2026-10-28": ("d28_story1.png", "d28_story2.png", "lote-outubro"),
    "2026-10-29": ("d29_story1.png", "lote-teresa-stories/t07_29-10_esc_monsieur_muralha_story.mp4", "lote-outubro"),
    "2026-10-30": ("d30_story1.png", "d30_story2.png", "lote-outubro"),
    "2026-10-31": ("d31_story1.png", "lote-teresa-stories/t08_31-10_esc_monsieur_muralha_story.mp4", "lote-outubro"),
    "2026-11-02": (None, "lote-teresa-stories/c01_02-11_story.mp4", "lote-novembro"),
    "2026-11-01": ("lote-todos-santos-stories/ts_story1.png", "lote-todos-santos-stories/ts_story2.png", "lote-novembro"),
    "2026-11-04": ("lote-set1-corpo/d2_story1.png", "lote-teresa-stories/c02_04-11_story.mp4", "lote-novembro"),
    "2026-11-06": ("lote-set1-corpo/d4_story1.png", "lote-teresa-stories/c03_06-11_story.mp4", "lote-novembro"),
    "2026-11-08": ("lote-set1-corpo/d7_story1.png", "lote-teresa-stories/c04_08-11_story.mp4", "lote-novembro"),
    "2026-11-10": ("lote-set3-amizade/seg15_story1.png", "lote-teresa-stories/c05_10-11_story.mp4", "lote-novembro"),
    "2026-11-12": ("lote-set3-amizade/qua17_story1.png", "lote-teresa-stories/c06_12-11_story.mp4", "lote-novembro"),
    "2026-11-14": ("lote-set3-amizade/sex19_story1.png", "lote-teresa-stories/c07_14-11_story.mp4", "lote-novembro"),
    "2026-11-16": ("lote-set3-amizade/dom21_story1.png", "lote-teresa-stories/c08_16-11_story.mp4", "lote-novembro"),
    "2026-11-18": ("lote-set5-acidia-deus/n18_story1.png", "lote-teresa-stories/c09_18-11_story.mp4", "lote-novembro"),
    "2026-11-20": ("lote-set5-acidia-deus/n20_story1.png", "lote-teresa-stories/c10_20-11_story.mp4", "lote-novembro"),
    "2026-11-22": ("lote-set5-acidia-deus/n22_story1.png", "lote-teresa-stories/c11_22-11_story.mp4", "lote-novembro"),
    "2026-11-24": ("lote-set5-acidia-deus/n24_story1.png", "lote-teresa-stories/c12_24-11_story.mp4", "lote-novembro"),
    "2026-11-26": ("lote-set5-acidia-deus/n26_story1.png", "lote-teresa-stories/c13_26-11_story.mp4", "lote-novembro"),
    "2026-11-28": ("lote-set5-acidia-deus/n28_story1.png", "lote-teresa-stories/c14_28-11_story.mp4", "lote-novembro"),
    "2026-11-30": ("lote-set5-acidia-deus/n30_story1.png", "lote-teresa-stories/c15_30-11_story.mp4", "lote-novembro"),
    "2026-11-03": ("lote-set1-corpo/d1_story1.png", "lote-set1-corpo/d1_story2.png", "lote-novembro"),
    "2026-11-05": ("lote-set1-corpo/d3_story1.png", "lote-set1-corpo/d3_story2.png", "lote-novembro"),
    "2026-11-07": ("lote-set1-corpo/d5_story1.png", "lote-set1-corpo/d5_story2.png", "lote-novembro"),
    "2026-11-09": ("lote-set1-corpo/d6_story1.png", "lote-set1-corpo/d6_story2.png", "lote-novembro"),
    "2026-11-11": ("lote-set3-amizade/ter16_story1.png", "lote-set3-amizade/ter16_story2.png", "lote-novembro"),
    "2026-11-13": ("lote-set3-amizade/qui18_story1.png", "lote-set3-amizade/qui18_story2.png", "lote-novembro"),
    "2026-11-15": ("lote-set3-amizade/sab20_story1.png", "lote-set3-amizade/sab20_story2.png", "lote-novembro"),
    "2026-11-17": ("lote-set5-acidia-deus/n17_story1.png", "lote-set5-acidia-deus/n17_story2.png", "lote-novembro"),
    "2026-11-19": ("lote-set5-acidia-deus/n19_story1.png", "lote-set5-acidia-deus/n19_story2.png", "lote-novembro"),
    "2026-11-21": ("lote-set5-acidia-deus/n21_story1.png", "lote-set5-acidia-deus/n21_story2.png", "lote-novembro"),
    "2026-11-23": ("lote-set5-acidia-deus/n23_story1.png", "lote-set5-acidia-deus/n23_story2.png", "lote-novembro"),
    "2026-11-25": ("lote-set5-acidia-deus/n25_story1.png", "lote-set5-acidia-deus/n25_story2.png", "lote-novembro"),
    "2026-11-27": ("lote-set5-acidia-deus/n27_story1.png", "lote-set5-acidia-deus/n27_story2.png", "lote-novembro"),
    "2026-11-29": ("lote-set5-acidia-deus/n29_story1.png", "lote-set5-acidia-deus/n29_story2.png", "lote-novembro"),
    "2026-12-01": ("lote-dezembro-a/d01_story1.png", "lote-dezembro-a/d01_story2.png", "lote-dezembro"),
    "2026-12-02": ("lote-dezembro-a/d02_story1.png", "lote-teresa-stories/c01_02-12_story.mp4", "lote-dezembro"),
    "2026-12-03": ("lote-dezembro-a/d03_story1.png", "lote-dezembro-a/d03_story2.png", "lote-dezembro"),
    "2026-12-05": ("lote-dezembro-b/d05_story1.png", "lote-dezembro-b/d05_story2.png", "lote-dezembro"),
    "2026-12-07": ("lote-dezembro-b/d07_story1.png", "lote-dezembro-b/d07_story2.png", "lote-dezembro"),
    "2026-12-09": ("lote-dezembro-b/d09_story1.png", "lote-dezembro-b/d09_story2.png", "lote-dezembro"),
    "2026-12-11": ("lote-dezembro-b/d11_story1.png", "lote-dezembro-b/d11_story2.png", "lote-dezembro"),
    "2026-12-13": ("lote-dezembro-b/d13_story1.png", "lote-dezembro-b/d13_story2.png", "lote-dezembro"),
    "2026-12-15": ("lote-dezembro-b/d15_story1.png", "lote-dezembro-b/d15_story2.png", "lote-dezembro"),
    "2026-12-04": ("lote-dezembro-b/d04_story1.png", "lote-teresa-stories/c02_04-12_story.mp4", "lote-dezembro"),
    "2026-12-06": ("lote-dezembro-b/d06_story1.png", "lote-teresa-stories/c03_06-12_story.mp4", "lote-dezembro"),
    "2026-12-08": (None, "lote-teresa-stories/c04_08-12_story.mp4", "lote-dezembro"),
    "2026-12-10": ("lote-dezembro-b/d10_story1.png", "lote-teresa-stories/c05_10-12_story.mp4", "lote-dezembro"),
    "2026-12-12": (None, "lote-teresa-stories/c06_12-12_story.mp4", "lote-dezembro"),
    "2026-12-14": (None, "lote-teresa-stories/c07_14-12_story.mp4", "lote-dezembro"),
    "2026-12-16": ("lote-novena-natal/nat16_story1.png", "lote-teresa-stories/c08_16-12_story.mp4", "lote-dezembro"),
    "2026-12-18": ("lote-novena-natal/nat18_story1.png", "lote-teresa-stories/c09_18-12_story.mp4", "lote-dezembro"),
    "2026-12-20": ("lote-novena-natal/nat20_story1.png", "lote-teresa-stories/c10_20-12_story.mp4", "lote-dezembro"),
    "2026-12-22": ("lote-novena-natal/nat22_story1.png", "lote-teresa-stories/c11_22-12_story.mp4", "lote-dezembro"),
    "2026-12-24": ("lote-novena-natal/nat24_story1.png", "lote-teresa-stories/c12_24-12_story.mp4", "lote-dezembro"),
    "2026-12-17": ("lote-novena-natal/nat17_story1.png", "lote-novena-natal/nat17_story2.png", "lote-dezembro"),
    "2026-12-19": ("lote-novena-natal/nat19_story1.png", "lote-novena-natal/nat19_story2.png", "lote-dezembro"),
    "2026-12-21": ("lote-novena-natal/nat21_story1.png", "lote-novena-natal/nat21_story2.png", "lote-dezembro"),
    "2026-12-23": ("lote-novena-natal/nat23_story1.png", "lote-novena-natal/nat23_story2.png", "lote-dezembro"),
    "2026-12-26": (None, "lote-teresa-stories/c13_26-12_story.mp4", "lote-dezembro"),
    "2026-12-28": (None, "lote-teresa-stories/c14_28-12_story.mp4", "lote-dezembro"),
    "2026-12-30": (None, "lote-teresa-stories/c15_30-12_story.mp4", "lote-dezembro"),
    "2026-12-25": ("lote-natal-oitava/d25_story1.mp4", "lote-stories-natal-2512/m1_25-12_teresinha_menino_jesus_te_quero.mp4", "lote-dezembro"),
    "2026-12-27": ("lote-natal-oitava/d27_story1.mp4", "lote-stories-natal-2512/m2_27-12_teresinha_sagrada_familia_vida_comum.mp4", "lote-dezembro"),
    "2026-12-29": ("lote-natal-oitava/d29_story1.mp4", "lote-stories-natal-2512/m3_29-12_joao_cruz_ver_a_deus_com_os_olhos.mp4", "lote-dezembro"),
    "2026-12-31": ("lote-natal-oitava/d31_story1.mp4", "lote-stories-natal-2512/m4_31-12_teresa_neste_natal_um_grandissimo_amor.mp4", "lote-dezembro"),
    "2027-01-01": ("lote-hora-marcada/j01_story.png", "lote-stories-natal-2512/m5_01-01_teresa_alegria_de_alma_neste_natal.mp4", "lote-dezembro"),
    "2027-01-02": ("lote-hora-marcada/j02_story1.png", "lote-hora-marcada/j02_story2.png", "lote-dezembro"),
    "2027-01-03": ("lote-hora-marcada/j03_story1.png", "lote-hora-marcada/j03_story2.png", "lote-dezembro"),
    "2027-01-04": ("lote-hora-marcada/j04_story1.png", "lote-hora-marcada/j04_story2.png", "lote-dezembro"),
    "2027-01-05": ("lote-hora-marcada/j05_story1.png", "lote-hora-marcada/j05_story2.png", "lote-dezembro"),
    "2027-01-06": ("lote-hora-marcada/j06_story1.png", "lote-hora-marcada/j06_story2.png", "lote-dezembro"),
    "2027-01-07": ("lote-hora-marcada/j07_story1.png", "lote-hora-marcada/j07_story2.png", "lote-dezembro"),
    "2027-01-08": ("lote-sentei/s08_story1.png", "lote-cinco-passos/s08_story2_reel.png", "lote-dezembro"),
    "2027-01-09": ("lote-sentei/s09_story1.png", "lote-sentei/s09_story2.png", "lote-dezembro"),
    "2027-01-10": ("lote-sentei/s10_story1.png", "lote-sentei/s10_story2.png", "lote-dezembro"),
    "2027-01-11": ("lote-sentei/s11_story1.png", "lote-sentei/s11_story2.png", "lote-dezembro"),
    "2027-01-12": ("lote-sentei/s12_story1.png", "lote-sentei/s12_story2.png", "lote-dezembro"),
    "2027-01-13": ("lote-sentei/s13_story1.png", "lote-sentei/s13_story2.png", "lote-dezembro"),
    "2027-01-14": ("lote-sentei/s14_story1.png", "lote-sentei/s14_story2.png", "lote-dezembro"),
    "2027-01-15": ("lote-fala-senhor/f15_story1.png", "lote-fala-senhor/f15_story2.png", "lote-dezembro"),
    "2027-01-16": ("lote-fala-senhor/f16_story1.png", "lote-fala-senhor/f16_story2.png", "lote-dezembro"),
    "2027-01-17": ("lote-fala-senhor/f17_story1.png", "lote-fala-senhor/f17_story2.png", "lote-dezembro"),
    "2027-01-18": ("lote-fala-senhor/f18_story1.png", "lote-fala-senhor/f18_story2.png", "lote-dezembro"),
    "2027-01-19": ("lote-fala-senhor/f19_story1.png", "lote-fala-senhor/f19_story2.png", "lote-dezembro"),
    "2027-01-20": ("lote-fala-senhor/f20_story1.png", "lote-fala-senhor/f20_story2.png", "lote-dezembro"),
    "2027-01-21": ("lote-fala-senhor/f21_story1.png", "lote-fala-senhor/f21_story2.png", "lote-dezembro"),
    "2026-07-01": ("seg06_story1.png", "seg06_story2.png", "lote-06-12-jul"),
    "2026-07-02": ("ter07_story1.png", "ter07_story2.png", "lote-06-12-jul"),
    "2026-07-03": ("qua08_story1.png", "qua08_story2.png", "lote-06-12-jul"),
    "2026-07-04": ("qui09_story1.png", "qui09_story2.png", "lote-06-12-jul"),
    "2026-07-05": (None, "story_teresa_so_deus_basta.png", "lote-frases-santo"),
    "2026-07-18": ("sex10_story1.png", "sex10_story2.png", "lote-06-12-jul"),
    "2026-07-19": ("lote-extra/s1.png", "story_jac_sede.png", "lote-frases-santo"),
    "2026-07-20": ("lote-extra/s2.png", "story_jac_tusabes.png", "lote-frases-santo"),
    "2026-07-22": (None, "madalena_story.png", "lote-santo-madalena"),  # SANTO DO DIA Maria Madalena: so tarde (convite a rezar); manha sem story
    "2026-07-23": ("lote-extra/s4.png", "story_jac2_compaixao.png", "lote-frases-santo"),
    "2026-07-25": ("lote-extra/s5.png", "story_jac2_aquem_iremos.png", "lote-frases-santo"),
    "2026-07-26": ("lote-extra/s6.png", "story_jac2_corca.png", "lote-frases-santo"),
    "2026-07-28": ("lote-extra/s7.png", "story_jac2_arroz.png", "lote-frases-santo"),
    "2026-07-06": ("sab11_story1.png", "sab11_story2.png", "lote-06-12-jul"),
    "2026-07-07": ("dom12_story1.png", "dom12_story2.png", "lote-06-12-jul"),
    "2026-07-08": ("seg13_story1.png", "seg13_story2.png", "lote-13-19-jul"),
    "2026-07-09": ("lote-jaculatorias/jac_01_confio.png", "story_joao_entardecer.png", "lote-frases-santo"),
    "2026-07-10": ("qua15_story1.png", "qua15_story2.png", "lote-13-19-jul"),
    "2026-07-11": ("qui16_story1.png", "qui16_story2.png", "lote-13-19-jul"),
    "2026-07-12": ("lote-jaculatorias/jac_02_meu_tudo.png", "story_teresinha_olhar.png", "lote-frases-santo"),
    "2026-07-15": ("lote-jaculatorias/jac_03_aumentai_fe.png", "story_joao_onde_amor.png", "lote-frases-santo"),
    "2026-07-16": ("ter14_story1.png", "ter14_story2.png", "lote-13-19-jul"),
    "2026-07-17": ("sex17_story1.png", "sex17_story2.png", "lote-13-19-jul"),
    "2026-07-13": ("sab18_story1.png", "sab18_story2.png", "lote-13-19-jul"),
    "2026-07-14": ("dom19_story1.png", "dom19_story2.png", "lote-13-19-jul"),    # --- Serie "Jaculatoria de hoje" (stories, jul) ---
    "2026-07-21": ("jac_04_que_eu_veja.png", None, "lote-jaculatorias"),  # jac_05_abba guardada p/ 29/07 (Felipe 21/07)
    "2026-07-24": ("jac_06_meu_senhor.png", "jac_07_espirito.png", "lote-jaculatorias"),
    "2026-07-27": ("jac_08_vossa_vontade.png", "jac_09_mae.png", "lote-jaculatorias"),
    "2026-07-29": ("jac_10_sao_jose.png", "jac_05_abba.png", "lote-jaculatorias"),  # tarde era enchimento s8; recebe jac_05_abba guardada de 21/07
    "2026-07-30": ("jac_11_misericordia.png", "lote-extra/s9.png", "lote-jaculatorias"),
    "2026-07-31": ("jac_12_tudo_bem.png", "lote-extra/s10.png", "lote-jaculatorias"),
}


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def registrar(status):
    with open(HERE / "stories_log.txt", "a", encoding="utf-8") as f:
        f.write(f"[{now()}] {status}\n")
    print(f"[{now()}] {status}")



def _load_state(p):
    """Le o json de estado; se estiver corrompido (ex.: PC desligou no meio da
    gravacao), guarda um backup .corrupto.bak e recomeca vazio em vez de travar."""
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
    """Gravacao atomica: escreve num .tmp e troca, pra nunca truncar o arquivo."""
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def ja_postado(chave):
    return chave in _load_state(HERE / "stories_posted.json")


def marcar(chave, media_id):
    p = HERE / "stories_posted.json"
    d = _load_state(p)
    d[chave] = {"quando": now(), "media_id": media_id}
    _save_state(p, d)


def container_story_video(ig_id, path, token, secrets=None):
    """Story em VIDEO (.mp4 9:16, H.264, ate 60s): media_type=STORIES + video_url.
    Mesma cadeia de hosts do reel e espera maior pelo processamento da Meta."""
    secrets = secrets or {}
    base = {"media_type": "STORIES"}
    if secrets.get("HOST") == "github":
        url = host_github(Path(path), secrets.get("GITHUB", {}))
        cid = _post(f"{ig_id}/media", dict(base, video_url=url), token)["id"]
        wait_ready(cid, token, tries=90, delay=4)
        return cid
    ultimo = None
    for nome, fn in hosts_chain(secrets):
        try:
            url = fn(Path(path))
        except Exception as e:
            print(f"  host {nome} falhou no upload: {e}")
            ultimo = e
            continue
        try:
            cid = _post(f"{ig_id}/media", dict(base, video_url=url), token)["id"]
            wait_ready(cid, token, tries=90, delay=4)
            return cid
        except Exception as e:
            if _erro_de_download(e):
                ultimo = e
                continue
            raise
    raise RuntimeError(f"nenhum host serviu o video do story para a Meta (ultimo erro: {ultimo})")


def publish_story(ig_id, img_path, secrets):
    token = secrets["ACCESS_TOKEN"]
    if str(img_path).lower().endswith(".mp4"):
        cid = container_story_video(ig_id, img_path, token, secrets)
    else:
        cid = container_com_fallback(ig_id, img_path, token,
                                     {"media_type": "STORIES"}, secrets)
    return _post(f"{ig_id}/media_publish", {"creation_id": cid}, token).get("id")


def _stories_hoje_com_retry(ig_id, token, tentativas=3, espera=6):
    """Checagem 'ja no ar' com retry: um timeout transitorio (ex.: Read timed out
    na graph.instagram.com) NAO deve abortar o post do dia. So desiste apos N falhas."""
    ultimo = None
    for i in range(tentativas):
        try:
            return stories_hoje_brt(ig_id, token)
        except Exception as e:
            ultimo = e
            registrar(f"checagem 'ja no ar' tentativa {i+1}/{tentativas} falhou ({repr(e)[:120]})")
            if i < tentativas - 1:
                time.sleep(espera)
    raise ultimo


def _stories_ids_hoje_com_retry(ig_id, token, tentativas=3, espera=6):
    ultimo = None
    for i in range(tentativas):
        try:
            return stories_hoje_ids_brt(ig_id, token)
        except Exception as e:
            ultimo = e
            registrar(f"checagem 'ja no ar' (ids) tentativa {i+1}/{tentativas} falhou ({repr(e)[:120]})")
            if i < tentativas - 1:
                time.sleep(espera)
    raise ultimo


def _ids_nossos_conhecidos(chave):
    """Ids que ESTA maquina publicou em outros slots/pecas (anuncio das Moradas, santo, outro slot):
    sao stories nossos, mas nao sao a arte deste slot."""
    ids = set()
    for arq in ("stories_posted.json", "posted_reel_extra.json", "posted_santo.json"):
        try:
            d = json.loads((HERE / arq).read_text(encoding="utf-8"))
        except Exception:
            continue
        for k, v in d.items():
            if isinstance(v, dict) and not (arq == "stories_posted.json" and k == chave):
                ids.add(str(v.get("media_id")))
    return ids


def _duracao_mp4(b):
    """Duracao em segundos lida do cabecalho mvhd (sem ffmpeg)."""
    i = b.find(b"mvhd")
    if i < 0:
        raise ValueError("mp4 sem mvhd")
    if b[i + 4] == 1:
        esc, dur = int.from_bytes(b[i + 24:i + 28], "big"), int.from_bytes(b[i + 28:i + 36], "big")
    else:
        esc, dur = int.from_bytes(b[i + 16:i + 20], "big"), int.from_bytes(b[i + 20:i + 24], "big")
    return dur / esc


def _diferenca_imagens(a, b):
    """Diferenca media (0 a 255) entre duas imagens reduzidas a 32x32 em cinza."""
    import io
    from PIL import Image
    pa, pb = [list(Image.open(io.BytesIO(x)).convert("L").resize((32, 32)).tobytes()) for x in (a, b)]
    return sum(abs(x - y) for x, y in zip(pa, pb)) / len(pa)


def _eh_outra_arte(story, img):
    """True SO quando da pra provar que o story no ar e outra peca (Felipe 17/12: reposts dele e
    anuncios bloqueavam a fila). Na duvida devolve False = trata como nossa arte e nao posta."""
    tipo = story.get("media_type")
    video = str(img).lower().endswith(".mp4")
    if tipo not in ("IMAGE", "VIDEO"):
        return False
    if (tipo == "VIDEO") != video:
        return True
    try:
        import requests
        r = requests.get(story["media_url"], timeout=60)
        r.raise_for_status()
        nosso = Path(img).read_bytes()
        if video:
            return abs(_duracao_mp4(r.content) - _duracao_mp4(nosso)) > 2
        return _diferenca_imagens(r.content, nosso) > 12
    except Exception as e:
        print(f"  nao deu pra comparar o story {story.get('id')}: {repr(e)[:120]}")
        return False


def _arte_ja_no_ar(secrets, hoje, slot, chave, img, ignorar):
    """A arte DESTE slot ja esta no ar (PC, nuvem ou manual)? Outros stories nao contam."""
    ig, token = secrets["IG_USER_ID"], secrets["ACCESS_TOKEN"]
    ignorar = {str(i) for i in ignorar} | _ids_nossos_conhecidos(chave)
    cand = [str(mid) for (mid, t) in _stories_ids_hoje_com_retry(ig, token)
            if t.strftime("%Y-%m-%d") == hoje and str(mid) not in ignorar
            and ((t.hour < 14) if slot == "manha" else (t.hour >= 14))]
    if not cand:
        return False
    try:
        d = _get(f"{ig}/stories", {"fields": "id,media_type,media_url"}, token)
        info = {str(m["id"]): m for m in d.get("data", [])}
    except Exception as e:
        print(f"  sem detalhes dos stories: {repr(e)[:120]}")
        info = {}
    return any(not _eh_outra_arte(info.get(mid, {}), img) for mid in cand)


def main():
    slot = (sys.argv[1] if len(sys.argv) > 1 else "").lower()
    if slot not in ("manha", "tarde"):
        registrar("ERRO: informe o slot 'manha' ou 'tarde'.")
        return
    hoje = datetime.date.today().strftime("%Y-%m-%d")
    if hoje not in CAL_S:
        registrar(f"sem story para hoje ({hoje}) — nada postado.")
        return
    s1, s2, lote = CAL_S[hoje]
    nome = s1 if slot == "manha" else s2
    if not nome:
        registrar(f"{hoje}-{slot}: sem story neste slot — nada postado.")
        return
    chave = f"{hoje}-{slot}"
    if ja_postado(chave):
        registrar(f"{chave} ja foi postado — pulando.")
        return
    img = (INSTA / nome) if "/" in nome else (INSTA / lote / nome)
    if not img.exists():
        registrar(f"ERRO {chave}: imagem faltando: {img}")
        return
    # BACKUP NA NUVEM: se a ARTE do slot ja esta no ar hoje, nao duplica.
    # manha = qualquer story de hoje antes das 14h BRT; tarde = das 14h em diante.
    try:
        secrets = load_secrets()
        # Nos dias com santo do dia, o story do santo (postado cedo) NAO pode bloquear
        # o story regular da manha: desconsideramos o id dele na checagem "ja no ar".
        _santo_sid = santo_story_ids_hoje(hoje) if hoje in CAL_SANTO_DATES else []
        ja = _arte_ja_no_ar(secrets, hoje, slot, chave, img, _santo_sid)
        if ja:
            marcar(chave, "ja-no-ar (PC ou manual)")
            registrar(f"{chave}: story do slot ja esta no ar backup nao precisou agir.")
            return
    except Exception as e:
        registrar(f"AVISO {chave}: checagem 'ja no ar' falhou ({repr(e)[:150]}) NAO posto para nao arriscar duplicata.")
        _alerta_falha(f"Story {chave} (checagem)", e)
        return
    try:
        mid = publish_story(secrets["IG_USER_ID"], str(img), secrets)
        marcar(chave, mid)
        registrar(f"OK {chave}: story publicado ({nome}) media_id={mid}")
        _alerta_ok(f"Story {chave} ({Path(nome).stem})", mid)
    except Exception as e:
        registrar(f"ERRO {chave}: {repr(e)[:300]}")
        _alerta_falha(f"Story {chave}", e)


if __name__ == "__main__":
    main()
