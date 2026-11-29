# SPDX-FileCopyrightText: 2026 Peter Bezemek
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""
Syllabification (slabikovanie) of Slovak words.

A Slovak syllable has exactly one nucleus: a vowel, a diphthong, or a syllabic
consonant (ŕ, ĺ always; r, l when standing between consonants — vlk, prst).

The boundary falls where sonority stops falling and starts rising again. A
syllable takes as its onset every consonant that still rises towards the
nucleus and can open a Slovak word — A·bra·ham, o·kno, do·bre — and closes on
whatever is left, which is why ses·tra and mat·ka divide where they do: st and
tk do not rise, so they cannot both belong to the onset.

A morpheme boundary (prefix, derivational suffix, compound seam) overrides the
phonotactics: pod·ze·mie, roz·de·ľo·va·nie, ze·me·pis·ný.

This module produces the linguistic syllable analysis. :mod:`slabika.typo`
shares its phoneme layout and morpheme analysis, but independently applies the
PSP rules for written-word division; it does not derive its break points from
the syllable boundaries returned here.
"""

import json
import unicodedata
from pathlib import Path

from .phonology import (
    ALL_VOWELS,
    DIPHTHONGS,
    LONG_VOWELS,
    ANALYSABLE_LETTERS,
    ONSET_CLUSTERS,
    PRONOUNCED_FOREIGN_VOWELS,
    SONORY,
    is_consonant,
    native_spelling,
    split_into_phonemes,
)


# Slovak productive prefixes — longest first (order matters for matching)
_SK_PREFIXES = [
    # 5+ letter
    'medzi', 'proti', 'predo', 'trans',
    # 4 letter
    'pred', 'bezo', 'nado', 'podo', 'vzo', 'arci',
    # 3 letter — productive Slovak prefixes
    'naj', 'nad', 'pod', 'pre', 'pri', 'pro', 'roz', 'bez', 'obo', 'odo', 'pra', 'sú',
    # zne- is the prefix that makes a verb out of an adjective or a noun
    # (zne·hodnotiť, zne·možniť, zne·užiť). It is listed in its own right and not
    # as z + ne-, because the negative ne- is not what is in these words.
    'zne',
    # 2 letter
    'do', 'dô', 'na', 'ne', 'ob', 'od', 'po', 'vo', 'vy', 'vý', 'za', 'zo',
]

# Foreign prefixes are recognised only when their written boundary is familiar
# enough to be useful in Slovak text. This is morphology, not a language profile.
_FOREIGN_PREFIXES = ['auf']
_PREFIXES = [*_SK_PREFIXES, *_FOREIGN_PREFIXES]


def _by_length(forms):
    """Group fixed morpheme forms into (length, set) pairs, longest first.

    A word has exactly one prefix (or suffix) of any given length, so testing
    ``word[:n] in group`` once per distinct length is equivalent to walking the
    whole list with ``startswith`` — provided no shorter form is a prefix of a
    longer one, which would let it match first and shadow the longer form. The
    tables are checked for that; see ``test_no_fixed_form_shadows_a_longer_one``.
    """
    lengths = sorted({len(f) for f in forms}, reverse=True)
    return tuple((n, frozenset(f for f in forms if len(f) == n)) for n in lengths)


_PREFIXES_BY_LEN = _by_length(_PREFIXES)

_DOBR_INFLECTIONS = frozenset({
    'a', 'ami', 'e', 'ej', 'o', 'om', 'ou', 'u',
    'á', 'ách', 'ám', 'é', 'ého', 'ému', 'í', 'ú', 'ý', 'ých', 'ým', 'ými',
})
_NECHT_INFLECTIONS = frozenset({'', 'a', 'ami', 'e', 'mi', 'och', 'om', 'ov', 'u', 'y'})
_VOZ_INFLECTIONS = frozenset({
    '', 'a', 'e', 'mi', 'ne', 'ni', 'och', 'om', 'ov', 'u', 'y',
    'eň', 'ňa', 'ňami', 'ňoch', 'ňom', 'ňov', 'ňu',
})
_NEGER_CONTRACTED_INFLECTIONS = frozenset({'a', 'ami', 'i', 'och', 'om', 'ov', 'ovi'})
_POSTIT_INFLECTIONS = frozenset({
    'i', 'iac', 'ia', 'il', 'ila', 'ili', 'ilo', 'ime', 'ite', 'iť',
    'í', 'ím', 'íme', 'íš', 'íte',
    'enia', 'enie', 'ení', 'ením', 'eniu',  # pos·te·nie
    # the noun post: pos·te
    'e', 'u', 'y', 'om', 'ov', 'och', 'ami',
})
_POSTA_INFLECTIONS = frozenset({
    'a', 'e', 'ou', 'u', 'y', 'ovú', 'ovej', 'ovom', 'ovou', 'ová', 'ové',
    'ového', 'oví', 'ový', 'ových', 'ár', 'ára', 'árov',
})
_PRACH_INFLECTIONS = frozenset({'', 'mi', 'och', 'om', 'ov', 'u', 'y'})
_PRAHNUT_CONTRACTED_PAST = frozenset({'prahla', 'prahli', 'prahlo'})
_PRAK_INFLECTIONS = frozenset({'', 'mi', 'och', 'om', 'ov', 'u', 'y'})
_PRASTIT_INFLECTIONS = frozenset({
    'e', 'ene', 'ená', 'ené', 'eného', 'enej', 'enému', 'ení', 'enom', 'enou', 'enú',
    'ený', 'ených', 'eným', 'enými', 'i', 'iac', 'ia', 'il', 'ila', 'ili', 'ilo',
    'ime', 'ite', 'iť', 'í', 'ím', 'íme', 'íš', 'íte',
})
_MRSTIT_INFLECTIONS = frozenset({
    'tená', 'tené', 'teného', 'tenej', 'tenému', 'tení', 'tenia', 'tenie', 'tením', 'teniu', 'tenou',
    'tenosť', 'tenosti', 'tenosťou', 'teností', 'tenú', 'tený', 'tených', 'teným',
    'tenými', 'ti', 'tiac', 'tia', 'til', 'tila',
    'tili', 'tilo', 'time', 'tite', 'tiť', 'tí', 'tím', 'tíme', 'tíš', 'títe',
})
_NOVOCAIN_INFLECTIONS = frozenset({'', 'a', 'e', 'om', 'u'})
_OBAL_INFLECTIONS = frozenset({
    '', 'e', 'enej', 'enia', 'ená', 'ené', 'eného', 'ením', 'ený', 'enými',
    'ia', 'il', 'ila', 'iť', 'mi', 'och', 'om', 'ov', 'ovou', 'ová', 'ové',
    'ovú', 'ových', 'ovými', 'u', 'y', 'í',
})
_OBER_INFLECTIONS = frozenset({
    'al', 'ali', 'ač', 'ači', 'ačku', 'ačky', 'ajú', 'ajúcej', 'ajúcom', 'ať',
    'ie', 'iem', 'ieme', 'te', 'á', 'ám', 'áte', 'ú',
})
_OBVYKL_INFLECTIONS = frozenset({
    'a', 'e', 'ej', 'ejšia', 'ejšie', 'ejšieho', 'ejšiemu', 'ejších', 'ejší',
    'ejším', 'ejšími', 'om', 'ou', 'á', 'é', 'ého', 'ému', 'í', 'ú', 'ý', 'ých',
    'ým', 'ými',
})
_VYKN_INFLECTIONS = frozenset({
    'e', 'em', 'eme', 'ete', 'eš', 'i', 'ime', 'ite', 'ú', 'úc', 'úť',
})
_ODIAT_SUPPLETIVE_FORMS = frozenset({
    'odej', 'odeje', 'odejte', 'odejú', 'odel', 'odela', 'odeli',
})
_ODEN_INFLECTIONS = frozenset({
    'á', 'é', 'ého', 'ej', 'ému', 'í', 'om', 'ou', 'ú', 'ý', 'ých', 'ým', 'ými',
})
_ODET_INFLECTIONS = frozenset({
    'ie', 'á', 'é', 'ého', 'ej', 'ejšia', 'ejšie', 'ejšieho', 'ejšiemu', 'ejších',
    'ejší', 'ejším', 'ejšími', 'ému', 'í', 'om', 'ou', 'ú', 'ý', 'ých', 'ým', 'ými',
})
_ODEV_INFLECTIONS = frozenset({
    '', 'e', 'mi', 'ná', 'né', 'ného', 'nej', 'nému', 'ní', 'nom', 'nou', 'nú',
    'ný', 'ných', 'ným', 'nými', 'och', 'om', 'ov', 'u', 'y',
})
_ZOHNUT_INFLECTIONS = frozenset({
    'hla', 'hli', 'hlo', 'hol', 'hne', 'hnem', 'hneme', 'hneš', 'hnete', 'hni',
    'hnime', 'hnite', 'hnú', 'hnúť',
})
_PRESN_INFLECTIONS = frozenset({
    'e', 'ej', 'om', 'osť', 'osti', 'ostiam', 'ostiach', 'osťami', 'osťou', 'ostí',
    'ou', 'á', 'é', 'ého', 'ému', 'í', 'ú', 'ý', 'ých', 'ým', 'ými',
})
_RASTLINA_FAMILY_STEMS = ('rastlin', 'rastlín')
_SRSTNAT_FAMILY_STEM = 'srstnat'
_RASTLY_ENDINGS = ('lými', 'lého', 'lému', 'lých', 'lým', 'lej', 'lou', 'lom', 'lý', 'lá', 'lé', 'lú', 'lí')
_ST_DERIVATIVE_STEMS = ('spohan',)
_POKRYTECTVO_ENDINGS = frozenset({'tvo', 'tva', 'tve', 'tvom', 'tvu'})
_STRED_IE_INFLECTIONS = frozenset({'ie', 'ia', 'iu', 'í', 'ím', 'iam', 'iami', 'iach'})
_NONSYLLABIC_INITIAL_R_ROOTS = ('rdie', 'rmuc', 'rmút', 'rv')

_LEXICAL_SYLLABLE_LENGTHS = {
    'action': (2, 4),
    'bezosporu': (2, 2, 3, 2),
    'čoskoro': (2, 3, 2),
    'dakde': (2, 3),
    'hmkal': (2, 3),
    'nevši': (2, 3),
    'ostošesť': (4, 4),
    'polizba': (3, 2, 2),
    'pozdnom': (4, 3),
    'predovať': (3, 2, 3),
    'skrznaskrz': (4, 2, 4),
    'addition': (2, 2, 4),
    'allgemeine': (3, 2, 3, 2),
    'ambivius': (2, 2, 2, 2),
    'antonius': (2, 2, 2, 2),
    'archelaus': (2, 3, 2, 2),
    'aucklandskom': (4, 4, 4),
    'beaujolais': (4, 2, 4),
    'drugstore': (4, 5),
    'jones': (5,),
    'mahalaleel': (2, 2, 2, 4),
    'usporia': (4, 3),  # uspo·ria like uspo·ria·dať (operator 2026-10-08)
    # blind4000g, operator accepted the AI division (2026-10-08).
    # vyklo is left out: it is also the stem of vyklo·nil.
    'vykla': (3, 2), 'vykli': (3, 2),  # vyk·la from vyknúť like zvyk·la
    'nevykla': (2, 3, 2), 'nevykli': (2, 3, 2),
    'uzrú': (4,), 'neuzrú': (2, 4),  # like uzrie, uzrel
    'interpret': (2, 3, 4),  # in·ter·pret like in·ter·pre·tá·cia
    'fotografiami': (2, 2, 3, 2, 1, 2),  # fo·to·gra·fi·a·mi like mi·si·a·mi
    # blind4000i, operator 2026-10-09: the noun vyhňa keeps vyh·ňa. vyhne and
    # vyhni are left out: they are also forms of the verb vy·hnúť.
    'vyhní': (3, 2), 'vyhniach': (3, 5),
    # blind4000j, operator 2026-10-10: genitive plural of ob·lu·da. The rest of
    # oblúd- is o·blúdiť (oblú·dia) and stays.
    'oblúd': (2, 3),
}
_ALLBRIGHT_ENDINGS = frozenset({'', 'a'})
_ALZBETA_TAIL_LENGTHS = {
    'a': (2,),
    'e': (2,),
    'in': (3,),
    'inho': (3, 2),
    'inom': (2, 3),
    'ou': (3,),
    'u': (2,),
    'y': (2,),
}
_ALZBETINSK_ENDINGS = _DOBR_INFLECTIONS
_MACARTHUR_OVSK_ENDINGS = _DOBR_INFLECTIONS
_LOS_ANGELES_SK_ENDINGS = frozenset({
    'ká', 'ké', 'kého', 'kej', 'kému', 'kí', 'kom', 'kou', 'kú',
    'ký', 'kých', 'kým', 'kými',
})
_HALAPART_NON_SUFFIX_ENDINGS = frozenset({'ne', 'ňa', 'ňami'})
_AVANTGARDA_ENDINGS = frozenset({'a', 'e', 'ou', 'u', 'y'})
# Stems whose analysis must not depend on the inflectional ending that follows.
# The generic suffix stripper matches whole endings, so it fires on part of a
# paradigm and not on the rest: -ný is stripped off nevyhnut- and the recursion
# then cuts -nut off the root as well (ne·vyh|nut·ný), while -nosť is not
# stripped at all and the same stem comes out as ne·vy·hnut|nosť. Pinning the
# head of the stem here keeps every form of the family on one division; the
# tail is left whole so the phonotactic rules place the remaining points.
_PARADIGM_STABLE_STEMS: tuple[tuple[str, tuple[int, ...]], ...] = (
    ('mrštnos', (4,)),      # mršt·nosť, mršt·nos·ťou
    ('nazlos', (2,)),       # na·zlos·te·ná, not na·zlo·ste·ná
    ('nevyhnut', (2, 2)),    # ne·vy·hnut·ný, ne·vy·hnut·nosť
    ('pozdĺž', (3,)),        # poz·dĺž·ne (blind3000c, operator 2026-10-04)
    # potknúť sa: po- is not felt and tknúť means nothing on its own, so the
    # whole family divides after t (operator 2026-10-04, blind3000d).
    ('potk', (3,)),          # pot·knúť, pot·kne, pot·kla, pot·ký·nať
    ('nepotk', (2, 3)),      # ne·pot·kne, ne·pot·kla
    # dotknúť, vytknúť, zatknúť, pritknúť likewise divide after t (operator
    # 2026-10-04). Only -tkn-/-tkl-/-tkol forms: vytkať 'weave' stays vy·tka·ný.
    *(
        (head + 't' + tail, lengths)
        for head, lengths in (
            ('do', (3,)), ('vy', (3,)), ('za', (3,)), ('pri', (4,)),
            ('nedo', (2, 3)), ('nevy', (2, 3)), ('neza', (2, 3)), ('nepri', (2, 4)),
            ('najnedo', (3, 2, 3)),
        )
        for tail in ('kn', 'kl', 'kol')
    ),
    # blind3000c, operator accepted the AI division over earlier pins (2026-10-04).
    ('očistc', (5,)),        # očist·ca, not očis·tca
    ('zamestn', (2, 4)),     # za·mest·nan·ci, za·mest·ná·va
    ('nezamestn', (2, 2, 4)),
    ('našliap', (2,)),       # na·šliap·nuť keeps na-|šliapnuť
    ('našl', (3,)),          # naš·la, naš·li, vy·naš·la
    ('nenašl', (2, 3)),
    ('vynašl', (2, 3)),
    ('nevynašl', (2, 2, 3)),
    ('tancovačk', (3, 2, 2)),  # tan·co·va·čky
    ('zasadačk', (2, 2, 2)),   # za·sa·da·čke
    ('upratovačk', (1, 3, 2, 2)), # upra·to·va·čka
    # blind3000c retry batches, operator accepted the AI division (2026-10-04).
    ('nejd', (3,)),          # nej·de, nej·de·te, nej·dú like vyj·de (operator 2026-10-05, blind3000d)
    ('šnurovačk', (3, 2, 2)),  # šnu·ro·va·čky
    ('priestran', (5,)),     # pries·tran·ný like pries·tor
    ('nepriestran', (2, 5)),
    ('zúčast', (2, 4)),      # zú·čast·ňo·va·li, zú·čast·ním
    ('nezúčast', (2, 2, 4)),
    ('nenaklon', (2, 2)),    # ne·na·klo·ne·ný, ne·na·klo·ni·la
    ('umiestne', (6,)),      # umiest·ne·nej, umiest·ne·nie
    # blind3000d families, operator 2026-10-05.
    ('ústn', (3,)),          # úst·nu, úst·ne
    ('kostn', (4,)),         # kost·na·tý, kost·ni·ca like kost·ný
    ('hvozdn', (5,)),        # Hvozd·ni·ca
    ('pracn', (4,)),         # prac·ne
    ('drozdc', (5,)),        # drozd·ca
    ('hustn', (4,)),         # hust·nú·ca
    ('teskn', (4,)),         # tesk·no
    ('piskľ', (4,)),         # pisk·ľa·vo
    ('praskl', (5,)),        # prask·li·na like prask·la
    ('praskľ', (5,)),        # prask·ľa·vý
    ('praslič', (4,)),       # pras·lič·ka
    ('lístk', (4,)),         # líst·ko·vý like líst·ky
    ('nešťastnic', (2, 5)),  # ne·šťast·ni·ca
    ('nebonzn', (2, 4)),     # ne·bonz·ni
    ('nepočn', (2, 3)),      # ne·poč·nem like ne·zač·nú
    ('počn', (3,)),          # poč·ne
    ('začn', (3,)),          # zač·ne like ne·zač·nú
    ('vetchš', (5,)),        # vetch·ší
    ('veštb', (4,)),         # vešt·ba like očist·ca
    ('veštc', (4,)),         # vešt·ca
    ('sedadl', (2, 2)),      # se·da·dlo
    ('ponadňo', (2, 3)),     # po·nad·ňo
    ('pozaun', (2, 3)),      # po·zau·na
    ('pripozd', (3, 3)),     # pri·poz·di·lo
    ('írsk', (2,)),          # ír·sky, Ír·sko
    ('ostn', (3,)),          # ost·na·tý, ost·ne
    ('ostň', (3,)),          # ost·ňa·mi, ost·ňom
    ('bezodn', (2, 2)),      # be·zo·dný, be·zo·dnej·šie: bez + dno
    ('nezanevr', (2, 2, 3)), # ne·za·nev·ri
    ('zanevr', (2, 3)),      # za·nev·rieť, za·nev·re·li
    # blind3000e families, operator 2026-10-06.
    ('dôstoj', (3,)),        # dôs·toj·ný, dôs·toj·ník (operator chose ne·dôs·toj·nom)
    ('nedôstoj', (2, 3)),
    ('najdôstoj', (3, 3)),
    ('prenajdôstoj', (3, 3, 3)),
    ('veľadôstoj', (2, 2, 3)),
    ('obidv', (3,)),         # obi·dva
    ('obelst', (3,)),        # obe·lstiť
    ('softvér', (4,)),       # soft·vér, soft·vé·ri
    ('žriedl', (5,)),        # žried·lo like žried·la
    ('pražriedl', (3, 5)),
    ('nasladl', (2, 4)),     # na·slad·lo
    ('zvädl', (4,)),         # zväd·lo like zväd·la
    ('pištc', (4,)),         # pišt·ci
    ('listnat', (4,)),       # list·na·tý
    ('luskn', (4,)),         # lusk·núc like lusk·núť
    ('krasojazdc', (3, 2, 4)),  # kra·so·jazd·ca·mi like jazd·ca
    ('inteligentn', (2, 2, 2, 4)),  # in·te·li·gent·no
    ('nenavrstv', (2, 2, 4)),  # ne·na·vrst·vi·lo like vrst·va
    ('násťroč', (4,)),       # násť·roč·né·ho
    ('patnásťsekund', (3, 4)),  # pat·násť·se·kun·do·vej
    ('čochvíľ', (2,)),       # čo·chví·ľa
    ('znežn', (4,)),         # znež·nieť (operator 2026-10-06)
    # blind4000f families, operator 2026-10-08.
    ('privlastň', (3, 5)),   # pri·vlast·ňu·je like vlast·ný
    ('neprivlastň', (2, 3, 5)),
    ('obšťastň', (2, 5)),    # ob·šťast·ňu·je like ob·šťast·ňo·vať
    ('kormidl', (3, 3)),     # kor·mid·lo like kor·mid·lo·val
    ('napreduj', (2, 3, 2)), # na·pre·du·je like na·pre·do·vať
    ('nenapreduj', (2, 2, 3, 2)),
    ('bojazl', (2, 3)),      # naj·bo·jaz·li·vej·šie·ho
    ('nebojazl', (2, 2, 3)),
    ('najbojazl', (3, 2, 3)),
    ('prípravovn', (3, 3, 3)),  # prí·pra·vov·ni like prí·pra·vov·ňa
    ('poučn', (2, 2)),       # po·uč·nej·ší like po·uč·ný
    ('nepoučn', (2, 2, 2)),
    ('ozajstn', (4,)),       # naj·ozaj·stnej·ší like na·ozaj·stný
    ('naozajstn', (2, 4)),
    ('najozajstn', (3, 4)),
    ('zreproduk', (3, 3)),   # zre·pro·du·ko·val like re·pro·du·ko·val
    ('kaleidosk', (7,)),     # ka·lei·do·skop
    # blind4000g families, operator 2026-10-08.
    ('oslovsk', (2, 3)),     # os·lov·ské·ho from Os·lo, not o-|slov
    ('niktoš', (3,)),        # nik·to·šoch (operator 2026-10-06)
    # The operator chose upo·doz·rie·vať and the AI naj·po·doz·ri·vej·ším:
    # the whole podozr- family divides doz·r.
    ('podozr', (2, 3)),
    ('nepodozr', (2, 2, 3)),
    ('najpodozr', (3, 2, 3)),
    ('leskl', (4,)),         # lesk·lý, lesk·lá
    # Operator-approved blind2000 families (2026-10-03).
    ('hračk', (3,)),
    ('leskn', (4,)),
    ('kovadlin', (2, 2)),
    ('kovadlín', (2, 2)),
    ('vodidl', (2, 2)),
    ('predova', ()),
    ('predová', ()),
    ('predovu', ()),
    ('podlž', (2,)),
    ('priln', (3,)),
    # The whole vonkajšk- family takes the AI division von·kajš·ka (blind3000d,
    # operator 2026-10-05, replacing von·kaj·šku/von·kaj·škom of blind2000).
    ('vonkajškov', (3, 4)),  # von·kajš·ko·vo, von·kajš·ko·vosť
    ('vonkajšk', (3, 4)),    # von·kajš·ka, von·kajš·ky, von·kajš·kom
    ('úctyhodn', (4, 3)),    # úcty·hod·ný: the stem is úcta (operator 2026-10-05, blind3000d,
                             # replacing úc·ty·hod·ný of 2026-10-03)
    ('zavd', (3,)),
    ('zneutral', ()),
    # Operator-approved blind3000b families (2026-10-03): z-|ostriť and
    # z-|elektrizovať keep the root's opening vowel with the prefix consonant.
    ('zelektr', (5,)),       # zelek·tri·zo·va·ných
    ('neohne', (2, 1)),      # ne·ohne: o-|hnúť, not the oh·ni·vý of oheň
    ('zostren', (3,)),       # zos·tre·ní, not zo·stre·lil (zo-|strieľať)
    ('zostriť', (3,)),       # zos·triť, not zo·stri·hať
    ('zostril', (3,)),       # zos·tri·la
    ('zostrí', (3,)),        # zos·trí
    ('zostruj', (3,)),       # zos·tru·je
    ('skostnat', (5,)),      # skost·na·te·nej: kosť + -natý
    ('zatrpkn', (2, 4)),     # za·trpk·nu·tý: trpký + -núť
    ('zadn', (3,)),          # zad·ný: root zad-, not za- (Johanka, AI run 2026-10-01)
    ('žoldn', (4,)),         # žold·nie·rov: root žold
    ('úzkostliv', (2, 4)),   # úz·kost·li·vosť: úzkosť|-livý like sta·rost·li·vý (operator 2026-10-02, blind3000)
    ('vrchnostensk', ()),    # vrch·nos·ten·ský, vrch·nos·ten·skú
    ('vlastnost', ()),       # vlast·nos·tiach, vlast·nost·né
    # Families below were found by the same invariant, applied to the whole
    # corpus instead of one word at a time: forms sharing a stem and the two
    # letters after it must not be divided differently inside that stem. The
    # 69 families it reported were adjudicated by the operator on 2026-09-11;
    # these 28 are the ones he approved. The remaining 12 he refused, because
    # there the point the engine already has sits on a compound seam
    # (sa·mo·vrah, zo·svet·šte·nie) or inside a spelling PSP 5.4 keeps out of
    # reach (Mael·strö·me) -- so nothing is pinned for them. Longest stem
    # first, so a more specific family wins over one that is its prefix.
    # blind3000, operator accepted the AI division (2026-10-02).
    ('obšťastňo', (2, 5)),        # ob·šťast·ňo·vať, like ob·šťast·niť
    ('neviestč', (2, 5)),         # ne·viest·čia, like ne·viest·kar·ských
    ('neúprosn', (2, 1, 4)),      # ne·úpros·nosť
    ('úprosn', (1, 4)),           # úpros·nosť
    ('úskočn', (1, 4)),           # úskoč·nosť
    ('ustarost', (1, 3, 3)),      # usta·ros·te·ne, like usta·ros·te·ný
    ('podotk', (2, 3)),           # po·dot·knúť, po·dot·kla, like po·dot·kol
    ('nactiutŕh', (2, 3, 1)),     # na·cti·utŕ·hač·ský
    ('rozradostni', (3, 2, 4)),   # roz·ra·dost·nia
    ('spoluzachv', (3, 2, 2)),    # spo·lu·za·chvie·va
    ('rozmiestne', (3, 5)),       # roz·miest·ne·nie
    ('rozmiestni', (3, 5)),       # roz·miest·nia
    ('nezúčastne', (2, 2, 4)),    # ne·zú·čast·ne·ne
    ('privlastni', (3, 5)),       # pri·vlast·nia
    ('nezúčastni', (2, 2, 4)),    # ne·zú·čast·nia
    ('premiestni', (3, 5)),       # pre·miest·niť
    ('spoluposvä', (3, 2, 2)),    # spo·lu·po·svä·cu·je
    ('predpokla', (4, 2)),        # pred·po·klad
    ('obšťastne', (2, 5)),        # ob·šťast·ne·nia
    ('neviestka', (2, 5)),        # ne·viest·kar·ských
    ('nevlastni', (2, 5)),        # ne·vlast·nia
    ('obšťastni', (2, 5)),        # ob·šťast·niť
    ('novoprišl', (2, 2, 3)),     # no·vo·pri·šlá -- operator 2026-10-01,
                                  # like ne·pri·šla (r3 §3.1)
    ('svetlopla', (4, 2, 3)),     # svet·lo·pla·chá -- the compound seam the
                                  # operator kept, against both the engine's
                                  # svet·lop·la·chá and the rule's sve·tlo·
    ('polopráv', (2, 2)),         # po·lo·právd -- narrower than polo·prá,
                                  # which would shadow po·lo·prázd·na below
    ('umiestni', (6,)),           # umiest·nia
    ('zúčastne', (2, 4)),         # zú·čast·ne·ná
    ('zúčastni', (2, 4)),         # zú·čast·nia
    ('novopri', (2, 2)),          # no·vo·pri·cho·dzí
    ('vlastno', (5,)),            # vlast·no·ruč·ne
    ('vlastní', (5,)),            # vlast·ním
    ('čiastko', (5,)),            # čiast·ko·vé·ho
    ('nezobra', (2, 2)),          # ne·zo·bra·zil
    ('vlastni', (5,)),            # vlast·nia
    ('vlastne', (5,)),            # vlast·ne·nia
    ('miestn', (5,)),             # miest·ne·ho, miest·ny, miest·nos·ti --
                                  # the whole paradigm, not just the forms the
                                  # detector saw: it only reports a family whose
                                  # forms disagree with each other, and miest·ny
                                  # agreed with mies·tna by being wrong the same
                                  # way. The review had already settled 13 of
                                  # them against the engine.
    ('polozvi', (2, 2)),          # po·lo·zvi·nu·té
    ('telegra', (2, 2)),          # te·le·graph, te·le·graf
    ('nanebo', (2, 2, 2)),        # na·ne·bo·vstu·pu·jú·cich
    ('perzšt', (4,)),             # perz·šti·ne
    # The same two families once the stem palatalises. The detector cannot see
    # these: -miestň- and -miestn- are different strings, so the forms never
    # meet inside one family and nothing contradicts anything. The review had
    # settled them against the engine on 2026-09-10 all the same, and samovražda
    # is the samo|vrah seam the operator confirmed in the batch, carried onto
    # the noun. Longest stem first within the block.
    ('premiestňova', (3, 5, 2)),  # pre·miest·ňo·val
    ('rozmiestňova', (3, 5, 2)),  # roz·miest·ňo·va·ní
    ('premiestňu', (3, 5)),       # pre·miest·ňu·je
    ('rozmiestňu', (3, 5)),       # roz·miest·ňu·je
    ('umiestňova', (6, 2)),       # umiest·ňo·val
    ('samovraž', (2, 2)),         # sa·mo·vraž·da, sa·mo·vra·žed·ná
    ('samovráž', (2, 2)),         # sa·mo·vrážd
    # na- before a d-initial root, named one by one: nadr- is genuinely mixed,
    # with nad|radený and nad|riadený next to na|drobno and na|držaní, so no
    # rule over the prefix can be right for both halves.
    ('nenadre', (2, 2)),          # ne·na·drel
    ('nadranc', (2,)),            # na·dranc
    ('nadrog', (2,)),             # na·dro·go·va·ný
    ('nadrat', (2,)),             # na·dra·té·ho
    ('umiestňu', (6,)),           # umiest·ňu·je
)
_OBOJPOHLAV_ENDINGS = frozenset({'ná', 'né', 'ného', 'nej', 'nému', 'ní', 'nom', 'nou', 'nú', 'ný', 'ných', 'ným', 'nými'})
_MASTNAK_INFLECTIONS = frozenset({'', 'a', 'ami', 'e', 'mi', 'och', 'om', 'ov', 'ovi', 'u', 'y'})
_PODROBEN_ENDINGS = frozenset({
    '', 'e', 'ia', 'iam', 'iami', 'iach', 'ie', 'iu', 'í', 'ím',
    'osť', 'osti', 'ostiam', 'ostiach', 'osťami', 'osťou', 'ostí',
    'á', 'é', 'ého', 'ej', 'ému', 'om', 'ou', 'ú', 'ý', 'ých', 'ým', 'ými',
})
_ACTIVE_PARTICIPLE_INFLECTIONS = frozenset({
    '', 'a', 'e', 'eho', 'ej', 'emu', 'i', 'ich', 'im', 'imi', 'om', 'ou', 'u',
})
_PODROBI_ENDINGS = (
    frozenset({'a', 'l', 'la', 'li', 'lo', 'ť'})
    | {f'ac{ending}' for ending in _ACTIVE_PARTICIPLE_INFLECTIONS}
)
_PODROBI_LONG_ENDINGS = frozenset({'', 'm', 'me', 'te', 'š'})
_PODROBOV_ENDINGS = frozenset({
    'al', 'ala', 'ali', 'alo', 'ane', 'ať',
    'anie', 'ania', 'aniam', 'aniami', 'aniach', 'aniu', 'aní', 'aním',
    'aná', 'ané', 'aného', 'anej', 'anému', 'aní', 'anom', 'anou', 'anú',
    'aný', 'aných', 'aným', 'anými',
})
_PODROBUJ_ENDINGS = (
    frozenset({'', 'e', 'em', 'eme', 'ete', 'eš', 'me', 'te', 'ú'})
    | {f'úc{ending}' for ending in _ACTIVE_PARTICIPLE_INFLECTIONS}
)
_CASE_PRESERVING_PREFIX_FAMILIES = (
    ('nactiutŕh', 2),
    ('rozorv', 4),
    ('vyrv', 2),
    ('zavčas', 2),
)


def _parts_from_lengths(word: str, lengths: tuple[int, ...]) -> list[str]:
    parts = []
    offset = 0
    for length in lengths:
        parts.append(word[offset:offset + length])
        offset += length
    return parts


def _with_original_spelling(word: str, parts: list[str]) -> list[str]:
    return _parts_from_lengths(word, tuple(len(part) for part in parts))


def _lexical_syllables(word: str) -> list[str] | None:
    folded = word.casefold()
    if folded.startswith('sankci'):
        return [word[:4], *_syllabify_simple(word[4:])]
    if folded.startswith('allbright') and folded[9:] in _ALLBRIGHT_ENDINGS:
        return [word[:3], word[3:9], *([word[9:]] if len(word) > 9 else [])]
    if (
        folded.startswith('macarthurovsk')
        and folded[13:] in _MACARTHUR_OVSK_ENDINGS
    ):
        return [
            word[:3], word[3:5], word[5:8], word[8:11],
            *_syllabify_simple(word[11:]),
        ]
    if (
        folded.startswith('losangeles')
        and folded[10:] in _LOS_ANGELES_SK_ENDINGS
    ):
        return [
            word[:3], word[3:5], word[5:7], word[7:10],
            *_syllabify_simple(word[10:]),
        ]
    lengths = _LEXICAL_SYLLABLE_LENGTHS.get(folded)
    if lengths is None:
        return None
    return _parts_from_lengths(word, lengths)


def _alzbeta_parts(word: str) -> list[str] | None:
    folded = word.casefold()
    if not folded.startswith('alžbet'):
        return None
    if (
        folded.startswith('alžbetínsk')
        and folded[10:] in _ALZBETINSK_ENDINGS
    ):
        return [
            word[:3], word[3:5], word[5:8],
            *_syllabify_simple(word[8:]),
        ]
    tail_lengths = _ALZBETA_TAIL_LENGTHS.get(folded[6:])
    if tail_lengths is None:
        return None
    return [word[:3], word[3:5], *_parts_from_lengths(word[5:], tail_lengths)]


def _is_mastnak_form(word: str) -> bool:
    folded = word.casefold()
    return folded.startswith('mastňák') and folded[7:] in _MASTNAK_INFLECTIONS


def _split_zneucten_family(word: str) -> tuple[list[str], str] | None:
    folded = word.casefold()
    # zne·uc·ti·lo, zne·uc·te·nie: the root is uct- of úcta (operator
    # 2026-10-06, blind3000e, replacing zne·u·cte·nie).
    if folded.startswith(('nezneuct', 'nezneucť')):
        return [word[:2], word[2:5], word[5:7]], word[7:]
    if folded.startswith(('zneuct', 'zneucť')):
        return [word[:3], word[3:5]], word[5:]
    return None


def _is_podrobit_form(word: str) -> bool:
    """Distinguish pod-|robiť forms from the po-|drobný homographs."""
    folded = word.casefold()
    if not folded.startswith('podrob'):
        return False
    ending = folded[6:]
    return (
        ending in {'', 'me', 'te'}
        or (ending.startswith('en') and ending[2:] in _PODROBEN_ENDINGS)
        or (ending.startswith('i') and ending[1:] in _PODROBI_ENDINGS)
        or (ending.startswith('í') and ending[1:] in _PODROBI_LONG_ENDINGS)
        or (ending.startswith('ov') and ending[2:] in _PODROBOV_ENDINGS)
        or (ending.startswith('uj') and ending[2:] in _PODROBUJ_ENDINGS)
    )


# One root lexicon for the one-letter prefixes o- and u-. A root is a property
# of the word family, not of the prefix that happened to be reviewed first:
# o-|krad and u-|krad, o-|sved and u-|sved, o-|štv and u-|štv. Both prefixes
# read the same list wherever they stand — at the word start, after ne-/naj-,
# and inside compounds — so a newly met combination needs no extra entry.
_O_U_ROOTS = tuple(sorted({
    'berá', 'berať', 'bohat', 'byv', 'býv', 'cit', 'chor', 'die', 'dol', 'hyb', 'káz', 'myl',
    'pad', 'pak', 'patre', 'patri', 'patrí', 'patrn', 'pis', 'pät', 'sob',
    'hláv', 'hra', 'hrá', 'hroz', 'chrán', 'chráň', 'slab', 'slad', 'sláv', 'slep', 'slob', 'slov',
    'plach', 'plách', 'plak', 'plat', 'plášt', 'pleš', 'plet', 'plod', 'plot', 'pľu', 'pľú',
    'prac', 'prad', 'praď', 'pral', 'pras', 'praš', 'práš', 'prať',
    'neskor', 'pre', 'pri', 'pros', 'prot',
    'podstat', 'prav', 'práv', 'pust', 'sln', 'smel', 'spev', 'spra', 'streľ',
    'strih', 'strieľ', 'sved', 'svet', 'svie', 'svoj', 'sídl', 'tlač', 'tlak',
    'tras', 'trh', 'tráv', 'trav', 'tup', 'vplyv', 'zbroj', 'znač', 'živ',
    # o-|kraj, o-|krad, o-|kras (operator 2026-10-01): okraj, okrad·li, okráš·le·ní
    'kraj', 'krad', 'krád', 'kras', 'krás', 'krášl',
    'bud', 'cten', 'hrad', 'hrád', 'krát', 'kráť', 'kry', 'krý', 'mr', 'pokoj', 'poslúch',
    'prostred', 'rod', 'smer', 'smej', 'smia', 'smiev', 'spokoj', 'sporiad', 'spôsob',
    'staj', 'stal', 'stan', 'stat', 'stať', 'stá', 'staľ', 'stel', 'stl', 'stoj', 'stráp',
    'stráž', 'strn', 'stroj', 'stup', 'stúp', 'tiah', 'tích', 'tka', 'tká', 'tráp', 'trel',
    'tret', 'trie', 'tried', 'trus', 'trús', 'tŕh', 'tvr', 'zamk', 'zdrav', 'zna', 'zná',
    'znes', 'znie', 'šľacht', 'škrn', 'škŕň', 'štud', 'taj', 'tláč',
    # u-|smrť, u-|svedčiť, u-|štvať (operator 2026-10-01): ne·usmr·til, usved·čiť, uštva·ný
    'smr', 'štv',
    'chlad', 'chrom', 'chvej', 'hlas', 'hlás', 'hluch', 'hmat', 'hnu', 'hol', 'hryz',
    'klam', 'krídl', 'mdliev', 'slav', 'toč', 'táč', 'šklb',
    'chvát', 'drž', 'hlad', 'klad', 'mlč', 'mĺk', 'mŕtv', 'sporad', 'trp', 'tvrd', 'tŕž',
    'vrh', 'zn',
    # Human review + AI blind3331 agree (2026-10-02): obra·na, obran·ca, obrať,
    # obru·so·vať, obrú·siť, obrú·sok, otre·pa·ný, otria·sať, otrú, uprú,
    # upra·tať, upra·žiť, ne·ušted·ri·li. obrat/obratný (ob·rat) and the
    # reins opraty stay outside, so only the closed brať/upratať stems are listed.
    # obra·tý (operator 2026-10-02): the long-vowel participle endings keep
    # o-|brať apart from the noun ob·rat (ob·ra·ty, ob·ra·tu, ob·ra·tom).
    'bral', 'bran', 'braň', 'brán', 'bráň', 'brať', 'braté', 'bratí', 'bratia', 'bratie',
    'bratý', 'bratá', 'bratú', 'bratej',
    'brus', 'brús', 'trep', 'trias', 'trú', 'prú', 'praž',
    'pratal', 'pratan', 'pratať', 'prato', 'pratu', 'štedr',
    'trat',  # u-|tratiť (human + AI 2026-10-02): utra·til, utra·tí
    # blind3000, operator accepted the AI division (2026-10-02): ohrom·ne,
    # ohlo·da·ná, ohrie·vač, oklieš·ťo·va·nie, oplý·vať, ospa·lý, ozdo·be,
    # ozrej·mi·lo, ošmek·li, ožra·tý, obla·že·né·ho, oblú·dia, obu·la,
    # ne·ohý·bal, ne·opan·ta·la, ukrut·ný, ne·ublíž, ne·uctie·val, usku·toč·ní,
    # uspe·jem, usta·ros·te·ní, ustra·še·ný, ukri·žo·va·ním.
    'hrom', 'hlod', 'hluš', 'hlúp', 'hriev', 'hrej', 'klieš', 'plýv', 'plyv',
    'spal', 'zdob', 'zrejm', 'šmek', 'žra', 'blaž', 'blúd', 'bul', 'buť',
    'hýb', 'pant', 'krut', 'blíž', 'bliž', 'ctiev', 'ctil', 'ctiť', 'ctí',
    'skutoč', 'spej', 'spel', 'spie', 'staros', 'straš', 'križ',
    'beral', 'beran', 'samostat',  # za·obe·ra·la, osa·mo·stat·ne·nie
    'púšť', 'beraj', 'klies', 'plác', 'vrešť',
    # blind3000b, operator accepted the AI division (2026-10-03): obu·jú,
    # ne·ohá·ňa·jú, ne·ohne, ne·opý·tam, ne·opie·raj, za·ode·lo, osme·ľu·jem,
    # ušti·pač·né, upcha·tá, omla·dzu·jú·cim, uspí, okruž·ných, okrúh·li·ca,
    # uschop·ňo·va·ní, ohlu·po·va·li.
    'buj', 'háň', 'pýt', 'pier', 'deli', 'delo', 'dela', 'smeľ', 'štip',
    'pch', 'mladz', 'spí', 'kruž', 'krúh', 'schop', 'hlup',
    'búv', 'mlad', 'spať', 'spáv', 'span', 'kruh',
    # blind3000c, operator accepted the AI division (2026-10-04): za·odiať,
    # ne·obe·to·va·li, ne·ovo·nia·va·te, ne·ozý·va, ozveš, ne·udrú, ne·uhla,
    # ohľa·de, po·obe·do·val, usta·vič·ný, ustrá·cha·ná, uzmie·ri·li,
    # uzre·té·ho, oba·li·li, za·opat·ru·je, pre·osie·vať.
    'dia', 'bet', 'von', 'voň', 'zýv', 'zv', 'drú', 'hla', 'hľad', 'bed',
    'stav', 'strach', 'strách', 'zmier', 'zre', 'zrie', 'bal', 'patro', 'patru', 'siev',
    # blind3000d, operator accepted the AI division (2026-10-05): ne·opil,
    # za·ode·té, ne·oho·vá·ra·li, ne·oží·va, za·orá·vať, pre·osiať, ovlá·da·cia,
    # ovzdu·šie, ošľa·ha·nej, oba·re·ných, obu·tý, omdlieť, oschol, uhnať,
    # upnúť, usko·čí, ukriv·di·li, uskrom·ňo·vať, usta·ra·ne, utkve·lá,
    # ne·ofran·ko·va·ný, ne·okrô·cha·né, po·okria·li, oprs·ká, ne·obl·buj.
    'pi', 'pí', 'det', 'dej', 'hovár', 'hovor', 'húr', 'kúp', 'kup', 'povrh', 'pozer',
    'pusť', 'rie', 'ráv', 'sej', 'sia', 'slň', 'tehot', 'tĺk', 'tlk', 'vin', 'šív',
    'ťaž', 'žen', 'žij', 'žil', 'žív', 'baľ', 'mdl', 'sch', 'zdôb', 'hna', 'pn',
    'vlád', 'vrac', 'vzduš', 'chlast', 'chvál', 'hliad', 'kvet', 'kľuk', 'sval',
    'sťaž', 'sprost', 'škrel', 'šľah', 'baren', 'but', 'buv', 'krivd', 'kroj',
    'kleb', 'hniet', 'hniezd', 'chlách', 'sklad', 'skoč', 'skrom', 'slint', 'snu',
    'spat', 'staran', 'tkve', 'škriek', 'škrt', 'špin', 'frank', 'krôch', 'krial',
    'kriať', 'prsk', 'blb',
    # blind3000e, operator accepted the AI division (2026-10-06): ne·oso·žia,
    # ne·obeh·la, ne·olú·pil, ne·opo·meň, ne·otá·ľaj·te, ne·ove·re·ných,
    # pre·ohav·né·ho, ovla·žiť, upliesť, ohrý·zať, ospr·cho·vať, ovdo·ve·la,
    # oškra·bo·vať, uhlá·dza·né, uhniesť, uhre·šiť, uska·ko·vať, utkvie,
    # uvra·ve·né, uzro·zu·me·ný, uzri·te, uškľa·bil, okľúk, omno·ho.
    'sož', 'beh', 'bes', 'lúp', 'pomeň', 'pomen', 'pomín', 'táľ', 'koren', 'kúň',
    'mám', 'nemel', 'nemie', 'rez', 'ver', 'čist', 'čisť', 'ľut', 'šid', 'žar',
    'báv', 'hav', 'den', 'ral',
    'vlaž', 'plies', 'pliet', 'hrýz', 'sprch', 'vdov', 'škrab', 'škre', 'špliech',
    'chmat', 'chvac', 'hlád', 'hnies', 'hniez', 'hreš', 'krac', 'krič', 'kľud',
    'smaž', 'snies', 'skak', 'tkvie', 'vrav', 'zrozum', 'zri', 'škľab', 'kľúk',
    'mnoh', 'hnú', 'priad',
    # blind4000f, operator accepted the AI division (2026-10-08): ne·okú·ša,
    # ne·obie·ha, ne·opo·va·žu·je, ne·opá·li, ne·otl·čie, za·odel, omlá·te·ný,
    # ostaň, uklo·nil, uklá·ňa, uchva·ti·teľ, ušlia·pa·li.
    'kús', 'kúš', 'bieh', 'považ', 'pováž', 'pál', 'tlč', 'del', 'mlát',
    'staň', 'klon', 'kláň', 'chvat', 'šliap',
    'šľap',  # ušľa·pa·ný like ušlia·pa·li (blind4000h, operator 2026-10-09)
}))
# u-|tvoriť keeps its root whole (utvo·riť), but o-|tvoriť divides inside the
# t+v group: ot·vo·rí, ot·vá·rať (blind3000c, operator 2026-10-04, replacing
# the otvo·rí·me decision of 2026-10-01).
_U_ROOTS = (*_O_U_ROOTS, 'tvor', 'tvár')

_LEXICAL_PREFIX_ROOTS = (
    ('bezo', ('zvyšk',)),
    ('bohvie', ('ak',)),
    ('kveto', ('slav',)),
    ('hviezdo', ('slav',)),  # Hviez·do·sla·vov  # blind3000e, operator 2026-10-06
    ('milo', ('slav',)),  # Mi·lo·sla·vov
    ('de', ('flog', 'flor', 'grad')),
    # blind2000: di·ak·ri·ti·ka, not a dia-|krit- seam.
    ('di', ('akrit',)),
    ('homeo', ('pat', 'pát')),
    ('speleo', ('log', 'lóg')),
    ('stereo', ('typ', 'skop', 'metr')),  # ste·reo·met·ria (blind4000g)
    ('daktylo', ('skop',)),  # dak·ty·lo·sko·pie  # blind3000e, operator 2026-10-06
    ('nano', ('sklad',)),  # na·no·skla·da·ča
    ('infra', ('štruk',)),  # in·fra·štruk·tú·ra
    ('psycho', ('anal',)),  # psy·cho·ana·lý·za
    # blind3000d, operator accepted the AI division (2026-10-05).
    ('zá', ('rieč',)),             # Zá·rie·čie
    ('rasti', ('slav',)),          # Ras·ti·sla·vi·ce
    ('arci', ('zl',)),             # pra·ar·ci·zlých
    ('predivu', ('krás',)),        # pre·di·vu·krás·nej
    ('päťnásť', ('sekund',)),      # päť·násť·se·kun·do·vý
    ('sebe', ('stač',)),           # se·be·stač·ný
    ('sieťo', ('tlač',)),          # sie·ťo·tla·čiar
    ('taxi', ('služ',)),           # ta·xi·služ·ba
    ('z', ('degrad',)),            # zde·gra·do·vať
    ('ze', ('tlie', 'tlel')),      # ze·tlieť
    ('zjedno', ('tvár',)),         # zjed·no·tvár·ne·nie
    ('vidlo', ('chvost',)),        # vid·lo·chvost
    ('všeho', ('všud',)),          # vše·ho·všu·dy
    ('štyri', ('zastáv',)),        # šty·ri·za·stáv·ko·vý
    ('ekto', ('plazm',)),          # ek·to·plaz·ma
    ('ex', ('trakt',)),            # ex·trak·tov
    ('kontra', ('produkt',)),      # kon·tra·pro·duk·tív·ne
    ('dez', ('infek', 'integr', 'organ', 'orient')),  # dez·or·ga·ni·zá·cia  # blind3000e, operator 2026-10-06  # dez·in·fek·cia
    ('milost', ('pán',)),          # mi·lost·pán
    ('milosť', ('pan', 'pa')),     # mi·losť·pa·ňou
    ('nervy', ('drás',)),          # ner·vy·drá·sa·jú·ci
    ('roz', ('rdv',)),             # roz·rd·vil
    ('niekoľko', ('poschod',)),  # nie·koľ·ko·po·scho·do·vý (blind3000d)
    ('neuro', ('endokrin', 'fyz')),  # neu·ro·fy·zi·o·ló·gia (blind4000f)
    # blind4000f, operator accepted the AI division (2026-10-08).
    ('severo', ('amer',)),         # Se·ve·ro·ame·ri·čan like sta·ro·ame·ric·ký
    ('kryštalo', ('graf',)),       # kryš·ta·lo·gra·fi
    ('endo', ('krin',)),  # en·do·krin·ný (blind3000d)
    ('osteo', ('lóg', 'log', 'pat')),  # os·teo·lóg (blind3000d)
    ('neo', ('lit', 'nacis', 'kortex', 'katol')),  # neo·ka·to·lík  # blind3000e, operator 2026-10-06  # neo·lit (blind3000d)
    ('tmavo', ('ok', 'oranž')),  # tma·vo·oké·ho (blind3000d)
    ('šikmo', ('ok',)),
    ('široko', ('uhl',)),  # ši·ro·ko·uh·lý (blind3000d)
    ('hoci', ('ktor',)),
    ('hvezdo', ('prav',)),
    ('hrozo', ('straš',)),
    ('miesto', ('kráľ',)),
    ('mimo', ('priestor',)),
    ('domo', ('bran',)),
    ('vino', ('bran',)),
    ('zhrubo', ('hmot',)),
    ('zimo', ('mrav',)),
    ('žiaru', ('vzdor',)),
    ('zvero', ('kruh',)),
    ('kde', ('ktor',)),
    ('ni', ('kde', 'kto')),
    ('nie', ('kde', 'kto', 'ktor')),
    ('non', ('plusultra',)),
    # pažravý: pa- + žrať, operator 2026-10-01, pa·žrav·ca.
    ('pa', ('žr',)),
    # po-|účať: operator + AI 2026-10-02, ne·po·úča (like ne·od·išiel).
    ('po', ('úč',)),
    ('north', ('rup',)),
    ('plus', ('ultra',)),
    ('post', ('gradu',)),
    ('proti', ('alkohol', 'argument', 'oheň', 'otáz')),  # pro·ti·otáz·ke  # blind3000e, operator 2026-10-06
    ('kladko', ('stroj',)),
    ('nanebo', ('vstúp',)),
    ('naozaj', ('stn',)),
    ('ozaj', ('stn',)),

    # obo|známiť, not ob|oznámiť (operator + AI, blind3000 2026-10-02:
    # obo·zna·mu·je), so the whole family reads the vocalized prefix.
    ('obo', ('hn', 'zn', 'hr', 'str')),  # obo·hra·tá  # blind3000e, operator 2026-10-06; obo·stre·té (blind4000f)
    ('od', ('etym', 'íd', 'íď', 'tn', 'umier')),  # od·ety·mo·lo·gi·zo·vať, not o-|det  # od·íď (blind3000c)
    ('odo', ('hráv', 'pier')),  # odo·pie·ra·jú (operator 2026-10-04, blind3000c)
    ('ohňo', ('stroj', 'vzdor', 'žrút')),
    ('okolo', ('stoj', 'id')),  # oko·lo·idú·ci (blind3000d)
    ('oro', ('graf',)),
    ('steno', ('graf',)),
    ('teplo', ('vzduš',)),
    ('sto', ('stop',)),
    ('tele', ('graf', 'gram', 'skop')),
    ('telo', ('cvič', 'cvik')),
    ('traso', ('chvost',)),
    ('treti', ('dň',)),
    ('tri', ('štvrt',)),
    ('topo', ('graf',)),
    ('lito', ('graf',)),
    ('embryo', ('lóg', 'log')),  # em·bryo·lóg, but em·bry·o·nál·ny
    ('ideo', ('lóg', 'log')),    # ideo·ló·gi·ou (blind3000c, operator 2026-10-04)
    ('muzeo', ('lóg', 'log')),   # mu·zeo·lóg (blind3000c, operator 2026-10-04)
    ('typo', ('graf',)),
    ('práce', ('schop',)),
    ('sväto', ('pravdiv',)),
    ('vydaja', ('schop',)),
    ('vajco', ('hlav',)),
    ('vďaky', ('vzdan', 'vzdáv')),
    ('života', ('schop',)),
    ('životo', ('správ',)),
    ('časo', ('priestor',)),
    ('činu', ('schop',)),
    ('človeko', ('zviera',)),
    ('dva', ('uhol',)),
    ('dvoj', ('izb', 'okamih', 'uch')),
    ('päť', ('uhol',)),
    ('sedem', ('miest', 'uhol')),
    ('sext', ('akord',)),
    ('štvor', ('uhol', 'uhl')),
    ('porno', ('graf',)),
    ('pso', ('hlav',)),
    ('prvo', ('stvor', 'tlač', 'tried')),
    ('rozo', ('br', 'ber', 'chv', 'dn', 'dr', 'hna', 'hr', 'kl', 'mel', 'mieľ', 'mlet', 'pín', 'pl', 'pn', 'pol', 'pre', 'pri', 'rv', 'sad', 'sáp', 'sej', 'sia', 'sie', 'sl', 'smej', 'smia', 'smie', 'smut', 'spa', 'spie', 'sta', 'stl', 'strel', 'stret', 'strú', 'stup', 'stúp', 'tn', 'tret', 'trie', 'trú', 'vr', 'zvo', 'zvu', 'zna', 'zná', 'štv', 'šl', 'žen', 'žer', 'žier', 'žl', 'žr')),  # rozo·staviť, rozo·znať — not roz·os-
    ('zo', ('hl', 'hľad', 'tn', 'vš', 'žn')),  # zo·hla, zo·hľad·ním (blind3000)
    ('samo', ('stat', 'chvál', 'hlás', 'mluv', 'spravod', 'stvoriteľ', 'svet', 'sviet', 'vlád', 'vrav', 'vzdel', 'vznie', 'vytvor', 'zrej')),
    ('sedmo', ('spáč',)),
    ('slovo', ('sled',)),
    ('polo', (
        'bláz', 'brat', 'človek', 'francúz', 'hlas', 'hmot', 'plášť', 'pleš',
        'pravdiv', 'prázd', 'prizn', 'prorok', 'slep', 'slov', 'smr', 'spán',
        'spoloč', 'svet', 'tm', 'zdivoč', 'zhnit', 'zrel', 'zren', 'zviera', 'štrbin',
    )),
    ('pohano', ('kresťan',)),
    ('pomsty', ('chtiv',)),
    ('pro', ('stred', 'zret', 'strieť', 'striet', 'stret', 'stren', 'stier')),  # pro·zre·teľ·nosť (Johanka, AI run 2026-10-01); roz·pro·stre·nia (blind4000f)
    ('re', ('produ', 'prezent', 'štart', 'štruk')),  # re·štruk·tu·ra·li·zá·cia  # blind3000e, operator 2026-10-06  # re·pre·zen·tant, re·štar·to·val (blind3000d)
    ('zraku', ('chtiv',)),
    ('písmeno', ('žrút',)),
    ('pre', ('diabol', 'dier', 'dik', 'disk', 'dispoz', 'div', 'dra', 'driek', 'duchov', 'dup', 'glej', 'lst', 'sťah', 'tn', 'žhav', 'ľst')),
    ('pred', ('včer',)),
    ('pol', ('libr', 'liter', 'litr', 'ostrov', 'roč', 'rok', 'rúr')),
    ('plno', ('zvuč',)),
    ('rovno', ('zvuč',)),
    ('spolu', ('vysl', 'uteč', 'uč', 'násled', 'apoštol', 'obet', 'otáč', 'usp', 'uží', 'blaž', 'blíž', 'brat', 'chven', 'človek', 'hlás', 'hráč', 'kmit', 'kráľ', 'kresťan', 'krúž', 'kňaz', 'oživ', 'plod', 'posvät', 'prác', 'prac', 'prečist', 'precít', 'preciť', 'prež', 'príčin', 'sláv', 'sluh', 'služob', 'slúž', 'smrť', 'sprav', 'sprisah', 'správ', 'stolov', 'stvor', 'tvor', 'vlast', 'vlád', 'všemoh', 'úrad', 'vzbud', 'vzruš', 'zachrán', 'zachvát', 'zľutov', 'znič', 'zvuč')),
    ('staro', ('amer', 'arab', 'aristo', 'egypt', 'gréč', 'sláv', 'svet', 'zná')),
    ('sveta', ('skúsen',)),
    ('svetlo', ('prázd',)),
    ('sveto', ('človek', 'slep', 'slied', 'vlád', 'zná')),
    ('sväto', ('svät',)),
    ('tisíc', ('hlas', 'hlav')),
    ('tisíco', ('hlas',)),
    ('veľko', ('kráľ',)),
    ('vice', ('kráľ', 'prezid')),  # vi·ce·pre·zi·den·tom (blind3000c)
    ('srdce', ('rv',)),  # srd·ce·rvú·ci (operator 2026-10-04, blind3000c)
    ('predsa', ('vza', 'vzi', 'vzá', 'vzí', 'vzm')),  # pred·sa·vza·tie (blind3000c)
    ('uza', ('tvár', 'tvor', 'vre', 'vri', 'vrie', 'vrú')),  # uza·vri·te  # blind3000e, operator 2026-10-06; uza·vrú blind4000i
    ('zu', ('šľach',)),
    ('vele', ('cten', 'zrad')),
    ('víťazo', ('sláv',)),
    ('vlaso', ('štiep',)),
    ('vlasti', ('zrad',)),
    ('viero', ('vyzn',)),  # vie·ro·vy·zna·nie like vy·zna·nie (blind4000j)
    ('zadosť', ('učin',)),  # za·dosť·uči·ne·nia (blind3000)
    ('vše', ('strav', 'spravod', 'svet', 'svät', 'vlád', 'zľutov', 'žrút')),
    ('znovu', ('upad', 'nastol', 'oživ', 'navrát', 'otvor', 'smr', 'stret', 'zjednot', 'zre', 'zrod', 'zroď', 'zvol')),
    ('žalo', ('spev',)),
    ('žido', ('kresťan', 'grék', 'gréc')),
    ('o', _O_U_ROOTS),
    # i-|hrať (operator 2026-10-01: ihrá is undivided). Only the hra-/hrá-/hris-
    # stems, so German Ihrer keeps its own reading.
    # i-|hneď likewise (human + AI 2026-10-02): ihneď is undivided.
    ('i', ('hra', 'hrá', 'hris', 'hneď')),
    # bez- vocalized before the vowelless roots of česť and lesť (human + AI
    # 2026-10-02): be·ze·ctný, be·ze·lstný, not bez·ect·ný.
    ('beze', ('ctn', 'lstn')),
    # bejz|bal like volej|bal (human + AI 2026-10-02): bejz·ba·lo·vý.
    ('bejz', ('bal',)),
    # Jack|son keeps the name it is built from (human + AI 2026-10-02): Jack·so·na.
    ('jack', ('son',)),
    ('in', ('štruk',)),
    ('šéf', ('lekár',)),
    ('pa', ('kľúč', 'svetl', 'zvuk')),  # pa·zvu·ky (blind3000d)
    ('para', ('fráz', 'graf')),
    ('pra', ('arch', 'skutoč', 'ide', 'opor', 'iskr', 'otec', 'otc')),  # pra·otec  # blind3000e, operator 2026-10-06  # pra·ide·a·mi, pra·opor·ný (blind3000d)
    ('pri', ('sťah', 'ľn')),
    ('prie', ('plav', 'vlak', 'hlav', 'hľad', 'hrad', 'klep', 'skum', 'stran', 'strel', 'stup', 'svit', 'zrač')),
    ('prí', ('kras', 'svit', 'tma', 'tmi', 'tmí', 'zvuč', 'štip', 'klad', 'krat', 'krov', 'plat', 'prav', 'slov', 'sluš', 'sľub', 'spev', 'stav', 'streš', 'stroj', 'stup', 'tlač', 'tvrd', 'vlast', 'znak', 'zrak', 'zrač', 'zvuk')),
    ('naj', ('všestran',)),
    ('ne', ('analyz', 'etic', 'etick', 'exim', 'efekt', 'oceň', 'úder', 'útul', 'ctn',
            'cti', 'ctí',  # ne·ctia, ne·ctil like ne·ctnos·tí (blind4000h)
            'vcít', 'vciť', 'vdel', 'vmest', 'exist', 'identif', 'mst', 'obyčaj', 'ocen', 'ochot', 'oficiál', 'opís', 'otes', 'očak', 'scudzolož', 'sčet', 'sčerv', 'sčísel', 'sťah', 'sťaž', 'včas', 'vchádz', 'včlen', 'včleň', 'vdých', 'vdych', 'vhod', 'vklad', 'vkrad', 'vkrád', 'vkroč', 'vkus', 'vľúd', 'vmieš', 'vpad', 'vpál', 'vpi', 'vpláv', 'vplýv', 'vpust', 'vpúšť', 'vsad', 'vsádz', 'všed', 'všim', 'vším', 'vštep', 'vťah', 'vďač', 'vďak', 'zhas', 'zhod',
            'zhyp')),  # ne·zhyp·no·ti·zo·val like zhyp·no·ti·zo·val (blind4000j)
    ('novo', ('povst', 'prij', 'stan', 'stvor', 'vzbud', 'vznik', 'vysvät', 'zdol', 'zhotov', 'zjav', 'zrod', 'zvol')),
    ('ono', ('svet', 'stran')),  # ono·stran·stve  # blind3000e, operator 2026-10-06
    ('na', (
        'daj', 'dal', 'dan', 'darm', 'dať', 'dáv', 'del', 'deľ', 'dikt', 'div', 'dív', 'dobr', 'drie',
        'dobud', 'dobúd', 'doďak', 'doj', 'dopov', 'doraz', 'dostač',
        'cp', 'ctiutŕh', 'dvih', 'drob', 'duj', 'dul', 'dur', 'dut', 'dúv', 'jal', 'jat', 'jav', 'jazd',
        'jedia', 'jedl', 'jedo', 'jedz', 'jeme', 'jemn', 'jesť', 'jež', 'jím', 'obed', 'ozaj', 'stup', 'sťah',
        'zhromažd', 'žgrl',
        'okol', 'olej', 'deš', 'dizajn',  # na·oko·lo, na·ole·jo·val, na·de·šiel (blind3000d)
        'aranž', 'džez',  # na·aran·žo·va·la, na·dže·zo·va·ní (blind3000e)
    )),
    ('nade', ('všet',)),
    ('ná', ('strč', 'prah', 'stoj', 'šľap', 'brež', 'cvik', 'dvor', 'hľad', 'hrad', 'hrob', 'klad', 'klaď', 'klon', 'kres', 'prav', 'protiv', 'skok', 'sled', 'sten', 'strah', 'stroj', 'stup', 'tlak', 'vnad', 'vrat', 'znak')),
    ('sprí', ('stup',)),
    ('spo', ('plat', 'zna', 'zná')),
    ('s', ('prostred',)),
    # po·drobiť (rozdrobiť) against pod·robiť (podmaniť) — the two are spelled
    # alike and only the sense tells them apart. PSP prints po-drobný, and the
    # adjective and its adverbs are the frequent reading of the string.
    ('pod', ('oblas',)),
    # čakať has the prefixed allomorph -čkať (do·čkať, po·čkať, pre·čkať, vy·čkať).
    ('do', ('opek', 'čk', 'okol', 'hňup')),  # do·oko·la, do·hňu·pe·ná (blind3000d)
    ('po', ('sluh', 'dusi', 'dusí', 'dusen', 'dolie', 'duj', 'duš', 'dvoj', 'sluch', 'schod', 'plach', 'dopr', 'dopier', 'cten', 'ctiev', 'čk', 'daj', 'dal', 'dan', 'dateľ', 'dať', 'dá', 'dar', 'dej', 'del', 'delen', 'deli', 'delí', 'deľ', 'die', 'diel', 'dier', 'diev', 'dieľ', 'dív', 'div', 'dob', 'doj', 'dom', 'dotk', 'dotý', 'dozr', 'drážd', 'drep', 'driemk', 'drob', 'druh', 'klad', 'sled', 'slint', 'slúch', 'slúž', 'sluš', 'spas', 'mst', 'sťaž', 'vďač', 'vďak', 'vklad', 'všim', 'zdrav', 'zhas', 'zháň', 'zhovár', 'zhŕň', 'šl')),
    ('pre', ('čk', 'daj', 'dal', 'dan', 'dať', 'dav', 'dáv', 'del', 'der', 'orient', 'vďač', 'exist', 'drážd')),  # pre·exis·ten·cia (blind4000f); pre·dráž·de·ný (blind4000j)
    ('u', _U_ROOTS),
    ('vy', ('čk', 'chlad', 'cp', 'lh', 'pn', 'rv', 'sťah', 'tn')),
    ('za', ('ksicht', 'iskr', 'olej', 'oceán', 'obíd', 'obiš', *_NONSYLLABIC_INITIAL_R_ROOTS, 'mdl', 'tn', 'účink', 'včas', 'vda', 'vdá', 'vďač', 'vďak')),
    ('zá', ('sten', 'štit', 'snub', 'krok', 'pch', 'plav', 'sluh', 'strč', 'vrat', 'znam', 'blesk', 'brad', 'bran', 'chvat', 'chvev', 'clon', 'hlav', 'hrad', 'hrob', 'klad', 'krut', 'kryt', 'plat', 'prah', 'skok', 'stav', 'stup', 'svet', 'šklb')),
    ('ú', ('žľab', 'mer', 'mysel', 'mysl', 'čel', 'hľad', 'čin', 'rek', 'žer', 'teš', 'spech', 'speš', 'striž', 'chvat', 'klad', 'schov', 'skal', 'slov', 'sluh', 'svit', 'ct', 'hrad', 'kryt', 'nav', 'nos', 'plat', 'prav', 'pros', 'rad', 'rod', 'skoč', 'skok', 'služ', 'smev', 'spor', 'stav', 'stran', 'stred', 'stret', 'stroj', 'stup', 'škľab', 'škrn', 'tlak', 'toč', 'trat', 'tvar')),
)

_NEGATED_NONSYLLABIC_PREFIX_ROOTS = (
    ('z', ('hadz', 'hlt', 'hrab', 'hrdz', 'hreš', 'hrn', 'hromaž', 'hroz', 'hust', 'hyn')),
)

_NESTED_PREFIX_ROOTS = (
    ('do', ('tkn',)),
    ('o', _O_U_ROOTS),
    ('ob', ('íd', 'išiel', 'išl', 'ísť')),
    # obo|mknúť like odo|mknúť: ne·obo·mkne (blind3000e, operator 2026-10-06).
    ('obo', ('p', 'zret', 'hr', 'mkn')),
    ('od', ('íd', 'išiel', 'išl', 'ísť', 'tiah', 'umier', 'umr', 'vih', 'zrkadľ', 'ži')),
    ('odo', ('ber', 'bral', 'hnal', 'hrá', 'hral', 'hráv', 'mkn', 'pier', 'prel', 'pri', 'vzd', 'žen')),
    ('po', ('hl', 'hn', 'klon')),
    ('pri', ('klon', 'sn')),
    # Only the oheň root, not every roz+oh- string: rozo|hriať and rozo|hrať
    # have the vocalized prefix in front of hr-, the way PSP prints odo-brať
    # and predo-strieť, while roz|ohniť is roz- in front of the vowel-initial
    # ohn- of oheň (PSP roz-ísť sa).
    ('roz', ('ohne', 'ohni', 'ohní', 'ohňo', 'ohňu')),
    ('u', _U_ROOTS),
    ('za', ('obíd', 'obiš', 'tkn', 'hl', 'hn', 'mk', 'žn')),
    ('vy', ('hne', 'kla', 'pn', 'sch', 'zne')),
    ('zo', ('stáv', 'tn', 'žn')),
)

# Vocalized prefix variants (bezo-, nado-, obo-, podo-, predo-) exist only in
# licensed environments: obo- before the p-roots below and in obo|zretný,
# otherwise mainly the pronoun stems mn- and vš-: bezo mňa, podo
# mnou, nadovšetko, predovšetkým. Everywhere else the -o- belongs to the root,
# and the consonant-final base prefix is the correct analysis: bez·ohľadný,
# pod·oblasť, nad·oblačný, pred·obraz. Without this restriction the longer
# variant matches first and swallows the root's initial vowel.
_VOCALIZED_ONLY_BEFORE = {
    'bezo': ('mn',),
    'nado': ('vš', 'mn'),
    'obo': ('p', 'zret', 'zn'),
    'podo': ('mn',),
    'predo': ('vš', 'mn', 'hr', 'sl', 'sti', 'str', 'šl', 'zad'),
}

# Derivational suffixes that start with a consonant — these form a morpheme boundary.
# Only include those that cause mis-syllabification without the boundary.
# Format: suffix string (no dash), longest first.
#
# A vowel-initial suffix (-ota, -oba, -ový, -atý) must never appear here: it
# contributes no consonant to redistribute, so the phonotactic fallback already
# places the stem-final consonant in its onset (dob·ro·ta). Listing
# one only strands the stem's final cluster (dob·r·o·ta).
_SK_SUFFIXES_CONS = [
    # 4+ chars (longest first)
    'stiev',  # spoločen·stiev — the genitive plural of ·stvo
    'ština',  # francúz·ština
    'tina',   # kazaš·tina in language names; miliard·tina as a numeral fraction
    'ných', 'ného', 'nému',
    # 3 chars
    'stv',    # priateľ·stvo, kráľov·stvá
    'ctv',    # baní·ctvo, zdravotní·ctvo
    # The borrowed -tio suffix, across its whole paradigm: without the oblique
    # forms funk·cia keeps its seam but funk·cie loses it (fun·kcie).
    'cia', 'cie', 'cii', 'ciu', 'cio',
    'ník', 'níc', 'nik', 'nic', 'nil', 'kár',  # dl·žník, dážd·nik, účast·nil
    'ným', 'nej', 'nou', 'nom',   # ohrad·ným — the rest of the ·ný paradigm
    'dlo',    # mera·dlo
    'liv',    # hanb·livý, kost·livec
    'núť', 'nuť', 'nut',  # dotk·núť, písk·nuť; mľask·nutie
    # No 'tva'. It is not a suffix — pas·tva is section 4.3 doing its job,
    # because tv- opens tvoj and the point never has to move. Listed here it
    # outranked the real suffix in ·stva (mužs|tva for muž|stva) and overrode
    # 4.2 in words where tv is the whole cluster (bri|tva for brit|va).
    # 2 chars
    'sk',     # slo·ven·ský, Benát·ska, Holand·sko
    'ný', 'ná', 'né', 'nú', 'ní',   # ze·me·pis·ný, pís·om·ný, mast·nú, počest·ní
    'ňa',
]

_SUFFIXES_BY_LEN = _by_length(_SK_SUFFIXES_CONS)
_CINA_LANGUAGE_STEMS = frozenset({
    'barm', 'egypt', 'hind', 'hmong', 'holand', 'island', 'kurd', 'malt', 'maráth',
    'pašt', 'sesoth', 'sindh', 'sund', 'urd',
})
_CINA_INFLECTIONS = ('činami', 'činách', 'činou', 'čina', 'čine', 'činu', 'činy', 'čin')
_RHYTHMIC_SHORT_NIK = frozenset({'nik', 'nic'})
_RHYTHMIC_SHORT_NY_SUFFIXES = (
    'neho', 'nemu', 'nych', 'nymi', 'nym', 'ny', 'na', 'ne', 'no', 'nu', 'ni',
)
_RHYTHMIC_SHORT_NY_STEMS = frozenset({'hviezd', 'pôst', 'prázd', 'púšt', 'zvlášt'})
_RHYTHMIC_LONG_NUCLEI = LONG_VOWELS | DIPHTHONGS | {'ŕ', 'ĺ'}

_DLO_INFLECTIONS = ('dlami', 'dlách', 'dlom', 'dlám', 'diel', 'dla', 'dle', 'dlu', 'dlá')
_DLO_PARADIGM_STEMS = frozenset({
    'páči', 'napája', 'pája', 'stúpa',
    'diva', 'kadi', 'prá',  # di·va·dla·mi, ka·di·dlu, prá·dlu (blind3000c, operator 2026-10-04)
    'tlači', 'dúcha',  # tla·či·dla (Human corrections), dú·cha·dlo (Human)
    'leža',  # le·ža·dla like le·ža·dlo (operator 2026-10-08)
})
# -dlo nouns prefer the syllabic d·l in the whole paradigm (lie·tad·lo,
# zr·kad·lo like zr·kad·la; operator 2026-10-08) except these families, which
# the operator or Human review divided ·dl.
_MORPHEMIC_DLO_STEMS = (_DLO_PARADIGM_STEMS - {'páči'}) | {'seda', 'vodi'}
_DLO_PAST_PREFIXES = frozenset({'', 'do', 'na', 'nado', 'od', 'o', 'po', 'pre', 'pri', 'roz', 's', 'u', 'v', 'vy', 'vz', 'z', 'za'})
_D_FINAL_PAST_ROOTS = ('bud', 'hlad', 'hliad', 'hod', 'krad', 'klád', 'pad', 'priad', 'tvrd', 'vlád')  # opriad·lo (blind3000e), na·klád·lo (blind4000f), ne·roz·hod·lo (operator 2026-10-08)
_D_FINAL_PAST_STEMS = frozenset({'zjed'})
_LEXICAL_PAST_STEMS = frozenset({'žmurk', 'bled', 'cink', 'zhod', 'zhork'})  # bled·lo, zhork·la (blind3000d)
_TINA_INFLECTIONS = ('tinami', 'tinách', 'tinám', 'tinou', 'tine', 'tinu', 'tiny')
_TINA_NUMERAL_STEMS = frozenset({'biliard', 'miliard'})
_SKNUT_FINITE_SUFFIXES = ('neme', 'nete', 'nem', 'neš', 'ni')

# Short grammatical suffixes are boundaries only after consonant-final stems.
# Keep these separate from derivational suffixes to avoid treating every final
# -mi, -me, or -te sequence as morphology.
_SK_GRAMMATICAL_SUFFIXES_CONS = ('mi', 'me', 'te', 'ne', 'la', 'li', 'lo')
_SHORT_COMPARATIVE_INFLECTIONS = (
    'šieho', 'šiemu', 'šími', 'šej', 'ších', 'šia', 'šie', 'ším', 'šiu', 'šom', 'šou', 'ší',
)
_STAROSTLIV_DERIVATIVE_TAILS = frozenset({
    'ejšia', 'ejšie', 'ejšieho', 'ejšiemu', 'ejšej', 'ejších', 'ejší', 'ejším',
    'ejšími', 'ejšiu', 'ejšom', 'ejšou',
    'osť', 'osti', 'ostiam', 'ostiach', 'osťami', 'osťou', 'ostí',
})

# The nominal suffix ·k· cannot be listed above, because the vowel that follows
# it belongs to the ending, not to the suffix: klient·ka, klient·ky, klient·kou.
# It is therefore matched as the single letter k plus one of the endings of the
# paradigms it derives — the žena/ulica type, the mesto type, ·kyňa and ·kový.
_SK_K_SUFFIX_ENDINGS = frozenset({
    'a', 'y', 'e', 'u', 'ou', 'ám', 'ách', 'ami', 'am',        # klient·ka
    'o', 'i', 'om', 'ov', 'och', 'ovi', 'ovia',                # Robert·ko, líst·kov
    'yňa', 'yne', 'yňu',                                       # vešt·kyňa
    'ová', 'ové', 'ový', 'ovú', 'ovej', 'ovom', 'ovým',        # poist·ková
    'ovo', 'ovosť', 'ovosti', 'ovostí',                         # vonkajš·kovo/-kovosť
    'ovejšie',                                                  # moment·kovejšie
})
_K_SUFFIX_ENDING_LENGTHS = tuple(sorted({len(ending) for ending in _SK_K_SUFFIX_ENDINGS}))

# Compositional first-parts that act as hard split boundaries (troj·uholník, viac·hlasný...)
_SK_COMPOSITA = [
    'deväťdesiat', 'osemdesiat', 'sedemdesiat', 'šesťdesiat', 'päťdesiat',
    'štyridsať', 'tridsať', 'dvadsať',
    'devätnásť', 'osemnásť', 'sedemnásť', 'šestnásť', 'pätnásť',
    'štrnásť', 'trinásť', 'dvanásť', 'jedenásť',
    'video', 'niekoľko', 'deväť', 'sedem', 'osem', 'šesť', 'šest', 'päť', 'zeme', 'vrti',
    'troj', 'tri', 'dve', 'štyri', 'sto', 'tisíc', 'viac', 'geo', 'teo', 'bio', 'zoo', 'foto', 'auto', 'euro', 'etyl', 'steto',
    'agro', 'agri', 'astro', 'aero', 'anti', 'archi', 'arch', 'fyzio', 'epidemio',
    'kardio', 'socio', 'genea',  # blind3000b, operator 2026-10-03
    'hydro', 'termo', 'elektro', 'mikro', 'makro', 'mono', 'neuro', 'orto', 'poly',
    'pseudo', 'semi', 'hemi', 'kvazi', 'inter', 'intra', 'extra', 'ultra',
    'super', 'hyper', 'meta', 'multi', 'mini', 'maxi', 'omni',
    # Slovak-specific composita
    'modlo', 'rodo', 'rudo', 'jedno', 'stredo', 'brati', 'mäso', 'mast', 'krátko', 'krato', 'dobro', 'tvrdo', 'plno', 'právo', 'rovno',
    'bielo', 'bledo', 'blaho', 'boho', 'bohu', 'boja', 'bože', 'brato', 'čaro', 'ducha', 'blesko',
    'celo', 'choreo', 'chorobo', 'chválo', 'čierno', 'červeno',
    'česko', 'cudzo', 'ďaleko', 'darmo', 'delo', 'divo', 'drevo', 'drobno', 'duto', 'fajn', 'gramo',
    'hnedo', 'holo', 'hromo', 'hrôzo', 'hrubo', 'ino', 'jasno', 'jedino', 'jemno', 'juho', 'prirodzeno', 'prázdno',
    'koso', 'kozmo', 'krepo', 'krivo', 'krížo', 'kruto', 'krvi', 'krvo', 'kučeravo', 'kušo', 'kvart', 'ľano', 'ostro', 'pravdo', 'slabo',
    'leto', 'leuko', 'ľubo', 'ľúbo', 'ľudo', 'luko', 'lyko', 'lyro', 'málo', 'márno', 'medeno', 'medo', 'melo', 'mili', 'mimo', 'more', 'mrcho', 'mrkvo', 'svetsko',
    'veľa', 'veľko', 'veľ',   # veľa·vravný; veľko·vláda; veľ·kňaz, veľ·kolepý, veľ·mocný
    'seba',  # seba·vedomie, seba·kritika, seba·určenie
    # First parts that are only recognisable in front of a vowel — see
    # _VOWEL_SEAM_COMPOSITA.
    'bystro', 'dlho', 'hore', 'mnoho', 'mravo', 'novo', 'no', 'polo', 'viero',
    'vše', 'vysoko',
]

_CARDINAL_UNITS = ('jeden', 'dva', 'dve', 'tri', 'štyri', 'päť', 'šesť', 'sedem', 'osem', 'deväť')
_CARDINAL_TEENS = (
    'desať', 'jedenásť', 'dvanásť', 'trinásť', 'štrnásť',
    'pätnásť', 'šestnásť', 'sedemnásť', 'osemnásť', 'devätnásť',
)
_CARDINAL_DERIVED_TEEN_STEMS = tuple(
    form[:-1] + 't' for form in _CARDINAL_TEENS if form.endswith('násť')
)
_CARDINAL_TENS = (
    'dvadsať', 'tridsať', 'štyridsať', 'päťdesiat',
    'šesťdesiat', 'sedemdesiat', 'osemdesiat', 'deväťdesiat',
)
_HUNDRED_MULTIPLIERS = ('dve', 'tri', 'štyri', 'päť', 'sedem', 'osem', 'deväť')

# A compositional first part ending in the linking vowel of section 3.4 is not
# always one: hore·kovanie is no compound of hore, and vše·tkého no compound of
# vše. In front of a vowel it always is (hore·uvedený, vše·obecný,
# viero·uka) — and that is also the only environment where the seam decides
# anything, because it is what tells viero|uka from vie·rou·ka.
_VOWEL_SEAM_COMPOSITA = frozenset({
    'bystro', 'hore', 'mnoho', 'mravo', 'novo', 'polo', 'viero',
    'vše', 'vysoko',
})

# Compositional second-parts. A multiplicative numeral is a compound of the
# counting word and krát (dva·krát, koľko·krát, desať·sto·krát), so section 3.4
# puts the break at that seam and not where the consonant count would fall
# (dvak·rát). The seam is found before any prefix or first-part is stripped:
# without that, ob· and veľ· match first and swallow the numeral's own vowel.
_SK_COMPOUND_TAILS = ('krát',)

# Bound compositional second members. Section 3.4 divides a compound at its
# seam and 3.5 makes recognisability the test, not etymology: a Slovak reader
# sees the seam in vino|hrad or demo|krat because the same member recurs in front
# of him — demokrat/demokracia, aristokrat/aristokracia, byrokrat/byrokracia.
# Most members follow linking -o-; the fixed first part Bele- also licenses hrad.
# The member is searched inside the form
# (aristokratickými), and it needs a first part of its own: the s- of Sokrates
# is not one, and neither is the word-initial krat- of kratochvíľa.
_SK_BOUND_SECOND_MEMBERS = ('scholast', 'vysvetľ', 'príchod', 'prenik', 'služob', 'vzdor', 'chtiv', 'schop', 'blond', 'kniež', 'žrav', 'znej', 'žiar', 'zvan', 'hlúp', 'krat', 'krac', 'hrad', 'hned', 'naut', 'stán', 'tvár', 'tvor', 'znal', 'plav', 'plec', 'prázd', 'vrah', 'zlat', 'zvyk', 'zver', 'znič', 'vlás', 'vlas', 'hlav')
_BOUND_SECOND_MEMBER_HEADS = {
    'stán': frozenset({'sväto'}),
    'tvár': frozenset({'jedno', 'kyslo', 'mnoho'}),
    'vzdor': frozenset({'ohňo', 'prdo'}),
    'znal': frozenset({'hviezdo', 'písma', 'písmo', 'sveta', 'vše'}),
    'znej': frozenset({'hlboko', 'vysoko'}),
    'vlás': frozenset({'hnedo', 'svetlo', 'tmavo', 'zlato'}),
    'plec': frozenset({'široko', 'úzko'}),
    'prázd': frozenset({'polo', 'vzducho', 'ľudo'}),
    'vlas': frozenset({
        'ohnivo', 'plamenno', 'plavo', 'prosto', 'sivo', 'striebro', 'tmavo', 'žlto',
    }),
    'vrah': frozenset({'matko', 'otco', 'samo'}),
    'zlat': frozenset({
        'bledozeleno', 'ryšavo', 'svetlo', 'tmavo', 'trávovo', 'zelenkasto',
        'zeleno',
    }),
    'zvyk': frozenset({'zlo'}),
    'zver': frozenset({'novo', 'polo'}),
    'znič': frozenset({'polo'}),
    'plav': frozenset({
        'pieskovo', 'ryšavo', 'sivo', 'svetlo', 'svetlozlato', 'tmavo',
        'tmavozlato', 'vzducho', 'zlato', 'špinavo',
    }),
    'tvor': frozenset({
        'formo', 'miero', 'novo', 'obrazo', 'samo', 'slabiko', 'slovo', 'tóno',
        'všetko', 'zemo', 'zázrako', 'čino', 'žlčo',
    }),
}
_LINKING_VOWELS = frozenset({'o', 'e'})

# Greek second members that recur through a whole series of loans: pro|gram,
# dia|gram, tele|gram, kilo|gram; para|graf, foto|graf; pro|gnóza, dia|gnóza,
# dia|gnostika. Section 3.4 divides at their seam because the member is
# recognisable from the series even where the first part (pro-, dia-) is not;
# Note 1 of PSP keeps the syllabic point (prog|ram) as a variant beside it
# (operator 2026-11-29).
FOREIGN_SECOND_MEMBERS = ('gram', 'graf', 'gnóz', 'gnos')


def foreign_second_member_seams(word: str) -> frozenset[int]:
    """Offsets in *word* at which one of :data:`FOREIGN_SECOND_MEMBERS` begins
    after a vowel-final first part of at least three letters.

    The length keeps out the word-initial members of gramatika and agnostik,
    whose first letters are no first part (ne·gra·mot·ný, cog·nos·ci·tur).
    """
    wl = word.casefold()
    seams = set()
    for member in FOREIGN_SECOND_MEMBERS:
        start = wl.find(member, 3)
        while start >= 0:
            if wl[start - 1] in _VOWEL_LETTERS:
                seams.add(start)
            start = wl.find(member, start + 1)
    return frozenset(seams)

# These cited bound forms remain intact when a compositional boundary is made.
_BOUND_COMPOSITA = frozenset({'geo', 'teo', 'video'})

_COMPOSITA_BY_LEN = _by_length(_SK_COMPOSITA)

# The list above can only divide the compounds somebody remembered to type in:
# bledo|modrý was there and modro|sivý was not, although one rule builds both.
# tools/build_composita.py derives the first members from the Sapfo lexicon —
# every adjective root plus the linking vowel is a possible first member — so
# the seam is found in words no corpus has seen.
#
# A first member alone proves nothing (jahodo·vých is no compound): the
# remainder has to be headed by a lemma of its own and carry nothing after it
# but an inflectional tail.
_GENERATED_COMPOSITA = json.loads(
    (Path(__file__).resolve().parent / 'data' / 'composita.json').read_text(
        encoding='utf-8'
    )
)
# A cited first part — a numeral or a borrowed prefixoid — is a short string
# that turns up inside words it has nothing to do with (mini in minister, tri
# in roztriešti). Those already stand in the list above, where each one is
# answerable to a guard in _licenses_compositum, and the lexicon is not asked
# to overrule that. What the generated inventory adds is the productive part:
# the adverb, adjective and noun stems, and the native bound stems the lexicon
# happens not to record as adverbs (samo, boja, matko).
_GENERATED_FIRST_MEMBERS = frozenset(
    member
    for member, source in _GENERATED_COMPOSITA['first_members'].items()
    if source != 'cited'
)
#: First members the noun-stem branch derived rather than found: voda gives
#: vodo-, but no text ever wrote vodo on its own. They are inferences, and are
#: held to a stricter standard of what may head them than a cited stem is.
_INFERRED_FIRST_MEMBERS = frozenset(
    member
    for member, source in _GENERATED_COMPOSITA['first_members'].items()
    if source == 'noun stem'
)
_GENERATED_HEADS = dict(_GENERATED_COMPOSITA['heads'])
_GENERATED_HEAD_FORMS = (_GENERATED_COMPOSITA['head_forms'] if _GENERATED_COMPOSITA.get('schema_version') == 2 else _GENERATED_COMPOSITA.get('head_forms'))
_GENERATED_HEAD_PARADIGMS = (_GENERATED_COMPOSITA['head_paradigms']
                             if _GENERATED_COMPOSITA.get('schema_version') == 3 else None)
del _GENERATED_COMPOSITA

_COMPOSITUM_INFLECTIONS = frozenset("""
a e i o u y á é í ú ý ou ov om ovi ove ova ovo ovu ej ého ému ých ým ými ia iu
ie mi ch och ami iam iach am ám te me la lo li ly ne ná né ný nú ní nej
nom nou ného nému ných ným nými vej vou vom osť osti ostí ostiam ostiach osťami osťou
""".split())


def _heads_a_compositum(rest: str, inferred_first: bool = False) -> bool:
    for cut in range(len(rest), 2, -1):
        head = rest[:cut]
        kind = _GENERATED_HEADS.get(head)
        if kind is None:
            continue
        # Preserve homographic paradigms without lending a noun's permissions to verbs.
        if _GENERATED_HEAD_PARADIGMS is not None:
            roles = _GENERATED_HEAD_PARADIGMS.get(head, {})
            if any(
                rest in forms and (role != 'verb' or not inferred_first)
                for role, forms in roles.items() if role in {'lemma', 'root', 'verb'}
            ):
                return True
            continue
        if kind == 'verb' and inferred_first:
            continue
        if _GENERATED_HEAD_FORMS is not None:
            if rest in _GENERATED_HEAD_FORMS.get(head, ()):
                return True
            continue
        tail = rest[cut:]
        if (not tail and kind in ('lemma', 'verb')) or tail in _COMPOSITUM_INFLECTIONS:
            return True
        # With no exact paradigms, only the legacy inventory's endings apply.
    return False


def _lexical_znovu_compound(word: str) -> tuple[str, str] | None:
    wl = word.lower()
    if (
        wl.startswith('znovu') and len(word) > 7
        and wl[5] not in _VOWEL_LETTERS
        and _heads_a_compositum(wl[5:])
    ):
        return word[:5], word[5:]
    return None


def _generated_compositum(word: str) -> tuple[str, str] | None:
    """Split *word* at the leftmost lexicon-attested compound seam.

    The hand-written list has already been asked and has said no, or this
    function would not run. That *no* is a verdict for the cited first parts,
    which is why they are not in :data:`_GENERATED_FIRST_MEMBERS`; for a
    productive Slovak stem it is only the gap the generated inventory exists
    to close.
    """
    wl = word.lower()
    for cut in range(3, len(wl) - 2):
        first = wl[:cut]
        if first not in _GENERATED_FIRST_MEMBERS or (_GENERATED_HEAD_PARADIGMS is not None and first in _PREFIXES):
            continue
        # A generated lookalike must not displace a prefix with an attested base.
        pfx, base = _strip_prefix(word) if _GENERATED_HEAD_PARADIGMS is not None else (None, None)
        if pfx and (pfx.lower() in _PREFIXES or pfx.lower() in {'o', 'u'}) and len(pfx) < cut and ((first == pfx.lower() + 'o' and base[0].lower() in _VOWEL_LETTERS) or _heads_a_compositum(base.lower()) or _GENERATED_HEAD_PARADIGMS.get(base.lower()) or any(wl in _GENERATED_HEAD_PARADIGMS.get(wl[:n], {}).get('verb', ()) for n in range(3, len(wl) + 1))):
            continue
        if (
            first in _INFERRED_FIRST_MEMBERS
            and first.endswith('o')
            and wl[cut:].startswith('va')
        ):
            continue
        if not _heads_a_compositum(wl[cut:], first in _INFERRED_FIRST_MEMBERS):
            continue
        # A second member that opens with a prefix of its own is not a second
        # member: staro|osvedčenými would cut in front of the o- of osvedčiť,
        # and the word divides at the prefix (os·ved·če·ný·mi) instead.
        if _strip_prefix(word[cut:])[0] is not None:
            continue
        return word[:cut], word[cut:]
    # A consonant-initial passive participle can be a compound's second member
    # even when it has its own prefix (novo|prebudený, PSP V.1.d). Keep this
    # after existing candidates so it cannot displace an established analysis.
    for cut in range(3, len(wl) - 2):
        first, rest = wl[:cut], wl[cut:]
        if (
            first not in _GENERATED_FIRST_MEMBERS or (_GENERATED_HEAD_PARADIGMS is not None and first in _PREFIXES)
            or first in _INFERRED_FIRST_MEMBERS
            or rest[0] in _VOWEL_LETTERS
        ):
            continue
        if any(
            rest.endswith(ending) and (rest in _GENERATED_HEAD_PARADIGMS.get(rest[:-len(ending)], {}).get('verb', ()) if _GENERATED_HEAD_PARADIGMS is not None else
                _GENERATED_HEADS.get(rest[:-len(ending)]) == 'verb' and (_GENERATED_HEAD_FORMS is None or
                    rest in _GENERATED_HEAD_FORMS.get(rest[:-len(ending)], ())))
            for ending in (
                'ený', 'ená', 'ené', 'enú', 'ení', 'eného', 'enému',
                'enej', 'enom', 'enou', 'ených', 'eným', 'enými',
            )
        ):
            return word[:cut], word[cut:]
    return None

# Word-initial clusters that license a prefix boundary before a consonant that
# is not followed by a vowel (vz·nik, roz·str·hnúť). Includes the digraph ch.
# A cluster is listed because a Slovak word is written with it: vžd- is here
# because vždy is one, which is what makes na·vždy a prefix seam and not the
# consonant count of section 4.3 (nav·ždy).
_VALID_ONSETS = frozenset({
    'bd', 'bl', 'br', 'bz', 'ch', 'dr', 'fl', 'fr', 'gl', 'gr', 'kl', 'kr',
    'db', 'hľ', 'hv', 'kd', 'kt', 'mk', 'mn', 'pl', 'pr', 'sf', 'sl', 'sm', 'sn', 'sp', 'sr', 'st',
    'sv', 'sk', 'tk', 'tr', 'tl', 'lž', 'vn', 'vr', 'vl', 'vt', 'vz', 'zb', 'zd', 'zl',
    'zm', 'zn', 'zr', 'zv', 'šk', 'šp', 'št', 'šť', 'šv', 'žd',
    'pch', 'sch', 'vzd', 'vst', 'str', 'spr', 'skr', 'štv', 'vžd',
})

# What is written as a vowel: the vowel graphemes, plus the diphthongs that are
# written as a single letter (ô). Derived from the inventory rather than spelled
# out, so that adding a grapheme to data/phonology.json is enough to teach the
# whole package about it.
_VOWEL_LETTERS = (
    ALL_VOWELS | PRONOUNCED_FOREIGN_VOWELS
    | {d for d in DIPHTHONGS if len(d) == 1}
)

# What can be a nucleus at all — the above plus the syllabic consonants, used to
# check that a remainder is pronounceable. A root beginning with r- or l- still
# begins with a consonant however syllabic that consonant may become, which is
# why the two sets are distinct: testing prefixes against this one cost
# ne·roz·lú·čiť its prefix.
_VOWELS_SK = _VOWEL_LETTERS | SONORY

# No Slovak morpheme begins with these graphemes, so a prefix candidate that
# leaves one of them at the head of the remainder has not found a seam but a
# spelling accident: ob·ývať cut the b off bývať because ý looked like a root.
# ô is deliberately absent — ôsmy exists.
_NEVER_INITIAL = set('äyýĺŕ')

#: The vowel sequences that are written as two letters and read as one nucleus.
#: Slovak phonology counts four diphthongs and none of these is among them, but
#: word division is about the written syllable, and PSP §4.4 asks for the
#: decision to be made before a point is placed between the letters: the pair is
#: one nucleus wherever no morpheme seam runs through it (pau·za, pneu·ma·ti·ka,
#: ru·kou) and two where one does (po|učiť, zne|užiť). Foreign ai is one
#: nucleus before l (kok·tail, de·tail), but remains a hiatus elsewhere (na·ivný).
_FALLING_DIPHTHONGS = frozenset({'ai', 'au', 'eu', 'ou'})


def _starts_like_a_word(rem: str) -> bool:
    """True when *rem* opens with a cluster some Slovak word opens with.

    A compound seam is only a seam if what follows it could stand alone: agri·
    matches the opening of Agrippa, but no word begins pp-, so the boundary is
    the table's accident and not the word's.
    """
    onset = []
    for phoneme in split_into_phonemes(rem):
        if any(char in _VOWELS_SK for char in phoneme):
            break
        onset.append(phoneme)
    if len(onset) < 2:
        return True
    return ''.join(onset) in ONSET_CLUSTERS or ''.join(onset) in _VALID_ONSETS


_OST_TAILS = frozenset({'sť', 'sti', 'stí', 'stiam', 'stiach', 'sťami', 'sťou'})


def _licenses_compositum(comp: str, rem: str) -> bool:
    reml = rem.lower()
    # Antiochia is a city name, not anti- + och- (human + AI 2026-10-02: An·ti·o·chia).
    if comp == 'anti' and reml.startswith('och'):
        return False
    # The -osť of jasnosť, krutosť is a suffix, not a second member after an
    # adverb (jas·nos·ti, kru·tos·tí, blind3000d).
    if comp.endswith('o') and reml in _OST_TAILS:
        return False
    cited_root = False
    if comp in _VOWEL_SEAM_COMPOSITA and reml[0] not in _VOWEL_LETTERS:
        consonant_composita = {
            'bystro': ('sluch', 'zrak'),
            'novo': ('nastup', 'postav', 'stav', 'vytvor'),
            'polo': (
                'bláz', 'človek', 'francúz', 'hmot', 'krot', 'plášť', 'pleš',
                'prázd', 'prie', 'prizn', 'prorok', 'slov', 'smr', 'spán',
                'spoloč', 'tmav', 'vpravo', 'vyprah', 'štrbin',
            ),
            'vše': ('stran', 'stred'),
            'vysoko': ('cte', 'postav', 'škol'),
            'mnoho': (
                'hlav', 'hran', 'skúsen', 'slabič', 'sľub', 'štít', 'stran',
                'strom', 'tlam', 'tvár', 'vlád', 'vrav', 'žrút',
            ),
        }
        if not reml.startswith(consonant_composita.get(comp, ())):
            return False
        # The root was named here, which is the same kind of citation
        # guarded_compounds gives: vysoko·ctený needs no further onset proof.
        cited_root = True
    if (comp == 'mäso' and not reml.startswith('žrav')) or (_GENERATED_HEAD_PARADIGMS is not None and comp == 'jedno' and reml.startswith('tk')):
        return False
    if comp == 'gramo' and not reml.startswith('plat'):
        return False
    if comp == 'kvart' and not reml.startswith('sext'):
        return False
    if comp == 'fajn' and reml.startswith('ov'):
        return False
    guarded_compounds = {
        'niekoľko': ('dň',),
        'ducha': ('prítom',),
        'leto': ('hrád', 'kruh'),
        'leuko': ('plast',),
        'ľubo': ('zvu',),
        'ľúbo': ('zvu',),
        'ľudo': ('op', 'prázd', 'žrút'),
        'luko': ('stre',),
        'lyko': ('žrút',),
        'lyro': ('chvost',),
        'málo': ('kde', 'kto', 'ktor', 'vrav'),
        'márno': ('trat',),
        'medeno': ('plav',),
        'medo': ('slad',),
        'melo': ('dram',),
        'mili': ('gram',),
        'mimo': ('hmot',),
        'more': ('plav',),
        'mrcho': ('žrút',),
        'mrkvo': ('vlas',),
        'plno': ('plat', 'práv'),
        'prirodzeno': ('práv',),
        'právo': ('plat',),
        'prázdno': ('hlav',),
        'rovno': ('stup', 'práv', 'znač'),
        'rudo': ('hlav',),
        'slabo': ('zrak',),
        'steto': ('skop',),
        'svetsko': ('práv',),
        'veľa': ('cten', 'dôstoj', 'sľub', 'vedom', 'vrav', 'váž', 'význam', 'vznešen'),
        'veľko': ('slúž', 'stat', 'svet', 'vlád', 'zvuč', 'človek', 'šťast', 'špekulant'),
    }
    guarded_roots = guarded_compounds.get(comp)
    if guarded_roots is not None and not reml.startswith(guarded_roots):
        return False
    # miniatúra is not mini|atúra (blind3000 2026-10-02: mi·ni·a·túr·ny·mi).
    if comp == 'mini' and reml.startswith(('atúr', 'atur', 'eme', 'ete', 'ster', 'str', 'štr')):
        return False
    if comp == 'semi' and reml.startswith('en'):
        return False
    if (
        comp == 'mono' and reml.startswith('kl') and (
            reml[2:] in _NECHT_INFLECTIONS
            or (reml.startswith('klov') and reml[4:] in _DOBR_INFLECTIONS)
        )
    ) or (comp == 'teo' and reml.startswith('ret')):
        return False
    # fotoska is fotos|ka, not foto|ska (blind3000 2026-10-02: fo·tos·ky).
    if comp in {'termo', 'foto'} and reml.startswith('sk') and not reml.startswith('skop'):
        return False
    if comp == 'troj' and reml.startswith(('ak', 'ic', 'it')):
        return False
    if comp == 'čaro' and not reml.startswith(('hr', 'krás')):
        return False
    if comp in {'celo', 'červeno', 'duto', 'hnedo', 'holo', 'hrubo', 'jemno'} and reml.startswith(('sť', 'sti', 'stn')):
        return False
    consonant_final_quantity_before_vowel = (
        comp in _CARDINAL_UNITS
        and comp[-1] not in _VOWEL_LETTERS
        and reml[0] in _VOWEL_LETTERS
    )
    if (
        comp in _HUNDRED_MULTIPLIERS
        and not reml.startswith(('sto', 'tisíc'))
        and not consonant_final_quantity_before_vowel
    ):
        return False
    nested_compositum = any(
        reml.startswith(inner)
        and len(rem) > len(inner) + 2
        and _licenses_compositum(inner, rem[len(inner):])
        for _, group in _COMPOSITA_BY_LEN
        for inner in group
    )
    if (
        comp in _CARDINAL_TENS
        and not reml.startswith(_CARDINAL_UNITS + ('tisíc',))
        and not nested_compositum
    ):
        return False
    if comp == 'šest' and not reml.startswith('nás'):
        return False
    if comp == 'mast':
        return reml.startswith('no')
    if comp == 'no':
        return reml.startswith('ksicht')
    if comp == 'sto' and not reml.startswith(
        _CARDINAL_UNITS + _CARDINAL_TEENS + _CARDINAL_DERIVED_TEEN_STEMS
        + _CARDINAL_TENS + ('tisíc', 'člen')
    ):
        return False
    if comp == 'tisíc' and not reml.startswith(
        _CARDINAL_UNITS + _CARDINAL_TEENS + _CARDINAL_TENS
    ):
        return False
    if comp == 'arch' and not reml.startswith(('anjel', 'ae')):
        return False
    if comp == 'jedno' and reml.startswith('tliv'):
        return False  # jednot|livý like starost|livý: jed·not·li·vec (blind3000b)
    if comp == 'seba' and reml.startswith(('stiá', 'stia')):
        return False  # Se·bas·ti·án is a name, not seba|stián (blind3000b)
    if comp == 'viac' and reml.startswith('er'):
        return False  # via·ce·ro is one word, not viac|ero (blind3000b)
    if comp == 'neuro' and not reml.startswith(('bio', 'chirurg', 'kybern', 'lóg', 'log', 'tic', 'tič')):
        return False
    if comp == 'ostro' and not reml.startswith(('chvost', 'hran', 'streľ', 'vtip', 'zrak')):
        return False
    if comp == 'pravdo' and not reml.startswith('vrav'):
        return False
    if comp == 'inter' and reml.startswith(('es', 'iér')):
        return False
    # krátk-osti/-ostí and tvrd-osti are inflected -osť nouns, not compounds
    # whose first parts happen to end in -o.
    if comp == 'krátko' and reml in ('sti', 'stí'):
        return False
    if comp in {'drobno', 'tvrdo'} and reml in (
        'sť', 'sti', 'stí', 'stiam', 'stiach', 'sťami', 'sťou',
    ):
        return False
    return any(c in _VOWELS_SK for c in reml) and (
        guarded_roots is not None or cited_root or _starts_like_a_word(reml)
    )


def _is_vowel_seam(pfx: str, reml: str) -> bool:
    """True when a vowel-initial remainder is a root and not the rest of a stem.

    A prefix ending in a vowel in front of a vowel-initial remainder is not
    decidable from the spelling: pri|ateľstvo would be a seam by the letters and
    is not one, so the default is to reject the split. Two environments overturn
    it — a remainder that itself opens with a lexically listed prefix and root,
    and a remainder beginning with u.

    The u is the case section 4.4 is about. Every other vowel pair stays two
    nuclei whatever the analysis says, so the morphology changes nothing there;
    au, eu and ou are read as one nucleus, and only the seam tells po|učiť from
    pau·za.
    """
    if any(
        reml.startswith(inner_pfx + root)
        for inner_pfx, roots in (*_LEXICAL_PREFIX_ROOTS, *_NESTED_PREFIX_ROOTS)
        for root in roots
    ):
        return True
    # The pair itself may be the documented one. A borrowed root that takes no
    # prefix of its own (pre|orientovať) has no inner seam to point at, so the
    # only evidence for the split is the lexical pairing.
    if any(
        pfx == listed_pfx and reml.startswith(root)
        for listed_pfx, roots in _LEXICAL_PREFIX_ROOTS
        for root in roots
    ):
        return True
    return pfx == 'arci' or reml[0] == 'u'


def _strip_prefix(w: str) -> tuple[str, str] | tuple[None, None]:
    """Also checks compositional first-parts (_SK_COMPOSITA)."""
    """Return (prefix, remainder) if w starts with a known Slovak prefix
    and remainder is a valid start of a Slovak word (begins with consonant
    or vowel, has ≥3 chars, contains a vowel). Else (None, None).

    Key constraint: remainder must NOT start with a consonant cluster that
    would be invalid as a word start (e.g. 'dp', 'tp') — this catches
    false-positive prefix matches like 'zo' in 'zodpovedajúci'.
    Also: remainder must start with a vowel OR a single consonant followed
    by a vowel-like character (to avoid 'pri' + 'atelstvo' → bad split).
    """
    wl = w.lower()

    if any(wl.startswith(stem) for stem, _ in _LEXICAL_FALLING_DIPHTHONGS):
        return None, None
    if wl == 'dobrôt' or (
        wl.startswith('súst') and wl[4:] in ('', 'a', 'e', 'o', 'om', 'u')
    ):
        return None, None
    # Nadácia is a borrowed lexical stem, not na-/nad- plus dácia/ácia.
    if wl.startswith(('nadáci', 'transcendent')):
        return None, None
    if wl.startswith('veľkokráľ'):
        return w[:5], w[5:]
    if wl.startswith('predobr') and wl[7:] in _DOBR_INFLECTIONS:
        return w[:3], w[3:]
    if wl.startswith('predn') and wl[5:] in _DOBR_INFLECTIONS:
        return None, None
    if any(
        wl.startswith('ne' + nested_pfx + root)
        for nested_pfx, roots in _NESTED_PREFIX_ROOTS
        for root in roots
    ) or any(
        wl.startswith('ne' + nested_pfx + root)
        for nested_pfx, roots in _NEGATED_NONSYLLABIC_PREFIX_ROOTS
        for root in roots
    ):
        return w[:2], w[2:]

    # A longer recognised first part outranks a shorter prefix lookalike:
    # neuro·lóg is not ne·urológ and polo·vodič is not po·lovodič.
    for length, group in _COMPOSITA_BY_LEN:
        comp = wl[:length]
        if comp in group and len(w) == length:
            return None, None
        if comp in group and len(w) > length + 2:
            rem = w[length:]
            if _licenses_compositum(comp, rem):
                return None, None

    # The learned stem nauti- (nautika, nautilus) only looks like na|u-.
    # Its au is one nucleus; native na|utešovať remains a genuine prefix form.
    # The same au in -nauta (koz·mo·nau·ta, blind3000c, operator 2026-10-04).
    if wl.startswith('nauti') or (
        wl.startswith('naut') and not wl.startswith(('nauteš', 'nautek', 'nautie', 'nautr'))
    ):
        return None, None
    if wl.startswith('nechtík') or wl.startswith('necht') and wl[5:] in _NECHT_INFLECTIONS:
        return None, None
    if wl.startswith('obuš'):
        return None, None
    # Nefrit-, nezbed- and nežn- are lexical stems, not ne- forms.
    # neste is the imperative of niesť (nes·te); "you are not" is spelled nie ste.
    if wl.startswith(('nefrit', 'nektár', 'nezbed', 'nežn')) or wl in ('neger', 'neste') or (
        wl.startswith('negr') and wl[4:] in _NEGER_CONTRACTED_INFLECTIONS
    ):
        return None, None

    # Lookalikes of o-/u- + a shared root: Ukrajina is not u-|kraj,
    # ostrojazyčný is ostro-, not o-|stroj; otruby (ot·rúb) is not o-|trú.
    # Bezemek and Neufchâteau only look like bez- and ne-. oblíže is ob-|lízať,
    # not o-|blížiť.
    if wl.startswith((
        'ostrihom', 'prepošt', 'ukrajin', 'ostrojaz', 'otrúb', 'bezem', 'neufch',
        'oblíž', 'uhlam', 'uhlách', 'vyškov', 'dour', 'pozdišov', 'zneste', 'zoster',
        # Place names read whole: Po·do·lí·nec; pra·vos·ti is pravý + -osť (blind3000e).
        'podolín', 'pravost', 'pravosť',
    )):
        return None, None
    for pfx, roots in _LEXICAL_PREFIX_ROOTS:
        if any(wl.startswith(pfx + root) for root in roots):
            return w[:len(pfx)], w[len(pfx):]
    if wl.startswith('predá') and wl[5:] in ('', 'm', 'me', 'š', 'te'):
        return w[:3], w[3:]

    for length, group in _PREFIXES_BY_LEN:
        pfx = wl[:length]
        if pfx in group:
            rem = w[length:]
            reml = rem.lower()
            if pfx == 'pred' and wl.startswith(('predák', 'predátor')):
                continue
            if pfx == 'pre' and (
                wl.startswith('prestíž')
                # pres·ný, pres·ní, (u)pres·niť, upres·ne·nie (blind3000d);
                # pre|snívať, pre|snoriť and pre|snehobiely stay.
                or (wl.startswith('presn') and (
                    wl[5:] in _PRESN_INFLECTIONS
                    or (wl.startswith(('presni', 'presnen')) and not wl.startswith('presnív'))
                ))
            ):
                continue
            if len(rem) < 3:
                continue
            # In z-obraz-, z-ohľad-, z-ohnúť and z-otroč- the o belongs to the
            # vowel-initial base; keep genuine zo- forms such as zo-brať and
            # zo-stať (operator 2026-10-01, like zo-stúpiť) intact.
            if pfx == 'zo' and (
                wl == 'zostra'
                or reml.startswith(('braz', 'hľad', 'troč'))
            ):
                continue
            # Residual posl- families are lexical roots. Transparent po-|slint-,
            # po-|slúch-, po-|slúž-, po-|sluš- and po-|šl- match the guarded
            # lexical pairings above before reaching this fallback.
            if pfx == 'po' and reml.startswith('sl'):
                continue
            # Pospas-, pospol-, podl-, popruh-, postul-, pošv-, potk-,
            # povodn-/povodň- and povraz- are lexical stems,
            # not productive po- forms.
            if pfx == 'po' and (
                wl.startswith((
                    'podl', 'poplach', 'popruh', 'postul', 'pošv', 'potk',
                    'potmehúd', 'povodn', 'povodň', 'povraz', 'povráz', 'pokrov',
                ))
                or (
                    wl.startswith('poklad')
                    and (
                        wl[6:] in ('', 'e', 'mi', 'och', 'om', 'ov', 'u', 'y')
                        or wl.startswith('pokladn')
                    )
                )
                or reml.startswith('spas')
            ):
                continue
            # postiť is derived from pôst; only its closed inflectional paradigm
            # is protected because po-|st- remains productive elsewhere.
            if pfx == 'po' and reml.startswith('st') and reml[2:] in _POSTIT_INFLECTIONS:
                continue
            # Pošta and its derivatives have the lexical stem pošt-, unlike
            # po-|štekliť, po-|štípať and the other productive po- verbs.
            if pfx == 'po' and reml.startswith('št') and reml[2:] in _POSTA_INFLECTIONS:
                continue
            # Posteľ-/postel-/postieľ- is one lexical stem, not po- plus st-.
            if pfx == 'po' and wl.startswith(('posteľ', 'postel', 'postieľ')):
                continue
            # Prakt-, prask- and prašn- are lexical stems. Prach and prak keep
            # their closed noun paradigms, prahnúť has contracted past forms,
            # and praštiť keeps its inflectional paradigm; none contains the
            # Slovak ancestor prefix pra-.
            if pfx == 'pra' and (
                reml.startswith(('hn', 'kt', 'sk', 'šn'))
                or (wl.startswith('prach') and wl[5:] in _PRACH_INFLECTIONS)
                or wl in _PRAHNUT_CONTRACTED_PAST
                or (wl.startswith('prak') and wl[4:] in _PRAK_INFLECTIONS)
                or (wl.startswith('prašt') and wl[5:] in _PRASTIT_INFLECTIONS)
            ):
                continue
            # Doktor-, doktr- and dosk- in the doska family are lexical stems;
            # do-|sk- remains productive in doskočiť and doskákať.
            if pfx == 'do' and (
                wl.startswith(('doktor', 'doktr', 'doskov'))
                or (
                    wl.startswith('dosk')
                    and wl[4:] in ('a', 'ami', 'e', 'ou', 'u', 'y', 'ách', 'ám')
                )
            ):
                continue
            # dobr- is the lexical base of dobrý, dobro and dobrota, not do- +
            # br-. Keep genuine prefixed verbs such as do·brať and do·brúsiť.
            if pfx == 'do' and reml.startswith('br'):
                dobr_tail = reml[2:]
                if (
                    dobr_tail in _DOBR_INFLECTIONS
                    or dobr_tail.startswith(('ák', 'ác', 'ot'))
                ):
                    continue
            # domn- is the base of domnelý/domnienka/domnievať, and domkár is
            # derived from dom. Neither is the prefix do- plus an m-initial root.
            if pfx == 'do' and reml.startswith(('mkár', 'mn')):
                continue
            # Došv- is the lexical stem inside podošva, not do- plus šv-.
            if pfx == 'do' and wl.startswith('došv'):
                continue
            # doška/doštička are lexical stems, unlike do·škriabať.
            if pfx == 'do' and (reml == 'šky' or reml.startswith('štič')):
                continue
            # These pro-initial families have lexical stems, not the prefix pro-.
            if pfx == 'proti' and reml.startswith(('ven', 'vn')):
                continue
            if pfx == 'pro' and reml.startswith((
                'blem', 'blém', 'gnos', 'gnóz', 'gram', 'gres', 'sm',
                'spekt', 'sper', 'st', 'tiv', 'zret',
            )):
                continue
            # Súcn-, súd-, súkn-, súkrom- and súprav- are lexical stems, not sú- forms.
            if pfx == 'sú' and wl.startswith(('súcn', 'súd', 'súkn', 'súkrom', 'súprav')):
                continue
            # Rozum- and rozár- are lexical stems, not productive roz- forms.
            if pfx == 'roz' and reml.startswith(('um', 'ár')):
                continue
            # Vodl-/vodn-/vodň-, vosk-/vošk- and the closed voz/vozeň paradigms
            # are lexical stems, not productive vo- forms.
            if pfx == 'vo' and (
                wl.startswith(('vodl', 'vodn', 'vodň', 'vosk', 'vošk', 'vozn'))
                or (wl.startswith('voz') and wl[3:] in _VOZ_INFLECTIONS)
            ):
                continue
            # Podest- and podošv- are lexical stems, not pod- plus a vowel-initial root.
            if pfx == 'pod' and wl.startswith(('podest', 'podošv')):
                continue
            # Poden-/podenk- is the lexical stem of podenka, not pod- plus an e-initial root.
            if pfx == 'pod' and wl.startswith('poden'):
                continue
            # Odieť has suppletive odej-/odel-/oden-/odet- forms, and odev- is
            # their lexical nominal stem; none contains the productive prefix od-.
            if pfx == 'od' and (
                wl in _ODIAT_SUPPLETIVE_FORMS
                or (wl.startswith('oden') and wl[4:] in _ODEN_INFLECTIONS)
                or (wl.startswith('odet') and wl[4:] in _ODET_INFLECTIONS)
                or (wl.startswith('odev') and wl[4:] in _ODEV_INFLECTIONS)
            ):
                continue
            # Odolať/odolný, odôvodniť, oduševniť and the odut- forms of
            # oduť have lexical stems rather than the productive prefix od-.
            if pfx == 'od' and (
                wl == 'odol'
                or wl.startswith((
                    'odola', 'odolá', 'odoln', 'odôvod', 'odušev', 'odut',
                ))
            ):
                continue
            # Výšk- is the lexical family of výška, not the prefix vý- plus šk-.
            if pfx == 'vý' and wl.startswith('výšk'):
                continue
            # Vyknúť has the lexical stem vykn-/vyk-, not the prefix vy-.
            if (
                pfx == 'vy'
                and wl.startswith('vykn')
                and wl[4:] in _VYKN_INFLECTIONS
            ):
                continue
            # Listed ob-/obo- lookalikes are lexical stems, not the prefix ob-;
            # obrús- instead has the one-letter prefix o- before brúsiť.
            if pfx == 'ob' and (
                reml.startswith(('av', 'áv', 'rús', 'úch'))
                or wl.startswith((
                    'obadiáš', 'obaj', 'obalamut', 'obál', 'obaľ', 'obec',
                    'obed', 'obeh', 'obel', 'obes', 'obeš', 'obet', 'obeť',
                    'obéz', 'obež', 'obidv', 'obiel', 'obiet', 'obieh', 'obieľ',
                    'obil', 'obit', 'oblúd', 'oboch', 'obol', 'oboč', 'obohac',
                    'obohat', 'obohať', 'oboj', 'obor',
                    # The place name Obi·šov·ce (human + AI 2026-10-02).
                    'obišov',
                ))
                or wl in ('obom', 'oboma')
                or (wl.startswith('obal') and wl[4:] in _OBAL_INFLECTIONS)
                or (wl.startswith('ober') and wl[4:] in _OBER_INFLECTIONS)
                # German ober- before a consonant: ober·špe·ku·lant, Ober·leut·nant.
                or (wl.startswith('ober') and len(wl) > 4 and wl[4] not in _VOWEL_LETTERS)
            ):
                continue
            licensed = _VOCALIZED_ONLY_BEFORE.get(pfx)
            if licensed is not None and not reml.startswith(licensed):
                continue
            if not any(c in _VOWELS_SK for c in reml):
                continue
            if reml[0] in _NEVER_INITIAL:
                continue
            if licensed is not None:
                return w[:length], rem
            # Remainder must start with a vowel, or with a consonant followed
            # immediately by a vowel (CV start) — blocks 'dpo', 'tvo'→ok, 'dp'→bad
            if reml[0] in _VOWEL_LETTERS:
                # starts with vowel — only accept if prefix ends with consonant
                # (prevents 'pri' + 'atelstvo' splitting 'priateľstvo')
                if pfx[-1] in _VOWEL_LETTERS and not _is_vowel_seam(pfx, reml):
                    continue  # vowel+vowel boundary — skip, not a real prefix split
                return w[:length], rem
            else:
                # starts with consonant — next char must be vowel-like (CV)
                if len(reml) >= 2 and reml[1] in _VOWELS_SK:
                    return w[:length], rem
                # or it's a valid onset cluster (incl. digraph ch)
                if (reml[:2] in _VALID_ONSETS or reml[:3] in _VALID_ONSETS
                        or reml[:2] in ONSET_CLUSTERS or reml[:3] in ONSET_CLUSTERS):
                    return w[:length], rem
                # invalid onset after prefix — not a real prefix boundary
                continue
    return None, None


def _strip_nested_prefix(
    w: str, outer_prefix: str | None = None
) -> tuple[str, str] | tuple[None, None]:
    wl = w.casefold()
    for pfx, roots in _NESTED_PREFIX_ROOTS:
        if pfx == 'do' and outer_prefix != 'ne':
            continue
        if pfx == 'zo' and wl.startswith('zostáv') and outer_prefix != 'po':
            continue
        if any(wl.startswith(pfx + root) for root in roots):
            return w[:len(pfx)], w[len(pfx):]
    return None, None


#: An inflectional ending is short, and every one that follows a derivational
#: suffix begins with a vowel except the instrumental -mi. That is what lets a
#: suffix be found inside a word form and not only at its end: without it
#: chod·ník keeps its boundary but chod·ní·ky loses it.
_MAX_INFLECTION = 4
_CONSONANT_INITIAL_INFLECTIONS = ('mi',)
_NIK_DIMINUTIVE_INFLECTIONS = frozenset({
    'ek', 'ka', 'kami', 'koch', 'kom', 'kov', 'kovia', 'kovi', 'ku', 'ky',
})
_NIK_ADJECTIVE_INFLECTIONS = frozenset({
    'ka', 'ke', 'keho', 'kej', 'kemu', 'ki', 'kom', 'kou', 'ku', 'ky', 'kych',
    'kym', 'kymi',
})


def _is_inflection(tail: str) -> bool:
    """True when *tail* can be what is left of a word after its last suffix."""
    if not tail:
        return True
    if len(tail) > _MAX_INFLECTION:
        return False
    return tail[0] in _VOWELS_SK or tail in _CONSONANT_INITIAL_INFLECTIONS


def _final_sonorant_needs_following_context(stem: str, following: str) -> bool:
    """Whether short stem-final r/l is syllabic before the next morpheme."""
    return (
        len(stem) >= 2
        and stem[-1].casefold() in ('r', 'l')
        and is_consonant(stem[-2])
        and bool(following)
        and is_consonant(following[0])
    )


def _is_prefixed_zna_verb(word: str) -> bool:
    """Whether prefixes reduce *word* to the finite ``zná`` form of znať."""
    remainder = word
    found_prefix = False
    while True:
        prefix, next_remainder = _strip_prefix(remainder)
        if prefix is None:
            return found_prefix and remainder.casefold() == 'zná'
        found_prefix = True
        remainder = next_remainder


def _is_d_final_past(word: str) -> bool:
    """Whether *word* is a d-final verb's past form, not a ``-dlo`` noun."""
    folded = word.casefold()
    if folded.startswith('ne'):
        folded = folded[2:]
    if not folded.endswith('lo'):
        return False
    stem = folded[:-2]
    return stem in _D_FINAL_PAST_STEMS or any(
        stem.endswith(root) and stem[:-len(root)] in _DLO_PAST_PREFIXES
        for root in _D_FINAL_PAST_ROOTS
    )


def _is_halapart_form(word: str) -> bool:
    folded = word.casefold()
    return (
        folded.startswith('halapart')
        and folded[8:] in _HALAPART_NON_SUFFIX_ENDINGS
    )


def _strip_suffix(w: str) -> tuple[str, str] | tuple[None, None]:
    """Return (stem, rest) if w carries a known consonant-initial suffix and
    the split produces a valid morpheme boundary. Else (None, None).

    Valid boundary: stem ≥3 chars and contains a vowel. A consonant-initial
    suffix remains a morpheme boundary even when the stem ends in a consonant
    cluster (ohyzd·ný, vlast·ný).
    """
    wl = w.lower()
    if wl.startswith('novocain') and wl[len('novocain'):] in _NOVOCAIN_INFLECTIONS:
        return None, None
    if _is_halapart_form(w):
        return None, None
    # srdce is no -cia noun: srd·cia·mi keeps the native diphthong (blind3000d).
    if 'srdci' in wl:
        return None, None
    for stem in _ST_DERIVATIVE_STEMS:
        if wl.startswith(stem + 'št'):
            return w[:len(stem)], w[len(stem):]
    for suffix in _DLO_INFLECTIONS:
        if wl.endswith(suffix) and wl[:-len(suffix)] in _DLO_PARADIGM_STEMS:
            start = len(w) - len(suffix)
            return w[:start], w[start:]

    for suffix in _TINA_INFLECTIONS:
        if wl.endswith(suffix) and wl[:-len(suffix)] in _TINA_NUMERAL_STEMS:
            start = len(w) - len(suffix)
            return w[:start], w[start:]

    for suffix in _CINA_INFLECTIONS:
        if wl.endswith(suffix) and wl[:-len(suffix)] in _CINA_LANGUAGE_STEMS:
            start = len(w) - len(suffix)
            return w[:start], w[start:]

    for rhythmic_stem in _RHYTHMIC_SHORT_NY_STEMS:
        if not wl.startswith(rhythmic_stem):
            continue
        tail = wl[len(rhythmic_stem):]
        if tail.startswith('nin'):
            continue
        if any(tail.startswith(suffix) for suffix in _RHYTHMIC_SHORT_NY_SUFFIXES):
            start = len(rhythmic_stem)
            return w[:start], w[start:]

    for suffix in _SHORT_COMPARATIVE_INFLECTIONS:
        stem = wl[:-len(suffix)]
        if wl.endswith(suffix) and stem.endswith('st') and any(c in _VOWELS_SK for c in stem):
            start = len(w) - len(suffix)
            return w[:start], w[start:]

    for suffix in _SKNUT_FINITE_SUFFIXES:
        stem = wl[:-len(suffix)]
        if wl.endswith(suffix) and stem.endswith(('sk', 'tk')) and any(c in _VOWELS_SK for c in stem):
            start = len(w) - len(suffix)
            return w[:start], w[start:]

    for alternant, endings in (
        ('níč', _NIK_DIMINUTIVE_INFLECTIONS),
        ('níc', _NIK_ADJECTIVE_INFLECTIONS),
    ):
        for tail in endings:
            marker = alternant + tail
            if wl.endswith(marker):
                start = len(w) - len(marker)
                stem = wl[:start]
                word_pfx = _strip_prefix(w)[0]
                stem_pfx = _strip_prefix(stem)[0]
                if (
                    len(stem) >= 3
                    and any(c in _VOWELS_SK for c in stem)
                    and (word_pfx is None or stem_pfx == word_pfx)
                ):
                    return w[:start], w[start:]

    for tail in _STAROSTLIV_DERIVATIVE_TAILS:
        marker = 'liv' + tail
        if not wl.endswith(marker):
            continue
        start = len(w) - len(marker)
        steml = wl[:start]
        if steml.endswith('starost'):
            return w[:start], w[start:]

    for length, group in _SUFFIXES_BY_LEN:
        for tail_length in range(_MAX_INFLECTION + 1):
            start = len(w) - length - tail_length
            if start < 3 or wl[start:start + length] not in group:
                continue
            tail = wl[start + length:]
            matched = wl[start:start + length]
            if matched == 'sk' and wl.startswith('termosk'):
                continue
            # -ialist- is one learned stem, not -cia + an ending: špe·ci·a·list·ka.
            if matched == 'cia' and tail.startswith('lis'):
                continue
            if not _is_inflection(tail) and not (
                matched == 'liv' and tail.startswith('c') and _is_inflection(tail[1:])
            ):
                continue
            steml = wl[:start]
            if matched == 'ná' and _is_prefixed_zna_verb(w):
                continue
            if matched in _RHYTHMIC_SHORT_NIK:
                last_nucleus = next(
                    (
                        phoneme
                        for phoneme in reversed(split_into_phonemes(steml))
                        if phoneme in ALL_VOWELS
                        or phoneme in DIPHTHONGS
                        or phoneme in {'ŕ', 'ĺ'}
                    ),
                    None,
                )
                if last_nucleus not in _RHYTHMIC_LONG_NUCLEI:
                    continue
            # -ectvo keeps the agent-noun stem in -ec: svedec·tvo, kupec·tvo.
            if matched == 'ctv' and steml.endswith('e'):
                continue
            if matched == 'stv' and steml[-1] in _VOWEL_LETTERS:
                continue
            if matched == 'ština' and steml[-1] in _VOWEL_LETTERS:
                continue
            if matched == 'tina' and not (steml.endswith('š') or steml in _TINA_NUMERAL_STEMS):
                continue
            if matched == 'dlo' and (
                wl == 'krídlo'
                or steml.endswith('vie')
                or wl.startswith(('vychladlo', 'nevychladlo'))
                or _is_d_final_past(w)
            ):
                continue
            if wl[start:start + length] == 'kár' and not steml.endswith('st'):
                continue
            if wl[start:start + length] == 'liv' and steml == 'ošk':
                continue
            if not any(c in _VOWELS_SK for c in steml):
                continue
            # u|schnúť: a root without a nucleus keeps -núť (uschnu·tej, blind4000f).
            if matched in ('núť', 'nuť', 'nut') and not _root_has_vowel(steml):
                continue
            # -sk- attaches to a consonant-final stem (Benát·ska, voj·sko). On
            # a vowel-final one the s belongs to the stem, not to a suffix:
            # mis·ka, bles·ky, po·ris·ko.
            # mis·ka, bles·ky, po·ris·ko. The one vowel-final stem that keeps
            # the boundary is one ending in a genuine hiatus: no suffix begins
            # with a vowel sequence, so lao·ský cannot be read any other way.
            if length == 2 and (steml[-1] in ALL_VOWELS or steml[-1] == 'ô'):
                genuine_hiatus = (
                    len(steml) >= 2
                    and steml[-2] in ALL_VOWELS
                    and steml[-2:] not in DIPHTHONGS
                )
                if not genuine_hiatus:
                    continue
            return w[:start], w[start:]
    return _strip_k_suffix(w)


def _strip_k_suffix(w: str) -> tuple[str, str] | tuple[None, None]:
    """Split the nominal suffix ·k· off a consonant-final stem.

    Without it a three-consonant cluster ending in tk is handed to section 4.3,
    which moves the point left of the whole tk- because tk- does open a Slovak
    word (tkáč): klien|tka. The suffix is a recognised morpheme boundary, so
    section 3 decides first and the result is klient|ka.

    A real ·sk· suffix is consumed by :func:`_strip_suffix` first. If that parse
    was rejected, ·k· may follow a sibilant-final noun stem (kolies·ko); its seam
    coincides with the regular two-consonant division in lookalikes such as bles·ky.
    """
    wl = w.lower()
    for tail_length in _K_SUFFIX_ENDING_LENGTHS:
        start = len(w) - 1 - tail_length
        if start < 3 or wl[start] != 'k':
            continue
        if wl[start + 1:] not in _SK_K_SUFFIX_ENDINGS:
            continue
        steml = wl[:start]
        if steml[-1] in ALL_VOWELS or steml[-1] == 'ô':
            continue
        # A stem ending in a syllabic r or l ends in a nucleus, not in a coda,
        # and the k opens its own syllable already: ja·bl·ko, not jabl·ko.
        if steml[-1] in ('r', 'l') and steml[-2:-1] and steml[-2] not in _VOWELS_SK:
            continue
        if not any(c in _VOWELS_SK for c in steml):
            continue
        return w[:start], w[start:]
    return None, None


def _split_compound_tail(w: str) -> tuple[str, str] | None:
    """Split a known compositional second part off the end of *w*."""
    wl = w.lower()
    for tail in _SK_COMPOUND_TAILS:
        head = wl[:-len(tail)]
        if wl.endswith(tail) and len(head) >= 2 and any(c in _VOWELS_SK for c in head):
            return w[:len(head)], w[len(head):]
    return None


def _split_bound_second_member(w: str) -> tuple[str, str] | None:
    """Split a bound compositional second member out of the middle of *w*."""
    wl = w.lower()
    for member in _SK_BOUND_SECOND_MEMBERS:
        seam = wl.find(member)
        licensed_heads = _BOUND_SECOND_MEMBER_HEADS.get(member)
        if licensed_heads is not None and wl[:seam] not in licensed_heads:
            continue
        if seam < 3:
            continue
        if licensed_heads is None:
            if member in {'chtiv', 'schop'}:
                if wl[:seam].startswith('naj') or wl[seam - 1] not in _VOWEL_LETTERS:
                    continue
            elif wl[seam - 1] not in _LINKING_VOWELS:
                continue
        # The head has to be a first part, not a prefix. In neohrada the ne- is
        # negation and the o- belongs to ohrada, so neo is no compositum stem
        # the way vino is in vinohrad.
        if wl[:seam - 1] in _PREFIXES:
            continue
        if (
            any(c in _VOWELS_SK for c in wl[:seam - 1])
            or wl[:seam] in _SK_COMPOSITA
        ):
            return w[:seam], w[seam:]
    return None


def _strip_grammatical_suffix(w: str) -> tuple[str, str] | tuple[None, None]:
    """Split consonant-initial endings only from a consonant-final stem."""
    wl = w.lower()
    if _is_halapart_form(w):
        return None, None
    for sfx in _SK_GRAMMATICAL_SUFFIXES_CONS:
        if not wl.endswith(sfx) or len(w) <= len(sfx) + 1:
            continue
        stem = w[:-len(sfx)]
        steml = stem.lower()
        if (
            sfx in ('la', 'li', 'lo')
            and _strip_prefix(stem)[0] is None
            and not steml.endswith(('st', 'sk'))
            and steml not in _LEXICAL_PAST_STEMS
            and not _is_d_final_past(w)
        ):
            continue
        if sfx in ('la', 'li', 'lo') and not _root_has_vowel(stem):
            continue  # u|schla, pri|schlo: the root sch- carries no syllable (blind3000d)
        if sfx == 'me' and steml.endswith('st'):
            continue
        # pomst-e and smršt-e are noun inflections, not imperative suffixes;
        # svet-št-e and ľud-št-e are derivational stems, not imperatives either.
        if sfx == 'te' and (
            wl in {'pomste', 'smršte'} or steml.endswith(('svetš', 'ľudš'))
        ):
            continue
        if is_consonant(steml[-1]) and any(c in _VOWELS_SK for c in steml):
            return stem, w[-len(sfx):]
    return None, None


def _root_has_vowel(stem: str) -> bool:
    """Whether *stem* still has a nucleus once all its prefixes are stripped."""
    for _ in range(4):
        pfx, rem = _strip_prefix(stem)
        if pfx is None:
            break
        stem = rem
    folded = stem.casefold()
    # A short remainder escapes _strip_prefix (ne|na|p-la), so look for a
    # prefix that leaves nothing but consonants behind.
    # Only the p- of pnúť is short enough to need it (ne·na·pla); vyk- of
    # zvyknúť is a root (na·vyk·li).
    if any(folded == pfx + 'p' for pfx in _PREFIXES):
        return False
    return any(ch in _VOWELS_SK for ch in folded)


def _suffix_keeps_prefix(word: str, stem: str) -> bool:
    """Whether a suffix split keeps the outer and nested superlative prefixes."""
    word_pfx, word_rem = _strip_prefix(word)
    stem_pfx, stem_rem = _strip_prefix(stem)
    if word_pfx is None or stem_pfx != word_pfx:
        return False
    if word_pfx != 'naj':
        return True
    inner_pfx = _strip_prefix(word_rem)[0]
    return (
        inner_pfx is None
        or (stem_rem is not None and _strip_prefix(stem_rem)[0] == inner_pfx)
    )


def _is_nested_suppletive_ist_past(word: str) -> bool:
    """Whether two prefixes precede the past-tense šl-/išl- stem of ísť."""
    _, outer_rem = _strip_prefix(word)
    if outer_rem is None:
        return False
    inner_pfx, inner_rem = _strip_prefix(outer_rem)
    return (
        inner_pfx is not None
        and inner_rem.casefold() in {'šla', 'šli', 'šlo', 'išla', 'išli', 'išlo'}
    )


def _split_potreb_family(word: str) -> tuple[list[str], str] | None:
    """Preserve po-|treb- through its o-, s-, u-, and ne- derivatives."""
    folded = word.casefold()
    parts = []
    offset = 0
    if folded.startswith('ne') and folded[2:].startswith(
        ('potreb', 'opotreb', 'spotreb', 'upotreb')
    ):
        parts.append(word[:2])
        offset = 2

    remainder = folded[offset:]
    if remainder.startswith('potreb'):
        return [*parts, word[offset:offset + 2]], word[offset + 2:]
    if remainder.startswith(('opotreb', 'upotreb')):
        prefixes = [*parts, word[offset:offset + 1], word[offset + 1:offset + 3]]
        return prefixes, word[offset + 3:]
    if remainder.startswith('spotreb'):
        return [*parts, word[offset:offset + 3]], word[offset + 3:]
    return None


def _split_compositum(word: str) -> tuple[str, str] | None:
    """Split *word* after a licensed compositional first part."""
    wl = word.lower()
    for length, group in _COMPOSITA_BY_LEN:
        comp = wl[:length]
        if comp in group and len(word) > length + 2:
            rem = word[length:]
            if _licenses_compositum(comp, rem):
                return word[:length], rem
    return _generated_compositum(word)


def get_morpheme_parts(word: str) -> list[str]:
    """Return the morphological units whose seams override phonotactics.

    Typographic hyphenation needs the same analysis as syllabification, but it
    applies a different rule inside each unit. Keeping the units explicit stops
    the PSP consonant-cluster rule from pulling a prefix-final consonant across
    a real morpheme boundary (``roz|ísť``, not ``ro|zísť``).
    """
    wl = word.lower()
    lexical = _lexical_syllables(word)
    if lexical is not None:
        return lexical
    if _is_mastnak_form(word):
        return [word[:4], word[4:]]
    # brnk·núť, brnk·lo, but brn·kať, brn·kol: the k opens a following vowel.
    if wl.startswith('brnk') and len(word) > 4 and wl[4] not in _VOWEL_LETTERS:
        return [word[:4], word[4:]]
    if wl.startswith(('odobri', 'odobren', 'odobruj')):
        return [word[:1], word[1:]]
    if wl.startswith('ohria'):
        return [word[:1], word[1:]]
    if wl.startswith('ostan') and wl[5:] in {'e', 'em', 'eme', 'ete', 'eš', 'ú'}:
        return [word[:1], word[1:]]
    zneucten_family = _split_zneucten_family(word)
    if zneucten_family is not None:
        prefixes, remainder = zneucten_family
        return [*prefixes[:-1], prefixes[-1] + remainder]
    if _is_podrobit_form(word):
        return [word[:3], *get_morpheme_parts(word[3:])]
    if wl.startswith('ne') and _is_podrobit_form(word[2:]):
        return [word[:2], word[2:5], *get_morpheme_parts(word[5:])]
    alzbeta_parts = _alzbeta_parts(word)
    if alzbeta_parts is not None:
        return alzbeta_parts
    if wl.startswith('abdrushin'):
        return [word[:3], word[3:5], word[5:]]
    if wl.startswith('apartmán'):
        return [word[:5], word[5:]]
    if wl.startswith('avantgard') and wl[9:] in _AVANTGARDA_ENDINGS:
        return [word[:5], word[5:]]
    if wl.startswith('obojpohlav') and wl[10:] in _OBOJPOHLAV_ENDINGS:
        return [word[:4], word[4:6], word[6:10], word[10:]]
    if wl.startswith('najúhlavnejš'):
        return [word[:3], word[3:4], word[4:8], word[8:]]
    for family_stem, head_lengths in _PARADIGM_STABLE_STEMS:
        if wl.startswith(family_stem):
            return _parts_from_lengths(word, head_lengths) + [word[sum(head_lengths):]]
    if wl == 'ovládlo':
        return [word[:1], word[1:5], word[5:]]
    if wl == 'neovládlo':
        return [word[:2], word[2:3], word[3:7], word[7:]]
    if wl.startswith('predlž'):
        return [word[:3], word[3:]]
    for prefix in ('pro', 'ú'):
        stem = prefix + 'stred'
        # The -ie ending opens with a vowel, so it gives no seam of its own
        # (§3.3): pro·stre·die, not pro·stred·ie.
        if wl.startswith(stem) and wl[len(stem):] in _STRED_IE_INFLECTIONS:
            return [word[:len(prefix)], word[len(prefix):]]
    potreb_family = _split_potreb_family(word)
    if potreb_family is not None:
        prefixes, remainder = potreb_family
        return [*prefixes, *get_morpheme_parts(remainder)]
    rastly_ending = next((
        ending for ending in _RASTLY_ENDINGS
        if wl.endswith(ending) and wl[:-len(ending)].endswith(('rast', 'rást'))
    ), None)
    if rastly_ending is not None:
        start = len(word) - len(rastly_ending)
        return [*get_morpheme_parts(word[:start]), word[start:]]
    if wl.startswith((*_RASTLINA_FAMILY_STEMS, _SRSTNAT_FAMILY_STEM)):
        return [word[:4], *get_morpheme_parts(word[4:])]
    # be·ze·ctný, be·ze·lstní: the vowelless root keeps its ending; lst- has no
    # syllabic l to carry a seam of its own.
    if wl.startswith(('bezectn', 'bezelstn')):
        return [word[:4], word[4:]]
    if wl.startswith('pokrytec') and wl[8:] in _POKRYTECTVO_ENDINGS:
        return [*get_morpheme_parts(word[:8]), word[8:]]
    if wl.startswith('obvykl') and wl[6:] in _OBVYKL_INFLECTIONS:
        return [word[:2], word[2:5], word[5:]]
    if wl.startswith('mrš') and wl[3:] in _MRSTIT_INFLECTIONS:
        return [word[:3], word[3:]]
    if wl.startswith('zmrš') and wl[4:] in _MRSTIT_INFLECTIONS:
        return [word[:4], word[4:]]

    second = _split_compound_tail(word)
    if second is not None:
        first, tail = second
        return [*get_morpheme_parts(first), tail]

    bound = _split_bound_second_member(word)
    if bound is not None:
        first, rest = bound
        if rest.casefold().startswith('naut'):
            return [*get_morpheme_parts(first), rest]
        return [*get_morpheme_parts(first), *get_morpheme_parts(rest)]

    if wl.startswith('naj') and any(part in wl[3:] for part in ('nejš', 'tejš')):
        return [word[:3], *get_morpheme_parts(word[3:])]

    comparative_n = wl.find('nejš')
    if comparative_n > 0:
        # The comparative is cut off first, and the stem it leaves is shorter
        # than the compound it came from: samo|statnejší would lose its seam
        # over samostat. Reconstruct the positive samostatný before asking.
        positive = word[:comparative_n] + 'ný'
        compositum = _split_compositum(positive) or _split_compositum(word)
        if compositum is not None:
            seam = len(compositum[0])
            return [
                *get_morpheme_parts(word[:seam]),
                *get_morpheme_parts(word[seam:]),
            ]
        return [*get_morpheme_parts(word[:comparative_n]), word[comparative_n:]]

    comparative_t = wl.find('tejš')
    if comparative_t > 0:
        return [*get_morpheme_parts(word[:comparative_t]), word[comparative_t:]]

    stem, sfx = _strip_suffix(word)
    pfx, rem = _strip_prefix(word)
    suffix_keeps_prefix = (
        stem is not None
        and _suffix_keeps_prefix(word, stem)
        and (rem is None or _strip_nested_prefix(rem, pfx)[0] is None)
    )
    if stem is not None and (
        sfx.casefold().startswith(('ník', 'níc')) or suffix_keeps_prefix
    ):
        compositum = _generated_compositum(word)
        if (
            pfx is not None
            and compositum is not None
            and len(compositum[0]) > len(pfx)
        ):
            first, rest = compositum
            return [*get_morpheme_parts(first), *get_morpheme_parts(rest)]
        return [*get_morpheme_parts(stem), sfx]

    grammatical_stem, grammatical_sfx = _strip_grammatical_suffix(word)
    grammatical_suffix_keeps_prefix = (
        grammatical_stem is not None
        and _suffix_keeps_prefix(word, grammatical_stem)
        and not _is_nested_suppletive_ist_past(word)
        and (rem is None or _strip_nested_prefix(rem, pfx)[0] is None)
    )
    if grammatical_suffix_keeps_prefix:
        return [*get_morpheme_parts(grammatical_stem), grammatical_sfx]

    if pfx is not None:
        compositum = _generated_compositum(word)
        if compositum is not None and len(compositum[0]) > len(pfx):
            first, rest = compositum
            return [*get_morpheme_parts(first), *get_morpheme_parts(rest)]
        # The lexicalized po-|dotk- family keeps its outer seam in the contracted
        # masculine past without turning the remainder back into do-|tkol.
        if pfx == 'po' and rem.casefold() == 'dotkol':
            return [pfx, rem]
        nested_pfx, nested_rem = _strip_nested_prefix(rem, pfx)
        if nested_pfx is not None:
            return [pfx, nested_pfx, *get_morpheme_parts(nested_rem)]
        # A lexically paired first part is a word, not a prefix from the list,
        # so it may carry a prefix of its own: naozaj|stný is na|ozaj|stný.
        if pfx.casefold() not in _PREFIXES and _strip_prefix(pfx)[0] is not None:
            return [*get_morpheme_parts(pfx), *get_morpheme_parts(rem)]
        rem_parts = get_morpheme_parts(rem)
        # A vowelless prefix carries no seam of its own (s|prostredkovať:
        # spro·stred·ko·vať, blind3000d).
        if not any(ch in _VOWELS_SK for ch in pfx.casefold()):
            return [pfx + rem_parts[0], *rem_parts[1:]]
        return [pfx, *rem_parts]

    if grammatical_stem is not None:
        compositum = _generated_compositum(word)
        if compositum is not None:
            first, rest = compositum
            return [*get_morpheme_parts(first), *get_morpheme_parts(rest)]
        return [*get_morpheme_parts(grammatical_stem), grammatical_sfx]

    compositum = _split_compositum(word)
    if compositum is not None:
        first, rest = compositum
        return [*get_morpheme_parts(first), *get_morpheme_parts(rest)]

    stem, sfx = _strip_suffix(word)
    if stem is not None:
        return [*get_morpheme_parts(stem), sfx]

    znovu_compound = _lexical_znovu_compound(word)
    if znovu_compound is not None:
        first, rest = znovu_compound
        return [first, *get_morpheme_parts(rest)]

    return [word]


class UnsupportedSpellingError(ValueError):
    """The spelling cannot be syllabified without a known pronunciation."""


def get_syllables(word: str) -> list[str]:
    """
    Return linguistic syllable units, without typographic line-break filtering.
    Slovak syllabification: each syllable has one vowel nucleus.
    Syllabic consonants: ŕ, ĺ always; r, l only between consonants (vlk, prst).

    Morpheme-aware: known Slovak prefixes and derivational suffixes form hard
    boundaries that override onset maximization
    (e.g. pod·ze·mie, roz·de·ľo·va·nie, ze·me·pis·ný, pas·tva).

    Rule: the next syllable claims the longest cluster that can open a Slovak
    word (:data:`slabika.phonology.ONSET_CLUSTERS`); the rest closes the
    syllable before it. A known morpheme boundary overrides this.

    :raises ValueError: if *word* contains a letter outside the Slovak writing
        system. Such a word is spelled in a foreign orthography whose sound
        values these rules may not assume, and answering anyway would be a
        guess: měsíc used to come back as a single syllable because ě was read
        as a consonant. :func:`slabika.hyphenate` returns such words untouched.
    """
    wl = word.lower()
    foreign = {
        char for char in wl
        if (char.isalpha() and char not in ANALYSABLE_LETTERS)
        or unicodedata.category(char).startswith("M")
    }
    if foreign:
        raise UnsupportedSpellingError(
            f"{word!r} is not spelled in Slovak: {''.join(sorted(foreign))}. "
            "Slovak syllabification cannot be applied to a foreign spelling "
            "without knowing its pronunciation (PSP §5.4)."
        )

    lexical = _lexical_syllables(word)
    if lexical is not None:
        return lexical
    if _is_mastnak_form(word):
        parts = _syllabify_simple(word[:4]) + get_syllables(word[4:])
        return _with_original_spelling(word, parts)
    zneucten_family = _split_zneucten_family(word)
    if zneucten_family is not None:
        prefixes, remainder = zneucten_family
        parts = [*prefixes, *get_syllables(remainder)]
        return _with_original_spelling(word, parts)
    if _is_podrobit_form(word):
        parts = _syllabify_simple(word[:3]) + get_syllables(word[3:])
        return _with_original_spelling(word, parts)
    if wl.startswith('ne') and _is_podrobit_form(word[2:]):
        parts = _syllabify_simple(word[:2]) + get_syllables(word[2:])
        return _with_original_spelling(word, parts)
    if wl.startswith('abdrushin'):
        return [word[:3], word[3:5], *_syllabify_simple(word[5:])]
    if wl.startswith(_SRSTNAT_FAMILY_STEM):
        parts = _syllabify_simple(word[:4]) + get_syllables(word[4:])
        return _with_original_spelling(word, parts)
    if wl.startswith(_RASTLINA_FAMILY_STEMS):
        return _syllabify_simple(word[:4]) + get_syllables(word[4:])
    for family, prefix_length in _CASE_PRESERVING_PREFIX_FAMILIES:
        if wl.startswith(family):
            parts = (
                _syllabify_simple(word[:prefix_length])
                + get_syllables(word[prefix_length:])
            )
            return _with_original_spelling(word, parts)
    if wl.startswith('ne') and wl[2:].startswith(('rozorv', 'vyrv')):
        parts = _syllabify_simple(word[:2]) + get_syllables(word[2:])
        return _with_original_spelling(word, parts)

    bound = _split_bound_second_member(word)
    if bound is not None and bound[1].casefold().startswith('naut'):
        return _syllabify_simple(word)

    # Split superlative naj- before applying the comparative -stejší- boundary.
    if wl.startswith('naj') and any(part in wl[3:] for part in ('nejš', 'tejš')):
        return _syllabify_simple(word[:3]) + get_syllables(word[3:])

    # Comparative -nejš- is a consonant-initial suffix and keeps the adjective
    # stem intact (šťast·nej·ší), overriding the syllabic cluster fallback.
    comparative_n = wl.find('nejš')
    if comparative_n > 0:
        return get_syllables(word[:comparative_n]) + _syllabify_simple(word[comparative_n:])

    # Root-final -st- crosses the syllable boundary before comparative -ejší-.
    comparative_t = wl.find('tejš')
    if comparative_t > 0:
        return get_syllables(word[:comparative_t]) + _syllabify_simple(word[comparative_t:])

    znovu_compound = _lexical_znovu_compound(word)
    if (
        znovu_compound is not None
        and _syllabify_simple(word)[:2] != _syllabify_simple(word[:5])
    ):
        first, rest = znovu_compound
        return _syllabify_simple(first) + get_syllables(rest)

    stem, sfx = _strip_suffix(word)
    pfx, rem = _strip_prefix(word)
    suffix_keeps_prefix = (
        stem is not None
        and _suffix_keeps_prefix(word, stem)
        and (rem is None or _strip_nested_prefix(rem, pfx)[0] is None)
    )
    if stem is not None and (
        sfx.casefold().startswith(('ník', 'níc')) or suffix_keeps_prefix
    ):
        return get_syllables(stem) + _syllabify_simple(sfx)

    grammatical_stem, grammatical_sfx = _strip_grammatical_suffix(word)
    grammatical_suffix_keeps_prefix = (
        grammatical_stem is not None
        and _suffix_keeps_prefix(word, grammatical_stem)
        and not _is_nested_suppletive_ist_past(word)
        and (rem is None or _strip_nested_prefix(rem, pfx)[0] is None)
    )
    if grammatical_suffix_keeps_prefix:
        return get_syllables(grammatical_stem) + _syllabify_simple(grammatical_sfx)

    # Prefix-aware split: recursively strip prefixes and syllabify remainder
    if pfx is not None:
        pfx_syls = _syllabify_simple(pfx)
        nested_pfx, nested_rem = _strip_nested_prefix(rem, pfx)
        if nested_pfx is not None:
            return pfx_syls + _syllabify_simple(nested_pfx) + get_syllables(nested_rem)
        rem_syls = get_syllables(rem)  # recursive — handles naj·ne·... stacks
        # A vowelless prefix is no syllable of its own: s|prostredkovať is
        # spro·stred·ko·vať, not s·pro·stred·ko·vať (blind3000d).
        if not any(ch in _VOWELS_SK for ch in pfx.casefold()):
            return [pfx + rem_syls[0], *rem_syls[1:]]
        return pfx_syls + rem_syls

    # Compositional first-part check (troj·uholník, viac·hlasný, ...)
    wl = word.lower()
    for length, group in _COMPOSITA_BY_LEN:
        comp = wl[:length]
        if comp in group and len(word) > length + 2:
            rem = word[length:]
            if _licenses_compositum(comp, rem):
                first_part = word[:length]
                first_syls = [first_part] if comp in _BOUND_COMPOSITA else _syllabify_simple(first_part)
                return first_syls + get_syllables(rem)

    generated = _generated_compositum(word)
    if generated is not None:
        first_part, rem = generated
        return _syllabify_simple(first_part) + get_syllables(rem)

    # Grammatical -mi/-me/-te split only after a consonant-final stem.
    stem, sfx = _strip_grammatical_suffix(word)
    if stem is not None:
        return get_syllables(stem) + _syllabify_simple(sfx)

    # Suffix-aware split: strip known consonant-initial derivational suffixes
    stem, sfx = _strip_suffix(word)
    if stem is not None:
        if _final_sonorant_needs_following_context(stem, sfx):
            stem_syllables = get_syllables(stem + sfx[0])
            stem_syllables[-1] = stem_syllables[-1][:-1]
        else:
            stem_syllables = get_syllables(stem)
        return stem_syllables + _syllabify_simple(sfx)

    return _syllabify_simple(word)


#: Consonants after which a long syllable is never followed by a native Slovak
#: diphthong. The palatals and the consonants that palatalize before i
#: (ť ď ň ľ č š ž c dz j t d n l s) carry the native endings that survive a long
#: stem — vrá·tia, chvá·lia, vtá·čia, hlá·sia — so they are excluded; what is
#: left takes the diphthong only in learned loans, where it is a hiatus.
_HIATUS_TRIGGERS = frozenset({'r', 'z', 'g', 'k', 'h', 'ch'})

_LONG_NUCLEI = LONG_VOWELS | DIPHTHONGS | {'ŕ', 'ĺ'}

#: Everything that can carry a syllable nucleus on its own, without depending on
#: what surrounds it — r and l are decided by context and are not in here.
_NUCLEI = ALL_VOWELS | PRONOUNCED_FOREIGN_VOWELS | DIPHTHONGS | {'ŕ', 'ĺ'}

#: Latin -eum and -eus decline a stem that ends in e, so their u opens a
#: syllable of its own: mú·ze·um, li·no·le·um, Or·fe·us. It is the -ium of
#: :func:`_resolve_hiatus` in the neuter and the masculine.
_LATIN_HIATUS_TAILS = ('eum', 'eus')

# These lexical families pronounce e-u as two syllables, unlike the otherwise
# reliable eu nucleus in learned loans.
_LEXICAL_FALLING_HIATUS = (('abeund', 2), ('aleut', 2), ('kreuj', 2))  # kre·u·je: operator 2026-10-06
# fiala/fialka/fialový: operator 2026-10-01, read fi-ja-, hence fi·a·lo·vá.
_LEXICAL_RISING_HIATUS = (
    ('triumf', 'iu'), ('ctiutŕh', 'iu'), ('fial', 'ia'),
    # blind3000, operator accepted the AI division (2026-10-02):
    # di·ag·nó·za, hi·e·rar·chie, mi·ni·a·túr·ny·mi, ti·a·rou, Mi·ri·am.
    ('diagn', 'ia'), ('hierarch', 'ie'), ('miniat', 'ia'), ('miriam', 'ia'),
    ('diakrit', 'ia'), ('patriarch', 'ia'), ('viadukt', 'ia'),
    # blind3000b (operator 2026-10-03): ma·te·ri·a·liz·mu, di·a·met·rál·nom, si·am·ský.
    ('materializ', 'ia'), ('materialist', 'ia'), ('diametr', 'ia'),
    # read špe-ci-ja-lis-ta (operator 2026-10-03), unlike the diphthong of bú·ria·ce.
    ('špecialist', 'ia'),
    # blind3000c (operator 2026-10-04): In·di·a·mi, di·a·po·zi·tí·vy.
    ('india', 'ia'), ('diapoz', 'ia'),
)
# Only at the start of the word: ti·a·ra, but plach·tia·rov, čis·tiar·ne.
_LEXICAL_INITIAL_RISING_HIATUS = tuple(
    (stem, 'ia') for stem in ('tiara', 'tiare', 'tiaru', 'tiary', 'tiaro', 'tiará', 'siam')
)
# Whole morphological parts read with a hiatus: the dia- of dia|kritika
# (operator 2026-10-01, di·a·kri·tic·kom).
_LEXICAL_RISING_HIATUS_PARTS = {'dia': 'ia'}
_LEXICAL_RISING_DIPHTHONG_STEMS = ('klient', 'pacient')
_LEXICAL_FALLING_DIPHTHONGS = (
    ('puoriad', 'uo'),
    ('hait', 'ai'),
    ('oppenheimer', 'ei'),
    ('ptolemai', 'ai'),
    ('voltai', 'ai'),
    ('proust', 'ou'),
    ('sieur', 'ieu'),  # French [sjœʁ]: i is a glide, not a second nucleus.
    # English oo [uː] and ea [eɪ] (human + AI 2026-10-02): boo·gie, Boo·lo·vi, stea·ku.
    ('boogie', 'oo'),
    ('bool', 'oo'),
    ('steak', 'ea'),
    # blind3000b (operator 2026-10-03): seiz·mic·ká, Hae·re·ti·ce.
    ('seizm', 'ei'),
    ('haeret', 'ae'),
    # blind3000c (operator 2026-10-04): ley·den·ská, Var·leym.
    ('leyden', 'ey'), ('varley', 'ey'),
    ('kalei', 'ei'),  # ka·lei·do·skop (blind4000f, operator 2026-10-08)
)
_LEXICAL_FALLING_NUCLEI = frozenset(pair for _, pair in _LEXICAL_FALLING_DIPHTHONGS)
_LEXICAL_FOREIGN_CONSONANT_GRAPHEMES = (
    ('pullman', 'll'),
    # One consonant each, read before the Slovak ending (human + AI 2026-10-02):
    # Ra·shi, Bi·scho·fo·vých, and the silent gh of Brigh·ta.
    ('rashi', 'sh'),
    ('bischof', 'sch'),
    ('bright', 'gh'),
    ('hack', 'ck'),  # English ck is one k: ha·cko·va·nia (blind3000c, operator 2026-10-04)
)
_LEXICAL_FOREIGN_SILENT_FINAL_E = frozenset({'voltaire', 'beauce'})

#: Written vowel graphemes, including the ones that are not phonological
#: diphthongs (ô is written as one grapheme; au, eu, ou are read as one).
_VOWEL_LIKE = (
    ALL_VOWELS | PRONOUNCED_FOREIGN_VOWELS | DIPHTHONGS | {'ô'}
    | _FALLING_DIPHTHONGS | _LEXICAL_FALLING_NUCLEI | {'eau'}
)

#: No Slovak syllable opens with more than three consonants (vzdych, štvrť).
_MAX_ONSET = 3

#: Stops, for the s + stop + consonant cluster after a syllabic r/l.
_STOPS_SK = frozenset('tkpbdg')


def breaks_after_stop(
    phonemes: list[str], nucleus: int, cluster: list[int]
) -> bool:
    """Whether an s + stop + consonant cluster after a syllabic r/l breaks
    after the stop: vrst·va, like krst·ná.

    Without this the one family splits two ways. The syllabic rule hands tv to
    the next syllable because tv opens Slovak words (tvár) and leaves t in the
    coda before tn because tn opens none; the mechanical point of PSP 2b falls
    after the s wherever no morpheme seam happens to lie further right. Either
    way vrs·tva stood beside krst·ná for no reason of the language. After a
    syllabic nucleus the stop closes it in both.

    *nucleus* and *cluster* are indices into *phonemes*: the nucleus that
    precedes the cluster, and the consonants standing between the two nuclei.
    """
    if phonemes[nucleus].lower() not in ('r', 'l'):
        return False
    if len(cluster) < 3:
        return False
    first, second = (phonemes[index].lower() for index in cluster[:2])
    return first == 's' and second in _STOPS_SK


def _resolve_hiatus(word: str, phonemes: list[str]) -> list[str]:
    """Resolve written i-vowel sequences as one nucleus or as a hiatus.

    Slovak spelling writes the diphthongs ia, ie, iu exactly like the hiatus of
    a learned loan, and the difference is etymological rather than phonotactic
    (pia·tok but Má·ri·a). Two environments are decidable without a lexicon:

    * ``-ium`` in absolute final position — no native Slovak ending has this
      shape, so the i is always a separate nucleus (akvá·ri·um, štú·di·um);
    * learned final ``-iakum``, whose ``i`` and ``a`` are separate nuclei;
    * the learned ``miliard-`` family, whose ``i`` and ``a`` are separate nuclei;
    * instrumental plural ``-ciami``, where ``-ami`` begins after the ``i``;
    * a diphthong standing after a long syllable and one of
      :data:`_HIATUS_TRIGGERS` — the rhythmic law bars a native diphthong there,
      so the word is a loan and the sequence is bisyllabic (Á·zi·a, bio·ló·gi·a).

    Everything else is left alone; a diphthong after a short syllable, or after a
    palatalizing consonant, stays one nucleus.
    """
    out: list[str] = []
    lexical_ient_diphthong = word.casefold().startswith(_LEXICAL_RISING_DIPHTHONG_STEMS)
    last = len(phonemes) - 1
    for i, ph in enumerate(phonemes):
        if ph in ('ia', 'ie', 'iu'):
            latin_neuter = ph == 'iu' and i == last - 1 and phonemes[last] == 'm'
            preceding = next(
                (p for p in reversed(phonemes[:i]) if p in _NUCLEI),
                None,
            )
            after_long = (
                preceding in _LONG_NUCLEI
                and i > 0
                and phonemes[i - 1] in _HIATUS_TRIGGERS
            )
            learned_iakum = (
                ph == 'ia'
                and phonemes[i + 1:] == ['k', 'u', 'm']
            )
            learned_milliard = (
                ph == 'ia'
                and phonemes[max(0, i - 3):i] == ['m', 'i', 'l']
                and phonemes[i + 1:i + 3] == ['r', 'd']
            )
            # diskusiami follows si·tu·á·ci·a·mi (blind3000d, operator 2026-10-05);
            # misiami and dimenziami likewise (operator 2026-10-06).
            cia_instrumental = (
                ph == 'ia'
                and i > 0
                and (
                    phonemes[i - 1] == 'c'
                    or word.casefold() in ('diskusiami', 'misiami', 'dimenziami')
                )
                and phonemes[i + 1:] == ['m', 'i']
                and 'srdci' not in word.casefold()  # srd·cia·mi (blind3000d)
            )
            # Ni·a·ga·ra is read ni-a- (blind4000g, operator 2026-10-08).
            learned_niagar = ph == 'ia' and i == 1 and word.casefold().startswith('niagar')
            # en·tu·zi·az·mus and ka·ri·e·riz·mus like ka·ri·é·ra (blind4000h,
            # operator 2026-10-09).
            learned_entuziazm = (
                (ph == 'ia' and 'entuzia' in word.casefold())
                or (ph == 'ie' and 'karier' in word.casefold())
                # di·a·dém, va·ri·e·té like Ni·a·ga·ra (blind4000i, operator 2026-10-09).
                or (ph == 'ia' and word.casefold().startswith('diadém'))
                or (ph == 'ie' and word.casefold().startswith('varieté'))
            )
            learned_ient = (
                ph == 'ie'
                and phonemes[i + 1:i + 3] == ['n', 't']
                and not lexical_ient_diphthong
            )
            native_ieho = ph == 'ie' and phonemes[i + 1:] == ['h', 'o']
            # múdrieť is native: zmúd·rie·te, zmúd·rieť (blind3000e, operator 2026-10-06).
            native_mudriet = ph == 'ie' and 'múdr' in word.casefold()
            native_kien = (
                ph == 'ie' and i > 0 and phonemes[i - 1] == 'k'
                and phonemes[i + 1:i + 2] == ['n']
            )
            # The native -iac- participle of -iť verbs keeps its diphthong
            # after a long root too: žia·riac, bú·ria·ce, ví·ria·ce, mie·riac
            # (blind3000b, operator 2026-10-03).
            active_ziar_participle = (
                ph == 'ia'
                and ''.join(phonemes[i + 1:])
                in {f'c{ending}' for ending in _ACTIVE_PARTICIPLE_INFLECTIONS}
            )
            if (
                not (native_ieho or native_mudriet or native_kien or active_ziar_participle)
                and (
                    latin_neuter or after_long or learned_iakum
                    or learned_milliard or cia_instrumental or learned_ient
                    or learned_niagar or learned_entuziazm
                )
            ):
                out.extend([ph[0], ph[1]])
                continue
        out.append(ph)
    return out


def _merge_latin_qu(phonemes: list[str]) -> list[str]:
    """Read qu as one onset grapheme: a·li·quid, not a·li·qu·id.

    Slovak writes the sound as kv and keeps qu only in unassimilated Latin,
    where the u is never a nucleus of its own.
    """
    if 'q' not in phonemes:
        return phonemes
    out: list[str] = []
    skip = False
    for i, ph in enumerate(phonemes):
        if skip:
            skip = False
            continue
        if ph == 'q' and i + 1 < len(phonemes) and phonemes[i + 1] == 'u':
            out.append('qu')
            skip = True
        else:
            out.append(ph)
    return out


def phoneme_layout(word: str) -> tuple[list[str], list[int], list[int]]:
    """Return the phonemes of *word*, their character offsets, and the indices
    of those that carry a syllable nucleus.

    The three lists are what any layer above needs in order to talk about
    positions in the original string: the phonemes never split a digraph or a
    diphthong, and the offsets are exact because every transformation here
    preserves the spelling.

    >>> phoneme_layout("dcéra")
    (['d', 'c', 'é', 'r', 'a'], [0, 1, 2, 3, 4], [2, 4])
    """
    phonemes = _phonemes(word)
    offsets, pos = [], 0
    for phoneme in phonemes:
        offsets.append(pos)
        pos += len(phoneme)
    return phonemes, offsets, _word_nuclei(word, phonemes)


def _seam_offsets(word: str) -> frozenset[int]:
    """Character offsets in *word* at which a morpheme unit begins."""
    offsets, position = set(), 0
    for part in get_morpheme_parts(word)[:-1]:
        position += len(part)
        offsets.add(position)
    return frozenset(offsets)


def _merge_falling_diphthongs(word: str, phonemes: list[str]) -> list[str]:
    """Read falling vowel groups as one nucleus where pronunciation supports it.

    Two adjacent vowel letters are not by themselves two syllables (PSP §4.4).
    Slovak writes these three both ways: as one nucleus in a loan or in the
    instrumental (pau·za, pneu·ma·ti·ka, ru·kou) and as two across a seam
    (po|učiť, zne|užiť, tro|j·uholník). The morphology decides, so the seams are
    taken from :func:`get_morpheme_parts` and the sequence is merged everywhere
    else; the Latin endings of :data:`_LATIN_HIATUS_TAILS` are the one hiatus no
    seam marks.
    """
    wl = word.lower()
    falling_diphthongs = _FALLING_DIPHTHONGS | {
        pair for stem, pair in _LEXICAL_FALLING_DIPHTHONGS if wl.startswith(stem)
    }
    if not any(pair in wl for pair in falling_diphthongs):
        return phonemes

    seams = _seam_offsets(word)
    out: list[str] = []
    offset = index = 0
    while index < len(phonemes):
        phoneme = phonemes[index]
        following = phonemes[index + 1] if index + 1 < len(phonemes) else ''
        pair = phoneme + following
        # French eau is one vowel [o] (Bu·reau, Cha·teau); Slovak has it only
        # after a prefix (ne|autorizovaný), which keeps it apart.
        if (
            phonemes[index:index + 3] == ['e', 'a', 'u']
            and offset + 1 not in seams
            and offset + 2 not in seams
            and wl[:offset + 1] not in _PREFIXES
        ):
            out.append('eau')
            offset += 3
            index += 3
            continue
        if (
            pair in falling_diphthongs
            and (
                pair != 'ai'
                or phonemes[index + 2:index + 3] == ['l']
                or (wl.startswith('hait') and offset == 1)
                or (wl.startswith('novocain') and offset == 5)
                or (wl.startswith('ptolemai') and offset == 6)
                or (wl.startswith('voltai') and offset == 4)
            )
            and offset + len(phoneme) not in seams
            and not wl.endswith(_LATIN_HIATUS_TAILS, offset)
            and not (
                pair == 'eu'
                and any(
                    wl.startswith(stem) and offset == hiatus_offset
                    for stem, hiatus_offset in _LEXICAL_FALLING_HIATUS
                )
            )
        ):
            out.append(pair)
            offset += len(pair)
            index += 2
            continue
        out.append(phoneme)
        offset += len(phoneme)
        index += 1
    return out


def _phonemes(word: str) -> list[str]:
    phonemes = _merge_latin_qu(_resolve_hiatus(word, split_into_phonemes(word)))
    wl = word.casefold()
    candidates = [
        *((stem, grapheme, False) for stem, grapheme in _LEXICAL_RISING_HIATUS),
        *((stem, grapheme, True) for stem, grapheme in _LEXICAL_INITIAL_RISING_HIATUS),
    ]
    for stem, grapheme, initial_only in candidates:
        # Anywhere in the word, so compounds such as svetlofialovo and
        # tmavofialovomodrej keep the hiatus too.
        start = wl.find(stem)
        if start < 0 or (initial_only and start > 0):
            continue
        target = start + stem.index(grapheme)
        offset = 0
        for index, phoneme in enumerate(phonemes):
            if offset == target and phoneme == grapheme:
                phonemes[index:index + 1] = grapheme
                break
            offset += len(phoneme)
    part_hiatus = _LEXICAL_RISING_HIATUS_PARTS.get(wl)
    if part_hiatus in phonemes:
        index = phonemes.index(part_hiatus)
        phonemes[index:index + 1] = part_hiatus
    for stem, grapheme in _LEXICAL_FOREIGN_CONSONANT_GRAPHEMES:
        if wl.startswith(stem):
            # The grapheme may span several phonemes (s + ch in sch).
            offset = 0
            for index, phoneme in enumerate(phonemes):
                if offset == stem.index(grapheme):
                    run, end = '', index
                    while len(run) < len(grapheme):
                        run += phonemes[end]
                        end += 1
                    if run == grapheme:
                        phonemes[index:end] = [grapheme]
                    break
                offset += len(phoneme)
    if wl in _LEXICAL_FOREIGN_SILENT_FINAL_E and phonemes[-1] == 'e':
        phonemes[-2:] = [''.join(phonemes[-2:])]
    return _merge_falling_diphthongs(word, phonemes)


def _nuclei(phonemes: list[str]) -> list[int]:
    n = len(phonemes)

    def is_nucleus(idx: int) -> bool:
        ph = phonemes[idx]
        if ph in _VOWEL_LIKE or ph in ('ŕ', 'ĺ'):
            return True
        if ph in ('r', 'l'):
            # Short r and l are nuclei only where no vowel can be one: between
            # consonants, as in vlk and prst. At the end of a word they are the
            # coda of the syllable before — An·na·mierl, not An·na·mie·rl.
            prev_ok = idx == 0 or phonemes[idx - 1] not in _VOWEL_LIKE
            next_ok = idx < n - 1 and phonemes[idx + 1] not in _VOWEL_LIKE
            return prev_ok and next_ok
        return False

    return [i for i in range(n) if is_nucleus(i)]


def _word_nuclei(word: str, phonemes: list[str]) -> list[int]:
    nuclei = _nuclei(phonemes)
    if word.casefold().startswith((*_NONSYLLABIC_INITIAL_R_ROOTS, 'lst', 'lž', 'ln', 'lh')) and nuclei[:1] == [0]:
        return nuclei[1:]
    return nuclei


def _syllabify_simple(word: str) -> list[str]:
    """Core syllabification without prefix awareness."""
    phonemes = _phonemes(word)
    n = len(phonemes)
    nuclei = _word_nuclei(word, phonemes)

    if not nuclei:
        return [word]

    def _best_split(cons_indices: list[int]) -> int:
        """Return the index at which the next syllable's onset begins.

        The onset is the longest run of the cluster that can open a Slovak word
        — it rises in sonority and is attested word-initially. Everything to its
        left closes the syllable before. A single intervocalic consonant is
        always an onset; a cluster that cannot rise (mat·ka, ses·tra, ag·rip·pa)
        gives up all but its last consonant. Explicit morpheme boundaries are
        handled before this phonotactic fallback.
        """
        for size in range(min(_MAX_ONSET, len(cons_indices)), 1, -1):
            cluster = native_spelling(''.join(phonemes[i] for i in cons_indices[-size:]))
            if cluster in ONSET_CLUSTERS:
                return cons_indices[-size]
        return cons_indices[-1]

    # Build syllable boundaries: each boundary is the index where a new syllable starts
    # Initial consonants before first nucleus belong to first syllable
    boundaries = [0]

    for k in range(len(nuclei) - 1):
        nuc_a = nuclei[k]
        nuc_b = nuclei[k + 1]
        # Consonants between nucleus A and nucleus B: indices nuc_a+1 .. nuc_b-1
        consonants_between = list(range(nuc_a + 1, nuc_b))
        if not consonants_between:
            # Two nuclei adjacent (adjacent vowels — next nucleus starts new syllable)
            boundaries.append(nuc_b)
        else:
            if breaks_after_stop(phonemes, nuc_a, consonants_between):
                boundaries.append(consonants_between[2])
            else:
                boundaries.append(_best_split(consonants_between))

    # Build syllables from boundaries; last syllable runs to end of word (includes trailing consonants)
    syllables = []
    for idx, start in enumerate(boundaries):
        end = boundaries[idx + 1] if idx + 1 < len(boundaries) else n
        syl = ''.join(phonemes[start:end])
        if syl:
            syllables.append(syl)

    return syllables if syllables else [word]
