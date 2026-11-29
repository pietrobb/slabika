# SPDX-FileCopyrightText: 2026 Peter Bezemek
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""
Typographic hyphenation (rozdeľovanie slov).

Syllable boundaries are linguistic facts; line-break points follow the separate
written convention codified in PSP, chapter V. Morpheme seams take precedence;
inside a morpheme, the boundary is derived from the number of consonants between
nuclei. A one-letter vowel is not left at either edge by default, non-native
graphemes are left untouched, and original casing is preserved.

PSP grade their own rules (section 9), and the API keeps the three grades apart.
The default output is the basic reading. ``all_points`` adds the codified
doublets of section 3.5 (``lieta|dlo`` aj ``lietad|lo``). ``contextual`` adds
what the norm permits but advises against — a one-letter opening syllable
(``i|deál``), or a compound's second part surrendering its initial vowel
(``pou|čiť``) — which only an exceptionally narrow measure justifies.

The default marker is the middle dot (U+00B7) so that output is unambiguous in
tests; pass ``separator="-"`` or ``separator="\\u00ad"`` for line-breaking use,
or call :func:`break_points` for raw character offsets.
"""

from .foreign import foreign_points, foreign_reading
from .foreign_patterns import _LETTERS, adapt_foreign_word, german_inflected_points
from .language import (
    detect_language, german_evidence, is_french, is_german, normalize_language, reviewed_language,
)
from .phonology import (
    HYPHENATABLE_LETTERS,
    is_consonant,
    is_vowel,
)
from .syllabify import (
    _DOBR_INFLECTIONS,
    _DLO_INFLECTIONS,
    _LEXICAL_FALLING_HIATUS,
    _MORPHEMIC_DLO_STEMS,
    _PREFIXES,
    _SK_SUFFIXES_CONS,
    _final_sonorant_needs_following_context,
    _lexical_syllables,
    _lexical_znovu_compound,
    breaks_after_stop,
    foreign_second_member_seams,
    get_morpheme_parts,
    phoneme_layout,
)

#: Letters a break may stand beside: Slovak spelling, plus the foreign letters
#: whose pronunciation is known, so that PSP §5.4 is satisfied — data layer.
_DIVISIBLE_LETTERS = HYPHENATABLE_LETTERS

#: Middle dot — the default, unambiguous break marker.
MIDDLE_DOT = '\u00b7'

#: Soft hyphen — what you want when the output goes into rendered text.
SOFT_HYPHEN = '\u00ad'

#: Inflected forms of productive -nosť whose seam belongs only to typographic
#: morphology. Splitting them before linguistic syllabification hides a short
#: syllabic r/l at the edge of the stem (opatrnosť: o-pa-tr-nosť).
_TYPOGRAPHIC_NOST_FORMS = (
    'nosťami', 'nostiach', 'nostiam', 'nosťou', 'ností', 'nosti', 'nosť',
)
_TYPOGRAPHIC_NOST_DERIVATIVE_ONSETS = ('n', 'ň')
_CNOST_INFLECTIONS = frozenset({
    'cnosť', 'cnosťami', 'cnostiach', 'cnostiam', 'cnosťou', 'cností', 'cnosti',
})
_CHRAN_ROOT_CONTEXTS = (
    ('ochran', ('', 'ne', 'seba')),
    ('záchran', ('', 'ne', 'seba')),
    ('ochraň', ('', 'ne', 'vše')),
    ('zachraň', ('', 'ne')),
    ('uchraň', ('', 'ne')),
)
_VYRVAN_VARIANT_ENDINGS = frozenset({'á', 'é'})
# Adapted Slovak loans keep their local consonant reading despite foreign spelling matches.
_SLOVAK_READING_STEMS = ('anglick', 'gangst', 'neser', 'soused', 'fack', 'hortenz', 'céd', 'neusch', 'prisch', 'energ', 'lamel', 'legend')
# Slovak forms spelled like English or French words (ho·re, mo·re, v ba·be,
# na la·ne, v mi·se). In Slovak text the Slovak reading wins (blind4000i,
# operator 2026-10-09; Human ba·be, lo·ne, pa·ce).
_SLOVAK_HOMOGRAPHS = frozenset({
    'babe', 'base', 'fare', 'hale', 'hone', 'hore', 'kine', 'lane', 'lise',
    'lone', 'mise', 'more', 'nore', 'nose', 'pace', 'pere', 'plate', 'pole',
    'role', 'rope', 'rose', 'rude', 'state', 'tete', 'tone', 'type', 'vile',
    'vine',
    # di·a·gram, epi·gram, mo·no·gram like pro·gram (operator 2026-11-29).
    'diagram', 'epigram', 'monogram',
})
_GERMAN_ER_NAME_ENDINGS = ('ovi', 'om', 'a', 'e', 'i', 'u')

# Exact pronunciation-backed points for unadapted foreign spellings. Generic
# Slovak grapheme rules cannot infer these safely.
_REVIEWED_FOREIGN_BREAK_POINTS = {
    'adrienne': (2,),
    'advienne': (2,),
    'aequata': (2, 5),
    'again': (),
    'against': (),
    'agnes': (2,),  # /g/ + /n/, not the French gn digraph.
    'albastone': (2, 4),
    'aliquandiu': (3, 7),
    'aliquid': (3,),
    'ambagesque': (2, 4, 7),
    'apelles': (4,),  # Apel·les (human + AI 2026-10-02).
    'armagnac': (2, 4),  # French gn is one consonant: ar·ma·gnac (blind3000b).
    'applausit': (2, 6),
    'bertrand': (3,),  # French Ber·trand (Johanka, AI run 2026-10-01).
    'blackburna': (5, 8),
    'blake': (),
    'boyle': (),  # English [bɔɪl], one syllable (human + AI 2026-10-02).
    'buckingham': (4, 7),  # English Buck·ing·ham (operator 2026-10-08).
    'buckinghamský': (4, 7, 10),
    'capehartom': (4, 7),
    'coeli': (3,),
    'cognac': (2,),  # French gn is one consonant [ɲ]: Co·gnac.
    'consumendi': (3, 5, 8),  # Latin con·su·men·di (human + AI 2026-10-02).
    'contents': (3,),  # English Con·tents (human + AI 2026-10-02).
    'cypress': (3,),
    'department': (2, 6),
    # French Dom + Rémy; om before a consonant is one nasal vowel [ɔ̃] (§5.4).
    'domremi': (3, 5),
    'domrémy': (3, 5),
    'domrémyjský': (3, 5, 8),
    'elenore': (3,),
    'escamillo': (2, 4, 6),  # Spanish ll is one sound: Es·ca·mi·llo.
    'exaudi': (2, 4),  # Latin ex·au·di (operator + AI, blind3000 2026-10-02).
    'excellence': (2, 5),
    'fahrenheita': (3, 6, 9),
    'fahrenheitovho': (3, 6, 9, 12),
    'fairfaxe': (4, 6),
    'fairfaxovci': (4, 6, 9),
    'fallbrook': (4,),
    'fallbrookovej': (4, 8, 10),
    'fallbrooková': (4, 8, 10),
    'fallbrooku': (4, 8),
    'falls': (),
    'gleisdorf': (5,),
    # blind3000b, operator accepted the AI division (2026-10-03):
    # Mi·tchel·lo·vom (tch is one č), Strau·ßa, Wil·so·no·vi.
    'mitchell': (2,),
    'strauß': (),
    'wilson': (3,),
    # blind3000c, operator accepted the AI division (2026-10-04):
    # grape·frui·te, qui·li·bet, re·qui·es·ca·mus.
    'grapefruit': (5,),
    'quilibet': (3, 5),
    'requiescamus': (2, 5, 7, 9),
    'rockefeller': (3, 5, 8),  # Roc·ke·fel·ler like Roc·ke·fel·le·ra (operator 2026-10-08).
    'superintendent': (2, 5, 7, 10),  # su·per·in·ten·dent like su·per·in·ten·den·ta (operator 2026-10-08).
    'gleisdorfu': (5, 8),
    'glendower': (4,),
    'glenview': (4,),
    'grossglockner': (5, 10),
    'grossglocknera': (5, 10, 12),
    'grossglockneru': (5, 10, 12),
    'großglockner': (4, 9),
    'großglocknera': (4, 9, 11),
    'großglockneri': (4, 9, 11),
    'großglocknerom': (4, 9, 11),
    'großglocknerov': (4, 9, 11),
    'hornblende': (4,),
    'immense': (2,),
    'jacques': (),
    'jargeau': (3,),  # French eau is one vowel [o]: Jar·geau.
    'jacquesa': (2,),
    'jaira': (3,),
    'joea': (),
    'joeom': (3,),
    'joeovi': (3, 4),
    'johnnie': (4,),
    'joinvilla': (4, 7),
    'joinville': (4,),
    'joinvillovcov': (4, 7, 10),
    'jonesa': (4,),
    'jonesovi': (4, 6),
    'jonesovia': (4, 6),
    'jowette': (2,),
    'joyce': (),
    'joycea': (3,),
    'lagny': (2,),  # French gn is one consonant [ɲ]: La·gny.
    'lengua': (3,),  # Spanish gu [gw] is one onset: len·gua (human + AI 2026-10-02).
    # Ler·chen·feld·čan·ky: -čan- after the whole German name
    # (operator + AI, blind3000 2026-10-02).
    'lerchenfeldčanky': (3, 7, 11, 14),
    'oberlerchenfeldčina': (4, 7, 11, 15, 17),
    'lockridge': (4,),
    'loira': (3,),
    'loire': (),
    'lois': (),
    'loquantut': (2, 6),
    'loua': (),
    'louis': (),
    'louisa': (3, 4),
    'louisovi': (3, 4, 6),
    'lounge': (),
    'lowry': (3,),
    'loyoly': (2, 4),
    'loyseleura': (3, 5, 8),
    'loyseleurovi': (3, 5, 8, 10),
    'loyseleurovo': (3, 5, 8, 10),
    'macquarie': (3, 6),
    'maelströme': (4, 8),
    'maelströmu': (4, 8),
    'magoon': (2,),
    'magoona': (2, 5),
    'magoonom': (2, 5),
    'magoonovi': (2, 5, 7),
    'mahalaleela': (2, 4, 6, 8, 9),
    'mahalaleelom': (2, 4, 6, 8, 9),
    'mahalaleelov': (2, 4, 6, 8, 9),
    'mahalaleelovi': (2, 4, 6, 8, 9, 11),
    'mahalaleelovmu': (2, 4, 6, 8, 9, 12),
    'main': (),
    'maine': (),
    'maioranos': (2, 4, 6),
    'maioranosa': (2, 4, 6, 8),
    'maiorem': (2, 4),
    'maisie': (3,),
    'maplewood': (2, 5),  # Ma·ple·wood (human + AI 2026-10-02).
    'marguerieho': (3, 6, 9),  # French gue: Mar·gue·rie·ho.
    'marlene': (3,),
    'montmartre': (4, 7),  # French Mont + martre; nasal on is one vowel [ɔ̃].
    'nadejde': (2, 5),  # Czech nadejít; operator 2026-10-01: na·dej·de, not nad·ej·de.
    'oglethorpe': (4,),
    'pipeau': (2,),  # French eau is one vowel: Pi·peau (human + AI 2026-10-02).
    'poitiers': (3,),  # French oi is one nucleus: Poi·tiers.
    'quirina': (3, 5),
    'ribeye': (3,),  # English rib + eye (human + AI 2026-10-02).
    'salvatorque': (3, 5),
    'teufelsbrücke': (3, 7, 11),
    'teufelsgalgen': (3, 7, 10),
    'teufelsritt': (3, 7),

    'teufelswand': (7,),
    'usque': (2,),  # Latin us·que (operator + AI, blind3000 2026-10-02).
    'wadeovou': (4, 5),
    # blind3000d, operator accepted the AI division (2026-10-05).
    'auxerre': (2,),  # Au·xerre
    'barmčania': (4, 6),  # Barm·ča·nia
    'bezoár': (2, 4),  # be·zo·ár
    'bloodgoodovou': (5, 8, 10),  # Blood·goo·do·vou
    'buckminster': (4, 7),  # Buck·min·ster
    'concernit': (3, 6),  # con·cer·nit
    'coolidgeovho': (3, 5, 10),  # Coo·li·dgeov·ho
    'crestline': (5,),  # Crest·line
    'deviate': (2, 5),  # de·via·te
    'dirigent': (2, 4),  # di·ri·gent
    'efrem': (2,),  # Ef·rem
    'ennsu': (3,),  # Enn·su
    'entièrement': (2, 7),  # en·tière·ment
    'exstinguitur': (2, 6, 9),  # ex·stin·gui·tur
    'extraktov': (2, 6),  # ex·trak·tov
    'fifty': (3,),  # Fif·ty
    'fillmore': (4,),  # Fill·more
    'fleret': (3,),  # fle·ret
    'floydom': (4,),  # Floy·dom
    'galbraithom': (3, 7),  # Gal·brai·thom
    'geigerovho': (3, 5, 8),  # Gei·ge·rov·ho
    'geigerovmu': (3, 5, 8),  # Gei·ge·rov·mu
    'geigerovo': (3, 5, 7),  # Gei·ge·ro·vo
    'geigerovom': (3, 5, 7),  # Gei·ge·ro·vom
    'geigerových': (3, 5, 7),  # Gei·ge·ro·vých
    'geigerovými': (3, 5, 7, 9),  # Gei·ge·ro·vý·mi
    'goldeck': (3,),  # Gol·deck
    'guineí': (3,),  # gui·neí
    'hardtop': (4,),  # hard·top
    'hicksa': (4,),  # Hick·sa
    'hooverovom': (3, 5, 7),  # Hoo·ve·ro·vom
    'identity': (4, 6),  # iden·ti·ty
    'influencer': (2, 5, 7),  # in·flu·en·cer
    'kamptal': (4,),  # Kamp·tal
    'kokteilový': (3, 6, 8),  # kok·tei·lo·vý
    'kokteilových': (3, 6, 8),  # kok·tei·lo·vých
    'lairda': (4,),  # Lair·da
    'lairdovi': (4, 6),  # lair·do·vi
    'legiend': (2,),  # le·giend
    'leicou': (3,),  # Lei·cou
    'leitnera': (4, 6),  # Leit·ne·ra
    'lerchenfelderke': (3, 7, 10, 13),  # Ler·chen·fel·der·ke
    'lerchenfeldčania': (3, 7, 11, 13),  # Ler·chen·feld·ča·nia
    'lisztovej': (4, 6),  # Lisz·to·vej
    'morningstarovi': (3, 7, 10, 12),  # Mor·ning·sta·ro·vi
    'morrison': (3, 5),  # Mor·ri·son
    'mueve': (3,),  # mue·ve
    'nellie': (3,),  # Nel·lie
    'nordhausenská': (4, 7, 10),  # nord·hau·sen·ská
    'peacocku': (3, 5),  # Pea·co·cku
    'petersburgu': (2, 6, 9),  # Pe·ters·bur·gu
    'pischelsdorfu': (2, 8, 11),  # Pi·schels·dor·fu
    'pittsburghu': (5, 8),  # Pitts·bur·ghu
    'porkpie': (4,),  # pork·pie
    'possidentes': (3, 5, 8),  # pos·si·den·tes
    'reverend': (2, 4),  # re·ve·rend
    'rhadamanthys': (3, 5, 8),  # Rha·da·man·thys
    'rothschilda': (4, 9),  # Roth·schil·da
    'salzburska': (4, 7),  # Salz·bur·ska
    'saturnčania': (2, 6, 8),  # Sa·turn·ča·nia
    'schöckli': (6,),  # Schöck·li
    'senzáciachtivosti': (3, 5, 7, 8, 12, 15),  # sen·zá·ci·a·chti·vos·ti
    'shakespearov': (5, 9),  # Shake·spea·rov
    'stickney': (5,),  # Stick·ney
    'suramericano': (3, 6, 8, 10),  # Sur·ame·ri·ca·no
    'tacuisses': (2, 4, 6),  # ta·cu·is·ses
    'teaku': (3,),  # tea·ku
    'telegram': (2, 4),  # te·le·gram
    'temperament': (3, 5, 7),  # tem·pe·ra·ment
    'teurgiu': (2, 4),  # te·ur·giu
    'teurgia': (2, 4),
    'teurgie': (2, 4),
    'guinea': (3,),  # Gui·nea, unchanged
    'leitnerovi': (4, 6, 8),  # Leit·ne·ro·vi
    'situáciach': (2, 4, 5, 7),  # si·tu·á·ci·ach
    'thorndyke': (5,),  # Thorn·dyke
    'transcendencií': (4, 8, 11),  # tran·scen·den·cií
    'transcendentno': (4, 8, 12),  # tran·scen·dent·no
    'transfer': (5,),  # trans·fer
    'umneymu': (2, 5),  # Um·ney·mu
    'upgrade': (2,),  # up·grade
    'übelbachu': (4, 6),  # Übel·ba·chu
    # blind3000e, operator accepted the AI division (2026-10-06).
    'algebra': (2, 5),  # al·geb·ra
    'metre': (3,),  # met·re
    'kilometre': (2, 4, 7),  # ki·lo·met·re
    'rifle': (3,),  # rif·le
    'prizmatické': (4, 6, 9),  # priz·ma·tic·ké
    'prizmatickú': (4, 6, 9),  # priz·ma·tic·kú
    'seanse': (2, 4),  # se·an·se
    'ambroise': (3,),  # Amb·roise
    'ampoule': (2,),  # Am·poule
    'barmčanom': (4, 6),  # Barm·ča·nom
    'cochrane': (4,),  # Coch·rane
    'cookoch': (3,),  # Coo·koch
    'cooneyho': (3, 6),  # Coo·ney·ho
    'edrei': (2,),  # Ed·rei
    'fitzgeralda': (4, 6, 9),  # Fitz·ge·ral·da
    'frankfurtu': (5, 8),  # Frank·fur·tu
    'galbraitha': (3, 7),  # Gal·brai·tha
    'galbraithovi': (3, 7, 10),  # Gal·brai·tho·vi
    'glocknera': (5, 7),  # Glock·ne·ra
    'hastingsovú': (3, 7, 9),  # Has·ting·so·vú
    'highland': (4,),  # High·land
    'hoovera': (3, 5),  # Hoo·ve·ra
    'innsbrucku': (4, 7),  # Inns·bru·cku
    'kingsleyho': (4, 8),  # King·sley·ho
    'lexingtonom': (2, 6, 8),  # Le·xing·to·nom
    'liszta': (4,),  # Lisz·ta
    'livingstone': (2, 6),  # Li·ving·stone
    'lymingtonovej': (2, 6, 8, 10),  # Ly·ming·to·no·vej
    'morningstarom': (3, 7, 10),  # Mor·ning·sta·rom
    'nathalie': (2, 5),  # Na·tha·lie
    'oceanside': (5,),  # Ocean·side
    'salzburgu': (4, 7),  # Salz·bur·gu
    'saturnčanmi': (2, 6, 9),  # Sa·turn·čan·mi
    'saturnčanov': (2, 6, 8),  # Sa·turn·ča·nov
    'seinu': (3,),  # Sei·nu
    'shakespeara': (5, 9),  # Shake·spea·ra
    'telegraph': (2, 4),  # Te·le·graph
    'terstčanmi': (5, 8),  # Terst·čan·mi
    'yorkshiru': (4, 7),  # York·shi·ru
    'autre': (),  # autre
    'cavalièrement': (2, 4, 9),  # ca·va·lière·ment
    'jüngste': (4,),  # jüng·ste
    'réunion': (2,),  # ré·union
    'translation': (5, 7),  # trans·la·tion
    'transoch': (4,),  # tran·soch
    'veľaty': (2, 4),  # Ve·ľa·ty
    'shakespeare': (5,),  # Shake·speare, unchanged
    'glocknerovo': (5, 7, 9),  # Glock·ne·ro·vo
    'veľopolie': (2, 4, 6),  # Ve·ľo·po·lie
    # blind4000f, operator accepted the AI division (2026-10-08).
    'barmčan': (4,),  # Barm·čan
    'barmčanov': (4, 6),  # Barm·ča·nov
    'saturnčan': (2, 6),  # Sa·turn·čan
    'frankfurt': (5,),  # Frank·furt
    'pittsburgh': (5,),  # Pitts·burgh
    'pravno': (4,),  # Prav·no
    'dobroč': (3,),  # Dob·roč like dob·ro·či·ne·nie
    'highball': (4,),  # high·ball
    'jerseyských': (3, 6),  # jer·sey·ských
    'dunois': (2,),  # Du·nois [dü-nwa] (blind4000g, operator 2026-10-08)
    # blind4000h, operator 2026-10-09.
    'brooklyn': (5,),  # Brook·lyn, Brook·ly·ne
    'brooklynskej': (5, 8),  # Brook·lyn·skej
    'brooklynských': (5, 8),  # Brook·lyn·ských
    'murray': (3,),  # Mur·ray, Mur·ray·ho
    # blind4000i, operator 2026-10-09.
    'armagnackí': (2, 4, 8),  # ar·ma·gnac·kí like ar·ma·gnac
    'armagnackých': (2, 4, 8),
    # French Rouen [rwɑ̃] is one syllable, like Du·nois [dü-nwa]; a vowel
    # ending takes the n: Roue·ne, Roue·nu.
    'rouen': (),
    'rouenský': (5,), 'rouenská': (5,), 'rouenské': (5,), 'rouenskú': (5,),
    'rouenskej': (5,), 'rouenskom': (5,), 'rouenským': (5,), 'rouenských': (5,),
    'rouenského': (5, 8), 'rouenskému': (5, 8), 'rouenskými': (5, 9),
}

# Slovak case endings a reviewed foreign name takes (Domrémy·ho, Co·gna·cu,
# Mont·mar·tri). Only the ending is Slovak; the stem keeps its reviewed points.
_FOREIGN_NAME_ENDINGS = frozenset({
    'a', 'e', 'i', 'u', 'y', 'á', 'ou', 'om', 'ov', 'ovi', 'ovia', 'och', 'ami',
    'ách', 'ám', 'ho', 'mu', 'm', 'mi',
    # Possessive adjectives and -ová surnames (Mi·tchel·lo·vom, Wil·so·no·vej).
    'ova', 'ove', 'ovo', 'ovu', 'ovom', 'ovej', 'ovho', 'ovmu', 'ovci', 'ovcov',
    'ová', 'ovú', 'ovou', 'ových', 'ovým', 'ovými',
})


def _reviewed_foreign_inflected_points(word: str) -> set[int] | None:
    """Points of a Slovak case form of a name in _REVIEWED_FOREIGN_BREAK_POINTS.

    The stem keeps its reviewed points. A consonant-initial ending is its own
    syllable (Dom·ré·my·ho); a vowel-initial ending either replaces the final
    vowel (Mont·mar·tre → Mont·mar·tri, Dom·ré·my → Dom·ré·mom) or takes over
    the stem-final consonant by PSP 2a–2c (Co·gnac → Co·gna·cu).
    """
    lower = word.lower()
    if lower.startswith('weldov') and lower[6:] in _DOBR_INFLECTIONS | {'', 'ho', 'mu'}:
        return {3, *_psp_points(word[3:], 3)}
    for key in sorted(_REVIEWED_FOREIGN_BREAK_POINTS, key=len, reverse=True):
        if len(key) < 5:
            continue
        points = _REVIEWED_FOREIGN_BREAK_POINTS[key]
        ending = lower[len(key):]
        if lower.startswith(key) and ending in _FOREIGN_NAME_ENDINGS:
            stem = key
            if not is_vowel(ending[0]):
                if not any(is_vowel(char) for char in ending):
                    return set(points)
                return {*points, len(stem), *(len(stem) + p for p in _psp_points(ending))}
            if is_vowel(stem[-1]):
                return None
        elif (
            is_vowel(key[-1])
            and lower.startswith(key[:-1])
            and lower[len(key) - 1:] in _FOREIGN_NAME_ENDINGS
            and is_vowel(lower[len(key) - 1])
        ):
            stem, ending = key[:-1], lower[len(key) - 1:]
        else:
            continue
        kept = {p for p in points if p < len(stem)}
        # The ending replaced the vowel of the last syllable (Mont·mar·tri):
        # nothing to resyllabify.
        if not any(is_vowel(char) for char in stem[max(kept, default=0):]):
            return kept
        start = len(stem)
        while start and not is_vowel(stem[start - 1]):
            start -= 1
        proxy = 'a' + stem[start:] + ending
        return {p for p in kept if p < start} | {start - 1 + p for p in _psp_points(proxy)}
    return None


def _preferred_internal_vowel_points(word: str) -> set[int]:
    """Operator-approved family seams that remain preferred around one vowel."""
    folded = word.casefold()
    if folded.startswith('neoch'):
        return {3}
    if folded.startswith('opotreb'):
        return {1}
    if folded.startswith('neupotrebiteľn'):
        return {3}
    if folded.startswith('dvojokamih'):
        return {5}
    if folded.startswith('kvartsextakord'):
        return {10}
    if folded.startswith('najúhlavnejš'):
        return {4}
    if folded.startswith('semiot'):
        return {5}  # se·mi·o·ti·ka (blind4000i, operator 2026-10-09)
    return set()


def _points_inside_preferred_roots(word: str) -> set[int]:
    """Syllabic points suppressed to preserve operator-approved native roots."""
    folded = word.casefold()
    if folded.startswith('úhlav'):
        return {2}
    if folded.startswith('uplyn'):
        return {2}  # u- + plyn-: keep the root's pl together.
    if folded.startswith('neuplyn'):
        return {4}
    if folded.startswith('zelektr'):
        return {2}  # z- + elektr-: the root's opening e stays (blind3000b).
    for leader in ('ne', 'seba'):
        if folded.startswith(leader + 'ovlád'):
            return {len(leader) + 2}
    # úcty·hod·ný: the stem is úcta, as in úcta, úctou (operator 2026-10-05).
    for leader in ('najne', 'naj', 'ne', ''):
        if folded.startswith(leader + 'úctyhod'):
            return {len(leader) + 2}
    return set()


def _nucleus_spans(word: str) -> tuple[list[str], list[int], list[tuple[int, int]]]:
    """Return phonemes, offsets, and logical nucleus spans for PSP division."""
    phonemes, offsets, nuclei = phoneme_layout(word)
    spans = [(index, index + 1) for index in nuclei]
    return phonemes, offsets, spans


def _psp_points(word: str, base: int = 0) -> list[int]:
    """Apply PSP 2a–2d inside one morphological unit."""
    phonemes, offsets, nuclei = _nucleus_spans(word)
    points = []
    for (_, previous_end), (next_start, _) in zip(nuclei, nuclei[1:]):
        between = list(range(previous_end, next_start))
        if not between:
            point = offsets[next_start]          # 2d: genuine hiatus
        elif len(between) == 1:
            point = offsets[between[0]]          # 2a: before the consonant
        elif breaks_after_stop(phonemes, previous_end - 1, between):
            point = offsets[between[2]]          # vrst·va, like krst·ná
        else:
            point = offsets[between[1]]          # 2b/2c: after the first
        points.append(base + point)
    return points


def _variant_crosses_seam(left: str, right: str) -> bool:
    """Whether PSP also licenses the syllabic point across this morpheme seam.

    Section 3.5 names three classes and no more: a base ending in a vowel before
    a suffix opening with a cluster, the c/č alternation of -cia adjectives, and
    an unclear cluster. A prefix seam is in none of them — what follows a prefix
    is the base, and the cluster there is the root's own onset, not a suffix that
    happens to be spelled alike. TeX offers nas|kladať; PSP does not, so neither
    do we.
    """
    if left.casefold() in _PREFIXES:
        return False
    _, _, right_nuclei = _nucleus_spans(right)
    initial_cluster = right_nuclei[0][0] if right_nuclei else 0
    leftl, rightl = left.casefold(), right.casefold()
    suffix_cluster = any(
        rightl.startswith(suffix)
        for suffix in (*_SK_SUFFIXES_CONS, *_DLO_INFLECTIONS)
    )
    unclear_compound = leftl == 'jedno' and rightl.startswith('tl')
    return (
        bool(left)
        and is_vowel(left[-1])
        and initial_cluster >= 2
        and (suffix_cluster or unclear_compound)
    ) or rightl.startswith('cia')


def _typographic_nost_seams(parts: list[str]) -> list[int]:
    """Return productive -nosť/-nost- seams without changing syllabification."""
    word = "".join(parts)
    folded = word.casefold()
    if (
        len(parts) >= 2
        and parts[0].casefold() == 'ne'
        and ''.join(parts[1:]).casefold() in _CNOST_INFLECTIONS
    ):
        return []
    for onset in _TYPOGRAPHIC_NOST_DERIVATIVE_ONSETS:
        marker = f'nost{onset}'
        start = folded.find(marker)
        if start >= 3 and any(is_vowel(char) for char in word[:start]):
            # Both seams are real: the stem before -nost- and the derivative
            # suffix after it. Returning only the second one leaves -nost-
            # open to the consonant-cluster rule, which then cuts the stem
            # short (vlas·tnost·né instead of vlast·nost·né). In cnosť the
            # n belongs to the root, so there the leading seam is not one.
            if folded[start - 1] == 'c':
                return [start + 4]
            return [start, start + 4]
    for form in _TYPOGRAPHIC_NOST_FORMS:
        if folded.endswith(form):
            seam = len(word) - len(form)
            stem = word[:seam]
            # The root inside the last unit must keep a nucleus: be·ze·ctnosť,
            # not be·zect·nosť (pod·lž·nos·ti keeps its syllabic l).
            root_start = len(word) - len(parts[-1])
            _, stem_offsets, stem_nuclei = phoneme_layout(stem)
            if seam >= 3 and any(is_vowel(char) for char in stem) and (
                len(parts) < 2 or len(parts[-1]) <= len(form)
                or any(stem_offsets[index] >= root_start for index in stem_nuclei)
            ):
                return [seam]
            break
    return []


def _chran_root_spans(word: str) -> list[tuple[int, int]]:
    """Return attested chran-/chraň- roots after their family prefixes."""
    folded = word.casefold()
    spans = []
    for family, leaders in _CHRAN_ROOT_CONTEXTS:
        root_offset = family.index('ch')
        for leader in leaders:
            if folded.startswith(leader + family):
                start = len(leader) + root_offset
                spans.append((start, start + 5))
                break
    return spans


def _french_gn_point(word: str) -> int | None:
    """Offset inside a French word-final ``-gne``, which spells a single /ɲ/.

    Section 5.4 bars tearing a foreign letter group that stands for one sound.
    A Slovak ``-gne`` is a different structure: a stem-final ``g`` meeting the
    ``-ne`` ending, and there a consonant precedes the ``g`` (preglg|ne). Only
    the French shape has a vowel in that position.
    """
    folded = word.casefold()
    if len(folded) < 5 or not folded.endswith('gne') or not is_vowel(folded[-4]):
        return None
    return len(word) - 2


# Compound first parts that end in a hiatus vowel. Rules r3 (§3.4) keep such a
# part whole at the basic level: bio|lóg, not bi|o|lóg.
_HIATUS_FIRST_PARTS = frozenset({
    'bio', 'geo', 'teo', 'video', 'choreo', 'biblio', 'rádio', 'judeo', 'zoo',
    'fyzio', 'epidemio',  # operator 2026-10-02: fyzio·gno·mic·ké, epi·de·mio·ló·ga
    'homeo', 'speleo', 'stereo',  # operator 2026-10-03, blind2000
    'kardio', 'socio', 'embryo', 'genea',  # operator 2026-10-03, blind3000b
    'ideo', 'muzeo',  # operator 2026-10-04, blind3000c
    'neo', 'osteo',  # operator 2026-10-05, blind3000d
})


def _split_at_foreign_members(word: str, parts: list[str]) -> tuple[list[str], set[int]]:
    """Cut *parts* at every seam of a recurring Greek second member that the
    morpheme analysis has not found itself (pro|gram, dia|gnóza).

    Returns the new parts and the offsets of the seams that were added: only
    those keep the syllabic point as a variant (prog|ram). Where the analysis
    already knew the first part (foto|graf, tele|gram) the seam is clear and
    nothing changes.
    """
    seams = foreign_second_member_seams(word)
    if not seams:
        return parts, set()
    out: list[str] = []
    added: set[int] = set()
    pos = 0
    for part in parts:
        start = 0
        for seam in sorted(seams):
            if pos < seam < pos + len(part):
                out.append(part[start:seam - pos])
                start = seam - pos
                added.add(seam)
        out.append(part[start:])
        pos += len(part)
    return out, added


def _is_zaujat_family(left: str, right: str) -> bool:
    """Operator verdict 2026-10-01: za|u|jímať, za|u|jať, zá|u|jem — the u- of
    this family is a syllable of its own, unlike po|uží|va|nie."""
    right = right.casefold()
    return (
        left.casefold().endswith(('za', 'zá'))
        and right.startswith('uj')
        and len(right) > 2
        and is_vowel(right[2])
    )


def _collect_points(word: str, language: str | None = None) -> tuple[set[int], set[int], set[int]]:
    """Return (preferred, variant, contextual) break offsets for *word*.

    The three sets are the three normative levels section 9 distinguishes.

    *preferred* holds one point per boundary: a morpheme seam where the analysis
    finds one, otherwise the syllabic point of section 4.

    *variant* holds the competing point PSP codifies as equally correct beside
    it, in the three classes of section 3.5 — ``lietad|lo`` next to
    ``lieta|dlo``, ``funk|čný`` next to ``funkč|ný``.

    *contextual* holds a point that is legal but that PSP tells the typesetter
    to avoid unless the measure leaves no choice: the one-letter opening
    syllable (``i|deál``), and the point that pulls the vowel opening a
    compound's second part onto its first (``pou|čiť``). Neither is a codified
    doublet, so neither belongs in *variant*.
    """
    language = language or reviewed_language(word)
    if language is None and word.lower() in _SLOVAK_HOMOGRAPHS:
        language = "slovak"
    if "-" in word or "‐" in word:
        parts = word.replace("‐", "-").split("-")
        if not all(part.isalpha() for part in parts):
            return set(), set(), set()
        preferred, variants, contextual = set(), set(), set()
        offset = 0
        for index, part in enumerate(parts):
            points = _collect_points(part, language)
            for target, source in zip((preferred, variants, contextual), points):
                target.update(offset + point for point in source)
            offset += len(part)
            if index < len(parts) - 1:
                offset += 1
                preferred.add(offset)
        return preferred, variants, contextual
    if not word.isalpha():
        return set(), set(), set()
    if language in ("english", "german", "french"):
        routed = foreign_points(word, _psp_points, language)
        if routed is not None:
            return routed
        if language in _LETTERS and all(char.lower() in _LETTERS[language] for char in word):
            return set(adapt_foreign_word(word, language).points), set(), set()
        # An explicit identity must never fall back to Slovak spelling rules.
        return set(), set(), set()

    # Lower-cased, not case-folded: folding turns ß into ss, which collapses
    # Großglockner and Grossglockner onto one key although the review divides
    # them at different offsets (Groß·glock·ner, Gross·glock·ner). No key in
    # the table has ever relied on the folding.
    reviewed_foreign = _REVIEWED_FOREIGN_BREAK_POINTS.get(word.lower()) if language is None else None
    if reviewed_foreign is not None:
        return set(reviewed_foreign), set(), set()
    reviewed_foreign = (
        _reviewed_foreign_inflected_points(word)
        if language is None and foreign_reading(word) is None else None
    )
    if reviewed_foreign is not None:
        return reviewed_foreign, set(), set()

    routed = foreign_points(word, _psp_points) if language is None else None
    if routed is not None:
        return routed

    lexical_parts = _lexical_syllables(word)
    automatic = language is None
    language = language or detect_language(word)
    german = german_evidence(word)
    if automatic and german.is_german and german.ending and detect_language(german.stem) == "german":
        # The Slovak ending can obscure the whole-word language vote.
        language = "german"
    if (
        lexical_parts is None
        and not word.casefold().startswith(_SLOVAK_READING_STEMS)
        and not any(word.casefold().startswith(stem) for stem, _ in _LEXICAL_FALLING_HIATUS)
        and language in _LETTERS
        and (is_german(word) if language == "german" else is_french(word))
    ):
        if language == "german":
            if german.is_german and german.ending:
                stem = word[:-len(german.ending)]
                ending = word[len(stem):]
                if (
                    stem.lower() == german.stem
                    and ending.lower() == german.ending
                    and all(char.lower() in _LETTERS[language] for char in stem)
                    and all(char.lower() in _DIVISIBLE_LETTERS for char in ending)
                ):
                    return german_inflected_points(stem, ending, _psp_points), set(), set()
            # A German -er name before a Slovak case ending the profile does not
            # strip (Böh·ne·ra, Hüt·ten·bren·ne·ra): the ending takes the r.
            folded = word.casefold()
            for ending in _GERMAN_ER_NAME_ENDINGS:
                stem = word[:-len(ending)]
                if (
                    not german.ending
                    and folded.endswith('er' + ending)
                    and len(stem) >= 5
                    and all(char.lower() in _LETTERS[language] for char in stem)
                    and is_german(stem)
                ):
                    return (
                        german_inflected_points(stem, word[len(stem):], _psp_points),
                        set(), set(),
                    )
        if all(char.lower() in _LETTERS[language] for char in word):
            return set(adapt_foreign_word(word, language).points), set(), set()

    if any(char.lower() not in _DIVISIBLE_LETTERS for char in word):
        return set(), set(), set()

    if len(_nucleus_spans(word)[2]) <= 1 and lexical_parts is None:
        return set(), set(), set()

    parts = lexical_parts or get_morpheme_parts(word)
    foreign_member_seams: set[int] = set()
    if lexical_parts is None:
        parts, foreign_member_seams = _split_at_foreign_members(word, parts)
    points: set[int] = set()
    variants: set[int] = set()
    contextual: set[int] = set()
    seams: list[tuple[int, str, str]] = []
    pos = 0
    for index, part in enumerate(parts):
        next_part = parts[index + 1] if index < len(parts) - 1 else ''
        if lexical_parts is None:
            if _final_sonorant_needs_following_context(part, next_part):
                points.update(
                    point for point in _psp_points(part + next_part[0], pos)
                    if point < pos + len(part)
                )
            else:
                points.update(_psp_points(part, pos))
        pos += len(part)
        if index < len(parts) - 1:
            points.add(pos)
            seams.append((pos, part, parts[index + 1]))

    folded = word.casefold()
    preferred_internal_vowels = _preferred_internal_vowel_points(word)
    # The oblique jazdec stem keeps jazd- before the reduced agent suffix -c-.
    if folded.startswith('jazdc') and folded[5:] in ('a', 'ami', 'i', 'och', 'om', 'ov', 'ovi', 'u'):
        points.discard(3)
        points.add(4)
    if folded.startswith('vyrvan') and folded[6:] in _VYRVAN_VARIANT_ENDINGS:
        variants.add(3)

    # Productive -nosť belongs to typographic morphology, but must not split the
    # input to linguistic syllabification: opatr|nosť still contains syllabic r.
    # Its seam replaces only a competing point inside the same consonant run.
    nost_seams = _typographic_nost_seams(parts)
    if nost_seams:
        _, offsets, nuclei = phoneme_layout(word)
        nucleus_offsets = {offsets[index] for index in nuclei}
        for seam in nost_seams:
            points = {
                point for point in points
                if point == seam
                or any(
                    offset in nucleus_offsets
                    for offset in range(min(point, seam), max(point, seam))
                )
                or not all(
                    is_consonant(char)
                    for char in word[min(point, seam):max(point, seam)]
                )
            }
            points.add(seam)

    # PSP explicitly permits both the morphemic point and the competing
    # syllabic point in these structural classes. The raw whole-word rule gives
    # that second point; only a consonant-only shift across the seam is admitted.
    raw_points = _psp_points(word)
    zaujat_points: set[int] = set()
    for seam, left, right in seams:
        if folded == 'poslednýkrát' and left.casefold() == 'po':
            variants.add(seam + 1)
        if left.casefold() == 'obo' and right.casefold().startswith('zret'):
            variants.add(seam - 2)

        # Section 3.4 keeps the second part's initial vowel off the first part
        # "podľa možnosti" — a preference, not a ban. Section 3.5 does not name
        # this class, so pou|čiť is no codified doublet of po|učiť; it is a
        # plain 4.1 point the norm asks the typesetter not to take unless the
        # measure forces it. That is the contextual level, not the variant one.
        if _is_zaujat_family(left, right):
            points.add(seam + 1)
            zaujat_points.add(seam + 1)
        elif (
            len(right) > 1
            and is_vowel(right[0])
            and seam + 1 in points
            and seam + 1 not in preferred_internal_vowels
        ):
            points.discard(seam + 1)
            contextual.add(seam + 1)

        if seam in foreign_member_seams:
            # PSP Note 1: where the seam is not evident, the syllabic point
            # is admitted beside it (pro|gram and prog|ram).
            variants.update(
                point for point in raw_points
                if point != seam
                and all(is_consonant(char) for char in word[min(point, seam):max(point, seam)])
            )
        elif left.casefold().endswith('ec') and right.casefold().startswith('tv'):
            variants.add(seam - 1)
        elif left.casefold().endswith('jednot') and right.casefold().startswith('liv'):
            variants.add(seam - 1)  # jednot|livý preferred, jedno|tlivý kept
        elif (
            is_vowel(left[-1])
            and left.casefold() not in _PREFIXES
            and right.casefold().startswith('čk')
        ):
            # A vowel-final base before -čka is a section 3.5 doublet. The
            # operator prefers the syllabic point (hrač|ka, tancovač|ky) and
            # keeps the suffix point (hra|čka) as the variant (blind4000f, 2026-10-08).
            points.discard(seam)
            points.add(seam + 1)
            variants.add(seam)
        elif _variant_crosses_seam(left, right):
            alternatives = [
                point for point in raw_points
                if point != seam
                and all(is_consonant(char) for char in word[min(point, seam):max(point, seam)])
            ]
            if alternatives:
                alternative = min(alternatives, key=lambda point: abs(point - seam))
                # In the -ctv- doublet, prefer the point that leaves c with
                # the base (baníc·tvo); keep the morphemic point as a variant.
                if right.casefold().startswith('ctv'):
                    points.discard(seam)
                    points.add(alternative)
                    variants.add(seam)
                elif (
                    right.casefold().startswith('dl')
                    and folded[:seam] not in _MORPHEMIC_DLO_STEMS
                    and left.casefold() not in _MORPHEMIC_DLO_STEMS
                ):
                    points.discard(seam)
                    points.add(alternative)
                    variants.add(seam)
                else:
                    variants.add(alternative)

        # Borrowed nouns in -cia form -čný adjectives by c/č alternation. When
        # the consonant before č remains visible, PSP permits both komerč|ný and
        # komer|čný (likewise funkč|ný and funk|čný).
        if (
            len(left) >= 2
            and left.casefold().endswith('č')
            and is_consonant(left[-2])
            and right.casefold().startswith('n')
        ):
            variants.add(seam - 1)

    for point in _points_inside_preferred_roots(word):
        points.discard(point)
        variants.discard(point)
        contextual.discard(point)

    for seam, end in _chran_root_spans(word):
        points.add(seam)
        first_nucleus = next(
            index for index in range(seam, end) if is_vowel(word[index])
        )
        points = {point for point in points if not seam < point <= first_nucleus}
        variants = {point for point in variants if not seam < point <= first_nucleus}
        contextual = {point for point in contextual if not seam < point <= first_nucleus}

    # The two edges are not the same rule. Leaving a one-letter syllable at the
    # end of a word is barred outright (section 9, basic level), so that point
    # is dropped from every level. Detaching a one-letter opening syllable is
    # merely discouraged — "predvolene odstrániť", admitted in exceptionally
    # narrow measure — which is the contextual level and nothing stronger.
    if (
        word
        and (is_vowel(word[0]) or word.casefold().startswith(('rdús', 'rčen')))
        and 1 not in preferred_internal_vowels
    ):
        if 1 in points or 1 in variants:
            contextual.add(1)
        points.discard(1)
        variants.discard(1)
    if word and is_vowel(word[-1]):
        points.discard(len(word) - 1)
        variants.discard(len(word) - 1)
        contextual.discard(len(word) - 1)

    # Inside the word the same asymmetry holds as at its start. A prefix that is
    # a single vowel letter (ne|u|kladajú, naj|u|tajenejšia) has a real seam on
    # both of its sides, but taking both leaves that letter standing alone. The
    # seam before it is the readable one — section 3.4 keeps the vowel with the
    # base it belongs to — so the point that closes it drops to the contextual
    # level, admitted only in exceptionally narrow measure.
    seam_offsets = {seam for seam, _, _ in seams}
    left_part_at = {seam: left.casefold() for seam, left, _ in seams}
    for point in sorted(points):
        if (
            point in preferred_internal_vowels
            or point in zaujat_points
            or lexical_parts is not None
            or point - 1 not in points
            or not is_vowel(word[point - 1])
        ):
            continue
        # A prefix vowel is a morpheme of its own, seamed on both sides, and
        # breaking after it welds it to what precedes into a shape the word
        # does not have (naju|tajenejšia reads na-ju-ta).
        if point - 1 in seam_offsets:
            points.discard(point)
            contextual.add(point)
        # A compound's first part ending in a hiatus vowel (bio|lóg, teo|lógia,
        # video|požičovňa) keeps its seam; the hiatus point inside that part
        # (bi|o) tears the part apart and is admitted only in narrow measure
        # (rules §3.4, project reading since r3). Only listed first parts
        # qualify: a suffix seam (akcio|nár, situá|cia) is no compound, and two
        # vowels inside a stem with no seam (arche|o|lóg) keep both points.
        # The protection holds only at the start of the word: after a prefix
        # (an·ti·bi·o·ti·ka·mi, an·ti·zo·o·lo·gič·ky) both points stay.
        elif (
            left_part_at.get(point) in _HIATUS_FIRST_PARTS
            and point == len(left_part_at[point])
            and point - 1 not in preferred_internal_vowels
            and is_vowel(word[point - 2])
            # embryo|lóg is a compound; embryon|álny is not (em·bry·o·nál·ny).
            and not (left_part_at[point] == 'embryo' and word[point:point + 1].casefold() == 'n')
        ):
            points.discard(point - 1)
            contextual.add(point - 1)

    gn_point = _french_gn_point(word)
    if gn_point is not None:
        points.discard(gn_point)
        variants.discard(gn_point)
        contextual.discard(gn_point)

    if lexical_parts is None and _lexical_znovu_compound(word) is not None and 5 not in points:
        # Move only the competing consonant-cluster point; retain breaks inside the second member.
        points = {
            point for point in points
            if point < 5 or any(is_vowel(char) for char in word[5:point])
        }
        points.add(5)

    return points, variants - points, contextual - points - variants


def break_points(
    word: str,
    all_points: bool = False,
    contextual: bool = False,
    left_min: int = 1,
    right_min: int = 1,
    *,
    language: str | None = None,
) -> list[int]:
    """
    Return the character offsets at which *word* may be broken across lines.

    Offsets are positions in the original string: a value ``i`` means a break
    is allowed between ``word[i - 1]`` and ``word[i]``. An empty list means the
    word must not be broken.

    The two flags follow the three normative levels of section 9. By default one
    point per boundary is returned — the reading a human expects.

    ``all_points=True`` adds the competing points PSP codifies as equally
    correct, the three classes of section 3.5.

    ``contextual=True`` adds the points PSP permits but tells the typesetter to
    avoid: a one-letter opening syllable, and the vowel that opens a compound's
    second part. Ask for these only when setting an exceptionally narrow
    measure — they are legal, and they are ugly.

    ``left_min`` and ``right_min`` are typographic settings, not language
    rules: a point leaving fewer than ``left_min`` characters before it or
    fewer than ``right_min`` after it is dropped. The defaults of 1 drop
    nothing.

    >>> break_points("Prekladateľský")
    [3, 6, 8, 11]
    >>> break_points("lietadlo")
    [3, 6]
    >>> break_points("lietadlo", all_points=True)
    [3, 5, 6]
    >>> break_points("poučiť")
    [2]
    >>> break_points("poučiť", contextual=True)
    [2, 3]
    >>> break_points("ideál", contextual=True)
    [1, 3]
    >>> break_points("ideál", contextual=True, left_min=2)
    [3]
    >>> break_points("Prekladateľský", left_min=2, right_min=4)
    [3, 6, 8]
    """
    if left_min < 1 or right_min < 1:
        raise ValueError("left_min and right_min must be at least 1")
    preferred, variants, contextuals = _collect_points(word, normalize_language(language))
    offsets = set(preferred)
    if all_points:
        offsets |= variants
    if contextual:
        offsets |= contextuals
    return sorted(
        offset for offset in offsets
        if left_min <= offset <= len(word) - right_min
    )


def divisions(word: str, *, language: str | None = None) -> list[str]:
    """
    Return every permissible division of *word*, written out with a hyphen.

    >>> divisions("lietadlo")
    ['lie-tadlo', 'lieta-dlo', 'lietad-lo']
    """
    return [
        f"{word[:point]}-{word[point:]}"
        for point in break_points(word, all_points=True, language=language)
    ]


def hyphenate(
    word: str,
    separator: str = MIDDLE_DOT,
    all_points: bool = False,
    contextual: bool = False,
    left_min: int = 1,
    right_min: int = 1,
    *,
    language: str | None = None,
) -> str:
    """
    Return *word* with *separator* inserted at every valid break point.

    Original casing is preserved. Supported DE/FR words use native patterns
    adapted to PSP when both the shared router and language evidence agree.
    Existing lexical readings take precedence; unsupported spellings stay unchanged.
    ``left_min`` and ``right_min`` work as in :func:`break_points`.
    ``language`` explicitly selects EN/DE/FR/SK pronunciation/routing, still
    adapted to Slovak PSP. None uses exported review language labels before
    automatic detection. Hyphenated words are processed member by member;
    a point after an existing hyphen denotes
    the seam, whose hyphen the typesetter must repeat on the following line.

    >>> hyphenate('Prekladateľský')
    'Pre·kla·da·teľ·ský'
    >>> hyphenate('Prekladateľský', separator='-')
    'Pre-kla-da-teľ-ský'
    >>> hyphenate('lietadlo')
    'lie·tad·lo'
    >>> hyphenate('lietadlo', all_points=True)
    'lie·ta·d·lo'
    >>> hyphenate('poučiť')
    'po·učiť'
    >>> hyphenate('poučiť', contextual=True)
    'po·u·čiť'
    >>> hyphenate('Prekladateľský', left_min=2, right_min=4)
    'Pre·kla·da·teľský'
    """
    offsets = break_points(word, all_points, contextual, left_min, right_min, language=language)
    if not offsets:
        return word

    out = []
    prev = 0
    for pos in offsets:
        out.append(word[prev:pos])
        prev = pos
    out.append(word[prev:])
    return separator.join(out)
