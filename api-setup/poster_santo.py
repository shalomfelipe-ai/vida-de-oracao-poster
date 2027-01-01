#!/usr/bin/env python3
"""
Poster de SANTO DO DIA do @felipebzr_ — peca EXTRA (nao conta como o post nem o
story do dia; a fila evergreen continua igual). Publica cedo (disparado no inicio
da tarefa da manha, antes do poster_stories): um REEL no feed + um STORY.

Regra (Felipe 23/07): santo do dia entra como extra e vai bem cedo no dia.
O feed regular das 12h e o story regular da manha seguem normais — poster_diario
e poster_stories ficam santo-aware e ignoram estas pecas na checagem "ja no ar"
(feed regular so conta a partir das 11h BRT; story regular ignora o id do santo).

Guard proprio: posted_santo.json (chaves 'AAAA-MM-DD-feed' e 'AAAA-MM-DD-story').
Modo --uma (Felipe 29/12/2026, pecas espalhadas no dia): cada chamada publica so a PROXIMA
peca pendente (feed 1, story 1, feed 2, story 2). O PC chama as 11h, 12h, 13h e 14h de Viena.
Sem argumento publica tudo o que faltar (rede de seguranca das 15h e da nuvem).
Dedup entre PC e nuvem: se ja ha hoje um feed com a legenda DESTA peca, ela ja saiu e nao
republica. Posts feitos a mao, com outra legenda, nao bloqueiam (25/12/2026).
"""
import re, sys, json, datetime, os, difflib
from pathlib import Path

HERE = Path(__file__).resolve().parent
INSTA = HERE.parent
sys.path.insert(0, str(HERE))
from postar_instagram_api import (publish_reel, publish, load_secrets, feed_hoje_ids_brt,  # noqa
                                  container_com_fallback, _post, _get)
try:
    from alerta_telegram import alertar_falha as _alerta_falha, alertar_sucesso as _alerta_ok
except Exception:
    def _alerta_falha(*a, **k):
        return False
    def _alerta_ok(*a, **k):
        return False


# data -> dict(feed=[arquivos], feed_lote, feed_secao, story=arquivo|None, story_lote)
CAL_SANTO = {
    "2027-01-16": {
        "feed": ["frase01_teresa_por_baixinho_que_fale.mp4"], "feed_lote": "lote-frases-semanal-2312",
        "feed_secao": "## FRASE 1 TERESA BAIXINHO",
        "story": "frase01_teresa_por_baixinho_que_fale_story.mp4", "story_lote": "lote-frases-semanal-2312",
    },
    "2027-01-18": {
        "feed": ["frase02_teresa_assobio_do_pastor.mp4"], "feed_lote": "lote-frases-semanal-2312",
        "feed_secao": "## FRASE 2 TERESA ASSOBIO",
        "story": "frase02_teresa_assobio_do_pastor_story.mp4", "story_lote": "lote-frases-semanal-2312",
    },
    "2027-01-19": {
        "feed": ["frase03_teresa_acharemos_alivio_em_conta_las.mp4"], "feed_lote": "lote-frases-semanal-2312",
        "feed_secao": "## FRASE 3 TERESA CONTAR",
        "story": "frase03_teresa_acharemos_alivio_em_conta_las_story.mp4", "story_lote": "lote-frases-semanal-2312",
    },
    "2027-01-20": {
        "feed": ["frase04_joao_cruz_nega_os_teus_desejos.mp4"], "feed_lote": "lote-frases-semanal-2312",
        "feed_secao": "## FRASE 4 JOAO CRUZ DESEJOS",
        "story": "frase04_joao_cruz_nega_os_teus_desejos_story.mp4", "story_lote": "lote-frases-semanal-2312",
    },
    "2027-01-21": {
        "feed": ["frase05_joao_cruz_um_so_pensamento.mp4"], "feed_lote": "lote-frases-semanal-2312",
        "feed_secao": "## FRASE 5 JOAO CRUZ PENSAMENTO",
        "story": "frase05_joao_cruz_um_so_pensamento_story.mp4", "story_lote": "lote-frases-semanal-2312",
    },
    "2027-01-22": {
        "feed": ["frase06_teresinha_tinha_sede_de_amor.mp4"], "feed_lote": "lote-frases-semanal-2312",
        "feed_secao": "## FRASE 6 TERESINHA SEDE",
        "story": "frase06_teresinha_tinha_sede_de_amor_story.mp4", "story_lote": "lote-frases-semanal-2312",
    },
    "2027-01-10": {
        "feed": ["teresinha_neve_reel.mp4"], "feed_lote": "lote-santo-teresinha-neve",
        "feed_secao": "## FEED",
        "story": None, "story_lote": "lote-santo-teresinha-neve",
    },
    "2026-12-01": {
        "feed": ["frase03_teresa_convida_a_todos_escrita.mp4"], "feed_lote": "lote-frases-semanal-1811",
        "feed_secao": "## FRASE TERESA CONVIDA A TODOS",
        "story": "frase03_teresa_convida_a_todos_story.png", "story_lote": "lote-frases-semanal-1811",
    },
    "2026-12-02": {
        "feed": ["frase04_joao_cruz_noite_ditosa_escrita.mp4"], "feed_lote": "lote-frases-semanal-1811",
        "feed_secao": "## FRASE JOAO CRUZ NOITE DITOSA",
        "story": "frase04_joao_cruz_noite_ditosa_story.png", "story_lote": "lote-frases-semanal-1811",
    },
    "2026-12-04": {
        "feed": ["frase05_teresinha_crianca_dormindo_escrita.mp4"], "feed_lote": "lote-frases-semanal-1811",
        "feed_secao": "## FRASE TERESINHA CRIANCA DORMINDO",
        "story": "frase05_teresinha_crianca_dormindo_story.png", "story_lote": "lote-frases-semanal-1811",
    },
    "2026-12-05": {
        "feed": ["frase06_teresa_buscando_a_deus_escrita.mp4"], "feed_lote": "lote-frases-semanal-1811",
        "feed_secao": "## FRASE TERESA BUSCANDO A DEUS",
        "story": "frase06_teresa_buscando_a_deus_story.png", "story_lote": "lote-frases-semanal-1811",
    },
    "2026-12-06": {
        "feed": ["frase01_joao_cruz_olhos_so_nele_escrita.mp4"], "feed_lote": "lote-frases-semanal-2511",
        "feed_secao": "## FRASE 1 JOAO CRUZ OLHOS SO NELE",
        "story": "frase01_joao_cruz_olhos_so_nele_story.png", "story_lote": "lote-frases-semanal-2511",
    },
    "2026-12-07": {
        "feed": ["frase02_joao_cruz_grandeza_humildade_escrita.mp4"], "feed_lote": "lote-frases-semanal-2511",
        "feed_secao": "## FRASE 2 JOAO CRUZ GRANDEZA HUMILDADE",
        "story": "frase02_joao_cruz_grandeza_humildade_story.png", "story_lote": "lote-frases-semanal-2511",
    },
    "2026-12-10": {
        "feed": ["frase03_teresa_bom_amigo_aridez_escrita.mp4"], "feed_lote": "lote-frases-semanal-2511",
        "feed_secao": "## FRASE 3 TERESA BOM AMIGO ARIDEZ",
        "story": "frase03_teresa_bom_amigo_aridez_story.png", "story_lote": "lote-frases-semanal-2511",
    },
    "2026-12-11": {
        "feed": ["frase04_edith_primeira_hora_escrita.mp4"], "feed_lote": "lote-frases-semanal-2511",
        "feed_secao": "## FRASE 4 EDITH PRIMEIRA HORA",
        "story": "frase04_edith_primeira_hora_story.png", "story_lote": "lote-frases-semanal-2511",
    },
    "2026-12-15": {
        "feed": ["frase05_teresa_pastores_cordeiro_escrita.mp4"], "feed_lote": "lote-frases-semanal-2511",
        "feed_secao": "## FRASE 5 TERESA PASTORES CORDEIRO",
        "story": "frase05_teresa_pastores_cordeiro_story.png", "story_lote": "lote-frases-semanal-2511",
    },
    "2026-12-16": {
        "feed": ["frase06_teresinha_noite_luminosa_natal_escrita.mp4"], "feed_lote": "lote-frases-semanal-2511",
        "feed_secao": "## FRASE 6 TERESINHA NOITE LUMINOSA NATAL",
        "story": "frase06_teresinha_noite_luminosa_natal_story.png", "story_lote": "lote-frases-semanal-2511",
    },
    "2026-12-17": {
        "feed": ["frase01_teresinha_brinquedinho_menino_jesus_escrita.mp4"], "feed_lote": "lote-frases-semanal-0212",
        "feed_secao": "## FRASE 1 TERESINHA BRINQUEDINHO MENINO JESUS",
        "story": "frase01_teresinha_brinquedinho_menino_jesus_story.png", "story_lote": "lote-frases-semanal-0212",
    },
    "2026-12-19": {
        "feed": ["frase02_edith_amor_de_cristo_natal_escrita.mp4"], "feed_lote": "lote-frases-semanal-0212",
        "feed_secao": "## FRASE 2 EDITH AMOR DE CRISTO NATAL",
        "story": "frase02_edith_amor_de_cristo_natal_story.png", "story_lote": "lote-frases-semanal-0212",
    },
    "2026-12-20": {
        "feed": ["frase03_teresa_sao_jose_mestre_escrita.mp4"], "feed_lote": "lote-frases-semanal-0212",
        "feed_secao": "## FRASE 3 TERESA SAO JOSE MESTRE",
        "story": "frase03_teresa_sao_jose_mestre_story.png", "story_lote": "lote-frases-semanal-0212",
    },
    "2026-12-21": {
        "feed": ["canisio_card.png"], "feed_lote": "lote-santo-pedro-canisio",
        "feed_secao": "## SAO PEDRO CANISIO",
        "story": "canisio_story.png", "story_lote": "lote-santo-pedro-canisio",
    },
    "2026-12-26": {
        "feed": ["estevao_card.png"], "feed_lote": "lote-santo-estevao",
        "feed_secao": "## SANTO ESTEVAO",
        "story": "estevao_story.png", "story_lote": "lote-santo-estevao",
    },
    "2026-12-27": {
        "feed": ["sagrada_card.png"], "feed_lote": "lote-santo-sagrada-familia",
        "feed_secao": "## SAGRADA FAMILIA",
        "story": "sagrada_story.png", "story_lote": "lote-santo-sagrada-familia",
    },
    "2026-12-28": {
        "feed": ["inocentes_card.png"], "feed_lote": "lote-santo-inocentes",
        "feed_secao": "## SANTOS INOCENTES",
        "story": "inocentes_story.png", "story_lote": "lote-santo-inocentes",
    },
    "2026-12-22": {
        "feed": ["frase04_teresa_presepio_de_belem_escrita.mp4"], "feed_lote": "lote-frases-semanal-0212",
        "feed_secao": "## FRASE 4 TERESA PRESEPIO DE BELEM",
        "story": "frase04_teresa_presepio_de_belem_story.png", "story_lote": "lote-frases-semanal-0212",
    },
    "2026-12-23": {
        "feed": ["t23_card.png"], "feed_lote": "lote-teresa-natal-2312",
        "feed_secao": "## TERESA POESIA DE NATAL",
        "story": "t23_story.png", "story_lote": "lote-teresa-natal-2312",
    },
    "2026-12-24": {
        "feed": ["frase05_joao_cruz_pasmo_da_mae_nascimento_escrita.mp4"], "feed_lote": "lote-frases-semanal-0212",
        "feed_secao": "## FRASE 5 JOAO CRUZ PASMO DA MAE NASCIMENTO",
        "story": "frase05_joao_cruz_pasmo_da_mae_nascimento_story.png", "story_lote": "lote-frases-semanal-0212",
    },
    "2026-12-25": {
        "feed": ["pastores_velais_escrita.mp4"], "feed_lote": "lote-pastores-natal-2512",
        "feed_secao": "## REEL POEMA PASTORES VELAIS",
        "story": "pastores_velais_story.mp4", "story_lote": "lote-pastores-natal-2512",
    },
    "2026-11-20": {
        "feed": ["frase02_teresa_conduzir_ao_amor_escrita.mp4"], "feed_lote": "lote-frases-semanal-1111",
        "feed_secao": "## FRASE TERESA CONDUZIR AO AMOR",
        "story": "frase02_teresa_conduzir_ao_amor_story.png", "story_lote": "lote-frases-semanal-1111",
    },
    "2026-11-23": {
        "feed": ["frase03_teresinha_elevador_escrita.mp4"], "feed_lote": "lote-frases-semanal-1111",
        "feed_secao": "## FRASE TERESINHA ELEVADOR",
        "story": "frase03_teresinha_elevador_story.png", "story_lote": "lote-frases-semanal-1111",
    },
    "2026-11-25": {
        "feed": ["frase04_teresa_torres_sem_alicerces_escrita.mp4"], "feed_lote": "lote-frases-semanal-1111",
        "feed_secao": "## FRASE TERESA TORRES SEM ALICERCES",
        "story": "frase04_teresa_torres_sem_alicerces_story.png", "story_lote": "lote-frases-semanal-1111",
    },
    "2026-11-26": {
        "feed": ["frase05_joao_cruz_ausentas_escrita.mp4"], "feed_lote": "lote-frases-semanal-1111",
        "feed_secao": "## FRASE JOAO CRUZ AUSENTAS",
        "story": "frase05_joao_cruz_ausentas_story.png", "story_lote": "lote-frases-semanal-1111",
    },
    "2026-11-27": {
        "feed": ["frase06_teresinha_alma_simples_escrita.mp4"], "feed_lote": "lote-frases-semanal-1111",
        "feed_secao": "## FRASE TERESINHA ALMA SIMPLES",
        "story": "frase06_teresinha_alma_simples_story.png", "story_lote": "lote-frases-semanal-1111",
    },
    "2026-11-30": {
        "feed": ["andre_card.png"], "feed_lote": "lote-santo-andre",
        "feed_secao": "## FEED",
        "story": "andre_story.png", "story_lote": "lote-santo-andre",
    },
    "2026-12-03": {
        "feed": ["xavier_card.png"], "feed_lote": "lote-santo-francisco-xavier",
        "feed_secao": "## FEED",
        "story": "xavier_story_video.mp4", "story_lote": "lote-santo-francisco-xavier",
    },
    "2026-11-24": {
        "feed": ["dung_lac_card.png"], "feed_lote": "lote-santo-dung-lac",
        "feed_secao": "## FEED",
        "story": "dung_lac_story.png", "story_lote": "lote-santo-dung-lac",
    },
    "2026-11-13": {
        "feed": ["frase02_joao_cruz_puro_amor_escrita.mp4"], "feed_lote": "lote-frases-semanal-0411",
        "feed_secao": "## FRASE JOAO CRUZ PURO AMOR",
        "story": "frase02_joao_cruz_puro_amor_story.png", "story_lote": "lote-frases-semanal-0411",
    },
    "2026-11-14": {
        "feed": ["frase03_teresa_santos_padres_escrita.mp4"], "feed_lote": "lote-frases-semanal-0411",
        "feed_secao": "## FRASE TERESA SANTOS PADRES",
        "story": "frase03_teresa_santos_padres_story.png", "story_lote": "lote-frases-semanal-0411",
    },
    "2026-11-16": {
        "feed": ["frase05_teresa_castelo_diamante_escrita.mp4"], "feed_lote": "lote-frases-semanal-0411",
        "feed_secao": "## FRASE TERESA CASTELO DIAMANTE",
        "story": "frase05_teresa_castelo_diamante_story.png", "story_lote": "lote-frases-semanal-0411",
    },
    "2026-10-30": {
        "feed": ["frase01_teresa_amigo_paga_escrita.mp4"], "feed_lote": "lote-frases-semanal-2810",
        "feed_secao": "## FRASE TERESA AMIGO PAGA",
        "story": "frase01_teresa_amigo_paga_story.png", "story_lote": "lote-frases-semanal-2810",
    },
    "2026-10-31": {
        "feed": ["frase02_joao_cruz_silencio_escrita.mp4"], "feed_lote": "lote-frases-semanal-2810",
        "feed_secao": "## FRASE JOAO CRUZ SILENCIO",
        "story": "frase02_joao_cruz_silencio_story.png", "story_lote": "lote-frases-semanal-2810",
    },
    "2026-11-05": {
        "feed": ["frase03_teresa_poco_escrita.mp4"], "feed_lote": "lote-frases-semanal-2810",
        "feed_secao": "## FRASE TERESA POCO",
        "story": "frase03_teresa_poco_story.png", "story_lote": "lote-frases-semanal-2810",
    },
    "2026-11-07": {
        "feed": ["frase04_teresinha_evangelho_escrita.mp4"], "feed_lote": "lote-frases-semanal-2810",
        "feed_secao": "## FRASE TERESINHA EVANGELHO",
        "story": "frase04_teresinha_evangelho_story.png", "story_lote": "lote-frases-semanal-2810",
    },
    "2026-11-09": {
        "feed": ["frase05_joao_cruz_amor_escrita.mp4"], "feed_lote": "lote-frases-semanal-2810",
        "feed_secao": "## FRASE JOAO CRUZ AMOR",
        "story": "frase05_joao_cruz_amor_story.png", "story_lote": "lote-frases-semanal-2810",
    },
    "2026-11-11": {
        "feed": ["frase06_teresinha_confianca_escrita.mp4"], "feed_lote": "lote-frases-semanal-2810",
        "feed_secao": "## FRASE TERESINHA CONFIANCA",
        "story": "frase06_teresinha_confianca_story.png", "story_lote": "lote-frases-semanal-2810",
    },
    "2026-10-28": {
        "feed": ["judas_simao_card.png"], "feed_lote": "lote-santo-judas-simao",
        "feed_secao": "## FEED",
        "story": "judas_simao_story.png", "story_lote": "lote-santo-judas-simao",
    },
    "2026-11-03": {
        "feed": ["martinho_card.png"], "feed_lote": "lote-santo-martinho",
        "feed_secao": "## FEED",
        "story": "martinho_story.png", "story_lote": "lote-santo-martinho",
    },
    "2026-11-01": {
        "feed": ["todos_santos_card.png"], "feed_lote": "lote-santo-todos-santos",
        "feed_secao": "## FEED",
        "story": "todos_santos_story.png", "story_lote": "lote-santo-todos-santos",
    },
    "2026-11-02": {
        "feed": ["finados_card.png"], "feed_lote": "lote-santo-finados",
        "feed_secao": "## FEED",
        "story": "finados_story.png", "story_lote": "lote-santo-finados",
    },
    "2026-11-08": {
        "feed": ["elisabete_card.png"], "feed_lote": "lote-santo-elisabete",
        "feed_secao": "## FEED",
        "story": "elisabete_story.png", "story_lote": "lote-santo-elisabete",
    },
    "2026-11-21": {
        "feed": ["apresentacao_card.png"], "feed_lote": "lote-santo-apresentacao",
        "feed_secao": "## FEED",
        "story": "apresentacao_story.png", "story_lote": "lote-santo-apresentacao",
    },
    "2026-10-02": {
        "feed": ["reel_anjos.mp4"], "feed_lote": "lote-outubro",
        "feed_secao": "## 02/10 REEL ANJOS",
        "story": None, "story_lote": "lote-outubro",
    },
    "2026-10-22": {
        "feed": ["jp2_card.png"], "feed_lote": "lote-santo-jp2",
        "feed_secao": "## FEED",
        "story": "jp2_story.png", "story_lote": "lote-santo-jp2",
    },
    "2026-10-12": {
        "feed": ["aparecida_card.png"], "feed_lote": "lote-santo-aparecida",
        "feed_secao": "## FEED",
        "story": "aparecida_story.png", "story_lote": "lote-santo-aparecida",
    },
    "2026-10-07": {
        "feed": ["rosario_card.png"], "feed_lote": "lote-santo-rosario",
        "feed_secao": "## FEED",
        "story": "rosario_story.png", "story_lote": "lote-santo-rosario",
    },
    "2026-10-11": {
        "feed": ["joao23_card.png"], "feed_lote": "lote-santo-joao23",
        "feed_secao": "## FEED",
        "story": "joao23_story.png", "story_lote": "lote-santo-joao23",
    },
    "2026-09-23": {
        "feed": ["padre_pio_card.png"], "feed_lote": "lote-santo-padre-pio",
        "feed_secao": "## FEED",
        "story": "padre_pio_story.png", "story_lote": "lote-santo-padre-pio",
    },
    "2026-09-29": {
        "feed": ["arcanjos_card.png"], "feed_lote": "lote-santo-arcanjos",
        "feed_secao": "## FEED",
        "story": "arcanjos_story.png", "story_lote": "lote-santo-arcanjos",
    },
    "2026-08-28": {
        "feed": ["agostinho_card.png"], "feed_lote": "lote-santo-agostinho",
        "feed_secao": "## FEED",
        "story": "agostinho_story.png", "story_lote": "lote-santo-agostinho",
    },
    "2026-08-27": {
        "feed": ["monica_card.png"], "feed_lote": "lote-santo-monica",
        "feed_secao": "## FEED",
        "story": "monica_story.png", "story_lote": "lote-santo-monica",
    },
    "2026-08-20": {
        "feed": ["bernardo_card.png"], "feed_lote": "lote-santo-bernardo",
        "feed_secao": "## FEED",
        "story": "bernardo_story.png", "story_lote": "lote-santo-bernardo",
    },
    "2026-08-15": {
        "feed": ["assuncao_card.png"], "feed_lote": "lote-santo-assuncao",
        "feed_secao": "## FEED",
        "story": "assuncao_story.png", "story_lote": "lote-santo-assuncao",
    },
    "2026-08-14": {
        "feed": ["kolbe_card.png"], "feed_lote": "lote-santo-kolbe",
        "feed_secao": "## FEED",
        "story": "kolbe_story.png", "story_lote": "lote-santo-kolbe",
    },
    "2026-08-13": {
        "feed": ["edith_card.png"], "feed_lote": "lote-santo-edith",
        "feed_secao": "## FEED",
        "story": "edith_story.png", "story_lote": "lote-santo-edith",
    },
    "2026-08-11": {
        "feed": ["clara_card.png", "clara_slide2.png"], "feed_lote": "lote-santo-clara",
        "feed_secao": "## FEED",
        "story": "clara_story1.png", "story_lote": "lote-santo-clara",
    },
    "2026-07-26": {
        "feed": ["santa_ana_reel_music.mp4"], "feed_lote": "lote-santo-ana",
        "feed_secao": "Legenda do post",
        "story": "santa_ana_story.png", "story_lote": "lote-santo-ana",
    },
    "2026-07-29": {
        "feed": ["marta_reel.mp4"], "feed_lote": "lote-santo-marta",
        "feed_secao": "## FEED",
        "story": "marta_story.png", "story_lote": "lote-santo-marta",
    },
    "2026-07-31": {
        "feed": ["inacio_card_reel.mp4"], "feed_lote": "lote-santo-inacio",
        "feed_secao": "## FEED",
        "story": "inacio_story.png", "story_lote": "lote-santo-inacio",
    },
    "2026-12-14": {
        "feed": ["joao_card.png"], "feed_lote": "lote-santo-joao-cruz",
        "feed_secao": "## SANTO CARD",
        "story": "joao_story.png", "story_lote": "lote-santo-joao-cruz",
    },
    "2026-12-09": {
        "feed": ["jd0912_card.png"], "feed_lote": "lote-guadalupe-juan-diego",
        "feed_secao": "## SANTO JUAN DIEGO",
        "story": "jd0912_story.png", "story_lote": "lote-guadalupe-juan-diego",
    },
    "2026-12-08": {
        "feed": ["d08_santo.png"], "feed_lote": "lote-dezembro-b",
        "feed_secao": "## SANTO IMACULADA",
        "story": "d08_santo_story.png", "story_lote": "lote-dezembro-b",
    },
    "2026-12-13": {
        "feed": ["lz1312_card.png"], "feed_lote": "lote-santa-luzia",
        "feed_secao": "## SANTO SANTA LUZIA",
        "story": "lz1312_story.png", "story_lote": "lote-santa-luzia",
    },
    "2026-12-12": {
        "feed": ["d12_santo.png"], "feed_lote": "lote-dezembro-b",
        "feed_secao": "## SANTO GUADALUPE",
        "story": "d12_santo_story.png", "story_lote": "lote-dezembro-b",
    },
    "2026-10-25": {
        "feed": ["livro01_card.png"], "feed_lote": "lote-livro-advento",
        "feed_secao": "## LIVRO APRESENTA",
        "story": "livro01_story.png", "story_lote": "lote-livro-advento",
    },
    "2026-11-04": {
        "feed": ["livro02_card.png"], "feed_lote": "lote-livro-advento",
        "feed_secao": "## LIVRO TRECHO",
        "story": "livro02_story.png", "story_lote": "lote-livro-advento",
    },
    "2026-11-15": {
        "feed": ["livro04_card.png"], "feed_lote": "lote-livro-advento",
        "feed_secao": "## LIVRO ORIGEM",
        "story": "livro04_story.png", "story_lote": "lote-livro-advento",
    },
    "2026-11-22": {
        "feed": ["livro05_card.png"], "feed_lote": "lote-livro-advento",
        "feed_secao": "## LIVRO ADVENTO COMECA",
        "story": "livro05_story.png", "story_lote": "lote-livro-advento",
    },
    "2026-10-27": {
        "feed": [], "feed_lote": "lote-livro-advento",
        "feed_secao": "",
        "story": "livro_s27_10.png", "story_lote": "lote-livro-advento",
    },
    "2026-10-29": {
        "feed": [], "feed_lote": "lote-livro-advento",
        "feed_secao": "",
        "story": "livro_s29_10.png", "story_lote": "lote-livro-advento",
    },
    "2026-11-06": {
        "feed": [], "feed_lote": "lote-livro-advento",
        "feed_secao": "",
        "story": "livro_s06_11.png", "story_lote": "lote-livro-advento",
    },
    "2026-11-10": {
        "feed": [], "feed_lote": "lote-livro-advento",
        "feed_secao": "",
        "story": "livro_s10_11.png", "story_lote": "lote-livro-advento",
    },
    "2026-11-12": {
        "feed": [], "feed_lote": "lote-livro-advento",
        "feed_secao": "",
        "story": "livro_s12_11.png", "story_lote": "lote-livro-advento",
    },
    "2026-11-17": {
        "feed": ["isabel_hungria_card.png"], "feed_lote": "lote-santo-isabel-hungria",
        "feed_secao": "## FEED",
        "story": "isabel_hungria_story.png", "story_lote": "lote-santo-isabel-hungria",
    },
    "2026-11-18": {
        "feed": [], "feed_lote": "lote-livro-advento",
        "feed_secao": "",
        "story": "livro_s17_11.png", "story_lote": "lote-livro-advento",
    },
    "2026-11-19": {
        "feed": [], "feed_lote": "lote-livro-advento",
        "feed_secao": "",
        "story": "livro_s19_11.png", "story_lote": "lote-livro-advento",
    },
    "2026-12-29": {
        "feed": ["frase04_joao_cruz_amante_semelhante_escrita.mp4"], "feed_lote": "lote-frases-natal-1812",
        "feed_secao": "## FRASE 4 JOAO CRUZ SEMELHANTE",
        "story": "frase04_joao_cruz_amante_semelhante_story.mp4", "story_lote": "lote-frases-natal-1812",
    },
    "2026-12-30": {
        "feed": ["frase05_teresinha_nascer_mais_pobre_escrita.mp4"], "feed_lote": "lote-frases-natal-1812",
        "feed_secao": "## FRASE 5 TERESINHA POBRE",
        "story": "frase05_teresinha_nascer_mais_pobre_story.mp4", "story_lote": "lote-frases-natal-1812",
    },
    "2026-12-31": {
        "feed": ["frase06_teresa_nao_ha_que_temer_escrita.mp4"], "feed_lote": "lote-frases-natal-1812",
        "feed_secao": "## FRASE 6 TERESA SEM TEMER",
        "story": "frase06_teresa_nao_ha_que_temer_story.mp4", "story_lote": "lote-frases-natal-1812",
    },
    "2027-01-01": {
        "feed": ["frase07_joao_cruz_ja_tinha_mae_escrita.mp4"], "feed_lote": "lote-frases-natal-1812",
        "feed_secao": "## FRASE 7 JOAO CRUZ MAE",
        "story": "frase07_joao_cruz_ja_tinha_mae_story.mp4", "story_lote": "lote-frases-natal-1812",
    },
    "2027-01-02": {
        "feed": ["basilio_gregorio_card.png"], "feed_lote": "lote-santo-basilio-gregorio",
        "feed_secao": "## BASILIO E GREGORIO",
        "story": "basilio_gregorio_story.png", "story_lote": "lote-santo-basilio-gregorio",
    },
    "2027-01-03": {
        "feed": ["epifania_card.png"], "feed_lote": "lote-santo-epifania",
        "feed_secao": "## EPIFANIA",
        "story": "epifania_story.png", "story_lote": "lote-santo-epifania",
    },
    "2027-01-04": {
        "feed": ["chavara_card.png", "chavara_carrossel2_polaroid.png"], "feed_lote": "lote-santo-chavara",
        "feed_secao": "## SAO KURIAKOS ELIAS CHAVARA",
        "story": "chavara_story.png", "story_lote": "lote-santo-chavara",
    },
    "2027-01-05": {
        "feed": ["frase06_teresa_medo_de_oracao_mental_reel.mp4"], "feed_lote": "lote-frases-semanal-1612",
        "feed_secao": "## FRASE 6 TERESA MEDO DE ORACAO MENTAL",
        "story": "frase06_teresa_medo_de_oracao_mental_story60.mp4", "story_lote": "lote-frases-semanal-1612",
    },
    "2027-01-06": {
        "feed": ["frase06_teresa_santos_reis_da_lhe_o_coracao_escrita.mp4"], "feed_lote": "lote-frases-semanal-0912",
        "feed_secao": "## FRASE 6 TERESA SANTOS REIS DA LHE O CORACAO",
        "story": "frase06_teresa_santos_reis_da_lhe_o_coracao_story.png", "story_lote": "lote-frases-semanal-0912",
    },
    "2027-01-07": {
        "feed": ["frase07_joao_cruz_esposo_e_amigo_reel.mp4"], "feed_lote": "lote-frases-semanal-1612",
        "feed_secao": "## FRASE 7 JOAO CRUZ ESPOSO E AMIGO",
        "story": "frase07_joao_cruz_esposo_e_amigo_story60.mp4", "story_lote": "lote-frases-semanal-1612",
    },
    "2027-01-08": {
        "feed": ["pedro_tomas_card.png"], "feed_lote": "lote-santo-pedro-tomas",
        "feed_secao": "## SAO PEDRO TOMAS",
        "story": "pedro_tomas_story.png", "story_lote": "lote-santo-pedro-tomas",
    },
    "2027-01-09": {
        "feed": ["andre_corsini_card.png"], "feed_lote": "lote-santo-andre-corsini",
        "feed_secao": "## ANDRE CORSINI",
        "story": "andre_corsini_story.png", "story_lote": "lote-santo-andre-corsini",
    },
    "2027-01-11": {
        "feed": ["frase02_isabel_trindade_esquecer_me_de_mim_reel.mp4"], "feed_lote": "lote-frases-semanal-1612",
        "feed_secao": "## FRASE 2 ISABEL TRINDADE ESQUECER DE MIM",
        "story": "frase02_isabel_trindade_esquecer_me_de_mim_story60.mp4", "story_lote": "lote-frases-semanal-1612",
    },
    "2027-01-12": {
        "feed": ["frase03_teresa_nossa_senhora_fosse_minha_mae_reel.mp4"], "feed_lote": "lote-frases-semanal-1612",
        "feed_secao": "## FRASE 3 TERESA NOSSA SENHORA MINHA MAE",
        "story": "frase03_teresa_nossa_senhora_fosse_minha_mae_story60.mp4", "story_lote": "lote-frases-semanal-1612",
    },
    "2027-01-13": {
        "feed": ["frase01_teresa_tomais_em_conta_momentos_escrita.mp4"], "feed_lote": "lote-frases-semanal-0912",
        "feed_secao": "## FRASE 1 TERESA TOMAIS EM CONTA MOMENTOS",
        "story": "frase01_teresa_tomais_em_conta_momentos_story.png", "story_lote": "lote-frases-semanal-0912",
    },
    "2027-01-14": {
        "feed": ["frase02_joao_cruz_nao_tardaras_se_eu_esperar_escrita.mp4"], "feed_lote": "lote-frases-semanal-0912",
        "feed_secao": "## FRASE 2 JOAO CRUZ NAO TARDARAS SE EU ESPERAR",
        "story": "frase02_joao_cruz_nao_tardaras_se_eu_esperar_story.png", "story_lote": "lote-frases-semanal-0912",
    },
    "2027-01-15": {
        "feed": ["frase03_joao_cruz_obra_pequena_escondido_escrita.mp4"], "feed_lote": "lote-frases-semanal-0912",
        "feed_secao": "## FRASE 3 JOAO CRUZ OBRA PEQUENA ESCONDIDO",
        "story": "frase03_joao_cruz_obra_pequena_escondido_story.png", "story_lote": "lote-frases-semanal-0912",
    },
}
# SEGUNDA peca do mesmo dia (data -> mesmo formato de CAL_SANTO). Postada logo depois da primeira.
CAL_SANTO_2 = {
    "2027-01-09": {
        "feed": ["frase01_teresa_nao_tenhais_medo_sede_reel.mp4"], "feed_lote": "lote-frases-semanal-1612",
        "feed_secao": "## FRASE 1 TERESA NAO TENHAIS MEDO SEDE",
        "story": "frase01_teresa_nao_tenhais_medo_sede_story60.mp4", "story_lote": "lote-frases-semanal-1612",
    },
    "2027-01-10": {
        "feed": ["batismo_card.png"], "feed_lote": "lote-santo-batismo-senhor",
        "feed_secao": "## BATISMO DO SENHOR",
        "story": "batismo_story.png", "story_lote": "lote-santo-batismo-senhor",
    },
    "2027-01-04": {
        "feed": [], "feed_lote": "lote-santo-chavara",
        "story": "chavara_story2_polaroid.png", "story_lote": "lote-santo-chavara",
    },
    "2027-01-05": {
        "feed": ["frase04_teresa_nao_nos_doa_o_tempo_escrita.mp4"], "feed_lote": "lote-frases-semanal-0912",
        "feed_secao": "## FRASE 4 TERESA NAO NOS DOA O TEMPO",
        "story": "frase04_teresa_nao_nos_doa_o_tempo_story.png", "story_lote": "lote-frases-semanal-0912",
    },
    "2027-01-08": {
        "feed": ["frase05_teresinha_viver_de_amor_dissipar_medo_reel.mp4"], "feed_lote": "lote-frases-semanal-1612",
        "feed_secao": "## FRASE 5 TERESINHA VIVER DE AMOR",
        "story": "frase05_teresinha_viver_de_amor_dissipar_medo_story60.mp4", "story_lote": "lote-frases-semanal-1612",
    },
    "2027-01-02": {
        "feed": ["frase05_teresinha_olhos_de_jesus_coracao_escrita.mp4"], "feed_lote": "lote-frases-semanal-0912",
        "feed_secao": "## FRASE 5 TERESINHA OLHOS DE JESUS CORACAO",
        "story": "frase05_teresinha_olhos_de_jesus_coracao_story.png", "story_lote": "lote-frases-semanal-0912",
    },
    "2027-01-03": {
        "feed": ["frase04_joao_cruz_meus_sao_os_ceus_reel.mp4"], "feed_lote": "lote-frases-semanal-1612",
        "feed_secao": "## FRASE 4 JOAO CRUZ MEUS SAO OS CEUS",
        "story": "frase04_joao_cruz_meus_sao_os_ceus_story60.mp4", "story_lote": "lote-frases-semanal-1612",
    },
    "2026-12-25": {
        "feed": ["frase06_teresa_nasce_hoje_na_lapa_escrita.mp4"], "feed_lote": "lote-frases-semanal-0212",
        "feed_secao": "## FRASE 6 TERESA NASCE HOJE NA LAPA",
        "story": "frase06_teresa_nasce_hoje_na_lapa_story.png", "story_lote": "lote-frases-semanal-0212",
    },
    "2026-12-26": {
        "feed": ["frase01_teresinha_menino_jesus_sim_desde_o_berco_escrita.mp4"], "feed_lote": "lote-frases-natal-1812",
        "feed_secao": "## FRASE 1 TERESINHA BERCO",
        "story": "frase01_teresinha_menino_jesus_sim_desde_o_berco_story.mp4", "story_lote": "lote-frases-natal-1812",
    },
    "2026-12-27": {
        "feed": ["frase02_teresa_ames_o_amigo_que_tirita_escrita.mp4"], "feed_lote": "lote-frases-natal-1812",
        "feed_secao": "## FRASE 2 TERESA AMIGO TREMENDO",
        "story": "frase02_teresa_ames_o_amigo_que_tirita_story.mp4", "story_lote": "lote-frases-natal-1812",
    },
    "2026-12-28": {
        "feed": ["frase03_teresinha_fazer_sorrir_o_menino_escrita.mp4"], "feed_lote": "lote-frases-natal-1812",
        "feed_secao": "## FRASE 3 TERESINHA SORRIR",
        "story": "frase03_teresinha_fazer_sorrir_o_menino_story.mp4", "story_lote": "lote-frases-natal-1812",
    },
    "2026-12-07": {
        "feed": ["ambrosio_card.png"], "feed_lote": "lote-santo-ambrosio",
        "feed_secao": "## FEED",
        "story": "ambrosio_story.png", "story_lote": "lote-santo-ambrosio",
    },
    "2026-11-27": {
        "feed": ["medalha_card.png"], "feed_lote": "lote-santo-medalha-milagrosa",
        "feed_secao": "## FEED",
        "story": "medalha_story.png", "story_lote": "lote-santo-medalha-milagrosa",
    },
    "2026-11-19": {
        "feed": ["frase01_joao_cruz_dois_juntos_escrita.mp4"], "feed_lote": "lote-frases-semanal-1111",
        "feed_secao": "## FRASE JOAO CRUZ DOIS JUNTOS",
        "story": "frase01_joao_cruz_dois_juntos_story.png", "story_lote": "lote-frases-semanal-1111",
    },
    "2026-11-14": {
        "feed": ["carmelo_todos_card.png"], "feed_lote": "lote-santo-todos-santos-carmelo",
        "feed_secao": "## FEED",
        "story": "carmelo_todos_story.png", "story_lote": "lote-santo-todos-santos-carmelo",
    },
    "2026-11-16": {
        "feed": ["gertrudes_card.png"], "feed_lote": "lote-santo-gertrudes",
        "feed_secao": "## FEED",
        "story": "gertrudes_story.png", "story_lote": "lote-santo-gertrudes",
    },
    "2026-11-12": {
        "feed": ["frase01_teresa_oracao_mental_escrita.mp4"], "feed_lote": "lote-frases-semanal-0411",
        "feed_secao": "## FRASE TERESA ORACAO MENTAL",
        "story": "frase01_teresa_oracao_mental_story.png", "story_lote": "lote-frases-semanal-0411",
    },
    "2026-11-15": {
        "feed": ["frase04_teresinha_ceu_bem_escrita.mp4"], "feed_lote": "lote-frases-semanal-0411",
        "feed_secao": "## FRASE TERESINHA CEU BEM",
        "story": "frase04_teresinha_ceu_bem_story.png", "story_lote": "lote-frases-semanal-0411",
    },
    "2026-11-18": {
        "feed": ["frase06_elisabete_ceu_em_nos_escrita.mp4"], "feed_lote": "lote-frases-semanal-0411",
        "feed_secao": "## FRASE ELISABETE CEU EM NOS",
        "story": "frase06_elisabete_ceu_em_nos_story.png", "story_lote": "lote-frases-semanal-0411",
    },
    "2026-11-03": {
        "feed": [], "feed_lote": "lote-livro-advento",
        "feed_secao": "",
        "story": "livro_s03_11.png", "story_lote": "lote-livro-advento",
    },
    "2026-11-04": {
        "feed": ["carlos_borromeu_card.png"], "feed_lote": "lote-santo-borromeu",
        "feed_secao": "## FEED",
        "story": "carlos_borromeu_story.png", "story_lote": "lote-santo-borromeu",
    },
    "2026-10-12": {
        "feed": ["carlo_acutis_card.png"], "feed_lote": "lote-santo-carlo-acutis",
        "feed_secao": "## FEED",
        "story": "carlo_acutis_story.png", "story_lote": "lote-santo-carlo-acutis",
    },
    "2026-11-17": {
        "feed": [], "feed_lote": "lote-santo-isabel-hungria",
        "feed_secao": "",
        "story": "isabel_capela_story.png", "story_lote": "lote-santo-isabel-hungria",
    },
    "2026-12-14": {
        "feed": ["joao_f_capa.png", "joao_f_s2.png", "joao_f_s3.png", "joao_f_s4.png", "joao_f_s5.png"], "feed_lote": "lote-santo-joao-cruz",
        "feed_secao": "## SANTO FRASES",
        "story": "joao_story2.png", "story_lote": "lote-santo-joao-cruz",
    },
    "2026-11-08": {
        "feed": ["livro03_card.png"], "feed_lote": "lote-livro-advento",
        "feed_secao": "## LIVRO COMO USAR",
        "story": "livro03_story.png", "story_lote": "lote-livro-advento",
    },
    "2026-11-06": {
        "feed": ["nuno_card.png"], "feed_lote": "lote-santo-nuno",
        "feed_secao": "## FEED",
        "story": "nuno_story.png", "story_lote": "lote-santo-nuno",
    },
    "2026-11-07": {
        "feed": ["palau_card.png"], "feed_lote": "lote-santo-palau",
        "feed_secao": "## FEED",
        "story": "palau_story.png", "story_lote": "lote-santo-palau",
    },
    "2026-11-11": {
        "feed": ["martinho_tours_card.png"], "feed_lote": "lote-santo-martinho-tours",
        "feed_secao": "## FEED",
        "story": "martinho_tours_story.png", "story_lote": "lote-santo-martinho-tours",
    },
    "2026-11-10": {
        "feed": ["leao_magno_card.png"], "feed_lote": "lote-santo-leao-magno",
        "feed_secao": "## FEED",
        "story": "leao_magno_story.png", "story_lote": "lote-santo-leao-magno",
    },
}
CAL_SANTO_DATES = set(CAL_SANTO) | set(CAL_SANTO_2)

STATE = HERE / "posted_santo.json"


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def registrar(status):
    with open(HERE / "santo_log.txt", "a", encoding="utf-8") as f:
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


# ---- helpers lidos por poster_diario / poster_stories (santo-aware) ----
def santo_feed_ids_hoje(hoje):
    """Ids dos feeds de santo de hoje (1a e 2a peca), pra poster_diario desconsiderar."""
    st = _load_state(STATE)
    out = []
    for k in (f"{hoje}-feed", f"{hoje}-feed2"):
        v = st.get(k)
        mid = v.get("media_id") if isinstance(v, dict) else None
        if mid and mid not in ("ja-no-ar", "sem-feed"):
            out.append(mid)
    return out


def santo_story_id_hoje(hoje):
    """Id do story do santo de hoje (pra poster_stories desconsiderar)."""
    v = _load_state(STATE).get(f"{hoje}-story")
    mid = v.get("media_id") if isinstance(v, dict) else None
    return mid if mid and mid != "ja-no-ar" else None


def santo_story_ids_hoje(hoje):
    """Ids dos stories de santo de hoje (1a e 2a peca) pra poster_stories desconsiderar."""
    st = _load_state(STATE)
    out = []
    for k in (f"{hoje}-story", f"{hoje}-story2"):
        v = st.get(k)
        mid = v.get("media_id") if isinstance(v, dict) else None
        if mid and mid != "ja-no-ar":
            out.append(mid)
    return out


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


def publish_story(ig_id, img_path, secrets):
    token = secrets["ACCESS_TOKEN"]
    if str(img_path).lower().endswith(".mp4"):
        from poster_stories import container_story_video  # story em VIDEO (parallax)
        cid = container_story_video(ig_id, img_path, token, secrets)
    else:
        cid = container_com_fallback(ig_id, img_path, token, {"media_type": "STORIES"}, secrets)
    return _post(f"{ig_id}/media_publish", {"creation_id": cid}, token).get("id")


def _rotulo(cfg):
    """Nome da peca no alerta do Telegram (Felipe 04/12: frase nao e santo)."""
    lote = (cfg.get("feed_lote") or cfg.get("story_lote") or "").lower()
    if "lote-santo" in lote:
        tipo = "Santo"
    elif "frase" in lote:
        tipo = "Frase da semana"
    elif "livro-advento" in lote:
        tipo = "Livro do Advento"
    else:
        tipo = "Peca extra"
    # Felipe 04/12: o aviso tem que dizer O QUE foi postado (nome da peca).
    arq = (cfg.get("feed") or [None])[0] or cfg.get("story") or ""
    nome = re.sub(r"\.(png|jpg|mp4)$", "", str(arq))
    nome = re.sub(r"_(escrita|card|story|story_video|reel)$", "", nome).replace("_", " ").strip()
    return f"{tipo} ({nome})" if nome else tipo


def _mesma_legenda(no_ar, nossa):
    """True se a legenda no ar e a da nossa peca. Sem legenda = na duvida, conta como nossa.
    Compara por semelhanca para uma correcao feita a mao na legenda nao gerar duplicata."""
    a, b = (" ".join((x or "").split())[:300] for x in (no_ar, nossa))
    if not a:
        return True
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.5


def _peca_no_ar(cfg, feeds, secrets):
    """O feed DESTA peca ja esta no ar? (Felipe 25/12: o reel do Hino das Laudes, postado a mao
    de manha, bloqueou as pecas de Natal.) feeds = [(id, hora)] de hoje. Peca so de story nao
    tem legenda para comparar: vale a regra antiga (qualquer feed antes das 11h BRT)."""
    if not cfg.get("feed"):
        return any(t.hour < 11 for _m, t in feeds)
    if not feeds:
        return False
    nossa = extrair_legenda(cfg["feed_lote"], cfg["feed_secao"])
    d = _get(f"{secrets['IG_USER_ID']}/media", {"fields": "id,caption", "limit": 25}, secrets["ACCESS_TOKEN"])
    leg = {str(m["id"]): m.get("caption") for m in d.get("data", [])}
    return any(_mesma_legenda(leg.get(str(m)), nossa) for m, _t in feeds)


def _story_da_tentativa_no_ar(cfg, hoje, rotulo, secrets):
    """So depois de um ERRO de story hoje: a Meta pode ter publicado mesmo assim.
    Compara a arte com os stories no ar antes de tentar de novo (nunca duplicar)."""
    try:
        log = (HERE / "santo_log.txt").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    if f"ERRO {hoje} ({rotulo}):" not in log:
        return False
    from poster_stories import _arte_ja_no_ar
    nome = cfg["story"]
    img = (INSTA / nome) if "/" in nome else (INSTA / cfg["story_lote"] / nome)
    return _arte_ja_no_ar(secrets, hoje, "manha", "", img, [])


def main1(uma=False):
    """Publica a 1a peca (feed + story). Com uma=True para depois de UMA publicacao
    e devolve True se publicou."""
    hoje = datetime.date.today().strftime("%Y-%m-%d")
    if uma:
        c, st = CAL_SANTO.get(hoje), _load_state(STATE)
        if not c or (f"{hoje}-feed" in st and (not c.get("story") or f"{hoje}-story" in st)):
            return False
    if hoje not in CAL_SANTO:
        registrar(f"sem santo do dia para hoje ({hoje}) — nada postado.")
        return
    cfg = CAL_SANTO[hoje]
    state = _load_state(STATE)
    feed_key, story_key = f"{hoje}-feed", f"{hoje}-story"

    try:
        secrets = load_secrets()
        feeds = feed_hoje_ids_brt(secrets["IG_USER_ID"], secrets["ACCESS_TOKEN"], hoje)
        # Ignora a 2a peca nossa; so conta como "ja no ar" o feed com a legenda desta peca.
        _v2 = state.get(f"{hoje}-feed2")
        _mid2 = _v2.get("media_id") if isinstance(_v2, dict) else None
        # O feed 1 que ESTA maquina publicou tambem nao conta: o story sai numa hora separada.
        _v1 = state.get(feed_key)
        _mid1 = _v1.get("media_id") if isinstance(_v1, dict) else None
        manha_no_ar = _peca_no_ar(cfg, [(m, x) for (m, x) in feeds if m not in (_mid1, _mid2)], secrets)
        if _mid1 == "ja-no-ar":
            manha_no_ar = True
        story_no_ar = bool(cfg.get("story")) and story_key not in state and \
            _story_da_tentativa_no_ar(cfg, hoje, "story", secrets)
    except Exception as e:
        registrar(f"AVISO {hoje}: checagem 'ja no ar' falhou ({repr(e)[:150]}) NAO posto (nao arriscar duplicata).")
        _alerta_falha(f"{_rotulo(cfg)} {hoje} (checagem)", e)
        return

    # ---------- FEED (reel) ----------
    if feed_key in state:
        if not uma:
            registrar(f"{feed_key} ja postado antes — pulando feed.")
    elif not cfg.get("feed"):
        pass  # peca so de story (ex.: divulgacao do livro): sem feed neste dia
    elif manha_no_ar:
        state[feed_key] = {"quando": now(), "media_id": "ja-no-ar"}
        _save_state(STATE, state)
        registrar(f"{hoje}: feed do santo ja esta no ar (outra maquina) — nao republico.")
    else:
        imgs = [str(INSTA / cfg["feed_lote"] / n) for n in cfg["feed"]]
        faltando = [p for p in imgs if not Path(p).exists()]
        if faltando:
            registrar(f"ERRO {hoje}: arquivos do feed faltando: {faltando}")
        else:
            try:
                legenda = extrair_legenda(cfg["feed_lote"], cfg["feed_secao"])
                if imgs[0].lower().endswith((".mp4", ".mov", ".m4v")):
                    mid = publish_reel(secrets["IG_USER_ID"], imgs[0], legenda, secrets, share_to_feed=True)
                else:
                    mid = publish(secrets["IG_USER_ID"], imgs, legenda, secrets)
                state[feed_key] = {"quando": now(), "media_id": mid}
                _save_state(STATE, state)
                registrar(f"OK {hoje}: feed do santo publicado media_id={mid}")
                _alerta_ok(f"{_rotulo(cfg)} {hoje} (feed)", mid)
                if uma:
                    return True
            except Exception as e:
                registrar(f"ERRO {hoje} (feed): {repr(e)[:300]}")
                _alerta_falha(f"{_rotulo(cfg)} {hoje} (feed)", e)

    # ---------- STORY ----------
    nome = cfg.get("story")
    if not nome:
        return
    if story_key in state:
        registrar(f"{story_key} ja postado antes — pulando story.")
        return
    if manha_no_ar:
        state[story_key] = {"quando": now(), "media_id": "ja-no-ar"}
        _save_state(STATE, state)
        registrar(f"{hoje}: story do santo ja no ar (outra maquina) — nao republico.")
        return
    if story_no_ar:
        state[story_key] = {"quando": now(), "media_id": "publicado-na-tentativa-anterior"}
        _save_state(STATE, state)
        registrar(f"{hoje}: story do santo saiu na tentativa anterior — nao republico.")
        return
    img = (INSTA / nome) if "/" in nome else (INSTA / cfg["story_lote"] / nome)
    if not img.exists():
        registrar(f"ERRO {hoje}: story faltando: {img}")
        return
    try:
        mid = publish_story(secrets["IG_USER_ID"], str(img), secrets)
        state[story_key] = {"quando": now(), "media_id": mid}
        _save_state(STATE, state)
        registrar(f"OK {hoje}: story do santo publicado ({nome}) media_id={mid}")
        _alerta_ok(f"{_rotulo(cfg)} {hoje} (story)", mid)
        return True
    except Exception as e:
        registrar(f"ERRO {hoje} (story): {repr(e)[:300]}")
        _alerta_falha(f"{_rotulo(cfg)} {hoje} (story)", e)


def main2(uma=False):
    """Segunda peca de santo no mesmo dia (CAL_SANTO_2). Nunca duplica: se a 1a peca ja
    estava no ar por outra maquina ('ja-no-ar') ou ha outro feed de manha alem das nossas, pula."""
    hoje = datetime.date.today().strftime("%Y-%m-%d")
    if hoje not in CAL_SANTO_2:
        return
    cfg = CAL_SANTO_2[hoje]
    state = _load_state(STATE)
    fk, sk = f"{hoje}-feed2", f"{hoje}-story2"
    if fk in state and (not cfg.get("story") or sk in state):
        return
    v1 = state.get(f"{hoje}-feed")
    if not isinstance(v1, dict):
        return  # 1a peca ainda nao resolvida (falha transitoria): tenta de novo na proxima
    if v1.get("media_id") in (None, "ja-no-ar"):
        for k in (fk, sk):
            if k not in state:
                state[k] = {"quando": now(), "media_id": "ja-no-ar"}
        _save_state(STATE, state)
        registrar(f"{hoje}: 2a peca do santo pulada (1a nao foi postada por esta maquina).")
        return
    try:
        secrets = load_secrets()
        feeds = feed_hoje_ids_brt(secrets["IG_USER_ID"], secrets["ACCESS_TOKEN"], hoje)
        v2 = state.get(fk)
        nossos = {v1.get("media_id"), v2.get("media_id") if isinstance(v2, dict) else None}
        feed2_no_ar = _peca_no_ar(cfg, [(m, x) for (m, x) in feeds if m not in nossos], secrets)
    except Exception as e:
        registrar(f"AVISO {hoje}: checagem 2a peca falhou ({repr(e)[:150]}) NAO posto.")
        _alerta_falha(f"{_rotulo(cfg)} {hoje} 2a (checagem)", e)
        return
    if feed2_no_ar:
        for k in (fk, sk):
            if k not in state:
                state[k] = {"quando": now(), "media_id": "ja-no-ar"}
        _save_state(STATE, state)
        registrar(f"{hoje}: 2a peca do santo ja no ar (outra maquina) — nao republico.")
        return
    if fk not in state and not cfg.get("feed"):
        state[fk] = {"quando": now(), "media_id": "sem-feed"}
        _save_state(STATE, state)
    if fk not in state:
        imgs = [str(INSTA / cfg["feed_lote"] / n) for n in cfg["feed"]]
        faltando = [p for p in imgs if not Path(p).exists()]
        if faltando:
            registrar(f"ERRO {hoje}: arquivos do feed 2 faltando: {faltando}")
        else:
            try:
                legenda = extrair_legenda(cfg["feed_lote"], cfg["feed_secao"])
                if imgs[0].lower().endswith((".mp4", ".mov", ".m4v")):
                    mid = publish_reel(secrets["IG_USER_ID"], imgs[0], legenda, secrets, share_to_feed=True)
                else:
                    mid = publish(secrets["IG_USER_ID"], imgs, legenda, secrets)
                state[fk] = {"quando": now(), "media_id": mid}
                _save_state(STATE, state)
                registrar(f"OK {hoje}: feed 2 do santo publicado media_id={mid}")
                _alerta_ok(f"{_rotulo(cfg)} {hoje} (feed 2)", mid)
                if uma:
                    return True
            except Exception as e:
                registrar(f"ERRO {hoje} (feed 2): {repr(e)[:300]}")
                _alerta_falha(f"{_rotulo(cfg)} {hoje} (feed 2)", e)
    nome = cfg.get("story")
    if nome and sk not in state:
        v1s = state.get(f"{hoje}-story")
        if not isinstance(v1s, dict):
            return
        if v1s.get("media_id") in (None, "ja-no-ar"):
            state[sk] = {"quando": now(), "media_id": "ja-no-ar"}
            _save_state(STATE, state)
            registrar(f"{hoje}: story 2 pulado (story 1 nao foi nosso).")
            return
        try:
            repetido = _story_da_tentativa_no_ar(cfg, hoje, "story 2", secrets)
        except Exception as e:
            registrar(f"AVISO {hoje}: checagem do story 2 falhou ({repr(e)[:150]}) NAO posto.")
            _alerta_falha(f"{_rotulo(cfg)} {hoje} story 2 (checagem)", e)
            return
        if repetido:
            state[sk] = {"quando": now(), "media_id": "publicado-na-tentativa-anterior"}
            _save_state(STATE, state)
            registrar(f"{hoje}: story 2 saiu na tentativa anterior — nao republico.")
            return
        img = (INSTA / nome) if "/" in nome else (INSTA / cfg["story_lote"] / nome)
        if not img.exists():
            registrar(f"ERRO {hoje}: story 2 faltando: {img}")
            return
        try:
            mid = publish_story(secrets["IG_USER_ID"], str(img), secrets)
            state[sk] = {"quando": now(), "media_id": mid}
            _save_state(STATE, state)
            registrar(f"OK {hoje}: story 2 do santo publicado ({nome}) media_id={mid}")
            _alerta_ok(f"{_rotulo(cfg)} {hoje} (story 2)", mid)
            return True
        except Exception as e:
            registrar(f"ERRO {hoje} (story 2): {repr(e)[:300]}")
            _alerta_falha(f"{_rotulo(cfg)} {hoje} (story 2)", e)


def _hora_da_moradas(hoje):
    """No verao europeu a Moradas sai as 11h de Viena (6h BRT), na mesma hora da 1a chamada."""
    brt = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3)))
    return hoje >= "2027-01-01" and brt.hour < 7


def main():
    if "--uma" in sys.argv:
        if _hora_da_moradas(datetime.date.today().strftime("%Y-%m-%d")):
            return
        if not main1(uma=True):
            main2(uma=True)
        return
    main1()
    main2()


if __name__ == "__main__":
    main()
