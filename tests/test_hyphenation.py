# SPDX-FileCopyrightText: 2026 Peter Bezemek
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Golden cases for syllabification and typographic hyphenation."""

import sqlite3
from pathlib import Path

import pytest

from slabika import (
    break_points,
    divisions,
    hyphenate,
    is_vowel,
    split_into_phonemes,
    syllables as get_syllables,
)
from slabika.syllabify import UnsupportedSpellingError
from slabika.review.tex_patterns import break_points as tex_break_points
from slabika.review.tex_patterns import load_tex
from tools.liang_experiment import (
    _exception_words,
    write_tex_patterns,
    cardinal_parts,
    cardinal_word,
    generate_numeral_training_words,
    load_words,
)


def test_slovak_hyphenation_golden_cases():
    expected = {
        "Prekladateľský": "Pre·kla·da·teľ·ský",
        "rozdeľovanie": "roz·de·ľo·va·nie",
        "podzemie": "pod·ze·mie",
        "zemepisný": "ze·me·pis·ný",
        "pastva": "pas·tva",
        "priateľstvo": "pria·teľ·stvo",
        "trojuholník": "troj·uhol·ník",
        "viacfarebný": "viac·fa·reb·ný",
        "MODLOSLUŽOBNÍČKA": "MOD·LO·SLU·ŽOB·NÍČ·KA",
        "stredoamerický": "stre·do·ame·ric·ký",
        "pohľad": "po·hľad",
        "pakľúč": "pa·kľúč",
        "pakľúčov": "pa·kľú·čov",
        "parafráza": "pa·ra·frá·za",
        "parafrázované": "pa·ra·frá·zo·va·né",
        "paragraf": "pa·ra·graf",
        "paragrafoch": "pa·ra·gra·foch",
        "pohľadom": "po·hľa·dom",
        "pohľady": "po·hľa·dy",
        "Opatrnosť": "Opa·tr·nosť",
        "krátkosti": "krát·kos·ti",
        "krátkostí": "krát·kos·tí",
        "krátkozraký": "krát·ko·zra·ký",
        "dôkladne": "dô·klad·ne",
        "ohrada": "ohra·da",
        "ohradený": "ohra·de·ný",
        "ohradzovať": "ohra·dzo·vať",
        "ohradným": "ohrad·ným",
        "ohraničený": "ohra·ni·če·ný",
        "neohraničený": "ne·ohra·ni·če·ný",
        "ohrádka": "ohrád·ka",
        "ohrádzať": "ohrá·dzať",
        "obohraných": "obo·hra·ných",
        "obohratá": "obo·hra·tá",
        "rozohrať": "ro·zo·hrať",
        "neohrabaný": "ne·ohra·ba·ný",
        "porkpie": "pork·pie",
        "pornograf": "por·no·graf",
        "pornografickej": "por·no·gra·fic·kej",
        "porisko": "po·ris·ko",
        "porota": "po·ro·ta",
        "Excelencia": "Ex·ce·len·cia",
        "Excelencie": "Ex·ce·len·cie",
        "Excelenciu": "Ex·ce·len·ciu",
        "najnešťastnejší": "naj·ne·šťast·nej·ší",
        "najprostejšiu": "naj·pros·tej·šiu",
        "najistejšiu": "naj·is·tej·šiu",
        "neurológ": "neu·ro·lóg",
        "neurológovia": "neu·ro·ló·go·via",
        "neukrátené": "ne·ukrá·te·né",
        "úkryt": "úkryt",
        "samozrejme": "sa·mo·zrej·me",
        "afrodiziakum": "af·ro·di·zi·a·kum",
        "akciami": "ak·ci·a·mi",
        "funkciami": "funk·ci·a·mi",
        "licenciami": "li·cen·ci·a·mi",
        "klientka": "klient·ka",
        "koeficientom": "ko·e·fi·ci·en·tom",
        "kocúrieho": "ko·cú·rie·ho",
        "Kazaština": "Ka·zaš·ti·na",
        "Malgaština": "Mal·gaš·ti·na",
        "francúzština": "fran·cúz·šti·na",
        "koliesko": "ko·lies·ko",
        "laoský": "la·o·ský",
        "koktailový": "kok·tai·lo·vý",
        "detail": "de·tail",
        "naivný": "na·iv·ný",
        "aeronauti": "ae·ro·nau·ti",
        "aeronautika": "ae·ro·nau·ti·ka",
        "aleutskí": "ale·ut·skí",
        "aleutských": "ale·ut·ských",
        "naučiť": "na·učiť",
        "nautešujú": "na·ute·šu·jú",
        "arciposlami": "ar·ci·pos·la·mi",
        "arciposlovia": "ar·ci·pos·lo·via",
        "mahagónovohneda": "ma·ha·gó·no·vo·hne·da",
        "mastnoksichtej": "mast·no·ksich·tej",
    }

    assert {word: hyphenate(word) for word in expected} == expected


def test_readme_morphology_tables_match_current_engine():
    root = Path(__file__).resolve().parents[1]
    for filename in ("README.md", "README.sk.md"):
        rows = []
        for line in (root / filename).read_text(encoding="utf-8").splitlines():
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if len(cells) == 5 and " + " in cells[2]:
                rows.append((cells[1].strip("`"), cells[4].strip("`")))

        assert len(rows) == 21
        assert {word: hyphenate(word) for word, _ in rows} == dict(rows)


def test_client_and_patient_keep_codified_diphthongal_ie():
    expected = {
        "klient": "klient",
        "klienta": "klien·ta",
        "klientka": "klient·ka",
        "klientov": "klien·tov",
        "pacient": "pa·cient",
        "pacienta": "pa·cien·ta",
        "pacientka": "pa·cient·ka",
        "pacientov": "pa·cien·tov",
        "koeficientom": "ko·e·fi·ci·en·tom",
        "preorientovanie": "pre·ori·en·to·va·nie",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_pokrytectvo_prefers_the_agent_noun_seam_and_keeps_the_variant():
    assert hyphenate("pokrytectvo") == "po·kry·tec·tvo"
    assert hyphenate("pokrytectvo", all_points=True) == "po·kry·te·c·tvo"
    assert hyphenate("pokrytectvom") == "po·kry·tec·tvom"
    assert hyphenate("pokrytectvom", all_points=True) == "po·kry·te·c·tvom"


def test_aleut_hiatus_does_not_split_later_ou_endings():
    assert get_syllables("aleutskí") == ["a", "le", "ut", "skí"]
    assert get_syllables("Aleutkou") == ["a", "le", "ut", "kou"]


def test_u_prefix_keeps_the_kryt_root_cluster_intact():
    expected = {
        "ukryť": "ukryť",
        "ukrytú": "ukry·tú",
        "ukrytý": "ukry·tý",
        "ukrývať": "ukrý·vať",
        "ukrývali": "ukrý·va·li",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("úkrytu") == "úkry·tu"
    assert hyphenate("krytý") == "kry·tý"


def test_pra_lookalikes_keep_lexical_stems_and_true_prefix_contrasts():
    expected = {
        "prachmi": "prach·mi",
        "prahla": "prah·la",
        "prahli": "prah·li",
        "prahlo": "prah·lo",
        "prakmi": "prak·mi",
        "prašná": "praš·ná",
        "prašteným": "praš·te·ným",
        "praštiť": "praš·tiť",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("prahistorický") == "pra·his·to·ric·ký"
    assert hyphenate("prakmeň") == "pra·kmeň"
    assert hyphenate("prakrajania") == "pra·kra·ja·nia"
    assert hyphenate("praskali") == "pras·ka·li"
    assert hyphenate("prašpecifické") == "pra·špe·ci·fic·ké"


def test_attested_bd_onset_licenses_real_prefix_boundaries():
    expected = {
        "prebdel": "pre·bdel",
        "prebdela": "pre·bde·la",
        "prebdená": "pre·bde·ná",
        "prebdieť": "pre·bdieť",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_prazd_family_keeps_suffix_and_compound_seams():
    expected = {
        "prázdna": "prázd·na",
        "prázdneho": "prázd·ne·ho",
        "zaneprázdnená": "za·ne·prázd·ne·ná",
        "zaneprázdnenosti": "za·ne·prázd·ne·nos·ti",
        "prázdny": "prázd·ny",
        "prázdnymi": "prázd·ny·mi",
        "prázdnohlaví": "prázd·no·hla·ví",
        "prázdnosť": "prázd·nosť",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_reviewed_rmss_families_follow_psp_morpheme_evidence():
    expected = {
        "halapartne": "ha·la·par·tne",
        "halapartňami": "ha·la·par·tňa·mi",
        "halapartníci": "ha·la·part·ní·ci",
        "najprospešnejšie": "naj·pro·speš·nej·šie",
        "nepozostáva": "ne·po·zo·stá·va",
        "nepozostávajú": "ne·po·zo·stá·va·jú",
        "nepozostávali": "ne·po·zo·stá·va·li",
        "neprospech": "ne·pro·spech",
        "nevyprázdni": "ne·vy·prázd·ni",
        "poloprázdna": "po·lo·prázd·na",
        "ľudoprázdna": "ľu·do·prázd·na",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_oneskor_family_keeps_the_documented_o_ne_skor_seams():
    expected = {
        "oneskorenej": "one·sko·re·nej",
        "oneskorenia": "one·sko·re·nia",
        "oneskorenom": "one·sko·re·nom",
        "oneskorenou": "one·sko·re·nou",
        "oneskorené": "one·sko·re·né",
        "oneskorený": "one·sko·re·ný",
        "oneskorených": "one·sko·re·ných",
        "oneskoril": "one·sko·ril",
        "oneskorila": "one·sko·ri·la",
        "oneskoriť": "one·sko·riť",
        "oneskorenie": "one·sko·re·nie",
        "oneskorenosť": "one·sko·re·nosť",
        "oneskorievať": "one·sko·rie·vať",
        "oneskorovať": "one·sko·ro·vať",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("onehdy") == "oneh·dy"
    assert hyphenate("onen") == "onen"
    assert break_points("oneskorenie", contextual=True) == [1, 3, 6, 8]


def test_rmss_root_conflicts_are_independently_decided_by_psp():
    expected = {
        "doktor": "dok·tor",
        "doktorský": "dok·tor·ský",
        "Doktrína": "Dok·trí·na",
        "doktrinálne": "dok·tri·nál·ne",
        "poloprázdny": "po·lo·prázd·ny",
        "prázdniny": "práz·dni·ny",
        "prázdninový": "práz·dni·no·vý",
        "zostra": "zos·tra",
        "povrázok": "pov·rá·zok",
        "transcendentný": "tran·scen·dent·ný",
        "transcendentálne": "tran·scen·den·tál·ne",
        "transcendentálny": "tran·scen·den·tál·ny",
        "súkromie": "súk·ro·mie",
        "súkromne": "súk·rom·ne",
        "súkromník": "súk·rom·ník",
        "súkromný": "súk·rom·ný",
        "poklad": "po·klad",
        "pokladník": "po·klad·ník",
        "potmehúdsky": "pot·me·húd·sky",
        "prestíž": "pres·tíž",
        "prestížny": "pres·tíž·ny",
        "doska": "dos·ka",
        "halapartňa": "ha·la·par·tňa",
        "Haitská": "Hait·ská",
        "nektár": "nek·tár",
        "poklop": "po·klop",
        "pokrový": "pok·ro·vý",
        "krídlo": "kríd·lo",
    }
    assert {word: hyphenate(word) for word in expected} == expected

    true_prefixes = {
        "doskočiť": "do·sko·čiť",
        "doskákal": "do·ská·kal",
        "pokladať": "po·kla·dať",
        "poklopal": "po·klo·pal",
        "pokropiť": "po·kro·piť",
        "zostrelil": "zo·stre·lil",
    }
    assert {word: hyphenate(word) for word in true_prefixes} == true_prefixes


def test_pa_prefix_is_limited_to_the_pakluc_family():
    assert hyphenate("pakľúč") == "pa·kľúč"
    assert hyphenate("pakľúčov") == "pa·kľú·čov"
    assert hyphenate("pahreba") == "pah·re·ba"


def test_para_prefix_is_limited_to_known_families():
    assert hyphenate("paragraf") == "pa·ra·graf"
    assert hyphenate("paragrafov") == "pa·ra·gra·fov"
    assert hyphenate("parafráza") == "pa·ra·frá·za"
    assert hyphenate("paradajka") == "pa·ra·daj·ka"
    assert hyphenate("parazit") == "pa·ra·zit"


def test_pri_prefix_is_recognised_in_the_stup_and_krat_families():
    assert hyphenate("prístup") == "prí·stup"
    assert hyphenate("neprístupný") == "ne·prí·stup·ný"
    assert hyphenate("príkratko") == "prí·krat·ko"


def test_prost_short_comparative_is_not_misread_as_pro_prefix():
    assert hyphenate("prostší") == "prost·ší"
    assert hyphenate("najprostšia") == "naj·prost·šia"


def test_superlatives_keep_the_naj_prefix_and_compound_stem_seams():
    assert hyphenate("najranejší") == "naj·ra·nej·ší"
    assert hyphenate("najprvotriednejšieho") == "naj·pr·vo·tried·nej·šie·ho"


def test_lengthened_na_and_za_prefixes_keep_lexical_root_seams():
    expected = {
        "náklad": "ná·klad",
        "nákladnými": "ná·klad·ný·mi",
        "náklaďákov": "ná·kla·ďá·kov",
        "náklaďáku": "ná·kla·ďá·ku",
        "náklaďáky": "ná·kla·ďá·ky",
        "nástup": "ná·stup",
        "nástupníctvo": "ná·stup·níc·tvo",
        "prazáklad": "pra·zá·klad",
        "základňa": "zá·klad·ňa",
        "zástup": "zá·stup",
        "zástupcovia": "zá·stup·co·via",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_discovered_stup_families_keep_their_morpheme_seams():
    expected = {
        "priestupok": "prie·stu·pok",
        "rozostupovanie": "ro·zo·stu·po·va·nie",
        "sprístupniť": "sprí·stup·niť",
        "nesprístupnená": "ne·sprí·stup·ne·ná",
        "novonastupujúci": "no·vo·na·stu·pu·jú·ci",
        "rovnostupňové": "rov·no·stup·ňo·vé",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("vstupovať") == "vstu·po·vať"
    assert hyphenate("ustupovať") == "ustu·po·vať"


def test_discovered_plat_families_keep_their_morpheme_seams():
    expected = {
        "príplatok": "prí·pla·tok",
        "záplata": "zá·pla·ta",
        "právoplatný": "prá·vo·plat·ný",
        "neprávoplatnými": "ne·prá·vo·plat·ný·mi",
        "plnoplatný": "pl·no·plat·ný",
        "spoplatnené": "spo·plat·ne·né",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("splatil") == "spla·til"
    assert hyphenate("oplatí") == "opla·tí"


def test_second_discovered_family_batch_keeps_only_clear_seams():
    expected = {
        "všestredové": "vše·stre·do·vé",
        "plnoprávny": "pl·no·práv·ny",
        "prirodzenoprávna": "pri·ro·dze·no·práv·na",
        "rovnoprávnosť": "rov·no·práv·nosť",
        "svetskoprávne": "svet·sko·práv·ne",
        "nevychladlo": "ne·vy·chlad·lo",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("sprostredkovanie") == "spro·stred·ko·va·nie"
    assert hyphenate("ústredný") == "ústred·ný"
    assert hyphenate("umierať") == "umie·rať"
    assert hyphenate("oklamal") == "okla·mal"
    assert hyphenate("sklamal") == "skla·mal"
    assert hyphenate("správny") == "správ·ny"
    assert hyphenate("ochladenie") == "ochla·de·nie"
    assert hyphenate("schladenie") == "schla·de·nie"
    # Frozen here as svet·loch·lad·ne while the compound seam was invisible to
    # the engine; the operator corrected the form to svet·lo·chlad·ne on
    # 2026-09-11, and the generated inventory now finds that seam.
    assert hyphenate("svetlochladne") == "svet·lo·chlad·ne"


def test_stred_family_keeps_the_documented_root_seams():
    expected = {
        "prostredie": "pro·stre·die",  # blind1000 v5, approved 2026-10-01
        "prostrediu": "pro·stre·diu",
        "prostredníctvo": "pro·stred·níc·tvo",
        "sprostredkovanie": "spro·stred·ko·va·nie",
        "nesprostredkuje": "ne·spro·stred·ku·je",
        "ústredia": "ústre·dia",
        "ústredný": "ústred·ný",
        "praústrednou": "pra·ústred·nou",
        "uprostred": "upro·stred",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("najbezprostrednejšia") == "naj·bez·pro·stred·nej·šia"
    assert hyphenate("všestredové") == "vše·stre·do·vé"
    assert hyphenate("stredoeurópania") == "stre·do·eu·ró·pa·nia"


def test_linguistic_compound_seams_beat_the_consonant_count():
    # Section 3.4: a compound divides at its seam, and the linking vowel stays
    # with the first part. Without the seam, section 4.2 would cut the cluster
    # in half and hide the member the reader recognises (slo·vot·vor·ný).
    expected = {
        "slovotvorný": "slo·vo·tvor·ný",
        "slovotvorba": "slo·vo·tvor·ba",
        "slabikotvorný": "sla·bi·ko·tvor·ný",
        "slabikotvorných": "sla·bi·ko·tvor·ných",
        "mnohoslabičný": "mno·ho·sla·bič·ný",
        "mnohoslabičnými": "mno·ho·sla·bič·ný·mi",
        "ortografia": "or·to·gra·fia",
        "ortografický": "or·to·gra·fic·ký",
        "ortodoxný": "or·to·dox·ný",
        "ortopéd": "or·to·péd",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # The seam is cited, not guessed: -ový is a suffix and -ami an ending, so
    # neither licenses a compositional break, and ortuť is no compound at all.
    assert hyphenate("slabikový") == "sla·bi·ko·vý"
    assert hyphenate("slabikovými") == "sla·bi·ko·vý·mi"
    assert hyphenate("slovami") == "slo·va·mi"
    assert hyphenate("slovník") == "slov·ník"
    assert hyphenate("mnohý") == "mno·hý"
    assert hyphenate("ortuť") == "or·tuť"
    # Operator 2026-10-03: di·ak·ri·ti·ka replaces the earlier dia-|krit- seam.
    # This is a lexical family, not a productive first member.
    assert hyphenate("diakritika") == "di·ak·ri·ti·ka"
    assert hyphenate("dialekt") == "dia·lekt"


def test_generated_inventory_divides_compounds_nobody_typed_in():
    # The seam comes from the lexicon (tools/build_composita.py), not from a
    # hand-written list, so it is found in words the list never named.
    expected = {
        "samostatný": "sa·mo·stat·ný",
        "samostatne": "sa·mo·stat·ne",
        "samostatnosti": "sa·mo·stat·nos·ti",
        "samospokojnosti": "sa·mo·spo·koj·nos·ti",
        "samovrah": "sa·mo·vrah",
        "tmavovlasý": "tma·vo·vla·sý",
        "tmavovláska": "tma·vo·vlás·ka",
        "medenoblond": "me·de·no·blond",
        "platinovoblond": "pla·ti·no·vo·blond",
        "bojachtivý": "bo·ja·chti·vý",
        "bylinožravec": "by·li·no·žra·vec",
        "hmyzožravec": "hmy·zo·žra·vec",
        "všežravec": "vše·žra·vec",
        "cestovaniachtiví": "ces·to·va·nia·chti·ví",
        "svetachtivý": "sve·ta·chti·vý",
        "svätostánok": "svä·to·stá·nok",
        "dennobdelé": "den·no·bde·lé",
        "žltochvost": "žl·to·chvost",
        "demograf": "de·mo·graf",
        "všadeprítomný": "vša·de·prí·tom·ný",
        "svetlochladne": "svet·lo·chlad·ne",
        "vysokofrekvenčný": "vy·so·ko·frek·venč·ný",
        "vysokokvalitný": "vy·so·ko·kva·lit·ný",
        "hlbokoznejúcu": "hl·bo·ko·zne·jú·cu",
        "vysokoznejúci": "vy·so·ko·zne·jú·ci",
        "samožiariace": "sa·mo·žia·ria·ce",
        "svetložiariaci": "svet·lo·žia·ria·ci",
        "samovysvetľujúce": "sa·mo·vy·svet·ľu·jú·ce",
        "samozvaný": "sa·mo·zva·ný",
        "novopríchodzí": "no·vo·prí·cho·dzí",
        "novoscholastici": "no·vo·scho·las·ti·ci",
        "všetkoprenikajúca": "všet·ko·pre·ni·ka·jú·ca",
        "slepohlúpymi": "sle·po·hlú·py·mi",
        "veľkoknieža": "veľ·ko·knie·ža",
        "veľkoslužobník": "veľ·ko·slu·žob·ník",
        "vinobranie": "vi·no·bra·nie",
        "domobranec": "do·mo·bra·nec",
        "samostatnejšie": "sa·mo·stat·nej·šie",
        "najsamostatnejšia": "naj·sa·mo·stat·nej·šia",
        "svätostánku": "svä·to·stán·ku",
        "kyslotvárnych": "kys·lo·tvár·nych",
        "prdovzdorný": "pr·do·vzdor·ný",
        "hviezdoznalí": "hviez·do·zna·lí",
        "písmaznalí": "pís·ma·zna·lí",
        "svetaznalý": "sve·ta·zna·lý",
        "všeznalosti": "vše·zna·los·ti",
    }
    assert {word: hyphenate(word) for word in expected} == expected

    # What keeps the inventory from cutting everywhere. A cited first part --
    # a numeral or a borrowed prefixoid -- answers to the hand-written guards
    # and is not asked again, or minister would be mini|ster.
    assert hyphenate("ministrom") == "mi·nis·trom"
    assert hyphenate("roztriešti") == "roz·trieš·ti"
    # A bare adjective root is an ending in disguise: -val is the past tense.
    assert hyphenate("kormidloval") == "kor·mid·lo·val"
    # A proper name is no second member, or Brit would split celebrita.
    assert hyphenate("celebrite") == "ce·leb·ri·te"
    # A second member that opens with a prefix of its own is not one.
    assert hyphenate("staroosvedčenými") == "sta·ro·os·ved·če·ný·mi"
    assert hyphenate("mimoriadnych") == "mi·mo·riad·nych"
    assert hyphenate("dotvára") == "do·tvá·ra"
    assert hyphenate("navzdory") == "na·vzdo·ry"


def test_corpus_derived_inventory_finds_seams_the_lexicon_alone_missed():
    # The second witness in tools/build_composita.py is the project's own
    # corpus, read as surface forms. These divide because the corpus attests
    # the paradigm of the second member, not because anyone listed the word.
    expected = {
        "vetroplacha": "vet·ro·pla·cha",
        "vetroplachým": "vet·ro·pla·chým",
        "človekostroje": "člo·ve·ko·stro·je",
        "názvoslovie": "náz·vo·slo·vie",
        "múdrosloví": "múd·ro·slo·ví",
        "Vševšehomíra": "Vše·vše·ho·mí·ra",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_corpus_derived_first_members_do_not_cut_the_verb_suffix():
    # -ova- is a verb-forming suffix that ends in the same -o- a linking vowel
    # does, so an inferred first member would read every -ovať paradigm as a
    # compound. A cited or native stem is exempt: samovar is one.
    assert hyphenate("rezervovalo") == "re·zer·vo·va·lo"
    assert hyphenate("talentovanosť") == "ta·len·to·va·nosť"
    assert hyphenate("samovar") == "sa·mo·var"
    # Homographs the corpus evidence cannot settle are refused by name: oslo-
    # is a first member of osla, and osloviť has a prefix instead.
    assert hyphenate("oslovila") == "oslo·vi·la"
    assert hyphenate("našetrené") == "na·šet·re·né"
    # škár is the genitive plural of škára, not a lemma that heads a compound.
    assert hyphenate("svätoškársku") == "svä·toš·kár·sku"


def test_snk_free_inventory_preserves_reviewed_families():
    assert hyphenate("vysokošľachtický") == "vy·so·ko·šľach·tic·ký"
    assert hyphenate("sankcionovaného") == "sank·ci·o·no·va·né·ho"


def test_reviewed_derivatives_keep_their_established_stem_boundary():
    expected = {
        "starostlivejšie": "sta·rost·li·vej·šie",
        "starostlivosťou": "sta·rost·li·vos·ťou",
        "najstarostlivejších": "naj·sta·rost·li·vej·ších",
        "vrchnostenskú": "vrch·nos·ten·skú",
        "zosvetšteného": "zo·svet·šte·né·ho",
        "odľudštených": "od·ľud·šte·ných",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("najúzkostlivejšie") == "naj·úz·kost·li·vej·šie"
    assert hyphenate("najjednotlivejších") == "naj·jed·not·li·vej·ších"
    assert hyphenate("rostlivejšie") == "ros·tli·vej·šie"


def test_next_reviewed_batch_keeps_clear_stems_and_compound_seams():
    expected = {
        "biliardtina": "bi·liard·ti·na",
        "biliardtinu": "bi·liard·ti·nu",
        "bohvieakej": "boh·vie·akej",
        "bohvieaký": "boh·vie·aký",
        "Kvetoslavov": "Kve·to·sla·vov",
        "dvojizbový": "dvoj·iz·bo·vý",
        "lesklý": "lesk·lý",
        "mrštnosťou": "mršt·nos·ťou",
        "nazlostená": "na·zlos·te·ná",
        "Praveľkosvetového": "Pra·veľ·ko·sve·to·vé·ho",
        "samomluvu": "sa·mo·mlu·vu",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("bohviečo") == "boh·vie·čo"
    assert hyphenate("dvojitý") == "dvo·ji·tý"


def test_reviewed_prefix_seams_and_one_letter_syllabic_r():
    expected = {
        "doopekaj": "do·ope·kaj",
        "nadrie": "na·drie",
        "najneobyčajnejšie": "naj·ne·oby·čaj·nej·šie",
        "najneoceniteľnejšie": "naj·ne·oce·ni·teľ·nej·šie",
        "najneopísateľnejšie": "naj·ne·opí·sa·teľ·nej·šie",
        "najneotesanejšieho": "naj·ne·ote·sa·nej·šie·ho",
        "neexistoval": "ne·exis·to·val",
        "neočakávané": "ne·oča·ká·va·né",
        "reprodukuje": "re·pro·du·ku·je",
        "sedemmiestny": "se·dem·miest·ny",
        "zušľachtenejšie": "zu·šľach·te·nej·šie",
        "zušľachtiť": "zu·šľach·tiť",
        "rdúsenie": "rdú·se·nie",
        "rdúsite": "rdú·si·te",
        "rčenie": "rče·nie",
        "úhlavný": "úhlav·ný",
        "úhlavné": "úhlav·né",
        "úhlavného": "úhlav·né·ho",
        "úhlavnému": "úhlav·né·mu",
        "úhlavní": "úhlav·ní",
        "úhlavnom": "úhlav·nom",
        "úhlavných": "úhlav·ných",
        "úhlavným": "úhlav·ným",
        "úhlavnými": "úhlav·ný·mi",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("rdúsenie", contextual=True) == "r·dú·se·nie"
    assert hyphenate("rčenie", contextual=True) == "r·če·nie"


def test_third_discovered_family_batch_keeps_only_clear_seams():
    expected = {
        "formotvorné": "for·mo·tvor·né",
        "mierotvorný": "mie·ro·tvor·ný",
        "obrazotvornosť": "ob·ra·zo·tvor·nosť",
        "novotvorba": "no·vo·tvor·ba",
        "novovytvorený": "no·vo·vy·tvo·re·ný",
        "samovytvorený": "sa·mo·vy·tvo·re·ný",
        "spolutvorcami": "spo·lu·tvor·ca·mi",
        "prístav": "prí·stav",
        "novostavieb": "no·vo·sta·vieb",
        "novopostavený": "no·vo·po·sta·ve·ný",
        "vysokopostavený": "vy·so·ko·po·sta·ve·ný",
        "rovnoznačný": "rov·no·znač·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # o-|tvoriť (operator 2026-10-01, r3 §3.1): tv opens the base.
    assert hyphenate("otvorený") == "ot·vo·re·ný"
    assert hyphenate("pootvorený") == "po·ot·vo·re·ný"
    assert hyphenate("znovuotvorenie") == "zno·vu·ot·vo·re·nie"
    assert hyphenate("stvorený") == "stvo·re·ný"
    assert hyphenate("kosoštvorec") == "ko·so·štvo·rec"
    assert hyphenate("ústavný") == "ústav·ný"
    assert hyphenate("zástava") == "zá·sta·va"
    assert hyphenate("chvastavý") == "chvas·ta·vý"
    assert hyphenate("označený") == "ozna·če·ný"
    assert hyphenate("príznačný") == "príz·nač·ný"
    assert hyphenate("spred") == "spred"
    assert hyphenate("uhladený") == "uhla·de·ný"
    assert hyphenate("chladný") == "chlad·ný"


def test_fourth_discovered_family_batch_keeps_only_clear_seams():
    assert hyphenate("slovosled") == "slo·vo·sled"
    assert hyphenate("slovosledu") == "slo·vo·sle·du"
    assert hyphenate("spoluploditeľka") == "spo·lu·plo·di·teľ·ka"
    assert hyphenate("následok") == "ná·sle·dok"
    assert hyphenate("posledný") == "po·sled·ný"
    assert hyphenate("splodenie") == "splo·de·nie"
    assert hyphenate("oplodnenie") == "oplod·ne·nie"
    assert hyphenate("briadka") == "briad·ka"
    assert hyphenate("zriadenie") == "zria·de·nie"
    assert hyphenate("skrátenie") == "skrá·te·nie"
    assert hyphenate("opatrenie") == "opat·re·nie"
    assert hyphenate("patriarcha") == "pat·ri·ar·cha"


def test_fifth_discovered_family_batch_keeps_only_clear_seams():
    assert hyphenate("všestranný") == "vše·stran·ný"
    assert hyphenate("najvšestrannejšieho") == "naj·vše·stran·nej·šie·ho"
    assert hyphenate("prítvrdo") == "prí·tvr·do"
    assert hyphenate("priestranný") == "pries·tran·ný"  # blind3000c, operator 2026-10-04
    assert hyphenate("utvrdenie") == "utvr·de·nie"
    assert hyphenate("stvrdnutie") == "stvrd·nu·tie"
    assert hyphenate("pohľad") == "po·hľad"
    assert hyphenate("zrozumiteľný") == "zro·zu·mi·teľ·ný"


def test_sixth_discovered_family_batch_keeps_only_clear_seams():
    expected = {
        "samovládca": "sa·mo·vlád·ca",
        "spoluvládkyňa": "spo·lu·vlád·ky·ňa",
        "svetovláda": "sve·to·vlá·da",
        "veľkovládu": "veľ·ko·vlá·du",
        "vševládny": "vše·vlád·ny",
        "polobrat": "po·lo·brat",
        "spolubratia": "spo·lu·bra·tia",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("ovládanie") == "ovlá·da·nie"
    assert hyphenate("zvládnuť") == "zvlád·nuť"
    assert hyphenate("schovať") == "scho·vať"
    assert hyphenate("uprosiť") == "upro·siť"
    assert hyphenate("neúprosný") == "ne·úpros·ný"
    assert hyphenate("obratný") == "ob·rat·ný"
    assert hyphenate("zbratať") == "zbra·tať"
    assert hyphenate("chradnúť") == "chrad·núť"


def test_seventh_discovered_family_batch_keeps_only_clear_seams():
    expected = {
        "polohlasne": "po·lo·hlas·ne",
        "tisíchlasným": "ti·síc·hlas·ným",
        "tisícohlasnú": "ti·sí·co·hlas·nú",
        "rozoznám": "ro·zo·znám",
        "spoznávame": "spo·zná·va·me",
        "nespoznáme": "ne·spo·zná·me",
        "staroznáme": "sta·ro·zná·me",
        "svetoznámy": "sve·to·zná·my",
        "novovzniknutého": "no·vo·vznik·nu·té·ho",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("ohlas") == "ohlas"
    assert hyphenate("chlastom") == "chlas·tom"
    assert hyphenate("uniesol") == "unie·sol"
    assert hyphenate("zniesol") == "znie·sol"
    assert hyphenate("oznámenie") == "ozná·me·nie"
    assert hyphenate("oboznámenie") == "obo·zná·me·nie"
    assert hyphenate("ochutiť") == "ochu·tiť"
    assert hyphenate("schuti") == "schu·ti"
    assert hyphenate("unikajú") == "uni·ka·jú"
    assert hyphenate("nevznikali") == "ne·vzni·ka·li"
    assert hyphenate("technika") == "tech·ni·ka"


def test_eighth_discovered_family_batch_keeps_only_clear_seams():
    expected = {
        "životaschopnosť": "ži·vo·ta·schop·nosť",
        "konkurencieschopnosť": "kon·ku·ren·cie·schop·nosť",
        "uznášaniaschopnosť": "uzná·ša·nia·schop·nosť",
        "práceschopným": "prá·ce·schop·ným",
        "vydajaschopného": "vy·da·ja·schop·né·ho",
        "činuschopnou": "či·nu·schop·nou",
        "hvezdopravec": "hvez·do·pra·vec",
        "polopravdivé": "po·lo·prav·di·vé",
        "príprava": "prí·pra·va",
        "nápravný": "ná·prav·ný",
        "svätopravdivého": "svä·to·prav·di·vé·ho",
        "samospravodlivých": "sa·mo·spra·vod·li·vých",
        "všespravodlivý": "vše·spra·vod·li·vý",
        "spoluspravovať": "spo·lu·spra·vo·vať",
        "rozostúpiť": "ro·zo·stú·piť",
        "nanebovstúpenie": "na·ne·bo·vstú·pe·nie",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("uschopnil") == "uschop·nil"
    assert hyphenate("spraviť") == "spra·viť"
    assert hyphenate("upraviť") == "upra·viť"
    assert hyphenate("kamienka") == "ka·mien·ka"
    assert hyphenate("spomienka") == "spo·mien·ka"
    assert hyphenate("ustúpi") == "ustú·pi"
    assert hyphenate("poodstúpiť") == "po·od·stú·piť"
    assert hyphenate("nárast") == "ná·rast"
    assert hyphenate("prírastok") == "prí·ras·tok"
    assert hyphenate("urastený") == "uras·te·ný"
    assert hyphenate("vzrastie") == "vzras·tie"


def test_ninth_discovered_family_batch_has_no_safe_new_output_points():
    expected = {
        "desaťnásobný": "de·sať·ná·sob·ný",
        "dvojnásobný": "dvoj·ná·sob·ný",
        "svetonázor": "sve·to·ná·zor",
        "zaobstarať": "za·ob·sta·rať",
        "prelahodný": "pre·la·hod·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("znásobiť") == "zná·so·biť"
    assert hyphenate("predvorie") == "pred·vo·rie"
    assert hyphenate("zdvorilý") == "zdvo·ri·lý"
    assert hyphenate("znázorniť") == "zná·zor·niť"
    assert hyphenate("bastard") == "bas·tard"
    assert hyphenate("ustarostený") == "usta·ros·te·ný"
    assert hyphenate("blahodarný") == "bla·ho·dar·ný"
    assert hyphenate("ulahodiť") == "ula·ho·diť"


def test_tenth_discovered_family_batch_keeps_only_clear_seams():
    expected = {
        "onosvetský": "ono·svet·ský",
        "polosvetlo": "po·lo·svet·lo",
        "samosvetlo": "sa·mo·svet·lo",
        "starosvetský": "sta·ro·svet·ský",
        "všesvety": "vše·sve·ty",
        "praarchanjel": "pra·arch·an·jel",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("pasvetla") == "pa·svet·la"
    assert hyphenate("samovysvetľujúce") == "sa·mo·vy·svet·ľu·jú·ce"
    assert hyphenate("zásvetie") == "zá·sve·tie"
    assert hyphenate("ostáva") == "ostá·va"
    assert hyphenate("zhrozenie") == "zhro·ze·nie"
    assert hyphenate("evanjelium") == "evan·je·li·um"
    assert hyphenate("transport") == "trans·port"
    assert hyphenate("bezosporu") == "be·zo·spo·ru"
    assert hyphenate("bezozvyšku") == "be·zo·zvyš·ku"


def test_reviewed_native_morpheme_seams_replace_false_cluster_points():
    expected = {
        "Brnknite": "Brnk·ni·te",
        "brnkať": "brn·kať",
        "brnklo": "brnk·lo",
        "brnkol": "brn·kol",
        "odobrenú": "odob·re·nú",
        "odobril": "odob·ril",
        "odobrili": "odob·ri·li",
        "odobruje": "odob·ru·je",
        "ohriata": "ohria·ta",
        "ostane": "osta·ne",
        "nábrežie": "ná·bre·žie",
        "kvartsextakord": "kvart·sext·a·kord",
        "zásvetie": "zá·sve·tie",
        "zásvetný": "zá·svet·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("neodobral") == "ne·odo·bral"
    assert hyphenate("portfólia") == "por·tfó·lia"
    assert hyphenate("kvintesencia") == "kvin·te·sen·cia"
    assert hyphenate("upravia") == "upra·via"
    assert hyphenate("vytiahnutí") == "vy·tiah·nu·tí"


def test_operator_approved_scale_1000_native_forms():
    expected = {
        "polizba": "pol·iz·ba",
        "podrobujete": "pod·ro·bu·je·te",
        "podrobenými": "pod·ro·be·ný·mi",
        "podrobujúc": "pod·ro·bu·júc",
        "podrobiť": "pod·ro·biť",
        "rozorvanej": "ro·zo·rva·nej",
        "rozorvane": "ro·zo·rva·ne",
        "rozorval": "ro·zo·rval",
        "hmkal": "hm·kal",
        "vyrve": "vy·rve",
        "vyrvite": "vy·rvi·te",
        "dakde": "da·kde",
        "ostošesť": "osto·šesť",
        "nactiutŕhača": "na·cti·utŕ·ha·ča",
        "nactiutŕhanie": "na·cti·utŕ·ha·nie",
        "nactiutŕhačný": "na·cti·utŕ·hač·ný",
        "skrznaskrz": "skrz·na·skrz",
        "bezosporu": "be·zo·spo·ru",
        "čoskoro": "čo·sko·ro",
        "pozdnom": "pozd·nom",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_operator_approved_second_scale_1000_native_forms():
    expected = {
        "zavčas": "za·včas",
        "zavčasu": "za·vča·su",
        "srstnatého": "srst·na·té·ho",
        "srstnatú": "srst·na·tú",
        "srstnatá": "srst·na·tá",
        "vyrvaná": "vy·rva·ná",
        "vyrvané": "vy·rva·né",
        "podrobia": "pod·ro·bia",
        "nepodrobí": "ne·pod·ro·bí",
        "podrobuje": "pod·ro·bu·je",
        "podrobení": "pod·ro·be·ní",
        "podrobenej": "pod·ro·be·nej",
        "podrobujeme": "pod·ro·bu·je·me",
        "nevši": "ne·vši",
        "podrobených": "pod·ro·be·ných",
        "podrobí": "pod·ro·bí",
        "podrobením": "pod·ro·be·ním",
        "rozorvaných": "ro·zo·rva·ných",
        "nactiutŕhania": "na·cti·utŕ·ha·nia",
        "podrobená": "pod·ro·be·ná",
        "podrobíš": "pod·ro·bíš",
        "podrobila": "pod·ro·bi·la",
        "podrobenom": "pod·ro·be·nom",
        "podrobenie": "pod·ro·be·nie",
        "podrobeným": "pod·ro·be·ným",
        "podrob": "pod·rob",
        "podrobilo": "pod·ro·bi·lo",
        "predovať": "pre·do·vať",
        "rozorvanou": "ro·zo·rva·nou",
        "rozorvanosťou": "ro·zo·rva·nos·ťou",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("vyrvaná", all_points=True) == "vy·r·va·ná"
    assert hyphenate("vyrvané", all_points=True) == "vy·r·va·né"
    assert divisions("vyrvaná") == ["vy-rvaná", "vyr-vaná", "vyrva-ná"]
    assert divisions("vyrvané") == ["vy-rvané", "vyr-vané", "vyrva-né"]


def test_approved_native_divisions_apply_to_whole_word_families():
    expected = {
        "nactiutŕhač": "na·cti·utŕ·hač",
        "nactiutŕhaním": "na·cti·utŕ·ha·ním",
        "nactiutŕhaný": "na·cti·utŕ·ha·ný",
        "podrobenia": "pod·ro·be·nia",
        "podrobene": "pod·ro·be·ne",
        "nepodrobene": "ne·pod·ro·be·ne",
        "podrobený": "pod·ro·be·ný",
        "nepodrobeného": "ne·pod·ro·be·né·ho",
        "podrobiac": "pod·ro·biac",
        "podrobiaci": "pod·ro·bia·ci",
        "podrobiacemu": "pod·ro·bia·ce·mu",
        "nepodrobiac": "ne·pod·ro·biac",
        "podrobil": "pod·ro·bil",
        "podrobme": "pod·rob·me",
        "podroboval": "pod·ro·bo·val",
        "podrobovane": "pod·ro·bo·va·ne",
        "nepodrobovane": "ne·pod·ro·bo·va·ne",
        "podrobovať": "pod·ro·bo·vať",
        "podrobujem": "pod·ro·bu·jem",
        "podrobuj": "pod·ro·buj",
        "podrobujme": "pod·ro·buj·me",
        "podrobujte": "pod·ro·buj·te",
        "podrobujú": "pod·ro·bu·jú",
        "podrobujúcom": "pod·ro·bu·jú·com",
        "podrobujúcu": "pod·ro·bu·jú·cu",
        "nepodrobujte": "ne·pod·ro·buj·te",
        "podrobím": "pod·ro·bím",
        "podrobíte": "pod·ro·bí·te",
        "podrobte": "pod·rob·te",
        "rozorvať": "ro·zo·rvať",
        "rozorvem": "ro·zo·rvem",
        "rozorvený": "ro·zo·rve·ný",
        "vyrvať": "vy·rvať",
        "vyrvem": "vy·rvem",
        "vyrval": "vy·rval",
        "vyrvaný": "vy·rva·ný",
        "srstnatý": "srst·na·tý",
        "srstnaté": "srst·na·té",
        "srstnatou": "srst·na·tou",
        "srstnatosť": "srst·na·tosť",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("podrobnosti") == "po·drob·nos·ti"
    assert hyphenate("podrobný") == "pod·rob·ný"
    assert hyphenate("podrobne") == "pod·rob·ne"
    assert hyphenate("nepodrobný") == "ne·pod·rob·ný"
    assert hyphenate("rozorala") == "roz·ora·la"
    assert hyphenate("podrobina") == "po·dro·bi·na"
    assert divisions("vyrvaný") == ["vy-rvaný", "vyrva-ný"]
    assert divisions("nevyrvaná") == ["ne-vyrvaná", "nevy-rvaná", "nevyrva-ná"]
    cased_syllables = {
        "Podrobila": ["Pod", "ro", "bi", "la"],
        "Nepodrobili": ["Ne", "pod", "ro", "bi", "li"],
        "NEVYRVE": ["NE", "VY", "RVE"],
        "NEPODROBUJTE": ["NE", "POD", "RO", "BUJ", "TE"],
        "NEPODROBIACI": ["NE", "POD", "RO", "BIA", "CI"],
        "NEPODROBOVANE": ["NE", "POD", "RO", "BO", "VA", "NE"],
        "SRSTNATÁ": ["SRST", "NA", "TÁ"],
        "Nactiutŕhanie": ["Na", "cti", "u", "tŕ", "ha", "nie"],
        "ROZORVAL": ["RO", "ZO", "RVAL"],
        "Vyrvaná": ["Vy", "rva", "ná"],
        "ZAVČAS": ["ZA", "VČAS"],
    }
    assert {word: get_syllables(word) for word in cased_syllables} == cased_syllables


def test_eleventh_discovered_family_batch_has_no_safe_new_output_points():
    expected = {
        "najosudnejšie": "naj·osud·nej·šie",
        "poškodenie": "po·ško·de·nie",
        "najskalnatejšia": "naj·skal·na·tej·šia",
        "zachovanie": "za·cho·va·nie",
        "zapamätať": "za·pa·mä·tať",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("posudok") == "po·su·dok"
    assert hyphenate("vrchnosudcovský") == "vrch·no·sud·cov·ský"
    assert hyphenate("uškodiť") == "uš·ko·diť"
    assert hyphenate("získal") == "zís·kal"
    assert hyphenate("úskalie") == "úska·lie"
    assert hyphenate("schovať") == "scho·vať"
    assert hyphenate("uchovať") == "ucho·vať"
    assert hyphenate("spamätať") == "spa·mä·tať"


def test_twelfth_discovered_family_batch_keeps_only_clear_seams():
    expected = {
        "nerestný": "ne·rest·ný",
        "hrozostrašnú": "hro·zo·straš·nú",
        "neosobný": "ne·osob·ný",
        "tristojednotke": "tri·sto·jed·not·ke",
        "všejednotou": "vše·jed·no·tou",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("prestrel") == "pre·strel"
    assert hyphenate("zvrchovaný") == "zvr·cho·va·ný"
    assert hyphenate("ustrašene") == "ustra·še·ne"
    assert hyphenate("zosobnenie") == "zo·sob·ne·nie"
    assert hyphenate("zjednotenie") == "zjed·no·te·nie"


def test_thirteenth_discovered_family_batch_keeps_only_clear_seams():
    expected = {
        "okolostojaci": "oko·lo·sto·ja·ci",
        "okolostojaceho": "oko·lo·sto·ja·ce·ho",
        "duchoveda": "du·cho·ve·da",
        "márnotratný": "már·no·trat·ný",
        "najšetrnejší": "naj·še·tr·nej·ší",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("okraj") == "okraj"  # o-|kraj (operator 2026-10-01)
    assert hyphenate("dozvedať") == "do·zve·dať"
    assert hyphenate("strata") == "stra·ta"
    assert hyphenate("dôstojný") == "dôs·toj·ný"
    assert hyphenate("neprístojnosť") == "ne·prís·toj·nosť"
    assert hyphenate("nástojčivý") == "ná·stoj·či·vý"
    assert hyphenate("ustojíme") == "usto·jí·me"
    assert hyphenate("ošetriť") == "ošet·riť"


def test_fourteenth_discovered_family_batch_keeps_only_clear_seams():
    expected = {
        "nevhodný": "ne·vhod·ný",
        "najnevhodnejší": "naj·ne·vhod·nej·ší",
        "vševíťaznou": "vše·ví·ťaz·nou",
        "sedemmiestny": "se·dem·miest·ny",
        "veľkomiest": "veľ·ko·miest",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("jahodovočervené") == "ja·ho·do·vo·čer·ve·né"
    assert hyphenate("zhodovať") == "zho·do·vať"
    assert hyphenate("zvíťaziť") == "zví·ťa·ziť"
    assert hyphenate("umiestniť") == "umiest·niť"
    assert hyphenate("pohyb") == "po·hyb"


def test_fifteenth_discovered_family_batch_keeps_only_clear_seams():
    expected = {
        "nevďačný": "ne·vďač·ný",
        "najnevďačnejší": "naj·ne·vďač·nej·ší",
        "povďační": "po·vďač·ní",
        "prevďačná": "pre·vďač·ná",
        "zavďačiť": "za·vďa·čiť",
        "vďakyvzdania": "vďa·ky·vzda·nia",
        "nezhoda": "ne·zho·da",
        "nezhodil": "ne·zho·dil",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("nezdanená") == "ne·zda·ne·ná"
    assert hyphenate("hvízdanie") == "hvíz·da·nie"
    assert hyphenate("odovzdanie") == "odo·vzda·nie"
    assert hyphenate("ožiarený") == "ožia·re·ný"
    assert hyphenate("mažiare") == "ma·žia·re"
    assert hyphenate("rozhodnutie") == "roz·hod·nu·tie"
    assert hyphenate("údaje") == "úda·je"
    assert hyphenate("pribúdajú") == "pri·bú·da·jú"


def test_sixteenth_discovered_family_batch_keeps_only_clear_seams():
    expected = {
        "prvotlači": "pr·vo·tla·či",
        "prítlačnej": "prí·tlač·nej",
        "velezradca": "ve·le·zrad·ca",
        "vlastizrada": "vlas·ti·zra·da",
        "kníhtlače": "kníh·tla·če",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("hviezda") == "hviez·da"
    assert hyphenate("zviezť") == "zviezť"
    assert hyphenate("plávať") == "plá·vať"
    assert hyphenate("sláva") == "slá·va"
    assert hyphenate("stlačenie") == "stla·če·nie"
    assert hyphenate("otlačky") == "otlač·ky"
    assert hyphenate("otriasa") == "otria·sa"
    assert hyphenate("striasa") == "stria·sa"
    assert hyphenate("bezradný") == "bez·rad·ný"
    assert hyphenate("rozradostený") == "roz·ra·dos·te·ný"


def test_seventeenth_discovered_family_batch_keeps_only_clear_seams():
    expected = {
        "plnozvučného": "pl·no·zvuč·né·ho",
        "rovnozvučne": "rov·no·zvuč·ne",
        "rozozvučať": "ro·zo·zvu·čať",
        "spoluzvučnú": "spo·lu·zvuč·nú",
        "veľkozvučné": "veľ·ko·zvuč·né",
        "rozostretých": "ro·zo·stre·tých",
        "znovustretnutie": "zno·vu·stret·nu·tie",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("bezvodé") == "bez·vo·dé"
    assert hyphenate("rozvod") == "roz·vod"
    assert hyphenate("ozvučná") == "ozvuč·ná"  # o-|zv like ozve·na (blind3000c)
    assert hyphenate("ohovoriť") == "oho·vo·riť"
    assert hyphenate("zhovorčivý") == "zho·vor·či·vý"
    assert hyphenate("skamenieť") == "ska·me·nieť"
    assert hyphenate("ústretový") == "ústre·to·vý"  # ú-|stret (blind3000c)


def test_eighteenth_discovered_family_batch_has_no_safe_new_output_points():
    expected = {
        "vdýchnuť": "vdých·nuť",
        "ustarostený": "usta·ros·te·ný",
        "stráviť": "strá·viť",
        "otráviť": "otrá·viť",
        "zvetrávať": "zvet·rá·vať",
        "osemhranný": "osem·hran·ný",
        "štvorhranný": "štvor·hran·ný",
        "uhrančivý": "uhran·či·vý",
        "ochrana": "ochra·na",
        "záchrana": "zá·chra·na",
        "chryzolit": "chry·zo·lit",
        "ohryzok": "ohry·zok",
        "uhryznúť": "uhryz·núť",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_nineteenth_discovered_family_batch_has_no_safe_new_output_points():
    expected = {
        "odkýchať": "od·ký·chať",
        "slovenských": "slo·ven·ských",
        "medzitriedy": "me·dzi·trie·dy",
        "zriedkavý": "zried·ka·vý",
        "vyvarovať": "vy·va·ro·vať",
        "pretvarovať": "pre·tva·ro·vať",
        "pridružiť": "pri·dru·žiť",
        "združenie": "zdru·že·nie",
        "obohatiť": "obo·ha·tiť",
        "zbohatnúť": "zbo·hat·núť",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_twentieth_discovered_family_batch_has_no_safe_new_output_points():
    expected = {
        "kníhviazač": "kníh·via·zač",
        "uviazať": "uvia·zať",
        "zviazať": "zvia·zať",
        "bohapusto": "bo·ha·pus·to",
        "kapusta": "ka·pus·ta",
        "spustenie": "spus·te·nie",
        "upustiť": "upus·tiť",
        "vpustiť": "vpus·tiť",
        "priepustka": "prie·pust·ka",
        "malomestský": "ma·lo·mest·ský",
        "veľkomesta": "veľ·ko·mes·ta",
        "námestie": "ná·mes·tie",
        "zmestiť": "zmes·tiť",
        "vmestiť": "vmes·tiť",
        "skleslý": "skles·lý",
        "pokles": "po·kles",
        "ovisnúť": "ovis·núť",
        "parkovisko": "par·ko·vis·ko",
        "stanovisko": "sta·no·vis·ko",
        "jehovista": "je·ho·vis·ta",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_twenty_first_discovered_family_batch_keeps_only_clear_seams():
    expected = {
        "poslúžiť": "po·slú·žiť",
        "neposlúži": "ne·po·slú·ži",
        "spoluslúžia": "spo·lu·slú·žia",
        "veľkoslúžiaci": "veľ·ko·slú·žia·ci",
        "záhrobie": "zá·hro·bie",
        "záhrobný": "zá·hrob·ný",
        "posol": "po·sol",
        "poslať": "pos·lať",
        "poslúchať": "po·slú·chať",
        "chrobák": "chro·bák",
        "záhrada": "zá·hra·da",
        "strasie": "stra·sie",
        "utrasie": "utra·sie",
        "sústrasti": "sú·stras·ti",
        "rozložiť": "roz·lo·žiť",
        "bezradný": "bez·rad·ný",
        "rozradostený": "roz·ra·dos·te·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_poslat_uses_its_po_seam_while_postit_remains_lexical():
    expected = {
        "pošla": "po·šla",
        "nepošle": "ne·po·šle",
        "nepošlem": "ne·po·šlem",
        "nepošlete": "ne·po·šle·te",
        "neposlintané": "ne·po·slin·ta·né",
        "neposlúcha": "ne·po·slú·cha",
        "neposlúchajú": "ne·po·slú·cha·jú",
        "neposlúchal": "ne·po·slú·chal",
        "neposlúchali": "ne·po·slú·cha·li",
        "neposlúchnem": "ne·po·slúch·nem",
        "neuposlúchnutie": "ne·upo·slúch·nu·tie",
        "nepostí": "ne·pos·tí",
        "nepostia": "ne·pos·tia",
        "nepostil": "ne·pos·til",
        "nepostíme": "ne·pos·tí·me",
        "nepošliapal": "ne·po·šlia·pal",
        "nepošmykli": "ne·po·šmyk·li",
        "nepostihne": "ne·po·stih·ne",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_postul_posva_and_potk_families_do_not_gain_a_false_po_prefix():
    expected = {
        "postulátom": "pos·tu·lá·tom",
        "pošvy": "poš·vy",
        "potkana": "pot·ka·na",
        "potkla": "pot·kla",
        "potkne": "pot·kne",
        "potknúť": "pot·knúť",
        "potkol": "pot·kol",
        "potkýnajú": "pot·ký·na·jú",
        # The whole potknúť family divides after t (operator 2026-10-04).
        "potknutia": "pot·knu·tia",
        "nepotkne": "ne·pot·kne",
        "nepotkla": "ne·pot·kla",
        "podotkla": "po·dot·kla",
        "podotkli": "po·dot·kli",
        # dotknúť, vytknúť, zatknúť as well; vytkať 'weave' keeps its prefix.
        "dotknúť": "dot·knúť",
        "dotkla": "dot·kla",
        "nedotknuteľný": "ne·dot·knu·teľ·ný",
        "nedotkla": "ne·dot·kla",
        "najnedotknuteľnejšieho": "naj·ne·dot·knu·teľ·nej·šie·ho",
        "vytknúť": "vyt·knúť",
        "vytkol": "vyt·kol",
        "zatknutie": "zat·knu·tie",
        "nezatkli": "ne·zat·kli",
        "pritknúť": "prit·knúť",
        "vytkaný": "vy·tka·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_twenty_second_discovered_family_batch_keeps_only_clear_seams():
    expected = {
        "priesvitný": "prie·svit·ný",
        "nepriesvitné": "ne·prie·svit·né",
        "polopriesvitný": "po·lo·prie·svit·ný",
        "priestrel": "prie·strel",
        "nepriestrelný": "ne·prie·strel·ný",
        "rozostrel": "ro·zo·strel",
        "priesmyk": "pries·myk",
        "priestor": "pries·tor",
        "prieskum": "prie·skum",
        "úsvit": "úsvit",
        "prísvit": "prí·svit",
        "vstrel": "vstrel",
        "zbystreli": "zbys·tre·li",
        "spríjemniť": "sprí·jem·niť",
        "blesk": "blesk",
        "doručiteľ": "do·ru·či·teľ",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_twenty_third_discovered_family_batch_keeps_only_clear_compound_seams():
    expected = {
        "kladkostroj": "klad·ko·stroj",
        "kladkostrojmi": "klad·ko·stroj·mi",
        "ohňostroj": "oh·ňo·stroj",
        "ohňostrojové": "oh·ňo·stro·jo·vé",
        "nástroj": "ná·stroj",
        "prístroj": "prí·stroj",
        "sestroja": "ses·tro·ja",
        "ústrojenstvo": "ústro·jen·stvo",
        "splynie": "sply·nie",
        "neuplynul": "ne·uply·nul",
        "ochudobniť": "ochu·dob·niť",
        "schudla": "schud·la",
        "dvadsaťdvojok": "dvad·sať·dvo·jok",
        "tridsaťdvojka": "trid·sať·dvoj·ka",
        "podvojná": "po·dvoj·ná",
        "predvoj": "pred·voj",
        "zdvojnásobiť": "zdvoj·ná·so·biť",
        "naskladať": "na·skla·dať",
        "poskladať": "po·skla·dať",
        "ukladať": "ukla·dať",
        "vkladať": "vkla·dať",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_uplyn_family_keeps_the_plyn_root_together():
    expected = {
        "uplynie": "uply·nie",
        "uplynul": "uply·nul",
        "uplynula": "uply·nu·la",
        "uplynulej": "uply·nu·lej",
        "uplynuli": "uply·nu·li",
        "uplynulo": "uply·nu·lo",
        "uplynulom": "uply·nu·lom",
        "uplynulou": "uply·nu·lou",
        "uplynulé": "uply·nu·lé",
        "uplynulého": "uply·nu·lé·ho",
        "uplynulému": "uply·nu·lé·mu",
        "uplynulú": "uply·nu·lú",
        "uplynulý": "uply·nu·lý",
        "uplynulých": "uply·nu·lých",
        "uplynutie": "uply·nu·tie",
        "uplynutí": "uply·nu·tí",
        "uplynutím": "uply·nu·tím",
        "uplynú": "uply·nú",
        "uplynúť": "uply·núť",
        "neuplynul": "ne·uply·nul",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("splynul") == "sply·nul"
    assert hyphenate("vplynulo") == "vply·nu·lo"


def test_twenty_fourth_discovered_family_batch_keeps_only_clear_compound_seams():
    expected = {
        "samovrave": "sa·mo·vra·ve",
        "samovravu": "sa·mo·vra·vu",
        "veľavravne": "ve·ľa·vrav·ne",
        "veľavravnými": "ve·ľa·vrav·ný·mi",
        "veľadôstojní": "ve·ľa·dôs·toj·ní",
        "najveľadôstojnejší": "naj·ve·ľa·dôs·toj·nej·ší",
        "stočlenná": "sto·člen·ná",
        "stočlennou": "sto·člen·nou",
        "ostrihané": "ostri·ha·né",
        "neostrihané": "ne·ostri·ha·né",
        "uvravené": "uvra·ve·né",
        "dohromady": "do·hro·ma·dy",
        "pohroma": "po·hro·ma",
        "včlenenie": "včle·ne·nie",
        "nevčlenili": "ne·včle·ni·li",
        "komunikácia": "ko·mu·ni·ká·cia",
        "exkomunikácia": "ex·ko·mu·ni·ká·cia",
        "tunika": "tu·ni·ka",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_twenty_fifth_discovered_family_batch_keeps_only_clear_compound_seams():
    expected = {
        "samohláskami": "sa·mo·hlás·ka·mi",
        "samohlások": "sa·mo·hlá·sok",
        "spoluhláskami": "spo·lu·hlás·ka·mi",
        "spoluhlások": "spo·lu·hlá·sok",
        "chliev": "chliev",
        "vlieva": "vlie·va",
        "zlieva": "zlie·va",
        "omdlievať": "omdlie·vať",
        "ohlásenie": "ohlá·se·nie",
        "neohlásil": "ne·ohlá·sil",
        "právnik": "práv·nik",
        "trávnik": "tráv·nik",
        "kávnik": "káv·nik",
        "uchopiť": "ucho·piť",
        "schopný": "schop·ný",
        "psychopat": "psy·cho·pat",
        "uschopnil": "uschop·nil",
        "ustáliť": "ustá·liť",
        "neustále": "ne·ustá·le",
        "piedestál": "pie·des·tál",
        "vestálka": "ves·tál·ka",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_twenty_sixth_discovered_family_batch_keeps_only_clear_seams():
    expected = {
        "polozrelý": "po·lo·zre·lý",
        "spolupracovať": "spo·lu·pra·co·vať",
        "nespolupracuje": "ne·spo·lu·pra·cu·je",
        "prívlastok": "prí·vlas·tok",
        "spoluvlastníctve": "spo·lu·vlast·níc·tve",
        "plnohodnotný": "pl·no·hod·not·ný",
        "zhodnotenie": "zhod·no·te·nie",
        "maškrtami": "maš·kr·ta·mi",
        "uškrtil": "uškr·til",
        "spracovať": "spra·co·vať",
        "opracovať": "opra·co·vať",
        "uzrel": "uzrel",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_twenty_seventh_discovered_family_batch_has_no_safe_new_seams():
    expected = {
        "spolucestujúcimi": "spo·lu·ces·tu·jú·ci·mi",
        "prícestným": "prí·cest·ným",
        "polceste": "pol·ces·te",
        "scestie": "sces·tie",
        "incestu": "in·ces·tu",
        "lesklo": "lesk·lo",
        "prásklo": "prásk·lo",
        "zhnusenie": "zhnu·se·nie",
        "uvelebiť": "uve·le·biť",
        "zvelebovať": "zve·le·bo·vať",
        "ovládať": "ovlá·dať",
        "zvládať": "zvlá·dať",
        "sebaovládanie": "se·ba·ovlá·da·nie",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_twenty_eighth_discovered_family_batch_keeps_only_clear_svat_seams():
    expected = {
        "novovysvätený": "no·vo·vy·svä·te·ný",
        "spoluposvätená": "spo·lu·po·svä·te·ná",
        "svätosväte": "svä·to·svä·te",
        "všesvätá": "vše·svä·tá",
        "nezbledne": "ne·zbled·ne",
        "zbledol": "zble·dol",
        "uzmieriť": "uzmie·riť",
        "modrobielu": "mod·ro·bie·lu",
        "neodrobil": "ne·od·ro·bil",
        "odrobinku": "od·ro·bin·ku",
        "fízlom": "fíz·lom",
        "kúzlom": "kúz·lom",
        "rozlomil": "roz·lo·mil",
        "uzlom": "uz·lom",
        "žezlom": "žez·lom",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_twenty_ninth_discovered_family_batch_keeps_only_clear_compound_seams():
    expected = {
        "poloslepý": "po·lo·sle·pý",
        "svetočlovek": "sve·to·člo·vek",
        "svetloprázdna": "svet·lo·prázd·na",
        "svetoslepý": "sve·to·sle·pý",
        "svetosliedičský": "sve·to·slie·dič·ský",
        "päťuholník": "päť·uhol·ník",
        "sedemuholníkový": "se·dem·uhol·ní·ko·vý",
        "tridsaťdvauholníková": "trid·sať·dva·uhol·ní·ko·vá",
        "štvoruholník": "štvor·uhol·ník",
        "podotknúť": "po·dot·knúť",
        "stuhol": "stu·hol",
        "nestuhol": "ne·stu·hol",
        "rozmer": "roz·mer",
        "nadrozmerné": "nad·roz·mer·né",
        "encyklopédia": "en·cyk·lo·pé·dia",
        "kyklopi": "kyk·lo·pi",
        "neobklopuje": "ne·ob·klo·pu·je",
        "sklopiť": "sklo·piť",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_thirtieth_discovered_family_batch_keeps_only_clear_compound_seams():
    expected = {
        "znovunavrátený": "zno·vu·na·vrá·te·ný",
        "spolublížni": "spo·lu·blíž·ni",
        "spolusprávca": "spo·lu·správ·ca",
        "životospráva": "ži·vo·to·sprá·va",
        "zvrátiť": "zvrá·tiť",
        "neodvrátený": "ne·od·vrá·te·ný",
        "ovplyvniť": "ovplyv·niť",
        "neovplyvnený": "ne·ovplyv·ne·ný",
        "ublížiť": "ublí·žiť",
        "zblížiť": "zblí·žiť",
        "dvojposchodový": "dvoj·pos·cho·do·vý",
        "desaťposchodovú": "de·sať·pos·cho·do·vú",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_thirty_first_discovered_family_batch_keeps_only_clear_slav_seams():
    expected = {
        "spolusláviť": "spo·lu·slá·viť",
        "staroslávny": "sta·ro·sláv·ny",
        "víťazoslávny": "ví·ťa·zo·sláv·ny",
        "skriviť": "skri·viť",
        "ukrivdil": "ukriv·dil",
        "neukrivdil": "ne·ukriv·dil",
        "šumel": "šu·mel",
        "ošumelý": "ošu·me·lý",
        "rumelku": "ru·mel·ku",
        "bdelo": "bde·lo",
        "podelo": "po·de·lo",
        "údelom": "úde·lom",
        "usvedčiť": "usved·čiť",
        "neusvedčili": "ne·usved·či·li",
        "staroosvedčenými": "sta·ro·os·ved·če·ný·mi",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_thirty_second_discovered_family_batch_keeps_only_clear_ktor_seams():
    expected = {
        "hociktorý": "ho·ci·kto·rý",
        "kdektorému": "kde·kto·ré·mu",
        "niektorými": "nie·kto·rý·mi",
        "faktor": "fak·tor",
        "detektormi": "de·tek·tor·mi",
        "šéfredaktor": "šéf·re·dak·tor",
        "uspôsobené": "uspô·so·be·né",
        "neuspôsobil": "ne·uspô·so·bil",
        "uzdravený": "uzdra·ve·ný",
        "ozdravenie": "ozdra·ve·nie",
        "zmorený": "zmo·re·ný",
        "ošľahaný": "ošľa·ha·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_thirty_third_discovered_family_batch_keeps_only_clear_krestan_seams():
    expected = {
        "pohanokresťanmi": "po·ha·no·kres·ťan·mi",
        "spolukresťanov": "spo·lu·kres·ťa·nov",
        "židokresťanskými": "ži·do·kres·ťan·ský·mi",
        "protiliek": "pro·ti·liek",
        "mliekar": "mlie·kar",
        "navliekať": "na·vlie·kať",
        "utrápený": "utrá·pe·ný",
        "strápnili": "stráp·ni·li",
        "okríkol": "ok·rí·kol",
        "skríkne": "skrík·ne",
        "cukríky": "cuk·rí·ky",
        "bezmenný": "bez·men·ný",
        "rozmeniť": "roz·me·niť",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_thirty_fourth_discovered_family_batch_keeps_only_clear_graf_and_slub_seams():
    expected = {
        "orografia": "oro·gra·fia",
        "stenograf": "ste·no·graf",
        "telegrafický": "te·le·gra·fic·ký",
        "topograficky": "to·po·gra·fic·ky",
        "typografický": "ty·po·gra·fic·ký",
        "prísľubmi": "prí·sľub·mi",
        "veľasľubné": "ve·ľa·sľub·né",
        "neopatrnosť": "ne·opa·tr·nosť",
        "veľkopatriarcha": "veľ·ko·pat·ri·ar·cha",
        "nedopatrenie": "ne·do·pat·re·nie",
        "ozbrojený": "ozbro·je·ný",
        "neozbrojený": "ne·ozbro·je·ný",
        "rozbroj": "roz·broj",
        "zaútočil": "za·úto·čil",
        "smútočný": "smú·toč·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_thirty_fifth_discovered_family_batch_keeps_only_clear_stan_and_spev_seams():
    expected = {
        "novostanovenom": "no·vo·sta·no·ve·nom",
        "príspevok": "prí·spe·vok",
        "príspevky": "prí·spev·ky",
        "žalospev": "ža·lo·spev",
        "žalospevoch": "ža·lo·spe·voch",
        "zhustený": "zhus·te·ný",
        "nezhustla": "ne·zhust·la",
        "substancia": "sub·stan·cia",
        "protestant": "pro·tes·tant",
        "novoustanovený": "no·vo·usta·no·ve·ný",
        "novopovstanie": "no·vo·po·vsta·nie",
        "dohorel": "do·ho·rel",
        "bohorúhač": "bo·ho·rú·hač",
        "stredohoria": "stre·do·ho·ria",
        "praskajúce": "pras·ka·jú·ce",
        "spolukajúcnikov": "spo·lu·ka·júc·ni·kov",
        "chválospev": "chvá·lo·spev",
        "ospevoval": "ospe·vo·val",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_thirty_sixth_discovered_family_batch_keeps_only_the_clear_blesk_seam():
    expected = {
        "záblesk": "zá·blesk",
        "zábleskami": "zá·bles·ka·mi",
        "záblesková": "zá·bles·ko·vá",
        "neuplynul": "ne·uply·nul",
        "splynul": "sply·nul",
        "vplynulo": "vply·nu·lo",
        "vliezol": "vlie·zol",
        "zliezť": "zliezť",
        "želiezka": "že·liez·ka",
        "zhoršenie": "zhor·še·nie",
        "nezhoršil": "nez·hor·šil",
        "choršie": "chor·šie",
        "ubúdanie": "ubú·da·nie",
        "neubúda": "ne·ubú·da",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_thirty_seventh_discovered_family_batch_keeps_only_nested_ob_oznam_seams():
    expected = {
        "neoboznámené": "ne·obo·zná·me·né",
        "neoboznámil": "ne·obo·zná·mil",
        "ozval": "ozval",
        "neozvala": "ne·ozva·la",
        "rozvaliť": "roz·va·liť",
        "uviaže": "uvia·že",
        "zviažeme": "zvia·že·me",
        "poukazovať": "po·uka·zo·vať",
        "príkazov": "prí·ka·zov",
        "zviera": "zvie·ra",
        "uzavierajú": "uza·vie·ra·jú",
        "poznámka": "po·znám·ka",
        "svetoznámy": "sve·to·zná·my",
        "neoznámi": "ne·ozná·mi",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_thirty_eighth_discovered_family_batch_has_no_safe_new_seams():
    expected = {
        "sklenej": "skle·nej",
        "presklené": "pre·skle·né",
        "zasklený": "za·skle·ný",
        "pošteklenie": "po·štek·le·nie",
        "pasvetla": "pa·svet·la",
        "samovysvetľujúce": "sa·mo·vy·svet·ľu·jú·ce",
        "zásvetie": "zá·sve·tie",
        "bostonské": "bos·ton·ské",
        "albastone": "al·ba·stone",
        "šestonedelí": "šes·to·ne·de·lí",
        "umierať": "umie·rať",
        "neumiera": "ne·umie·ra",
        "odumierať": "od·umie·rať",
        "zmierať": "zmie·rať",
        "všehomiera": "vše·ho·mie·ra",
        "striekačka": "strie·kač·ka",
        "postriekali": "po·strie·ka·li",
        "škriekanie": "škrie·ka·nie",
        "zriekať": "zrie·kať",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_thirty_ninth_discovered_family_batch_keeps_only_po_diel_and_za_prah_seams():
    expected = {
        "podiel": "po·diel",
        "podiele": "po·die·le",
        "podielnici": "po·diel·ni·ci",
        "podielom": "po·die·lom",
        "podielu": "po·die·lu",
        "záprah": "zá·prah",
        "záprahový": "zá·pra·ho·vý",
        "záprahu": "zá·pra·hu",
        "bezvládny": "bez·vlád·ny",
        "údiel": "údiel",
        "náprahu": "ná·pra·hu",
        "polovyprahnutom": "po·lo·vy·prah·nu·tom",
        "sprahnutej": "sprah·nu·tej",
        "vsiaknuť": "vsiak·nuť",
        "zúčtovať": "zúč·to·vať",
        "naúčtovať": "na·úč·to·vať",
        "neúčtoval": "ne·úč·to·val",
        "vyúčtovanie": "vy·úč·to·va·nie",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_fortieth_discovered_family_batch_keeps_only_pol_ostrov_seams():
    expected = {
        "polostrov": "pol·os·trov",
        "polostrova": "pol·os·tro·va",
        "polostrove": "pol·os·tro·ve",
        "polostrovu": "pol·os·tro·vu",
        "polostrovy": "pol·os·tro·vy",
        "rozväzovať": "roz·vä·zo·vať",
        "guráž": "gu·ráž",
        "kurážne": "ku·ráž·ne",
        "samovládca": "sa·mo·vlád·ca",
        "neovláda": "ne·ovlá·da",
        "umiestniť": "umiest·niť",
        "vmiesť": "vmiesť",
        "zmiesť": "zmiesť",
        "kostrové": "kos·tro·vé",
        "súostrovie": "sú·os·tro·vie",
        "zaostrovali": "za·os·tro·va·li",
        "zostrovať": "zo·stro·vať",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_forty_first_discovered_family_batch_keeps_only_clear_plav_compounds():
    expected = {
        "pieskovoplavých": "pies·ko·vo·pla·vých",
        "ryšavoplavé": "ry·ša·vo·pla·vé",
        "sivoplavý": "si·vo·pla·vý",
        "svetloplavé": "svet·lo·pla·vé",
        "svetloplavými": "svet·lo·pla·vý·mi",
        "svetlozlatoplavé": "svet·lo·zla·to·pla·vé",
        "tmavoplavé": "tma·vo·pla·vé",
        "tmavoplavých": "tma·vo·pla·vých",
        "tmavozlatoplavej": "tma·vo·zla·to·pla·vej",
        "vzduchoplavby": "vzdu·cho·plav·by",
        "vzduchoplavci": "vzdu·cho·plav·ci",
        "vzduchoplavcov": "vzdu·cho·plav·cov",
        "zlatoplavé": "zla·to·pla·vé",
        "zlatoplavými": "zla·to·pla·vý·mi",
        "špinavoplavými": "špi·na·vo·pla·vý·mi",
        "povznáša": "po·vzná·ša",
        "roznáša": "roz·ná·ša",
        "neuznášali": "ne·uzná·ša·li",
        "prieplavu": "prie·pla·vu",
        "záplava": "zá·pla·va",
        "splaviť": "spla·viť",
        "vplavuje": "vpla·vu·je",
        "úplavicu": "úp·la·vi·cu",
        "neustať": "ne·ustať",
        "ostať": "ostať",
        "vstať": "vstať",
        "povstať": "po·vstať",
        "zaostať": "za·ostať",
        "sprístupniť": "sprí·stup·niť",
        "sprísniť": "sprís·niť",
        "obluda": "ob·lu·da",
        "najobludnejší": "naj·ob·lud·nej·ší",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_povsimnut_family_keeps_the_prefix_seam():
    assert hyphenate("povšimnúť") == "po·všim·núť"
    assert hyphenate("nepovšimnutý") == "ne·po·všim·nu·tý"
    assert hyphenate("všimnúť") == "všim·núť"
    assert hyphenate("povstať") == "po·vstať"


def test_forty_second_discovered_family_batch_keeps_only_clear_compound_seams():
    expected = {
        "bledozelenozlaté": "ble·do·ze·le·no·zla·té",
        "ryšavozlatých": "ry·ša·vo·zla·tých",
        "svetlozlato": "svet·lo·zla·to",
        "svetlozlatoplavé": "svet·lo·zla·to·pla·vé",
        "tmavozlatoplavej": "tma·vo·zla·to·pla·vej",
        "trávovozlatozelená": "trá·vo·vo·zla·to·ze·le·ná",
        "zelenkastozlato": "ze·len·kas·to·zla·to",
        "zelenkastozlaté": "ze·len·kas·to·zla·té",
        "zelenozlato": "ze·le·no·zla·to",
        "zelenozlatá": "ze·le·no·zla·tá",
        "zlozvyk": "zlo·zvyk",
        "zlozvykom": "zlo·zvy·kom",
        "zlozvykov": "zlo·zvy·kov",
        "zlozvyku": "zlo·zvy·ku",
        "zlozvyky": "zlo·zvy·ky",
        "útvar": "útvar",
        "paútvarov": "pa·út·va·rov",
        "lektvar": "lek·tvar",
        "neodolal": "ne·odo·lal",
        "stodola": "sto·do·la",
        "ubrániť": "ubrá·niť",
        "neubránil": "ne·ubrá·nil",
        "desaťzlatkovú": "de·sať·zlat·ko·vú",
        "bledozlaté": "ble·do·zla·té",
        "dozlata": "do·zla·ta",
        "nezvyklé": "ne·zvyk·lé",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_forty_third_discovered_family_batch_keeps_only_nested_uza_vrel_seam():
    expected = {
        "uzavrel": "uza·vrel",
        "uzavrela": "uza·vre·la",
        "uzavreli": "uza·vre·li",
        "uzavrelo": "uza·vre·lo",
        "neuzavrel": "ne·uza·vrel",
        "neuzavrela": "ne·uza·vre·la",
        "neuzavreli": "ne·uza·vre·li",
        "neuzavrelo": "ne·uza·vre·lo",
        "vzklíčiť": "vzklí·čiť",
        "sklíčka": "sklíč·ka",
        "oplátku": "op·lát·ku",
        "splátka": "splát·ka",
        "sklapne": "sklap·ne",
        "poschodovom": "po·scho·do·vom",
        "vchodové": "vcho·do·vé",
        "sedemchodovú": "se·dem·cho·do·vú",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_forty_fourth_discovered_family_batch_keeps_only_clear_prefix_seams():
    expected = {
        "odopierať": "odo·pie·rať",
        "neodopieral": "ne·odo·pie·ral",
        "preduchovnenie": "pre·du·chov·ne·nie",
        "preduchovniť": "pre·du·chov·niť",
        "neokresávať": "ne·ok·re·sá·vať",
        "pohanokresťanmi": "po·ha·no·kres·ťan·mi",
        "netopierom": "ne·to·pie·rom",
        "popierať": "po·pie·rať",
        "vzduchové": "vzdu·cho·vé",
        "zduchovnenie": "zdu·chov·ne·nie",
        "mierumilovný": "mie·ru·mi·lov·ný",
        "zmilovať": "zmi·lo·vať",
        "uhrešiť": "uhre·šiť",
        "zhrešiť": "zhre·šiť",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_forty_fifth_discovered_family_batch_needs_no_new_runtime_seam():
    expected = {
        "nezbehla": "ne·zbeh·la",
        "rozbehla": "roz·beh·la",
        "neotvoril": "ne·ot·vo·ril",
        "pootvorené": "po·ot·vo·re·né",
        "divotvorné": "di·vo·tvor·né",
        "potvora": "po·tvo·ra",
        "prežila": "pre·ži·la",
        "použila": "po·uži·la",
        "ožila": "oži·la",
        "protismerné": "pro·ti·smer·né",
        "obojsmerná": "oboj·smer·ná",
        "usmernenie": "usmer·ne·nie",
        "neusmerní": "ne·usmer·ní",
        "sebausmernenie": "se·ba·usmer·ne·nie",
        "pohnutie": "po·hnu·tie",
        "prahnutie": "prah·nu·tie",
        "dobehnutie": "do·beh·nu·tie",
        "trhnutie": "trh·nu·tie",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_forty_sixth_discovered_family_batch_keeps_only_spolu_vzrus_seam():
    expected = {
        "spoluvzrušiteľnom": "spo·lu·vzru·ši·teľ·nom",
        "spoluvzdor": "spo·luv·zdor",
        "spoluvzrast": "spo·luv·zrast",
        "odchýlil": "od·chý·lil",
        "neodchýlila": "ne·od·chý·li·la",
        "uchýliť": "uchý·liť",
        "neuchýlil": "ne·uchý·lil",
        "schýlil": "schý·lil",
        "vyliečiť": "vy·lie·čiť",
        "mliečny": "mlieč·ny",
        "mliečnobiela": "mlieč·no·bie·la",
        "bezzákonnosť": "bez·zá·kon·nosť",
        "novozákonný": "no·vo·zá·kon·ný",
        "protizákonný": "pro·ti·zá·kon·ný",
        "uzákonený": "uzá·ko·ne·ný",
        "napriamo": "na·pria·mo",
        "upriamovať": "upria·mo·vať",
        "neupriamil": "ne·upria·mil",
        "vzpriamiť": "vzpria·miť",
        "narušiteľ": "na·ru·ši·teľ",
        "porušiteľný": "po·ru·ši·teľ·ný",
        "vzrušiteľný": "vzru·ši·teľ·ný",
        "nezrušiteľný": "ne·zru·ši·teľ·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_forty_seventh_discovered_family_batch_keeps_only_pre_dier_seam():
    expected = {
        "predierať": "pre·die·rať",
        "predierajúce": "pre·die·ra·jú·ce",
        "predierkovaných": "pre·dier·ko·va·ných",
        "odierať": "odie·rať",
        "doudierané": "do·udie·ra·né",
        "udierať": "udie·rať",
        "zdierať": "zdie·rať",
        "bokombradami": "bo·kom·bra·da·mi",
        "brada": "bra·da",
        "vlastizrada": "vlas·ti·zra·da",
        "rozvážny": "roz·váž·ny",
        "nerozvážnosť": "ne·roz·váž·nosť",
        "zuhoľnatenie": "zu·hoľ·na·te·nie",
        "rozvrat": "roz·vrat",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_forty_eighth_discovered_family_batch_keeps_only_na_pri_znak_seams():
    expected = {
        "náznak": "ná·znak",
        "náznakmi": "ná·znak·mi",
        "náznakoch": "ná·zna·koch",
        "náznakom": "ná·zna·kom",
        "náznakov": "ná·zna·kov",
        "náznaku": "ná·zna·ku",
        "náznaky": "ná·zna·ky",
        "príznak": "prí·znak",
        "príznakoch": "prí·zna·koch",
        "príznakov": "prí·zna·kov",
        "príznaky": "prí·zna·ky",
        "ploskočelí": "plos·ko·če·lí",
        "uskočiť": "usko·čiť",
        "vskočil": "vsko·čil",
        "úskočný": "úskoč·ný",
        "obralo": "obra·lo",
        "žobralo": "žob·ra·lo",
        "dalajláma": "da·laj·lá·ma",
        "olámali": "olá·ma·li",
        "vlámania": "vlá·ma·nia",
        "zlámať": "zlá·mať",
        "osprchovať": "ospr·cho·vať",
        "sprcha": "spr·cha",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_forty_ninth_discovered_family_batch_needs_no_new_runtime_seam():
    expected = {
        "neskľúči": "ne·skľú·či",
        "skľúčený": "skľú·če·ný",
        "zvečerilo": "zve·če·ri·lo",
        "zvečerievať": "zve·če·rie·vať",
        "inadiaľ": "ina·diaľ",
        "tadiaľ": "ta·diaľ",
        "zdiaľky": "zdiaľ·ky",
        "vzdiaľme": "vzdiaľ·me",
        "protiústavné": "pro·ti·ústav·né",
        "nesústavné": "ne·sú·stav·né",
        "sústava": "sú·sta·va",
        "opálené": "opá·le·né",
        "spáleného": "spá·le·né·ho",
        "upálené": "upá·le·né",
        "vpálené": "vpá·le·né",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_fiftieth_discovered_family_batch_keeps_only_novo_polo_zver_seams():
    expected = {
        "novozverbovaného": "no·vo·zver·bo·va·né·ho",
        "polozvermi": "po·lo·zver·mi",
        "bezverný": "bez·ver·ný",
        "číslovanie": "čís·lo·va·nie",
        "veslovanie": "ves·lo·va·nie",
        "reportér": "re·por·tér",
        "športový": "špor·to·vý",
        "prírodovedec": "prí·ro·do·ve·dec",
        "svedectvo": "sve·dec·tvo",
        "pahreba": "pah·re·ba",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_fifty_first_discovered_family_batch_keeps_only_clear_psp_seams():
    expected = {
        "návnad": "ná·vnad",
        "návnada": "ná·vna·da",
        "návnady": "ná·vna·dy",
        "matkovraha": "mat·ko·vra·ha",
        "matkovrahmi": "mat·ko·vrah·mi",
        "otcovrahov": "ot·co·vra·hov",
        "samovrah": "sa·mo·vrah",
        "samovrahovia": "sa·mo·vra·ho·via",
        "nesťažoval": "ne·sťa·žo·val",
        "nesťažuj": "ne·sťa·žuj",
        "posťažovať": "po·sťa·žo·vať",
        "posťažujete": "po·sťa·žu·je·te",
        "zjavovať": "zja·vo·vať",
        "nezjavovalo": "ne·zja·vo·va·lo",
        "omastené": "omas·te·né",
        "zmastili": "zmas·ti·li",
        "šlamastika": "šla·mas·ti·ka",
        "osťažená": "osťa·že·ná",
        "dvojsťažňové": "dvoj·sťaž·ňo·vé",
        "trojsťažník": "troj·sťaž·ník",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_fifty_second_discovered_family_batch_needs_no_new_runtime_seam():
    expected = {
        "aktov": "ak·tov",
        "kataraktov": "ka·ta·rak·tov",
        "extraktov": "ex·trak·tov",
        "faktov": "fak·tov",
        "kontaktov": "kon·tak·tov",
        "paktovania": "pak·to·va·nia",
        "skontaktovali": "skon·tak·to·va·li",
        "plán": "plán",
        "kaplán": "kap·lán",
        "kaplánovi": "kap·lá·no·vi",
        "naplánovať": "na·plá·no·vať",
        "bezplánovité": "bez·plá·no·vi·té",
        "kvet": "kvet",
        "okvetné": "okvet·né",
        "okvetí": "okve·tí",
        "vzkvetať": "vzkve·tať",
        "krížokveté": "krí·žo·kve·té",
        "rozkvet": "roz·kvet",
        "kroč": "kroč",
        "vkročiť": "vkro·čiť",
        "nevkročil": "ne·vkro·čil",
        "prekročiť": "pre·kro·čiť",
        "vykročiť": "vy·kro·čiť",
        "alej": "alej",
        "malej": "ma·lej",
        "nalej": "na·lej",
        "zalejú": "za·le·jú",
        "galejník": "ga·lej·ník",
        "dokonalejších": "do·ko·na·lej·ších",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_fifty_third_discovered_family_batch_keeps_only_polo_spolu_znic_seams():
    expected = {
        "polozničenú": "po·lo·zni·če·nú",
        "spoluzničený": "spo·lu·zni·če·ný",
        "železničná": "že·lez·nič·ná",
        "hriešny": "hrieš·ny",
        "orieška": "orieš·ka",
        "roztriešti": "roz·trieš·ti",
        "zmiluje": "zmi·lu·je",
        "nezmiluje": "ne·zmi·lu·je",
        "povlakom": "po·vla·kom",
        "tlakomery": "tla·ko·me·ry",
        "areál": "are·ál",
        "zreálnili": "zre·ál·ni·li",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_fifty_fourth_discovered_family_batch_keeps_only_sto_stop_and_samo_sviet_seams():
    expected = {
        "stostopovej": "sto·sto·po·vej",
        "tridsaťstopové": "trid·sať·sto·po·vé",
        "samosvietiace": "sa·mo·svie·tia·ce",
        "samosvietiacich": "sa·mo·svie·tia·cich",
        "osvieti": "osvie·ti",
        "cestopisných": "ces·to·pis·ných",
        "čistopis": "čis·to·pis",
        "druhoradú": "dru·ho·ra·dú",
        "huhora": "hu·ho·ra",
        "dotvárať": "do·tvá·rať",
        "stvárať": "stvá·rať",
        "utvárať": "utvá·rať",
        "dlhopis": "dl·ho·pis",
        "neopisuje": "ne·opi·su·je",
        "dopis": "do·pis",
        "popis": "po·pis",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_fifty_fifth_discovered_family_batch_keeps_only_prie_zrac_seams():
    expected = {
        "priezračný": "prie·zrač·ný",
        "najpriezračnejší": "naj·prie·zrač·nej·ší",
        "prízračný": "prí·zrač·ný",
        "zázračný": "záz·rač·ný",
        "spriateľovať": "spria·te·ľo·vať",
        "neopadne": "ne·opad·ne",
        "dopadne": "do·pad·ne",
        "popadne": "po·pad·ne",
        "nájazd": "ná·jazd",
        "krasojazdec": "kra·so·jaz·dec",
        "vjazd": "vjazd",
        "zjazd": "zjazd",
        "neotočil": "ne·oto·čil",
        "pootočil": "po·oto·čil",
        "červotoč": "čer·vo·toč",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_fifty_sixth_discovered_family_batch_keeps_only_bystro_sluch_seam():
    expected = {
        "bystrosluchých": "bys·tro·slu·chých",
        "poslucháč": "po·slu·cháč",
        "praobyvateľov": "pra·oby·va·te·ľov",
        "dobyvateľ": "do·by·va·teľ",
        "nádych": "ná·dych",
        "vdychovať": "vdy·cho·vať",
        "vzdych": "vzdych",
        "vládychtivý": "vlá·dy·chti·vý",
        "očista": "očis·ta",
        "najočistnejšie": "naj·očist·nej·šie",
        "nastoknutý": "na·stok·nu·tý",
        "stokrát": "sto·krát",
        "aristokrat": "aris·to·krat",
        "čistokrvné": "čis·to·krv·né",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_fifty_seventh_discovered_family_batch_keeps_only_polo_krot_seam():
    expected = {
        "polokrotký": "po·lo·krot·ký",
        "zhodli": "zhod·li",
        "sťahovať": "sťa·ho·vať",
        "odsťahovať": "od·sťa·ho·vať",
        "uťahovať": "uťa·ho·vať",
        "vzťahovať": "vzťa·ho·vať",
        "vpichu": "vpi·chu",
        "bankrot": "ban·krot",
        "skrotiť": "skro·tiť",
        "oplácať": "oplá·cať",
        "splácať": "splá·cať",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_fifty_eighth_discovered_family_batch_keeps_only_spolu_hrac_seam():
    expected = {
        "spoluhráč": "spo·lu·hráč",
        "spoluhráča": "spo·lu·hrá·ča",
        "spoluhráči": "spo·lu·hrá·či",
        "spoluhráčov": "spo·lu·hrá·čov",
        "zbudovať": "zbu·do·vať",
        "skrížiť": "skrí·žiť",
        "zášklb": "zá·šklb",
        "ošklbali": "oškl·ba·li",
        "neskvasených": "ne·skva·se·ných",
        "trkvasovia": "trk·va·so·via",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_fifty_ninth_discovered_family_batch_keeps_only_pri_zvuk_seam():
    expected = {
        "prízvuk": "prí·zvuk",
        "prízvukom": "prí·zvu·kom",
        "prízvukoval": "prí·zvu·ko·val",
        "prízvukujem": "prí·zvu·ku·jem",
        "ubiedená": "ubie·de·ná",
        "uposlúchnuť": "upo·slúch·nuť",
        "neuposlúchnutie": "ne·upo·slúch·nu·tie",
        "spolúradník": "spo·lú·rad·ník",
        "spoluúradníkom": "spo·lu·úrad·ní·kom",
        "súradnice": "sú·rad·ni·ce",
        "splesniveli": "sples·ni·ve·li",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_sixtieth_discovered_family_batch_has_no_safe_new_seam():
    expected = {
        "episkopátu": "epis·ko·pá·tu",
        "dopátrať": "do·pát·rať",
        "zakonopátené": "za·ko·no·pá·te·né",
        "popreli": "po·pre·li",
        "opreli": "opre·li",
        "podopreli": "po·do·pre·li",
        "upreli": "upre·li",
        "divokosť": "di·vo·kosť",
        "veľkosť": "veľ·kosť",
        "sladkosť": "slad·kosť",
        "ľudskosť": "ľud·skosť",
        "zaplieta": "za·plie·ta",
        "splieta": "splie·ta",
        "vplieta": "vplie·ta",
        "upliesť": "upliesť",
        "špliechanie": "šplie·cha·nie",
        "odbytovali": "od·by·to·va·li",
        "ubytovanie": "uby·to·va·nie",
        "neubytoval": "ne·uby·to·val",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_sixty_first_discovered_family_batch_keeps_only_clear_psp_seams():
    expected = {
        "zimomravý": "zi·mo·mra·vý",
        "umravniť": "umrav·niť",
        "jemnocit": "jem·no·cit",
        "neocitol": "ne·oci·tol",
        "pocit": "po·cit",
        "prediabolskú": "pre·dia·bol·skú",
        "zdiabolenie": "zdia·bo·le·nie",
        "nalakované": "na·la·ko·va·né",
        "oblakových": "ob·la·ko·vých",
        "tlakový": "tla·ko·vý",
        "nevkusnejší": "ne·vkus·nej·ší",
        "najnevkusnejších": "naj·ne·vkus·nej·ších",
        "najvkusnejšie": "naj·vkus·nej·šie",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_sixty_second_discovered_family_batch_keeps_only_clear_psp_seams():
    expected = {
        "nezhasne": "ne·zhas·ne",
        "pozhasínal": "po·zha·sí·nal",
        "rozhasilo": "roz·ha·si·lo",
        "záchvat": "zá·chvat",
        "záchvatovito": "zá·chva·to·vi·to",
        "úchvatný": "úchvat·ný",
        "uchvatiteľovi": "uchva·ti·te·ľo·vi",  # blind4000f, operator 2026-10-08
        "nespáchal": "ne·spá·chal",
        "spolupáchateľov": "spo·lu·pá·cha·te·ľov",
        "hostíš": "hos·tíš",
        "postíš": "pos·tíš",
        "nezniesol": "ne·znie·sol",
        "rozniesol": "roz·nie·sol",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_sixty_third_discovered_family_batch_keeps_only_clear_compound_seams():
    expected = {
        "ohnivovlasý": "oh·ni·vo·vla·sý",
        "plavovlasého": "pla·vo·vla·sé·ho",
        "tmavovlasá": "tma·vo·vla·sá",
        "žltovlasého": "žl·to·vla·sé·ho",
        "kriedovobiele": "krie·do·vo·bie·le",
        "mliečnobielou": "mlieč·no·bie·lou",
        "snehobiely": "sne·ho·bie·ly",
        "striebristobielymi": "strieb·ris·to·bie·ly·mi",
        "ustricovobiela": "us·tri·co·vo·bie·la",
        "pranajstaršieho": "pra·naj·star·šie·ho",
        "patrón": "pat·rón",
        "rozmar": "roz·mar",
        "obielený": "obie·le·ný",
        "stebielko": "ste·biel·ko",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_sixty_fourth_discovered_family_batch_has_no_safe_new_seam():
    expected = {
        "ukolísať": "uko·lí·sať",
        "ukolísaný": "uko·lí·sa·ný",
        "oprasiť": "opra·siť",
        "sprasiť": "spra·siť",
        "barokovo": "ba·ro·ko·vo",
        "brokovnica": "bro·kov·ni·ca",
        "krokový": "kro·ko·vý",
        "nárokovanie": "ná·ro·ko·va·nie",
        "otrokovi": "ot·ro·ko·vi",
        "úrokového": "úro·ko·vé·ho",
        "opakujeme": "opa·ku·je·me",
        "neopakuj": "ne·opa·kuj",
        "zopakuje": "zo·pa·ku·je",
        "ukameňovať": "uka·me·ňo·vať",
        "neukameňovaná": "ne·uka·me·ňo·va·ná",
        "prakameňmi": "pra·ka·meň·mi",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_sixty_fifth_discovered_family_batch_keeps_only_zvero_kruh_seam():
    expected = {
        "neraduj": "ne·ra·duj",
        "zaraduje": "za·ra·du·je",
        "úraduje": "úra·du·je",
        "traduje": "tra·du·je",
        "dotvorenie": "do·tvo·re·nie",
        "utvorenie": "utvo·re·nie",
        "stvorenie": "stvo·re·nie",
        "znovuotvorenie": "zno·vu·ot·vo·re·nie",
        "zverokruh": "zve·ro·kruh",
        "zverokruhom": "zve·ro·kru·hom",
        "zverokruhu": "zve·ro·kru·hu",
        "okruh": "okruh",
        "polkruh": "pol·kruh",
        "ustrážiť": "ustrá·žiť",
        "postrážil": "po·strá·žil",
        "nestráži": "ne·strá·ži",
        "oľutuje": "oľu·tu·je",
        "zľutuje": "zľu·tu·je",
        "neľutuj": "ne·ľu·tuj",
        "poľutujú": "po·ľu·tu·jú",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_sixty_sixth_discovered_family_batch_has_no_safe_new_seam():
    expected = {
        "prechmat": "pre·chmat",
        "vychmatol": "vy·chma·tol",
        "schmatnúť": "schmat·núť",
        "uchmatnúť": "uchmat·núť",
        "nemalá": "ne·ma·lá",
        "himalájske": "hi·ma·láj·ske",
        "zmalátniem": "zma·lát·niem",
        "nešteká": "ne·šte·ká",
        "poštekliť": "po·štek·liť",
        "noštek": "noš·tek",
        "ibišteka": "ibiš·te·ka",
        "oprášiť": "oprá·šiť",
        "poprášiť": "po·prá·šiť",
        "rozprášenie": "roz·prá·še·nie",
        "nesníma": "ne·sní·ma",
        "zosnímal": "zo·sní·mal",
        "objasním": "ob·jas·ním",
        "ujasním": "ujas·ním",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_sixty_seventh_discovered_family_batch_keeps_only_na_za_skok_seams():
    expected = {
        "náskok": "ná·skok",
        "náskokom": "ná·sko·kom",
        "záskok": "zá·skok",
        "úskok": "úskok",
        "odskoku": "od·sko·ku",
        "rímskokatolícky": "rím·sko·ka·to·líc·ky",
        "zákrok": "zá·krok",
        "makrokozmos": "mak·ro·koz·mos",
        "vodostehoch": "vo·do·ste·hoch",
        "dvanásteho": "dva·nás·te·ho",
        "vyhlasuje": "vy·hla·su·je",
        "ohlasuje": "ohla·su·je",
        "neohlasuj": "ne·ohla·suj",
        "slovosled": "slo·vo·sled",
        "oslovovať": "oslo·vo·vať",
        "zmyslovo": "zmys·lo·vo",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_sixty_eighth_discovered_family_batch_has_no_safe_new_seam():
    expected = {
        "splatiteľné": "spla·ti·teľ·né",
        "nesplatiteľnú": "ne·spla·ti·teľ·nú",
        "urazia": "ura·zia",
        "vrazia": "vra·zia",
        "zrazia": "zra·zia",
        "neobýval": "ne·obý·val",
        "obývali": "obý·va·li",
        "pohladenie": "po·hla·de·nie",
        "kladenie": "kla·de·nie",
        "ochladenie": "ochla·de·nie",
        "zvráskavená": "zvrás·ka·ve·ná",
        "zvrásňovalo": "zvrás·ňo·va·lo",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_sixty_ninth_discovered_family_batch_keeps_only_kral_compound_seams():
    expected = {
        "miestokráľ": "mies·to·kráľ",
        "miestokráľa": "mies·to·krá·ľa",
        "miestokráľom": "mies·to·krá·ľom",
        "miestokráľovi": "mies·to·krá·ľo·vi",
        "spolukráľ": "spo·lu·kráľ",
        "tisíckráľom": "ti·síc·krá·ľom",
        "veľkokráľom": "veľ·ko·krá·ľom",
        "veľkokráľovná": "veľ·ko·krá·ľov·ná",
        "vicekráľom": "vi·ce·krá·ľom",
        "oškrabaná": "oškra·ba·ná",
        "okopaniny": "oko·pa·ni·ny",
        "skopať": "sko·pať",
        "vkopaný": "vko·pa·ný",
        "rozbor": "roz·bor",
        "ôsmej": "ôs·mej",
        "usmeje": "usme·je",
        "pousmeje": "po·usme·je",
        "rozosmeje": "ro·zo·sme·je",
        "nerozosmeje": "ne·ro·zo·sme·je",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_seventieth_discovered_family_batch_keeps_only_rozo_zvon_seam():
    expected = {
        "rozozvonil": "ro·zo·zvo·nil",
        "rozvoniavať": "roz·vo·nia·vať",
        "bezstromovú": "bez·stro·mo·vú",
        "mnohostrom": "mno·ho·strom",
        "majstrom": "maj·strom",
        "ministrom": "mi·nis·trom",
        "orchestrom": "or·ches·trom",
        "svetlozlato": "svet·lo·zla·to",
        "trávovozlatozelená": "trá·vo·vo·zla·to·ze·le·ná",
        "kladkostrojov": "klad·ko·stro·jov",
        "nástrojovej": "ná·stro·jo·vej",
        "prístrojov": "prí·stro·jov",
        "ústrojov": "ústro·jov",
        "zazvonil": "za·zvo·nil",
        "ropucha": "ro·pu·cha",
        "opuchlina": "opuch·li·na",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_seventy_first_discovered_family_batch_keeps_only_three_compound_families():
    expected = {
        "spolukňazi": "spo·lu·kňa·zi",
        "spolukňazom": "spo·lu·kňa·zom",
        "novozjaveného": "no·vo·zja·ve·né·ho",
        "novozjavujúcou": "no·vo·zja·vu·jú·cou",
        "polozvieracej": "po·lo·zvie·ra·cej",
        "polozvieracích": "po·lo·zvie·ra·cích",
        "polozvieratý": "po·lo·zvie·ra·tý",
        "človekozvieraťom": "člo·ve·ko·zvie·ra·ťom",
        "okrikoval": "ok·ri·ko·val",
        "bezviera": "bez·vie·ra",
        "predzvieratami": "pred·zvie·ra·ta·mi",
        "nadkráľovskej": "nad·krá·ľov·skej",
        "prakráľovná": "pra·krá·ľov·ná",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_seventy_second_discovered_family_batch_keeps_only_two_compound_families():
    expected = {
        "ohňožrúti": "oh·ňo·žrú·ti",
        "písmenožrútstvo": "pís·me·no·žrút·stvo",
        "všežrúta": "vše·žrú·ta",
        "samostvoriteľkou": "sa·mo·stvo·ri·teľ·kou",
        "samostvoriteľom": "sa·mo·stvo·ri·te·ľom",
        "rotmajstrovi": "rot·maj·stro·vi",
        "rybmajstrovi": "ryb·maj·stro·vi",
        "stolmajstrov": "stol·maj·strov",
        "zmajstrovať": "zmaj·stro·vať",
        "opálenie": "opá·le·nie",
        "spálenie": "spá·le·nie",
        "upálenie": "upá·le·nie",
        "rozráža": "roz·rá·ža",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_seventy_third_discovered_family_batch_keeps_only_vysoko_skol_seam():
    expected = {
        "vysokoškolské": "vy·so·ko·škol·ské",
        "vysokoškoláci": "vy·so·ko·ško·lá·ci",
        "stredoškolskú": "stre·do·škol·skú",
        "vyškolenie": "vy·ško·le·nie",
        "ušliapali": "ušlia·pa·li",  # blind4000f, operator 2026-10-08
        "zmnožuje": "zmno·žu·je",
        "správou": "sprá·vou",
        "životosprávou": "ži·vo·to·sprá·vou",
        "druhoradej": "dru·ho·ra·dej",
        "mnohorakosť": "mno·ho·ra·kosť",
        "hrachora": "hra·cho·ra",
        "zhora": "zho·ra",
        "úhora": "úho·ra",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_seventy_fourth_discovered_family_batch_has_no_safe_new_seam():
    expected = {
        "spoluradca": "spo·lu·rad·ca",
        "poradca": "po·rad·ca",
        "veľradca": "veľ·rad·ca",
        "velezradca": "ve·le·zrad·ca",
        "vlastizradca": "vlas·ti·zrad·ca",
        "zradca": "zrad·ca",
        "spolužitie": "spo·lu·ži·tie",
        "nežitie": "ne·ži·tie",
        "použitie": "po·uži·tie",
        "využitie": "vy·uži·tie",
        "zneužitie": "zne·uži·tie",
        "bohoslovec": "bo·ho·slo·vec",
        "bohosloveckou": "bo·ho·slo·vec·kou",
        "uspôsobil": "uspô·so·bil",
        "neuspôsobil": "ne·uspô·so·bil",
        "prispôsobil": "pri·spô·so·bil",
        "nezdrapíte": "ne·zdra·pí·te",
        "rozdrapiť": "roz·dra·piť",
        "nerozdrapilo": "ne·roz·dra·pi·lo",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_seventy_fifth_discovered_family_batch_keeps_only_spolu_stolov_seam():
    expected = {
        "spolustolovníkom": "spo·lu·sto·lov·ní·kom",
        "spolustolovníkov": "spo·lu·sto·lov·ní·kov",
        "kostolov": "kos·to·lov",
        "zdrevenel": "zdre·ve·nel",
        "zdrevnatejú": "zdrev·na·te·jú",
        "arciesejca": "ar·ci·esej·ca",
        "neseje": "ne·se·je",
        "porozumenie": "po·ro·zu·me·nie",
        "šumenie": "šu·me·nie",
        "zvlečením": "zvle·če·ním",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_seventy_sixth_discovered_family_batch_keeps_only_clear_prefix_seams():
    expected = {
        "prieklep": "prie·klep",
        "prieklepové": "prie·kle·po·vé",
        "neodumiera": "ne·od·umie·ra",
        "neodumierajú": "ne·od·umie·ra·jú",
        "neodcestoval": "ne·od·ces·to·val",
        "scestovaný": "sces·to·va·ný",
        "sprieči": "sprie·či",
        "vzprieči": "vzprie·či",
        "ohanbia": "ohan·bia",
        "ohanbie": "ohan·bie",
        "preklepnúť": "pre·klep·núť",
        "odumierať": "od·umie·rať",
        "neumiera": "ne·umie·ra",
        "zmierať": "zmie·rať",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_seventy_seventh_discovered_family_batch_keeps_only_pre_dobr_seam():
    expected = {
        "predobré": "pre·dob·ré",
        "predobrého": "pre·dob·ré·ho",
        "predobrému": "pre·dob·ré·mu",
        "predobrý": "pre·dob·rý",
        "predobrým": "pre·dob·rým",
        "predobrať": "pred·obrať",
        "preddobrého": "pred·dob·ré·ho",
        "všedobré": "vše·dob·ré",
        "scivilizovaný": "sci·vi·li·zo·va·ný",
        "krovinatých": "kro·vi·na·tých",
        "uvedenie": "uve·de·nie",
        "zvedenie": "zve·de·nie",
        "zamračenie": "za·mra·če·nie",
        "omračujúce": "omra·ču·jú·ce",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_seventy_eighth_discovered_family_batch_keeps_only_clear_compound_seams():
    expected = {
        "mimopriestorové": "mi·mo·pries·to·ro·vé",
        "mimopriestorový": "mi·mo·pries·to·ro·vý",
        "časopriestorový": "ča·so·pries·to·ro·vý",
        "sedmospáč": "sed·mo·spáč",
        "sedmospáči": "sed·mo·spá·či",
        "sedmospáčov": "sed·mo·spá·čov",
        "nedosušeného": "ne·do·su·še·né·ho",
        "zosušilo": "zo·su·ši·lo",
        "ektoplazma": "ek·to·plaz·ma",
        "vplaziť": "vpla·ziť",
        "ohrýzať": "ohrý·zať",
        "priesmyk": "pries·myk",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_seventy_ninth_discovered_family_batch_keeps_only_clear_compound_seams():
    expected = {
        "spoluzľutovaniu": "spo·lu·zľu·to·va·niu",
        "všezľutovnej": "vše·zľu·tov·nej",
        "zrušenie": "zru·še·nie",
        "vzrušenie": "vzru·še·nie",
        "znervóznel": "zner·vóz·nel",
        "zmena": "zme·na",
        "zámena": "zá·me·na",
        "bremena": "bre·me·na",
        "písmenami": "pís·me·na·mi",
        "znamenajú": "zna·me·na·jú",
        "zdemoralizovaní": "zde·mo·ra·li·zo·va·ní",
        "sedemoktávový": "se·dem·ok·tá·vo·vý",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_eightieth_discovered_family_batch_keeps_only_clear_compound_seams():
    expected = {
        "telocvik": "te·lo·cvik",
        "telocvikom": "te·lo·cvi·kom",
        "novoprijatou": "no·vo·pri·ja·tou",
        "novoprijatí": "no·vo·pri·ja·tí",
        "nácvik": "ná·cvik",
        "výcviku": "vý·cvi·ku",
        "udržanie": "udr·ža·nie",
        "zdržanie": "zdr·ža·nie",
        "tryskáča": "trys·ká·ča",
        "tryskáčov": "trys·ká·čov",
        "poslaná": "pos·la·ná",
        "neposlaná": "ne·pos·la·ná",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_eighty_first_discovered_family_batch_needs_no_new_runtime_seam():
    expected = {
        "dôveryhodnosť": "dô·ve·ry·hod·nosť",
        "pozoruhodnosť": "po·zo·ru·hod·nosť",
        "vhodnosť": "vhod·nosť",
        "nevhodnosť": "ne·vhod·nosť",
        "neporušil": "ne·po·ru·šil",
        "oporu": "opo·ru",
        "sporu": "spo·ru",
        "generálporučík": "ge·ne·rál·po·ru·čík",
        "samočinnosťou": "sa·mo·čin·nos·ťou",
        "zločinnosť": "zlo·čin·nosť",
        "účinnosť": "účin·nosť",
        "doplnenie": "do·pl·ne·nie",
        "nesplnenie": "ne·spl·ne·nie",
        "splnenie": "spl·ne·nie",
        "protispise": "pro·ti·spi·se",
        "jaspisom": "jas·pi·som",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_eighty_second_discovered_family_batch_keeps_only_velko_spekulant_seam():
    expected = {
        "veľkošpekulanta": "veľ·ko·špe·ku·lan·ta",
        "veľkošpekulantovi": "veľ·ko·špe·ku·lan·to·vi",
        "uváženie": "uvá·že·nie",
        "zváženie": "zvá·že·nie",
        "škola": "ško·la",
        "školami": "ško·la·mi",
        "rukolapný": "ru·ko·lap·ný",
        "pozvoľnom": "po·zvoľ·nom",
        "svojvoľnom": "svoj·voľ·nom",
        "odovzdanosť": "odo·vzda·nosť",
        "usporiadanosť": "uspo·ria·da·nosť",
        "veľkolepý": "veľ·ko·le·pý",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_eighty_third_discovered_family_batch_keeps_only_safe_nested_seams():
    expected = {
        "neodohráva": "ne·odo·hrá·va",
        "neodohrávajú": "ne·odo·hrá·va·jú",
        "svetaskúsení": "sve·ta·skú·se·ní",
        "svetaskúsený": "sve·ta·skú·se·ný",
        "oboplávanie": "obo·plá·va·nie",
        "vplávanie": "vplá·va·nie",
        "vprúdi": "vprú·di",
        "vprúdiť": "vprú·diť",
        "ostrapkaná": "os·trap·ka·ná",
        "ostrapkanými": "os·trap·ka·ný·mi",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_eighty_fourth_discovered_family_batch_keeps_only_real_existing_seams():
    expected = {
        "učenie": "uče·nie",
        "poučenie": "po·uče·nie",
        "ponaučenie": "po·na·uče·nie",
        "mučenie": "mu·če·nie",
        "zaručenie": "za·ru·če·nie",
        "zdravie": "zdra·vie",
        "vyzdravie": "vy·zdra·vie",
        "vyzdraviete": "vy·zdra·vie·te",
        "vyzdravieť": "vy·zdra·vieť",
        "nevyzdravie": "ne·vy·zdra·vie",
        "ozdravie": "ozdra·vie",
        "ozdravieť": "ozdra·vieť",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_pri_prefix_is_recognised_in_the_slov_and_slus_families():
    assert hyphenate("príslovie") == "prí·slo·vie"
    assert hyphenate("príslovka") == "prí·slov·ka"
    assert hyphenate("príslušný") == "prí·sluš·ný"


def test_po_prefix_is_recognised_in_the_slus_family():
    assert hyphenate("poslušný") == "po·sluš·ný"
    assert hyphenate("neposlušnosť") == "ne·po·sluš·nosť"
    assert hyphenate("najposlušnejší") == "naj·po·sluš·nej·ší"


def test_batch_72_guarded_po_and_nested_prefix_families():
    expected = {
        "podať": "po·dať",
        "podajú": "po·da·jú",
        "nepodala": "ne·po·da·la",
        "podarený": "po·da·re·ný",
        "nepodarok": "ne·po·da·rok",
        "podeliť": "po·de·liť",
        "podeje": "po·de·je",
        "podela": "po·de·la",
        "podenka": "po·den·ka",
        "podeniek": "po·de·niek",
        "podesta": "po·des·ta",
        "podošva": "po·doš·va",
        "podieť": "po·dieť",
        "podierkovaný": "po·dier·ko·va·ný",
        "podívaná": "po·dí·va·ná",
        "podojiť": "po·do·jiť",
        "podomácky": "po·do·mác·ky",
        "podomový": "po·do·mo·vý",
        "podlý": "pod·lý",
        "podlo": "pod·lo",
        "podotknem": "po·dot·knem",
        "podotkol": "po·dot·kol",
        "podotýka": "po·do·tý·ka",
        "nepodieľali": "ne·po·die·ľa·li",
        "nepodujme": "ne·po·duj·me",
        "nepohla": "ne·po·hla",
        "nepohli": "ne·po·hli",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("nepodopiera") == "ne·po·do·pie·ra"
    assert hyphenate("podrobiť") == "pod·ro·biť"


def test_batch_129_keeps_the_po_hreb_seam():
    expected = {
        "pohreb": "po·hreb",
        "pohrebe": "po·hre·be",
        "pohrebiská": "po·hre·bis·ká",
        "pohrebník": "po·hreb·ník",
        "pohrebnými": "po·hreb·ný·mi",
        "pohrebníctvo": "po·hreb·níc·tvo",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_130_keeps_pol_quantity_and_polo_compound_seams():
    expected = {
        "pollibra": "pol·lib·ra",
        "polliter": "pol·li·ter",
        "pollitrovka": "pol·lit·rov·ka",
        "poloblázna": "po·lo·bláz·na",
        "poločlovek": "po·lo·člo·vek",
        "polofrancúzskych": "po·lo·fran·cúz·skych",
        "polohmotným": "po·lo·hmot·ným",
        "poloplášť": "po·lo·plášť",
        "poloplešatú": "po·lo·ple·ša·tú",
        "poloprázdna": "po·lo·prázd·na",
        "polopriznania": "po·lo·pri·zna·nia",
        "poloprorok": "po·lo·pro·rok",
        "poloslová": "po·lo·slo·vá",
        "polosmrteľné": "po·lo·smr·teľ·né",
        "polospánku": "po·lo·spán·ku",
        "polospoločenskom": "po·lo·spo·lo·čen·skom",
        "pološtrbinami": "po·lo·štr·bi·na·mi",
        "polotmavé": "po·lo·tma·vé",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("polostrov") == "pol·os·trov"


def test_batch_131_keeps_pol_polo_and_pomsty_compound_seams():
    expected = {
        "polotme": "po·lo·tme",
        "polozdivočených": "po·lo·zdi·vo·če·ných",
        "polozhnitá": "po·lo·zhni·tá",
        "polozrenie": "po·lo·zre·nie",
        "polročné": "pol·roč·né",
        "polrok": "pol·rok",
        "polrúra": "pol·rú·ra",
        "pomste": "po·mste",
        "pomstychtivá": "po·msty·chti·vá",
        "pomstychtivosť": "po·msty·chti·vosť",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("polostrov") == "pol·os·trov"
    assert hyphenate("robte") == "rob·te"


def test_batch_132_keeps_nested_po_prefixes_and_the_lexical_poplach_stem():
    expected = {
        "poodišiel": "po·od·išiel",
        "poodišli": "po·od·iš·li",
        "poodtiahnuté": "po·od·tiah·nu·té",
        "poodvihne": "po·od·vih·ne",
        "poohmatával": "po·ohma·tá·val",
        "pootáčal": "po·otá·čal",
        "pootočení": "po·oto·če·ní",
        "poplach": "po·plach",
        "poplachu": "po·pla·chu",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("poplakať") == "po·pla·kať"
    assert hyphenate("poplašiť") == "po·pla·šiť"
    assert hyphenate("ohmatať") == "ohma·tať"
    assert hyphenate("zaobísť") == "za·ob·ísť"


def test_batch_133_keeps_the_lexical_popruh_stem():
    expected = {
        "popruh": "pop·ruh",
        "popruhmi": "pop·ruh·mi",
        "popruhoch": "pop·ru·hoch",
        "popruhu": "pop·ru·hu",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("poprosiť") == "po·pro·siť"
    assert hyphenate("poprieť") == "po·prieť"


def test_batch_135_keeps_post_compound_and_postel_family_boundaries():
    expected = {
        "postgraduálny": "post·gra·du·ál·ny",
        "postgraduálne": "post·gra·du·ál·ne",
        "posteľ": "pos·teľ",
        "postele": "pos·te·le",
        "postieľkach": "pos·tieľ·kach",
        "postieľok": "pos·tie·ľok",
        "pošta": "poš·ta",
        "poštový": "poš·to·vý",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("postihnúť") == "po·stih·núť"
    assert hyphenate("postiť") == "pos·tiť"
    assert hyphenate("poštípal") == "po·ští·pal"


def test_batch_127_distinguishes_po_drazd_drep_driemk_from_pod_raz():
    expected = {
        "podráždená": "po·dráž·de·ná",
        "podráždiť": "po·dráž·diť",
        "podrepe": "po·dre·pe",
        "podriemkavali": "po·driem·ka·va·li",
        "podrážajú": "pod·rá·ža·jú",
        "podrážka": "pod·ráž·ka",
        "podrástlo": "pod·rást·lo",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_73_guarded_po_prefix_and_lexical_stem_families():
    expected = {
        "nepohne": "ne·po·hne",
        "nepohnú": "ne·po·hnú",
        "nepoklonila": "ne·po·klo·ni·la",
        "praskajúce": "pras·ka·jú·ce",
        "nepopraskajú": "ne·po·pras·ka·jú",
        "rozumieť": "ro·zu·mieť",
        "neporozumie": "ne·po·ro·zu·mie",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("praktický") == "prak·tic·ký"
    assert hyphenate("praarchív") == "pra·ar·chív"
    assert hyphenate("nepodopiera") == "ne·po·do·pie·ra"


def test_batch_79_nested_pri_klon_keeps_both_prefix_seams():
    assert hyphenate("nepriklonila") == "ne·pri·klo·ni·la"


def test_batch_80_keeps_nested_roz_oh_rozo_zrat_and_sknut_seams():
    assert hyphenate("nerozohnil") == "ne·roz·oh·nil"
    assert hyphenate("nerozožerú") == "ne·ro·zo·že·rú"
    assert hyphenate("nerisknem") == "ne·risk·nem"
    assert hyphenate("nerozlúsknem") == "ne·roz·lúsk·nem"
    assert hyphenate("magnete") == "mag·ne·te"


def test_batch_81_keeps_ne_before_s_prefixed_stems():
    assert hyphenate("nesčervenieš") == "ne·sčer·ve·nieš"
    assert hyphenate("nesčervivela") == "ne·sčer·vi·ve·la"
    assert hyphenate("nescudzoložíš") == "ne·scu·dzo·lo·žíš"
    assert hyphenate("nescio") == "nes·cio"


def test_batch_82_keeps_negative_nested_seams_and_padlo_past_forms():
    expected = {
        "nespadlo": "ne·spad·lo",
        "nedopadlo": "ne·do·pad·lo",
        "nespoluprežíva": "ne·spo·lu·pre·ží·va",
        "nesťahuje": "ne·sťa·hu·je",
        "neuchránia": "ne·uchrá·nia",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # -dlo nouns keep the suffix point as a variant; past forms have none.
    assert hyphenate("klopadlo", all_points=True) == "klo·pa·d·lo"
    assert hyphenate("kúpadlo", all_points=True) == "kú·pa·d·lo"
    assert hyphenate("stúpadlo") == "stú·pa·dlo"


def test_batch_83_keeps_nested_u_prefixes_and_d_final_past_forms():
    expected = {
        "neuchváti": "ne·uchvá·ti",
        "neudržateľnosti": "ne·udr·ža·teľ·nos·ti",
        "neuhladenou": "ne·uhla·de·nou",
        "Neuhryzne": "Ne·uhryz·ne",
        "neuhryznem": "ne·uhryz·nem",
        "neukradlo": "ne·ukrad·lo",
        "neumlčali": "ne·uml·ča·li",
        "neumĺkol": "ne·umĺ·kol",
        "neumŕtvil": "ne·umŕt·vil",
        "neupadlo": "ne·upad·lo",
        "neuplatňuje": "ne·uplat·ňu·je",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    protected = {
        "neutrál": "ne·ut·rál",
        "zrkadlo": "zr·kad·lo",
        "čerpadlo": "čer·pad·lo",
        "lietadlo": "lie·tad·lo",  # operator 2026-10-08
        "poslucháč": "po·slu·cháč",
        "neuposlúchnuté": "ne·upo·slúch·nu·té",
    }
    assert {word: hyphenate(word) for word in protected} == protected


def test_batch_84_keeps_the_nested_u_sporad_allomorph_seam():
    assert hyphenate("Neusporadúvala") == "Ne·uspo·ra·dú·va·la"
    assert hyphenate("neusporadúvali") == "ne·uspo·ra·dú·va·li"
    assert hyphenate("usporadúvala") == "uspo·ra·dú·va·la"


def test_batch_85_keeps_guarded_negative_and_nested_u_seams():
    expected = {
        "neutrpel": "ne·utr·pel",
        "neutŕžili": "ne·utŕ·ži·li",
        "neutvrdili": "ne·utvr·di·li",
        "neuvrhlo": "ne·uvrh·lo",
        "neuzdravujem": "ne·uzdra·vu·jem",
        "neuznám": "ne·uznám",
        "nevčasnými": "ne·včas·ný·mi",
        "nevchádzajte": "ne·vchá·dzaj·te",
        "nevčleňovali": "ne·včle·ňo·va·li",
        "nevďakom": "ne·vďa·kom",
        "nevdýchnete": "ne·vdých·ne·te",
        "nevdychuje": "ne·vdy·chu·je",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("usvedčiť") == "usved·čiť"
    assert hyphenate("uzdravený") == "uzdra·ve·ný"


def test_batch_86_keeps_guarded_negative_v_stem_seams():
    expected = {
        "nevkladá": "ne·vkla·dá",
        "nevkradlo": "ne·vkrad·lo",
        "nevkročíte": "ne·vkro·čí·te",
        "nevľúdnymi": "ne·vľúd·ny·mi",
        "nevmiešal": "ne·vmie·šal",
        "nevpadnem": "ne·vpad·nem",
        "nevpálili": "ne·vpá·li·li",
        "nevpili": "ne·vpi·li",
        "nevpláva": "ne·vplá·va",
        "nevplývajú": "ne·vplý·va·jú",
        "nevpúšťajú": "ne·vpúš·ťa·jú",
        "nevpustíte": "ne·vpus·tí·te",
        "nevsádzate": "ne·vsá·dza·te",
        "nevšednému": "ne·všed·né·mu",
        "nevšímavosti": "ne·vší·ma·vos·ti",
        "nevšimnúť": "ne·všim·núť",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("neviestkami") == "ne·viest·ka·mi"
    assert hyphenate("nevohnali") == "ne·vo·hna·li"
    assert hyphenate("nevrhla") == "ne·vrh·la"
    assert hyphenate("nevstanem") == "ne·vsta·nem"


def test_batch_87_keeps_guarded_negative_and_nested_vy_seams():
    expected = {
        "nevštepil": "ne·všte·pil",
        "nevštepíte": "ne·všte·pí·te",
        "nevťahuj": "ne·vťa·huj",
        "nevyhne": "ne·vy·hne",
        "nevykla": "ne·vyk·la",  # from vyknúť (blind4000g, operator 2026-10-08)
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("nevyhnutný") == "ne·vy·hnut·ný"
    assert hyphenate("nevykladaj") == "ne·vy·kla·daj"


def test_batch_88_keeps_the_nested_vy_schnut_seam():
    expected = {
        "nevyschli": "ne·vy·schli",
        "nevyschlo": "ne·vy·schlo",
        "nevyschne": "ne·vy·schne",
        "nevyschnú": "ne·vy·schnú",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("vyschli") == "vy·schli"


def test_batch_90_keeps_the_nested_vy_zniest_seam():
    assert hyphenate("nevyznejú") == "ne·vy·zne·jú"
    assert hyphenate("nevyznieva") == "ne·vy·znie·va"


def test_batch_91_keeps_guarded_nested_za_allomorph_seams():
    expected = {
        "nezačne": "ne·zač·ne",
        "nezačnú": "ne·zač·nú",
        "nezahla": "ne·za·hla",
        "nezahná": "ne·za·hná",
        "nezahnila": "ne·za·hni·la",
        "nezamkla": "ne·za·mkla",
        "nezamknuté": "ne·za·mknu·té",
        "nezamknutými": "ne·za·mknu·tý·mi",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("nezáklad") == "ne·zá·klad"


def test_batch_92_keeps_guarded_nested_za_seams():
    expected = {
        "nezaobíde": "ne·za·ob·íde",
        "nezaobišla": "ne·za·ob·iš·la",
        "nezaobišlo": "ne·za·ob·iš·lo",
        "nezapodieva": "ne·za·po·die·va",
        "nezapodievajte": "ne·za·po·die·vaj·te",
        "nezapodieval": "ne·za·po·die·val",
        "Nezapodievali": "Ne·za·po·die·va·li",
        "nezatkne": "ne·zat·kne",  # operator 2026-10-04: after t
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("nezaoberám") == "ne·za·obe·rám"
    assert hyphenate("nezaopatrí") == "ne·za·opat·rí"


def test_batch_93_keeps_the_nested_za_zat_seam_and_the_lexical_nezbed_stem():
    assert hyphenate("nezažne") == "ne·za·žne"
    assert hyphenate("nezažnú") == "ne·za·žnú"
    expected = {
        "nezbed": "nez·bed",
        "nezbedná": "nez·bed·ná",
        "nezbedník": "nez·bed·ník",
        "nezbednosť": "nez·bed·nosť",
        "nezbednosti": "nez·bed·nos·ti",
        "nezbednými": "nez·bed·ný·mi",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_94_keeps_negative_ne_before_nonsyllabic_z_and_past_zjedlo():
    expected = {
        "nezhltli": "ne·zhlt·li",
        "nezhrabli": "ne·zhrab·li",
        "nezhrdzavel": "ne·zhr·dza·vel",
        "nezhreš": "ne·zhreš",
        "nezhrnula": "ne·zhr·nu·la",
        "nezhromažďuje": "ne·zhro·maž·ďu·je",
        "nezhrozte": "ne·zhroz·te",
        "nezhustla": "ne·zhust·la",
        "nezjedlo": "ne·zjed·lo",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("jedlo") == "jed·lo"
    assert hyphenate("neziđu") == "neziđu"


def test_batch_95_keeps_the_lexical_nezn_stem():
    expected = {
        "nežná": "než·ná",
        "nežného": "než·né·ho",
        "nežnej": "než·nej",
        "nežnosť": "než·nosť",
        "nežnosťami": "než·nos·ťa·mi",
        "nežnosti": "než·nos·ti",
        "nežnosťou": "než·nos·ťou",
        "nežnou": "než·nou",
        "nežný": "než·ný",
        "nežnými": "než·ný·mi",
        "nezobrazuje": "ne·zo·bra·zu·je",
        "nezohľadňoval": "ne·zo·hľad·ňo·val",
        "nezohneš": "ne·zo·hneš",
        # Operator 2026-10-01: zo-|stať like zo-|stúpiť (Nezos-talo was a book error).
        "nezostal": "ne·zo·stal",
        "nezostáva": "ne·zo·stá·va",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("nezobral") == "ne·zo·bral"
    assert hyphenate("nezohnali") == "ne·zo·hna·li"
    assert hyphenate("nezohrieva") == "ne·zo·hrie·va"
    assert hyphenate("nezostarne") == "ne·zo·star·ne"


def test_batch_96_keeps_only_documented_prefix_and_compound_seams():
    expected = {
        "nezotročení": "ne·zot·ro·če·ní",
        "nezožne": "ne·zo·žne",
        "nezožnú": "ne·zo·žnú",
        "niekoľkodňové": "nie·koľ·ko·dňo·vé",
        "niekoľkoposchodovom": "nie·koľ·ko·po·scho·do·vom",
        "niekde": "nie·kde",
        "niekto": "nie·kto",
        "nikde": "ni·kde",
        "nikdy": "nik·dy",
        "prenikdy": "pre·nik·dy",
        "nikto": "ni·kto",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("niekdajší") == "niek·daj·ší"
    assert hyphenate("niklák") == "nik·lák"
    assert hyphenate("dobrôt") == "dob·rôt"
    assert hyphenate("sústo") == "sús·to"
    assert hyphenate("sústa") == "sús·ta"
    assert hyphenate("sústom") == "sús·tom"
    assert hyphenate("sústava") == "sú·sta·va"
    assert hyphenate("nezostrojí") == "ne·zo·stro·jí"


def test_batch_97_keeps_documented_foreign_and_morpheme_seams():
    expected = {
        "nonplusultra": "non·plus·ul·tra",
        "Northrup": "North·rup",
        "Northrupa": "North·ru·pa",
        "Novocainom": "No·vo·cai·nom",
        "novopovstalého": "no·vo·po·vsta·lé·ho",
        "novopovstanie": "no·vo·po·vsta·nie",
        "novostvoreného": "no·vo·stvo·re·né·ho",
        "novovzbudený": "no·vo·vzbu·de·ný",
        "novozdolanom": "no·vo·zdo·la·nom",
        "novozhotovenej": "no·vo·zho·to·ve·nej",
        "novozrodený": "no·vo·zro·de·ný",
        "novozvolený": "no·vo·zvo·le·ný",
        "Obadiáša": "Oba·di·á·ša",
        "obaja": "oba·ja",
        "obalamutiť": "oba·la·mu·tiť",
        "obale": "oba·le",
        "obalená": "oba·le·ná",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("obava") == "oba·va"
    assert hyphenate("obrúsil") == "obrú·sil"
    assert hyphenate("naivný") == "na·iv·ný"


def test_batch_98_blocks_false_ob_prefixes_in_documented_lexical_families():
    expected = {
        "obálka": "obál·ka",
        "obálkami": "obál·ka·mi",
        "obálok": "obá·lok",
        "obaľuje": "oba·ľu·je",
        "obaľujú": "oba·ľu·jú",
        "obecenstvo": "obe·cen·stvo",
        "obecenstvu": "obe·cen·stvu",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("obarených") == "oba·re·ných"
    assert hyphenate("občerstvenie") == "ob·čer·stve·nie"


def test_batch_99_blocks_false_ob_prefixes_across_obe_families():
    expected = {
        "obecný": "obec·ný",
        "obecných": "obec·ných",
        "obeda": "obe·da",
        "obedienciu": "obe·dien·ciu",
        "obedňajšiu": "obed·ňaj·šiu",
        "obedoval": "obe·do·val",
        "obehne": "obeh·ne",
        "obehnutí": "obeh·nu·tí",
        "obelhávať": "obel·há·vať",
        "obeliskových": "obe·lis·ko·vých",
        "obelstiť": "obe·lstiť",
        "oberačku": "obe·rač·ku",
        "oberačky": "obe·rač·ky",
        "oberajúcej": "obe·ra·jú·cej",
        "oberie": "obe·rie",
        "oberte": "ober·te",
        "obeseného": "obe·se·né·ho",
        "obesiť": "obe·siť",
        "obešli": "obeš·li",
        "obetavosťou": "obe·ta·vos·ťou",
        "Obetavý": "Obe·ta·vý",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("občerstvenie") == "ob·čer·stve·nie"
    assert hyphenate("oboznámiť") == "obo·zná·miť"


def test_batch_100_blocks_false_ob_prefixes_and_keeps_true_ones():
    expected = {
        "obeživo": "obe·ži·vo",
        "obežnica": "obež·ni·ca",
        "obézneho": "obéz·ne·ho",
        "obidvoch": "obi·dvoch",
        "obiehajú": "obie·ha·jú",
        "obiehanie": "obie·ha·nie",
        "obieľať": "obie·ľať",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("obhrýzať") == "ob·hrý·zať"
    assert hyphenate("obídeme") == "ob·íde·me"


def test_batch_101_blocks_false_ob_prefixes_and_keeps_true_ones():
    expected = {
        "obielené": "obie·le·né",
        "obiet": "obiet",
        "obilie": "obi·lie",
        "obitá": "obi·tá",
        "oboch": "oboch",
        "obočie": "obo·čie",
        "obohacovať": "obo·ha·co·vať",
        "obohatiť": "obo·ha·tiť",
        "Obohaťte": "Obo·hať·te",
        "obohnať": "obo·hnať",
        "obohnaného": "obo·hna·né·ho",
        "obojaký": "obo·ja·ký",
        "obojka": "oboj·ka",
        "obojpohlavná": "oboj·po·hlav·ná",
        "obojstranná": "oboj·stran·ná",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("obišiel") == "ob·išiel"
    assert hyphenate("obľahnúť") == "ob·ľah·núť"
    assert hyphenate("obohratá") == "obo·hra·tá"


def test_batch_102_handles_vocalized_obo_and_lexical_ob_lookalikes():
    expected = {
        "obolov": "obo·lov",
        "obolus": "obo·lus",
        "obom": "obom",
        "oboma": "obo·ma",
        "obopínať": "obo·pí·nať",
        "obopla": "obo·pla",
        "oboplávanie": "obo·plá·va·nie",
        "obopnúť": "obo·pnúť",
        "obopol": "obo·pol",
        "obore": "obo·re",
        "oboriť": "obo·riť",
        "oborovať": "obo·ro·vať",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("obplietlo") == "ob·pliet·lo"
    assert hyphenate("obrať") == "obrať"
    assert hyphenate("obruč") == "ob·ruč"
    assert hyphenate("obrúsila") == "obrú·si·la"
    assert hyphenate("oboznámiť") == "obo·zná·miť"
    assert hyphenate("obozretný") == "obo·zret·ný"


def test_batch_76_prefixed_zna_verbs_do_not_gain_a_false_na_suffix():
    expected = {
        "nepozná": "ne·po·zná",
        "neprahnite": "ne·prah·ni·te",
        "nerozpozná": "ne·roz·po·zná",
        "spozná": "spo·zná",
        "prizná": "pri·zná",
        "víťazná": "ví·ťaz·ná",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_76_predat_family_keeps_the_pre_prefix_seam():
    expected = {
        "predať": "pre·dať",
        "predajú": "pre·da·jú",
        "nepredala": "ne·pre·da·la",
        "predaný": "pre·da·ný",
        "predajná": "pre·daj·ná",
        "nepredávajú": "ne·pre·dá·va·jú",
        "predám": "pre·dám",
        "predísť": "pred·ísť",
        "predobrý": "pre·dob·rý",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_144_pre_d_families_keep_real_morpheme_boundaries():
    expected = {
        "predákov": "pre·dá·kov",
        "predátory": "pre·dá·to·ry",
        "predavač": "pre·da·vač",
        "predchnutý": "pred·chnu·tý",
        "predchnutného": "pred·chnut·né·ho",
        "predelená": "pre·de·le·ná",
        "prederavená": "pre·de·ra·ve·ná",
        "prederiete": "pre·de·rie·te",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("predadamiti") == "pred·ada·mi·ti"
    assert hyphenate("Predexistenciu") == "Pred·exis·ten·ciu"
    assert hyphenate("predgeologických") == "pred·ge·o·lo·gic·kých"


def test_batch_145_distinguishes_pre_pred_and_predo_families():
    expected = {
        "predikáciu": "pre·di·ká·ciu",
        "prediskutovali": "pre·dis·ku·to·va·li",
        "predispozície": "pre·dis·po·zí·cie",
        "predivná": "pre·div·ná",
        "predivuhodná": "pre·di·vu·hod·ná",
        "predná": "pred·ná",
        "predný": "pred·ný",
        "predohra": "pre·do·hra",
        "predoslať": "pre·do·slať",
        "predošlé": "pre·do·šlé",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("predišiel") == "pred·išiel"
    assert hyphenate("predísť") == "pred·ísť"
    assert hyphenate("predizbe") == "pred·iz·be"
    assert hyphenate("predobraz") == "pred·ob·raz"


def test_batch_146_distinguishes_pre_pred_and_predo_families():
    expected = {
        "predostiera": "pre·do·stie·ra",
        "predostrieť": "pre·do·strieť",
        "predrahý": "pre·dra·hý",
        "predrať": "pre·drať",
        "predražený": "pre·dra·že·ný",
        "predriekať": "pre·drie·kať",
        "predrieknuté": "pre·driek·nu·té",
        "predupal": "pre·du·pal",
        "predvčerajšia": "pred·vče·raj·šia",
        "predvčerom": "pred·vče·rom",
        "predpredvčerom": "pred·pred·vče·rom",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("predúčinku") == "pred·účin·ku"
    assert hyphenate("predurčiť") == "pred·ur·čiť"
    assert hyphenate("predvoj") == "pred·voj"
    assert hyphenate("predtvoru") == "pred·tvo·ru"


def test_batch_147_distinguishes_preglejka_and_pre_prefix_families():
    expected = {
        "preglejky": "pre·glej·ky",
        "preglgla": "pre·glg·la",
        "prekvapenie": "pre·kva·pe·nie",
        "prekvapkávať": "pre·kvap·ká·vať",
        "preľstená": "pre·ľste·ná",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_148_distinguishes_presn_and_pre_prefix_families():
    expected = {
        "prepošti": "pre·poš·ti",
        "prepoštov": "pre·poš·tov",
        "presný": "pres·ný",
        "presného": "pres·né·ho",
        "presnosť": "pres·nosť",
        "presníval": "pre·sní·val",
        "presnoril": "pre·sno·ril",
        "presťahovať": "pre·sťa·ho·vať",
        "presťahoval": "pre·sťa·ho·val",
        "preplieskal": "pre·plies·kal",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_149_keeps_pre_and_prie_prefix_boundaries():
    expected = {
        "presťahovať": "pre·sťa·ho·vať",
        "pretkaný": "pre·tka·ný",
        "pretnúť": "pre·tnúť",
        "pretrhnúť": "pre·trh·núť",
        "prezdobenom": "pre·zdo·be·nom",
        "prežhavená": "pre·žha·ve·ná",
        "priehľadný": "prie·hľad·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_150_distinguishes_prikrov_and_prikry_families():
    expected = {
        "priehrští": "prie·hrš·tí",
        "priehrštím": "prie·hrš·tím",
        "priekupníctvo": "prie·kup·níc·tvo",
        "príkrov": "prí·krov",
        "príkrovom": "prí·kro·vom",
        "príkrovu": "prí·kro·vu",
        "príkra": "prík·ra",
        "príkrejší": "prík·rej·ší",
        "príkro": "prík·ro",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert get_syllables("priehrští") == ["prie", "hrš", "tí"]
    assert {9, 10} <= set(break_points("priekupníctvo", all_points=True))


def test_batch_152_keeps_pri_stah_and_pri_stres_boundaries():
    expected = {
        "prisťahovalec": "pri·sťa·ho·va·lec",
        "prisťahovaní": "pri·sťa·ho·va·ní",
        "prístrešie": "prí·stre·šie",
        "prístreškami": "prí·streš·ka·mi",
        "prístrešok": "prí·stre·šok",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("prístroj") == "prí·stroj"
    assert hyphenate("prísvit") == "prí·svit"


def test_batch_153_keeps_pri_zrak_and_pro_initial_lexical_stems():
    expected = {
        "prízrakmi": "prí·zrak·mi",
        "problematické": "prob·le·ma·tic·ké",
        "prognostickú": "pro·gnos·tic·kú",  # operator 2026-11-29, like pro·gram
        "prognóza": "pro·gnó·za",
        "program": "pro·gram",
        "progresii": "prog·re·sii",
        "prosme": "pros·me",
        "prospech": "pro·spech",
        "prospeje": "pro·spe·je",
        "prospekt": "pros·pekt",
        "prosperovať": "pros·pe·ro·vať",
        "prospešná": "pro·speš·ná",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("prorokstvo") == "pro·rok·stvo"
    assert hyphenate("prozápadný") == "pro·zá·pad·ný"


def test_batch_154_keeps_pro_spiet_seam_and_proti_alkohol_seam():
    expected = {
        "prospie": "pro·spie",
        "prospieť": "pro·spieť",
        "protialkoholickej": "pro·ti·al·ko·ho·lic·kej",
        "protialkoholickú": "pro·ti·al·ko·ho·lic·kú",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("protiopatrenia") == "pro·ti·opat·re·nia"


def test_batch_155_distinguishes_lexical_stems_and_compound_seams():
    expected = {
        "protivenstiev": "pro·ti·ven·stiev",
        "protivný": "pro·tiv·ný",
        "protivníčke": "pro·tiv·níč·ke",
        "protivzbura": "pro·ti·vzbu·ra",
        "protizázraky": "pro·ti·záz·ra·ky",
        "Proust": "Proust",
        "prozreteľný": "pro·zre·teľ·ný",
        "prozreteľnosť": "pro·zre·teľ·nosť",
        "prvostvoreného": "pr·vo·stvo·re·né·ho",
        "prvotlači": "pr·vo·tla·či",
        "prvotriedna": "pr·vo·tried·na",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_156_keeps_psohlav_seam_and_foreign_consonant_graphemes():
    expected = {
        "psohlavca": "pso·hlav·ca",
        "Ptolemaios": "Pto·le·mai·os",
        "Ptolemaiovi": "Pto·le·mai·o·vi",
        "Pullmana": "Pull·ma·na",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # Ptolemaiovi is where the two part company: o is a syllable of its own, but
    # a break may not leave it standing alone, so -ovi stays whole in the break.
    assert get_syllables("Ptolemaiovi") == ["pto", "le", "mai", "o", "vi"]
    coinciding = {w: r for w, r in expected.items() if w != "Ptolemaiovi"}
    assert {word: get_syllables(word) for word in coinciding} == {
        word: result.casefold().split("·") for word, result in coinciding.items()
    }


def test_batch_157_keeps_rastlina_seam_and_inflectional_iach_nucleus():
    expected = {
        "rastlina": "rast·li·na",
        "rastlinách": "rast·li·nách",
        "rastlinkami": "rast·lin·ka·mi",
        "rastlinného": "rast·lin·né·ho",
        "rastlinstva": "rast·lin·stva",
        "reakciách": "re·ak·ci·ách",
        "relikviách": "re·lik·vi·ách",
        "reprezentáciách": "re·pre·zen·tá·ci·ách",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("radiátor") == "ra·di·á·tor"
    assert hyphenate("reprezentáciou") == "re·pre·zen·tá·ci·ou"


def test_batch_158_reuma_family_reads_eu_as_one_nucleus():
    expected = {
        "reumatické": "reu·ma·tic·ké",
        "reumatizmus": "reu·ma·tiz·mus",
        "reume": "reu·me",
        "reumu": "reu·mu",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("pneumatika") == "pneu·ma·ti·ka"
    assert hyphenate("neurológ") == "neu·ro·lóg"
    assert hyphenate("leukémia") == "leu·ké·mia"
    assert hyphenate("eufória") == "eu·fó·ria"
    assert hyphenate("Európa") == "Eu·ró·pa"


def test_podob_and_podiv_do_not_gain_a_false_pod_prefix():
    assert hyphenate("podoba") == "po·do·ba"
    assert hyphenate("napodobenie") == "na·po·do·be·nie"
    assert hyphenate("podivný") == "po·div·ný"


def test_dobr_family_does_not_gain_a_false_do_prefix():
    assert hyphenate("dobro") == "dob·ro"
    assert hyphenate("dobrom") == "dob·rom"
    assert hyphenate("dobrý") == "dob·rý"
    assert hyphenate("dobrota") == "dob·ro·ta"
    assert hyphenate("dobrák") == "dob·rák"
    assert hyphenate("dobrácka") == "dob·rác·ka"
    assert get_syllables("dobrom") == ["do", "brom"]
    assert hyphenate("dobrať") == "do·brať"
    assert hyphenate("dobrúsiť") == "do·brú·siť"


def test_dobro_compounds_keep_their_compositional_seam():
    assert hyphenate("dobroprajnosť") == "dob·ro·praj·nosť"
    assert hyphenate("dobrodruh") == "dob·ro·druh"
    assert get_syllables("dobroprajnosť") == ["do", "bro", "praj", "nosť"]


def test_dom_stems_are_not_mistaken_for_the_do_prefix():
    assert hyphenate("domkárov") == "dom·ká·rov"
    assert hyphenate("domnelý") == "dom·ne·lý"
    assert hyphenate("domnienka") == "dom·nien·ka"
    assert hyphenate("domnievať") == "dom·nie·vať"
    assert hyphenate("domlátenú") == "do·mlá·te·nú"


def test_batch_14_morpheme_seams_outweigh_cluster_fallbacks():
    expected = {
        "dorástli": "do·rást·li",
        "dorástlo": "do·rást·lo",
        "doštička": "doš·tič·ka",
        "dotknúť": "dot·knúť",  # operator 2026-10-04: after t
        "doviedlo": "do·vied·lo",
        "dovtedy": "do·vte·dy",
        "dôvtip": "dô·vtip",
        "dozdobená": "do·zdo·be·ná",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("doškriabané") == "do·škria·ba·né"


def test_st_final_past_participles_keep_their_grammatical_suffix():
    expected = {
        "hustla": "hust·la",
        "hustli": "hust·li",
        "hustlo": "hust·lo",
        "rástla": "rást·la",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_15_compounds_keep_their_compositional_seams():
    expected = {
        "drevoskladu": "dre·vo·skla·du",
        "drobnohľadov": "drob·no·hľa·dov",
        "dutohlavci": "du·to·hlav·ci",
        "dvetisícštyristo": "dve·ti·síc·šty·ri·sto",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_16_compounds_keep_their_compositional_seams():
    expected = {
        "dvojuchú": "dvoj·uchú",
        "etylalkoholu": "etyl·al·ko·ho·lu",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("dvojica") == "dvo·ji·ca"
    assert hyphenate("dvojitý") == "dvo·ji·tý"


def test_batch_18_fajn_family_distinguishes_compounds_from_ov_derivatives():
    expected = {
        "fajnšmeker": "fajn·šme·ker",
        "fajnšmekerka": "fajn·šme·ker·ka",
        "fajnšmekerstvo": "fajn·šme·ker·stvo",
        "fajnovo": "faj·no·vo",
        "fajnové": "faj·no·vé",
        "fajnovým": "faj·no·vým",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_los_angeles_adjective_family_uses_its_slovak_pronunciation():
    expected = {
        "losangeleskej": "los·an·ge·les·kej",
        "losangeleská": "los·an·ge·les·ká",
        "losangeleského": "los·an·ge·les·ké·ho",
        "losangeleských": "los·an·ge·les·kých",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_macarthur_adjective_family_preserves_the_name_pronunciation():
    assert hyphenate("macarthurovskej") == "mac·ar·thu·rov·skej"


def test_operator_approved_domestic_morpheme_seams_are_preferred():
    expected = {
        "apartmán": "apart·mán",
        "apartmáne": "apart·má·ne",
        "apartmánov": "apart·má·nov",
        "apartmánových": "apart·má·no·vých",
        "avantgardu": "avant·gar·du",
        "najposlednejšej": "naj·po·sled·nej·šej",
        "najposlednejšia": "naj·po·sled·nej·šia",
        "najposlednejšie": "naj·po·sled·nej·šie",
        "najposlednejšieho": "naj·po·sled·nej·šie·ho",
        "najposlednejšiemu": "naj·po·sled·nej·šie·mu",
        "najposlednejšiu": "naj·po·sled·nej·šiu",
        "najposlednejšom": "naj·po·sled·nej·šom",
        "najposlednejšou": "naj·po·sled·nej·šou",
        "najposlednejší": "naj·po·sled·nej·ší",
        "najposlednejších": "naj·po·sled·nej·ších",
        "najposlednejším": "naj·po·sled·nej·ším",
        "najúhlavnejších": "naj·ú·hlav·nej·ších",
        "najúhlavnejším": "naj·ú·hlav·nej·ším",
        "naposledy": "na·po·sle·dy",
        "neposlednom": "ne·po·sled·nom",
        "obojpohlavná": "oboj·po·hlav·ná",
        "obojpohlavné": "oboj·po·hlav·né",
        "poslednýkrát": "po·sled·ný·krát",
        "zákryty": "zá·kry·ty",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert 6 not in break_points("najposlednejšia", all_points=True)
    assert {2, 3} <= set(break_points("poslednýkrát", all_points=True))
    assert hyphenate("páčidlá") == "pá·čid·lá"
    assert {4, 5} <= set(break_points("páčidlá", all_points=True))


def test_rudo_compound_is_limited_to_the_hlav_family():
    assert hyphenate("Rudohlavcom") == "Ru·do·hlav·com"
    assert hyphenate("rudonosý") == "ru·do·no·sý"


def test_batch_19_gramo_compound_keeps_its_compositional_seam():
    assert hyphenate("gramoplatňami") == "gra·mo·plat·ňa·mi"
    assert hyphenate("gramofón") == "gra·mo·fón"


def test_batch_20_hemi_compound_keeps_its_compositional_seam():
    assert hyphenate("hemisféry") == "he·mi·sfé·ry"


def test_inter_compositum_does_not_split_lexical_interes_and_interier_stems():
    expected = {
        "interesentov": "in·te·re·sen·tov",
        "interesovať": "in·te·re·so·vať",
        "interiér": "in·te·ri·ér",
        "interiérový": "in·te·ri·é·ro·vý",
        "interakcia": "in·ter·ak·cia",
        "interurbánny": "in·ter·ur·bán·ny",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_inflected_teen_numeral_keeps_its_seams_inside_hundreds():
    expected = {
        "sedemstošestnástku": "se·dem·sto·šest·nást·ku",
        "dvestojedenástka": "dve·sto·je·de·nást·ka",
        "päťstodevätnástkou": "päť·sto·de·vät·nást·kou",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("sedemnástke") == "se·dem·nást·ke"


def test_semien_family_does_not_gain_a_false_semi_compound_seam():
    expected = {
        "semienka": "se·mien·ka",
        "semienkach": "se·mien·kach",
        "semienko": "se·mien·ko",
        "semienkom": "se·mien·kom",
        "semienku": "se·mien·ku",
        "semienok": "se·mie·nok",
        "semienkami": "se·mien·ka·mi",
        "semienkový": "se·mien·ko·vý",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("semifinále") == "se·mi·fi·ná·le"


def test_audited_linking_vowel_compounds_keep_their_compositional_seam():
    expected = {
        "bielovlasý": "bie·lo·vla·sý",
        "bledozlaté": "ble·do·zla·té",
        "blahoprajný": "bla·ho·praj·ný",
        "bohočlovek": "bo·ho·člo·vek",
        "bohoslužba": "bo·ho·služ·ba",
        "bleskozvod": "bles·ko·zvod",
        "celoštátny": "ce·lo·štát·ny",
        "červenovlasý": "čer·ve·no·vla·sý",
        "hnedovlasá": "hne·do·vla·sá",
        "holobradý": "ho·lo·bra·dý",
        "holobriadok": "ho·lo·bria·dok",
        "holohlavý": "ho·lo·hla·vý",
        "hromozvod": "hro·mo·zvod",
        "ohňovzdorná": "oh·ňo·vzdor·ná",
        "hrôzostrašný": "hrô·zo·straš·ný",
        "hrôzovláda": "hrô·zo·vlá·da",
        "hrubohmotný": "hru·bo·hmot·ný",
        "hrubozmyslový": "hru·bo·zmys·lo·vý",
        "inohmotný": "ino·hmot·ný",
        "jasnozrivý": "jas·no·zri·vý",
        "jedinovládca": "je·di·no·vlád·ca",
        "jemnohmotný": "jem·no·hmot·ný",
        "Juhoslávie": "Ju·ho·slá·vie",
        "kosodrevina": "ko·so·dre·vi·na",
        "kosoštvorec": "ko·so·štvo·rec",
        "kozmografický": "koz·mo·gra·fic·ký",
        "krepovlasý": "kre·po·vla·sý",
        "krivoprísažný": "kri·vo·prí·saž·ný",
        "krížokvetý": "krí·žo·kve·tý",
        "krutovláda": "kru·to·vlá·da",
        "krviprelievanie": "kr·vi·pre·lie·va·nie",
        "krvosmilstvo": "kr·vo·smil·stvo",
        "kučeravohlavý": "ku·če·ra·vo·hla·vý",
        "kušostrelec": "ku·šo·stre·lec",
        "ľanovlasý": "ľa·no·vla·sý",
        "letokruhy": "le·to·kru·hy",
        "leukoplast": "leu·ko·plast",
        "ľubozvučný": "ľu·bo·zvuč·ný",
        "ľudoprázdny": "ľu·do·prázd·ny",
        "lukostrelec": "lu·ko·stre·lec",
        "lykožrút": "ly·ko·žrút",
        "lyrochvostov": "ly·ro·chvos·tov",
        "málokde": "má·lo·kde",
        "máloktorým": "má·lo·kto·rým",
        "málovravný": "má·lo·vrav·ný",
        "márnotratný": "már·no·trat·ný",
        "medenoplavými": "me·de·no·pla·vý·mi",
        "medosladký": "me·do·slad·ký",
        "melodramatickému": "me·lo·dra·ma·tic·ké·mu",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("celostný") == "ce·lost·ný"
    assert hyphenate("červenosť") == "čer·ve·nosť"
    assert hyphenate("hnedosť") == "hne·dosť"
    assert hyphenate("holosť") == "ho·losť"
    assert hyphenate("hrubosť") == "hru·bosť"
    assert hyphenate("celistvý") == "ce·lis·tvý"
    assert hyphenate("málosti") == "má·los·ti"
    assert hyphenate("márnosti") == "már·nos·ti"
    assert hyphenate("medenosť") == "me·de·nosť"
    assert hyphenate("medovina") == "me·do·vi·na"
    assert hyphenate("melodický") == "me·lo·dic·ký"


def test_batch_33_guarded_compounds_and_mini_lookalikes():
    assert hyphenate("miligramov") == "mi·li·gra·mov"
    assert hyphenate("mimohmotného") == "mi·mo·hmot·né·ho"
    assert hyphenate("miliarda") == "mi·li·ar·da"
    assert hyphenate("miliardtinami") == "mi·li·ard·ti·na·mi"
    assert hyphenate("miliardtinu") == "mi·li·ard·ti·nu"
    assert hyphenate("mimochodom") == "mi·mo·cho·dom"
    assert hyphenate("minieme") == "mi·nie·me"
    assert hyphenate("miniete") == "mi·nie·te"
    assert hyphenate("minister") == "mi·nis·ter"
    assert hyphenate("ministra") == "mi·nis·tra"
    assert hyphenate("miništrant") == "mi·niš·trant"
    assert hyphenate("minisukňa") == "mi·ni·suk·ňa"
    assert hyphenate("minigolf") == "mi·ni·golf"


def test_batch_34_productive_morpheme_boundaries():
    expected = {
        "miništrovať": "mi·niš·tro·vať",
        "miništrujú": "mi·niš·tru·jú",
        "mľasknutiami": "mľask·nu·tia·mi",
        "momentkovejšie": "mo·ment·ko·vej·šie",
        "mnohohlavej": "mno·ho·hla·vej",
        "mnohohrannému": "mno·ho·hran·né·mu",
        "mnohoskúsení": "mno·ho·skú·se·ní",
        "mnohosľubný": "mno·ho·sľub·ný",
        "mnohoštítovú": "mno·ho·ští·to·vú",
        "mnohostrannosť": "mno·ho·stran·nosť",
        "mnohostrom": "mno·ho·strom",
        "mnohotlam": "mno·ho·tlam",
        "mnohotvárnosť": "mno·ho·tvár·nosť",
        "mnohovládcovia": "mno·ho·vlád·co·via",
        "mnohovravnosť": "mno·ho·vrav·nosť",
        "mnohožrúta": "mno·ho·žrú·ta",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("mnohosti") == "mno·hos·ti"
    assert hyphenate("mnohostnejšie") == "mno·host·nej·šie"


def test_batch_35_compounds_and_prefix_lookalikes():
    expected = {
        "moreplavba": "mo·re·plav·ba",
        "mrchožrútom": "mr·cho·žrú·tom",
        "mrkvovlasého": "mrk·vo·vla·sé·ho",
        "nácvik": "ná·cvik",
        "nácviku": "ná·cvi·ku",
        "nadácie": "na·dá·cie",
        "nadáciou": "na·dá·ci·ou",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("morela") == "mo·re·la"
    assert hyphenate("mrchavý") == "mr·cha·vý"
    assert hyphenate("mrkvový") == "mrk·vo·vý"
    assert hyphenate("nadpriemerný") == "nad·prie·mer·ný"


def test_batch_36_na_prefix_roots_do_not_become_false_nad_prefixes():
    expected = {
        "nadaného": "na·da·né·ho",
        "nadarmo": "na·dar·mo",
        "nadávanie": "na·dá·va·nie",
        "nadeliť": "na·de·liť",
        "nadeľujem": "na·de·ľu·jem",
        "nadevšetko": "na·de·všet·ko",
        "nadiktovať": "na·dik·to·vať",
        "nadivoko": "na·di·vo·ko",
        "nadobro": "na·dob·ro",
        "nadobúdanie": "na·do·bú·da·nie",
        "nadoďakovať": "na·do·ďa·ko·vať",
        "nadojené": "na·do·je·né",
        "nadopovaný": "na·do·po·va·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("nadchnúť") == "nad·chnúť"
    assert hyphenate("nadešiel") == "na·de·šiel"
    assert hyphenate("nadíde") == "nad·íde"
    assert hyphenate("nadočnicový") == "nad·oč·ni·co·vý"
    assert hyphenate("nadkrbový") == "nad·kr·bo·vý"


def test_batch_37_na_and_na_prefix_roots_keep_their_morpheme_seams():
    expected = {
        "nadoraz": "na·do·raz",
        "nadostač": "na·do·stač",
        "nadrobno": "na·drob·no",
        "nadurený": "na·du·re·ný",
        "nadutosti": "na·du·tos·ti",
        "nadúvanie": "na·dú·va·nie",
        "nádvorie": "ná·dvo·rie",
        "náhľad": "ná·hľad",
        "náhrobok": "ná·hro·bok",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("nadučenec") == "nad·uče·nec"
    assert hyphenate("nadvihnúť") == "na·dvih·núť"
    assert hyphenate("nadzmyslový") == "nad·zmys·lo·vý"


def test_batch_38_na_j_roots_do_not_become_false_superlatives():
    expected = {
        "najala": "na·ja·la",
        "najali": "na·ja·li",
        "najatého": "na·ja·té·ho",
        "najatým": "na·ja·tým",
        "najavo": "na·ja·vo",
        "najazdené": "na·jaz·de·né",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("najarogantnejší") == "naj·aro·gant·nej·ší"
    assert hyphenate("najbezohľadnejší") == "naj·bez·ohľad·nej·ší"


def test_batch_39_na_j_roots_do_not_become_false_superlatives():
    expected = {
        "najedia": "na·je·dia",
        "najedla": "na·jed·la",
        "najedli": "na·jed·li",
        "najedol": "na·je·dol",
        "najedz": "na·jedz",
        "najedzme": "na·jedz·me",
        "najedzte": "na·jedz·te",
        "najeme": "na·je·me",
        "najemno": "na·jem·no",
        "najesť": "na·jesť",
        "naježená": "na·je·že·ná",
        "naježené": "na·je·že·né",
        "naježil": "na·je·žil",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("najenergickejšie") == "naj·ener·gic·kej·šie"
    assert hyphenate("najestetickejšie") == "naj·es·te·tic·kej·šie"
    assert hyphenate("najéterickejších") == "naj·éte·ric·kej·ších"
    assert hyphenate("najextrémnejšie") == "naj·ex·trém·nej·šie"


def test_batch_40_na_jim_root_does_not_become_a_false_superlative():
    expected = {
        "najíma": "na·jí·ma",
        "najímajú": "na·jí·ma·jú",
        "najímal": "na·jí·mal",
        "najímam": "na·jí·mam",
        "najímať": "na·jí·mať",
        "najímate": "na·jí·ma·te",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("najideálnejšie") == "naj·ide·ál·nej·šie"
    assert hyphenate("najinteligentnejšie") == "naj·in·te·li·gent·nej·šie"
    assert hyphenate("najistejšie") == "naj·is·tej·šie"


@pytest.mark.parametrize("ending,marked", [
    ("ý", "ný"), ("á", "ná"), ("é", "né"), ("ú", "nú"), ("í", "ní"),
    ("ého", "né·ho"), ("ému", "né·mu"), ("ej", "nej"), ("om", "nom"),
    ("ou", "nou"), ("ých", "ných"), ("ým", "ným"), ("ými", "ný·mi"),
])
def test_compound_passive_participle_keeps_linking_vowel(ending, marked):
    # PSP V.1.d: novo|prebudený retains both compound and prefix boundaries.
    word = "novoprebuden" + ending
    expected = "no·vo·pre·bu·de·" + marked
    assert hyphenate(word) == expected
    assert "·".join(get_syllables(word)) == expected
    assert hyphenate(word.upper()) == expected.upper()


def test_compound_participle_fallback_preserves_existing_analysis():
    assert hyphenate("novostvárnené") == "no·vo·stvár·ne·né"
    assert hyphenate("staroosvedčenými") == "sta·ro·os·ved·če·ný·mi"
    assert hyphenate("rozradostený") == "roz·ra·dos·te·ný"
    assert hyphenate("vyšetrovali") == "vy·šet·ro·va·li"


def test_legacy_compound_participle_requires_verb_and_noninferred_first(monkeypatch):
    import slabika.syllabify as engine
    monkeypatch.setattr(engine, "_GENERATED_HEAD_PARADIGMS", None)
    assert engine._generated_compositum("novoprebudený") == ("novo", "prebudený")
    monkeypatch.setitem(engine._GENERATED_HEADS, "prebud", "root")
    assert engine._generated_compositum("novoprebudený") is None
    monkeypatch.setitem(engine._GENERATED_HEADS, "prebud", "verb")
    monkeypatch.setattr(engine, "_INFERRED_FIRST_MEMBERS", engine._INFERRED_FIRST_MEMBERS | {"novo"})
    assert engine._generated_compositum("novoprebudený") is None


def test_batch_41_lz_root_keeps_the_superlative_prefix_seam():
    assert hyphenate("lživý") == "lži·vý"
    assert hyphenate("najlživejšie") == "naj·lži·vej·šie"
    assert hyphenate("najlživejšou") == "naj·lži·vej·šou"
    assert hyphenate("najľstivejší") == "naj·ľsti·vej·ší"
    assert hyphenate("predlžovať") == "pre·dl·žo·vať"


def test_batch_42_nested_one_letter_prefixes_keep_guarded_root_seams():
    expected = {
        "najneohrozenejšieho": "naj·ne·ohro·ze·nej·šie·ho",
        "najneotrasiteľnejšej": "naj·ne·otra·si·teľ·nej·šej",
        "najneúplatnejšia": "naj·ne·úplat·nej·šia",
        "najneusporiadanejšia": "naj·ne·uspo·ria·da·nej·šia",
        "najneústupnejšou": "naj·ne·ústup·nej·šou",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("ohromný") == "ohrom·ný"
    assert hyphenate("otrok") == "ot·rok"
    assert hyphenate("úplný") == "úpl·ný"
    assert hyphenate("ústredný") == "ústred·ný"
    assert hyphenate("uspávanka") == "uspá·van·ka"


def test_batch_52_nested_u_prefix_keeps_guarded_root_seams():
    expected = {
        "najupokojujúcejšiu": "naj·upo·ko·ju·jú·cej·šiu",
        "najurodzenejších": "naj·uro·dze·nej·ších",
        "najuspokojivejšie": "naj·uspo·ko·ji·vej·šie",
        "najušľachtilejšie": "naj·ušľach·ti·lej·šie",
        "najutajenejšia": "naj·uta·je·nej·šia",
        "najutláčanejší": "naj·utlá·ča·nej·ší",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("usilovný") == "usi·lov·ný"
    assert hyphenate("urputný") == "ur·put·ný"
    assert hyphenate("užitočný") == "uži·toč·ný"


def test_batch_43_y_cannot_start_a_prefix_remainder():
    expected = {
        "obyčaj": "oby·čaj",
        "obydlie": "obyd·lie",
        "obytný": "obyt·ný",
        "obyvateľ": "oby·va·teľ",
        "obávaný": "obá·va·ný",
        "najobávanejší": "naj·obá·va·nej·ší",
        "najobyčajnejší": "naj·oby·čaj·nej·ší",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert get_syllables("obyčaj") == ["o", "by", "čaj"]
    assert hyphenate("najobyčajnejší", contextual=True) == "naj·o·by·čaj·nej·ší"
    assert hyphenate("obývať") == "obý·vať"


def test_batch_44_nested_o_prefix_keeps_guarded_root_seams():
    assert hyphenate("najopodstatnenejšia") == "naj·opod·stat·ne·nej·šia"
    assert hyphenate("najopravdivejší") == "naj·oprav·di·vej·ší"
    assert hyphenate("ohromný") == "ohrom·ný"
    assert hyphenate("opatrný") == "opa·tr·ný"


def test_batch_45_nested_o_prefix_and_ostro_compound_keep_guarded_seams():
    expected = {
        "najoprávnenejší": "naj·opráv·ne·nej·ší",
        "najopustenejšie": "naj·opus·te·nej·šie",
        "najoslnivejšie": "naj·osl·ni·vej·šie",
        "najostrieľanejších": "naj·ostrie·ľa·nej·ších",
        "najostrozrakejší": "naj·os·tro·zra·kej·ší",
        "najotrhanejší": "naj·otr·ha·nej·ší",
        "najotupenejší": "naj·otu·pe·nej·ší",
        "najoživujúcejšie": "naj·oži·vu·jú·cej·šie",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("osobný") == "osob·ný"
    assert hyphenate("otravný") == "otrav·ný"
    assert hyphenate("otvorený") == "ot·vo·re·ný"
    assert hyphenate("ostrosť") == "os·trosť"
    assert hyphenate("ostrovný") == "os·trov·ný"
    assert hyphenate("ozdobný") == "ozdob·ný"


def test_prie_hlad_and_prie_hrad_families_keep_their_root_seams():
    expected = {
        "priehľad": "prie·hľad",
        "priehľadný": "prie·hľad·ný",
        "polopriehľadné": "po·lo·prie·hľad·né",
        "priehrada": "prie·hra·da",
        "priehradný": "prie·hrad·ný",
        "náhrada": "ná·hra·da",
        "náhradný": "ná·hrad·ný",
        "záhrada": "zá·hra·da",
        "záhradník": "zá·hrad·ník",
        "predzáhradka": "pred·zá·hrad·ka",
        "vinohrad": "vi·no·hrad",
        "vinohradníci": "vi·no·hrad·ní·ci",
        "Petrohrad": "Pet·ro·hrad",
        "Belehrad": "Be·le·hrad",
        "Belehradu": "Be·le·hra·du",
        "belehradský": "be·le·hrad·ský",
        "najpriehľadnejšia": "naj·prie·hľad·nej·šia",
        "najnepriehľadnejšiu": "naj·ne·prie·hľad·nej·šiu",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("Leningrad") == "Le·nin·grad"
    assert hyphenate("chradnúť") == "chrad·núť"
    assert hyphenate("ohrada") == "ohra·da"
    assert hyphenate("uhradiť") == "uhra·diť"
    assert hyphenate("uhrádzať") == "uhrá·dzať"
    assert hyphenate("úhrada") == "úhra·da"


def test_batch_46_lexical_stems_and_pravdo_compound_keep_their_seams():
    expected = {
        "najpospolitejší": "naj·po·spo·li·tej·ší",
        "najpotrebnejší": "naj·po·treb·nej·ší",
        "najpraktickejšie": "naj·prak·tic·kej·šie",
        "najpravdovravnejší": "naj·prav·do·vrav·nej·ší",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("pokročilý") == "po·kro·či·lý"
    assert hyphenate("posvätný") == "po·svät·ný"
    assert hyphenate("pradávny") == "pra·dáv·ny"


def test_operator_approved_third_scale_1000_native_forms():
    expected = {
        "mastňákom": "mast·ňá·kom",
        "opotrebovaný": "o·po·tre·bo·va·ný",
        "opotrebovaných": "o·po·tre·bo·va·ných",
        "opotrebovaným": "o·po·tre·bo·va·ným",
        "opotrebovanými": "o·po·tre·bo·va·ný·mi",
        "opotrebovávané": "o·po·tre·bo·vá·va·né",
        "opotrebuje": "o·po·tre·bu·je",
        "opotrebúva": "o·po·tre·bú·va",
        "opotrebúvali": "o·po·tre·bú·va·li",
        "púštneho": "púšt·ne·ho",
        "púštny": "púšt·ny",
        "púštnych": "púšt·nych",
        "púštnym": "púšt·nym",
        "velectení": "ve·le·cte·ní",
        "zneuctenia": "zne·uc·te·nia",
        "zneucteniam": "zne·uc·te·niam",
        "zneuctenie": "zne·uc·te·nie",
        "zneuctená": "zne·uc·te·ná",
        "zneuctené": "zne·uc·te·né",
        "zneuctením": "zne·uc·te·ním",
        "zneuctený": "zne·uc·te·ný",
        "zneuctených": "zne·uc·te·ných",
        "zneucteným": "zne·uc·te·ným",
        "čarohra": "ča·ro·hra",
        "puoriadne": "puo·riad·ne",
        "nacpal": "na·cpal",
        "duchaprítomnosti": "du·cha·prí·tom·nos·ti",
        "duchaprítomnosť": "du·cha·prí·tom·nosť",
        "duchaprítomná": "du·cha·prí·tom·ná",
        "dvojokamihov": "dvoj·o·ka·mi·hov",
        "Polovpravo": "Po·lo·vpra·vo",
        "neupotrebiteľnom": "ne·u·po·tre·bi·teľ·nom",
        "neupotrebiteľným": "ne·u·po·tre·bi·teľ·ným",
        "nesčetnými": "ne·sčet·ný·mi",
        "nactiutŕhačskými": "na·cti·utŕ·hač·ský·mi",
        "nesčíselne": "ne·sčí·sel·ne",
        "nemstí": "ne·mstí",
        "prelstí": "pre·lstí",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_third_scale_1000_rules_cover_families_without_nearby_collisions():
    family_forms = {
        "mastňákovi": "mast·ňá·ko·vi",
        "púštnej": "púšt·nej",
        "púštnom": "púšt·nom",
        "púštnou": "púšt·nou",
        "púštnik": "púšt·nik",
        "velectený": "ve·le·cte·ný",
        "zneuctenú": "zne·uc·te·nú",
        "nezneuctený": "ne·zne·uc·te·ný",
        "čarohry": "ča·ro·hry",
        "puoriadny": "puo·riad·ny",
        "nacpať": "na·cpať",
        "nacpala": "na·cpa·la",
        "duchaprítomnosťou": "du·cha·prí·tom·nos·ťou",
        "dvojokamihový": "dvoj·o·ka·mi·ho·vý",
        "nesčetný": "ne·sčet·ný",
        "nactiutŕhačským": "na·cti·utŕ·hač·ským",
        "nesčíselnými": "ne·sčí·sel·ný·mi",
        "nemstiť": "ne·mstiť",
        "prelstia": "pre·lstia",
    }
    nearby_forms = {
        "púšťať": "púš·ťať",
        "zneužiť": "zne·užiť",
        "zneužitie": "zne·uži·tie",
        "neučený": "ne·uče·ný",
        "nacvičiť": "na·cvi·čiť",
        "čarodej": "ča·ro·dej",
        "poriadne": "po·riad·ne",
        "dvojakosť": "dvo·ja·kosť",
        "polovica": "po·lo·vi·ca",
        "polovodič": "po·lo·vo·dič",
        "nemčina": "nem·či·na",
        "prelúdium": "pre·lú·di·um",
        "potrestať": "po·tres·tať",
        "neukladajú": "ne·ukla·da·jú",
    }
    assert {word: hyphenate(word) for word in family_forms} == family_forms
    assert {word: hyphenate(word) for word in nearby_forms} == nearby_forms


def test_potreb_family_keeps_psp_attested_morpheme_boundary():
    expected = {
        "potreba": "po·tre·ba",
        "potrebný": "po·treb·ný",
        "nepotrebný": "ne·po·treb·ný",
        "potrebovali": "po·tre·bo·va·li",
        "nepotrebovali": "ne·po·tre·bo·va·li",
        "neopotrebovali": "ne·opo·tre·bo·va·li",
        "neopotrebovateľný": "ne·opo·tre·bo·va·teľ·ný",
        "neopotrebuje": "ne·opo·tre·bu·je",
        "spotreba": "spo·tre·ba",
        "nespotrebované": "ne·spo·tre·bo·va·né",
        "nespotrebuje": "ne·spo·tre·bu·je",
        "upotrebiť": "upo·tre·biť",
        "neupotrebiteľnom": "ne·u·po·tre·bi·teľ·nom",
        "neupotrebiteľným": "ne·u·po·tre·bi·teľ·ným",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    for word in expected:
        potreb_start = word.casefold().find("potreb")
        po_tre = potreb_start + 2
        pot_re = potreb_start + 3
        points = break_points(word, all_points=True, contextual=True)
        assert po_tre in points
        assert pot_re not in points


def test_cten_family_keeps_its_root_against_the_two_consonant_rule():
    expected = {
        "poctený": "po·cte·ný",
        "poctenú": "po·cte·nú",
        "zneuctený": "zne·uc·te·ný",
        "zneuctenie": "zne·uc·te·nie",
        "nezneuctenú": "ne·zne·uc·te·nú",
        "vysokoctený": "vy·so·ko·cte·ný",
        "najvysokoctenejší": "naj·vy·so·ko·cte·nej·ší",
        "veľactený": "ve·ľa·cte·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_the_czechoslovakia_paradigms_keep_the_compound_seam():
    # Česko + slovensko: the compound seam outranks the mechanical section 4.3
    # point inside the -kosl- cluster, and it holds across the whole paradigm.
    expected = {
        "Československo": "Čes·ko·slo·ven·sko",
        "Československa": "Čes·ko·slo·ven·ska",
        "Československu": "Čes·ko·slo·ven·sku",
        "Československom": "Čes·ko·slo·ven·skom",
        "československý": "čes·ko·slo·ven·ský",
        "československého": "čes·ko·slo·ven·ské·ho",
        "československými": "čes·ko·slo·ven·ský·mi",
        "československá": "čes·ko·slo·ven·ská",
        "československej": "čes·ko·slo·ven·skej",
        "českoslovenština": "čes·ko·slo·ven·šti·na",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # The short Czech adjective is no compound and keeps its own division.
    assert hyphenate("českého") == "čes·ké·ho"


def test_bound_second_member_hlav_is_found_from_the_member_side():
    # The seam is licensed by the recurring second member -hlav-, not by a
    # list of permitted first parts: bole-, zlato- and vajco- are unrelated
    # heads and none of them has to be enumerated for the seam to be seen.
    # Section 3.4's linking vowel is -o- in a nominal compound and -e- in a
    # verbal one (bolí + hlava), the same shape as Bele·hrad.
    expected = {
        "bolehlav": "bo·le·hlav",
        "zlatohlav": "zla·to·hlav",
        "zlatohlavu": "zla·to·hla·vu",
        "Belehrad": "Be·le·hrad",
        "Belehradu": "Be·le·hra·du",
        "vinohrad": "vi·no·hrad",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # A head with no vowel of its own is no first part, so pso· and tisíc·
    # still need their own licence and do not come from this rule.
    assert hyphenate("psohlavca") == "pso·hlav·ca"
    assert hyphenate("tisíchlavá") == "ti·síc·hla·vá"
    # -hlav- inside a prefixed simplex is not a compound seam.
    assert hyphenate("záhlavie") == "zá·hla·vie"
    assert hyphenate("podhlavník") == "pod·hlav·ník"


def test_compound_seams_survive_the_linking_vowel_and_the_prefix():
    assert hyphenate("letohrádok") == "le·to·hrá·dok"
    assert hyphenate("letohrádku") == "le·to·hrád·ku"
    assert hyphenate("priehlavok") == "prie·hla·vok"
    assert hyphenate("priehlavku") == "prie·hlav·ku"


def test_batch_56_lexical_stems_keep_their_documented_boundaries():
    assert hyphenate("napospas") == "na·po·spas"
    assert hyphenate("napospol") == "na·po·spol"
    assert hyphenate("naozajstný") == "na·ozaj·stný"
    assert hyphenate("naozajstnými") == "na·ozaj·stný·mi"
    assert hyphenate("naozaj") == "na·ozaj"
    assert hyphenate("pospať") == "po·spať"
    assert hyphenate("pozdravil") == "po·zdra·vil"


def test_batch_57_guarded_na_prefix_families_keep_their_seams():
    expected = {
        "nasťahoval": "na·sťa·ho·val",
        "nasťahovať": "na·sťa·ho·vať",
        "nástenné": "ná·sten·né",
        "nástennými": "ná·sten·ný·mi",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("naschvál") == "na·schvál"
    assert hyphenate("nástojčivý") == "ná·stoj·či·vý"


def test_batch_58_guarded_prefix_families_keep_their_seams():
    expected = {
        "nátlakovým": "ná·tla·ko·vým",
        "návratom": "ná·vra·tom",
        "naukladaného": "na·ukla·da·né·ho",
        "neukladajú": "ne·ukla·da·jú",
        "poukladaných": "po·ukla·da·ných",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("ukladať") == "ukla·dať"
    assert hyphenate("nástroj") == "ná·stroj"


def test_batch_59_guarded_na_prefix_families_keep_their_seams():
    expected = {
        "nažgrlil": "na·žgr·lil",
        "nazhromaždeného": "na·zhro·maž·de·né·ho",
        "nazhromaždili": "na·zhro·maž·di·li",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("žgrliť") == "žgr·liť"
    assert hyphenate("zhromaždiť") == "zhro·maž·diť"
    assert hyphenate("nazlostiť") == "na·zlos·tiť"


def test_batch_60_necht_and_cnost_families_keep_their_documented_structure():
    expected = {
        "nechta": "nech·ta",
        "nechtami": "nech·ta·mi",
        "nechte": "nech·te",
        "nechtom": "nech·tom",
        "nechtov": "nech·tov",
        "nechty": "nech·ty",
        "necnosť": "ne·cnosť",
        "necnosti": "ne·cnos·ti",
        "necnostiam": "ne·cnos·tiam",
        "necnosťou": "ne·cnos·ťou",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("nechtiac") == "ne·chtiac"
    assert hyphenate("nechtu") == "nech·tu"
    assert hyphenate("nechtoch") == "nech·toch"
    assert hyphenate("bezsúdnosť") == "bez·súd·nosť"


def test_batch_61_nested_prefixes_survive_suppletive_past_endings():
    expected = {
        "nedošla": "ne·do·šla",
        "nedošli": "ne·do·šli",
        "nedošlo": "ne·do·šlo",
        "neprišla": "ne·pri·šla",
        "nevyšla": "ne·vy·šla",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("došla") == "do·šla"
    assert hyphenate("nedorástli") == "ne·do·rást·li"
    assert hyphenate("nedostali") == "ne·do·sta·li"


def test_batch_62_dotkn_family_divides_after_t():
    # Operator 2026-10-04 (blind3000d) replaced the earlier do·tkn prefix seam.
    expected = {
        "nedotkne": "ne·dot·kne",
        "nedotknú": "ne·dot·knú",
        "nedotknuteľný": "ne·dot·knu·teľ·ný",
        "najnedotknuteľnejšieho": "naj·ne·dot·knu·teľ·nej·šie·ho",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("dotkne") == "dot·kne"
    assert hyphenate("podotknúť") == "po·dot·knúť"


def test_batch_63_ne_shaped_lexical_stems_do_not_gain_a_false_prefix():
    expected = {
        "nefrit": "nef·rit",
        "nefrite": "nef·ri·te",
        "nefritové": "nef·ri·to·vé",
        "nefritového": "nef·ri·to·vé·ho",
        "nefritovozelenými": "nef·ri·to·vo·ze·le·ný·mi",
        "nefritu": "nef·ri·tu",
        "neger": "ne·ger",
        "negra": "neg·ra",
        "negrami": "neg·ra·mi",
        "negroch": "neg·roch",
        "negrovi": "neg·ro·vi",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("negrék") == "ne·grék"


def test_batch_65_keeps_documented_nested_ob_and_o_prefix_seams():
    expected = {
        "neobíde": "ne·ob·íde",
        "neobídete": "ne·ob·íde·te",
        "neobišiel": "ne·ob·išiel",
        "neobišli": "ne·ob·iš·li",
        "neobomkne": "ne·obo·mkne",
        "neobopínajú": "ne·obo·pí·na·jú",
        "neobozretne": "ne·obo·zret·ne",
        "neobrúsi": "ne·obrú·si",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("obíde") == "ob·íde"
    assert hyphenate("obozretne") == "obo·zret·ne"
    assert hyphenate("obrúsi") == "obrú·si"
    assert hyphenate("neobohatil") == "ne·obo·ha·til"
    assert hyphenate("neobýva") == "ne·obý·va"


def test_batch_66_keeps_documented_nested_o_prefix_seams_before_ch():
    expected = {
        "neochladí": "ne·o·chla·dí",
        "neochladzujú": "ne·o·chla·dzu·jú",
        "neochráni": "ne·o·chrá·ni",
        "neochránili": "ne·o·chrá·ni·li",
        "neochromil": "ne·o·chro·mil",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("neochotne") == "ne·o·chot·ne"
    assert hyphenate("neochorejú") == "ne·o·cho·re·jú"


def test_neoch_human_review_corrections_keep_the_nested_o_morpheme():
    expected = {
        "neochladila": "ne·o·chla·di·la",
        "neochladilo": "ne·o·chla·di·lo",
        "neochladne": "ne·o·chlad·ne",
        "neochladzovala": "ne·o·chla·dzo·va·la",
        "neochladzuje": "ne·o·chla·dzu·je",
        "neochladzujú": "ne·o·chla·dzu·jú",
        "neochladí": "ne·o·chla·dí",
        "neochorejú": "ne·o·cho·re·jú",
        "neochorel": "ne·o·cho·rel",
        "neochoreli": "ne·o·cho·re·li",
        "neochorie": "ne·o·cho·rie",
        "neochoriete": "ne·o·cho·rie·te",
        "neochorieš": "ne·o·cho·rieš",
        "neochotne": "ne·o·chot·ne",
        "neochotnejšie": "ne·o·chot·nej·šie",
        "neochotné": "ne·o·chot·né",
        "neochotnú": "ne·o·chot·nú",
        "neochotný": "ne·o·chot·ný",
        "neochotnými": "ne·o·chot·ný·mi",
        "neochotu": "ne·o·cho·tu",
        "neochromil": "ne·o·chro·mil",
        "neochráni": "ne·o·chrá·ni",
        "neochránil": "ne·o·chrá·nil",
        "neochránila": "ne·o·chrá·ni·la",
        "neochránili": "ne·o·chrá·ni·li",
        "neochrániš": "ne·o·chrá·niš",
        "neochvej": "ne·o·chvej",
        "neochvejne": "ne·o·chvej·ne",
        "neochvejnej": "ne·o·chvej·nej",
        "neochvejnejšie": "ne·o·chvej·nej·šie",
        "neochvejnom": "ne·o·chvej·nom",
        "neochvejnosti": "ne·o·chvej·nos·ti",
        "neochvejnosť": "ne·o·chvej·nosť",
        "neochvejnosťou": "ne·o·chvej·nos·ťou",
        "neochvejnou": "ne·o·chvej·nou",
        "neochvejná": "ne·o·chvej·ná",
        "neochvejné": "ne·o·chvej·né",
        "neochvejného": "ne·o·chvej·né·ho",
        "neochvejnému": "ne·o·chvej·né·mu",
        "neochvejní": "ne·o·chvej·ní",
        "neochvejnú": "ne·o·chvej·nú",
        "neochvejný": "ne·o·chvej·ný",
        "neochvejných": "ne·o·chvej·ných",
        "neochvejným": "ne·o·chvej·ným",
        "neochvejnými": "ne·o·chvej·ný·mi",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_chran_family_keeps_direct_one_letter_prefix_seams():
    expected = {
        "nezáchranne": "ne·zá·chran·ne",
        "ochrana": "ochra·na",
        "ochranca": "ochran·ca",
        "ochrane": "ochra·ne",
        "ochranou": "ochra·nou",
        "ochranu": "ochra·nu",
        "ochrany": "ochra·ny",
        "ochranný": "ochran·ný",
        "ochraňovať": "ochra·ňo·vať",
        "sebaochrane": "se·ba·ochra·ne",
        "všeochraňujúcej": "vše·ochra·ňu·jú·cej",
        "uchraňujem": "uchra·ňu·jem",
        "záchrana": "zá·chra·na",
        "záchranca": "zá·chran·ca",
        "záchrane": "zá·chra·ne",
        "záchranu": "zá·chra·nu",
        "záchrany": "zá·chra·ny",
        "záchranný": "zá·chran·ný",
        "zachraňovať": "za·chra·ňo·vať",
        "ochránené": "ochrá·ne·né",
        "ochráni": "ochrá·ni",
        "ochránila": "ochrá·ni·la",
        "ochráň": "ochráň",
        "uchránený": "uchrá·ne·ný",
        "uchránia": "uchrá·nia",
        "uchránite": "uchrá·ni·te",
        "uchráňte": "uchráň·te",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("chrániť") == "chrá·niť"
    assert hyphenate("zachrániť") == "za·chrá·niť"
    assert hyphenate("neochráni") == "ne·o·chrá·ni"
    assert hyphenate("neuchránia") == "ne·uchrá·nia"
    assert hyphenate("schránka") == "schrán·ka"
    assert hyphenate("Cochrane") == "Coch·rane"
    assert hyphenate("načuchrané") == "na·čuch·ra·né"


def test_batch_67_keeps_documented_nested_od_and_odo_prefix_seams():
    expected = {
        "neodíde": "ne·od·íde",
        "neodišli": "ne·od·iš·li",
        "neodísť": "ne·od·ísť",
        "neodoberie": "ne·odo·be·rie",
        "neodobral": "ne·odo·bral",
        "neodohnal": "ne·odo·hnal",
        "neodohrá": "ne·odo·hrá",
        "neodohráva": "ne·odo·hrá·va",
        "neodomkne": "ne·odo·mkne",
        "neodopiera": "ne·odo·pie·ra",
        "neodoprel": "ne·odo·prel",
        "neodoprie": "ne·odo·prie",
        "neodovzdá": "ne·odo·vzdá",
        "neodoženie": "ne·odo·že·nie",
        "neodumiera": "ne·od·umie·ra",
        "neodumrel": "ne·od·umrel",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("neodieva") == "ne·odie·va"
    assert hyphenate("neodolá") == "ne·odo·lá"
    assert hyphenate("neodpláca") == "ne·od·plá·ca"


def test_batch_68_keeps_documented_nested_od_and_o_prefix_seams():
    expected = {
        "neodžijú": "ne·od·ži·jú",
        "Neodzrkadľuje": "Ne·od·zr·kad·ľu·je",
        "neohlasuj": "ne·ohla·suj",
        "neohluchli": "ne·ohluch·li",
        "neohnuteľné": "ne·ohnu·teľ·né",
        "neohryzená": "ne·ohry·ze·ná",
        "neoklamal": "ne·okla·mal",
        "neokrídlené": "ne·okríd·le·né",
        "neomdlieva": "ne·omdlie·va",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("neolit") == "neo·lit"
    assert hyphenate("neoficiálne") == "ne·ofi·ci·ál·ne"
    assert hyphenate("neohybný") == "ne·ohyb·ný"
    assert hyphenate("neokázalý") == "ne·oká·za·lý"
    assert hyphenate("neokrôchaný") == "ne·okrô·cha·ný"
    assert hyphenate("neomylný") == "ne·omyl·ný"
    assert hyphenate("ohnivovlasý") == "oh·ni·vo·vla·sý"
    assert hyphenate("oklamal") == "okla·mal"


def test_batch_69_keeps_only_documented_nested_o_prefix_seams():
    expected = {
        "neoplatí": "ne·opla·tí",
        "neoplatilo": "ne·opla·ti·lo",
        "neoplatím": "ne·opla·tím",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("neomylný") == "ne·omyl·ný"
    assert hyphenate("neopakoval") == "ne·opa·ko·val"
    assert hyphenate("neopätovať") == "ne·opä·to·vať"
    assert hyphenate("neopatrný") == "ne·opa·tr·ný"
    assert hyphenate("neopodstatnený") == "ne·opod·stat·ne·ný"
    assert hyphenate("neónové") == "ne·ó·no·vé"


def test_batch_70_keeps_only_documented_nested_o_prefix_seams():
    expected = {
        "neošklbal": "ne·oškl·bal",
        "neošklbali": "ne·oškl·ba·li",
        "neoslavuje": "ne·osla·vu·je",
        "neostrihané": "ne·ostri·ha·né",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("neosobný") == "ne·osob·ný"
    assert hyphenate("neospravedlnený") == "ne·ospra·ve·dl·ne·ný"
    assert hyphenate("Ostrihom") == "Os·tri·hom"


def test_batch_71_keeps_only_documented_nested_o_prefix_seams():
    expected = {
        "neovplyvnene": "ne·ovplyv·ne·ne",
        "neovplyvnila": "ne·ovplyv·ni·la",
        "neozbrojený": "ne·ozbro·je·ný",
        "neozbrojenými": "ne·ozbro·je·ný·mi",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("ovplyvniť") == "ovplyv·niť"
    assert hyphenate("ozbrojiť") == "ozbro·jiť"
    assert hyphenate("ovládanie") == "ovlá·da·nie"
    assert hyphenate("zvládnuť") == "zvlád·nuť"


def test_audited_lexical_compounds_keep_their_morpheme_seams():
    expected = {
        "bohuprisám": "bo·hu·pri·sám",
        "bojaschopná": "bo·ja·schop·ná",
        "Božechráň": "Bo·že·chráň",
        "bratovražednej": "bra·to·vra·žed·nej",
        "bystrozraká": "bys·tro·zra·ká",
        "čarokrásna": "ča·ro·krás·na",
        "čarovná": "ča·rov·ná",
        "choreografiek": "cho·reo·gra·fiek",
        "choroboplodný": "cho·ro·bo·plod·ný",
        "chválospevom": "chvá·lo·spe·vom",
        "čiernovlasá": "čier·no·vla·sá",
        "cudzokrajnými": "cu·dzo·kraj·ný·mi",
        "ďalekohľadov": "ďa·le·ko·hľa·dov",
        "darmožráčsky": "dar·mo·žráč·sky",
        "delostrelectvo": "de·lo·stre·lec·tvo",
        "divotvorca": "di·vo·tvor·ca",
        "dlhochvostý": "dl·ho·chvos·tý",
        "dlhotrvajúci": "dl·ho·tr·va·jú·ci",
        "dlhovlasý": "dl·ho·vla·sý",
        "kvartsextakord": "kvart·sext·a·kord",
        "kvarteto": "kvar·te·to",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_audited_de_prefix_families_keep_their_morpheme_seam():
    expected = {
        "deflogistón": "de·flo·gis·tón",
        "deflorácii": "de·flo·rá·cii",
        "degradovaný": "de·gra·do·va·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_rhythmically_shortened_nik_suffix_keeps_its_seam():
    expected = {
        "básnik": "bás·nik",
        "dáždnik": "dážd·nik",
        "pútnik": "pút·nik",
        "strážnik": "stráž·nik",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_rhythmically_shortened_ny_suffix_keeps_its_seam():
    expected = {
        "hviezdny": "hviezd·ny",
        "hviezdna": "hviezd·na",
        "hviezdneho": "hviezd·ne·ho",
        "hviezdnemu": "hviezd·ne·mu",
        "hviezdnych": "hviezd·nych",
        "hviezdnym": "hviezd·nym",
        "hviezdnymi": "hviezd·ny·mi",
        "zvláštny": "zvlášt·ny",
        "zvláštna": "zvlášt·na",
        "zvláštneho": "zvlášt·ne·ho",
        "zvláštnemu": "zvlášt·ne·mu",
        "zvláštnych": "zvlášt·nych",
        "zvláštnym": "zvlášt·nym",
        "zvláštnymi": "zvlášt·ny·mi",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_tvrdo_compounds_keep_their_compositional_seam():
    assert hyphenate("tvrdohlavý") == "tvr·do·hla·vý"
    assert hyphenate("najtvrdohlavejší") == "naj·tvr·do·hla·vej·ší"
    assert get_syllables("tvrdohlavý") == ["tvr", "do", "hla", "vý"]
    assert hyphenate("tvrdosti") == "tvr·dos·ti"
    assert hyphenate("tvrdostiach") == "tvr·dos·tiach"


def test_nut_suffix_preserves_the_consonant_final_stem():
    assert hyphenate("pumpnúť") == "pump·núť"
    assert hyphenate("dotknúť") == "dot·knúť"
    assert hyphenate("risknúť") == "risk·núť"


def test_liv_suffix_preserves_the_consonant_final_stem():
    assert hyphenate("hanblivý") == "hanb·li·vý"
    assert hyphenate("kostlivec") == "kost·li·vec"
    assert hyphenate("kostlivca") == "kost·liv·ca"
    assert hyphenate("kostlivce") == "kost·liv·ce"
    assert hyphenate("kostlivcom") == "kost·liv·com"
    assert hyphenate("trpezlivý") == "tr·pez·li·vý"
    assert hyphenate("palivo") == "pa·li·vo"
    assert hyphenate("jednotlivý") == "jed·not·li·vý"
    assert hyphenate("ošklivý") == "oš·kli·vý"


def test_nik_suffix_precedes_prefix_lookalikes():
    expected = {
        "pomník": "pom·ník",
        "podvodník": "pod·vod·ník",
        "podvodníček": "pod·vod·ní·ček",
        "podvodníčka": "pod·vod·níč·ka",
        "podvodníčkov": "pod·vod·níč·kov",
        "podvodníckeho": "pod·vod·níc·ke·ho",
        "podvodníckym": "pod·vod·níc·kym",
        "podvodníckymi": "pod·vod·níc·ky·mi",
        "protivník": "pro·tiv·ník",
        "povozník": "po·voz·ník",
        "predchodník": "pred·chod·ník",
        "podnik": "pod·nik",
        "podnikať": "pod·ni·kať",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert get_syllables("podvodník") == ["pod", "vod", "ník"]


def test_one_letter_o_prefix_is_recognised_only_in_known_families():
    expected = {
        "opláchol": "oplá·chol",
        "oplachoval": "opla·cho·val",
        "oplakať": "opla·kať",
        "opláštenie": "opláš·te·nie",
        "oplešatejú": "ople·ša·te·jú",
        "opletačky": "ople·tač·ky",
        "oplodnenie": "oplod·ne·nie",
        "oplodňovať": "oplod·ňo·vať",
        "oplotená": "oplo·te·ná",
        "opľuť": "opľuť",
        "opľúvaný": "opľú·va·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("neoplakal") == "ne·opla·kal"
    assert hyphenate("oplácať") == "oplá·cať"
    assert hyphenate("oplátku") == "op·lát·ku"
    assert hyphenate("oplývať") == "oplý·vať"
    assert hyphenate("oslobodiť") == "oslo·bo·diť"
    assert hyphenate("oslabiť") == "osla·biť"
    assert hyphenate("ospravedlniť") == "ospra·ve·dl·niť"
    assert hyphenate("osvietiť") == "osvie·tiť"
    assert hyphenate("osvojiť") == "osvo·jiť"
    assert hyphenate("ostro") == "os·tro"
    assert hyphenate("ospalý") == "ospa·lý"
    assert hyphenate("osemdesiat") == "osem·de·siat"


def test_batch_114_keeps_guarded_o_prefixes_and_foreign_ei():
    expected = {
        "opracovať": "opra·co·vať",
        "opradený": "opra·de·ný",
        "opraďte": "opraď·te",
        "oprali": "opra·li",
        "oprasiť": "opra·siť",
        "oprašovať": "opra·šo·vať",
        "oprať": "oprať",
        "oprášiť": "oprá·šiť",
        "Oppenheimer": "Op·pen·hei·mer",
        "Oppenheimerova": "Op·pen·hei·me·ro·va",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("oprátke") == "op·rát·ke"
    assert hyphenate("neistý") == "ne·is·tý"


def test_batch_115_suppresses_the_one_letter_o_prefix_in_guarded_families():
    expected = {
        "opreli": "opre·li",
        "opretého": "opre·té·ho",
        "opriasť": "opriasť",
        "oprie": "oprie",
        "oprite": "opri·te",
        "oprostí": "opros·tí",
        "oproti": "opro·ti",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_118_keeps_guarded_o_prefixes_and_lexical_contrasts():
    expected = {
        "ostreľovať": "ostre·ľo·vať",
        "ostrihané": "ostri·ha·né",
        "otlačili": "otla·či·li",
        "otlačky": "otlač·ky",
        "otlaky": "otla·ky",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("Ostrihom") == "Os·tri·hom"
    assert hyphenate("ostrapkaná") == "os·trap·ka·ná"
    assert hyphenate("otráviť") == "otrá·viť"
    assert hyphenate("ostro") == "os·tro"


def test_batch_122_keeps_nested_quantity_compound_seams():
    expected = {
        "päťizbovom": "päť·iz·bo·vom",
        "päťoktávový": "päť·ok·tá·vo·vý",
        "päťdesiatmiligramové": "päť·de·siat·mi·li·gra·mo·vé",
        "osemdesiatmiligramový": "osem·de·siat·mi·li·gra·mo·vý",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("päťdesiatosem") == "päť·de·siat·osem"
    assert hyphenate("miliarda") == "mi·li·ar·da"


def test_audited_prefix_families_keep_their_psp_seams():
    expected = {
        "nadobudnúť": "na·do·bud·núť",
        "podozrenie": "po·doz·re·nie",
        "pozdraviť": "po·zdra·viť",
        "rozostaviť": "ro·zo·sta·viť",
        "rozoznať": "ro·zo·znať",
        "podzemie": "pod·ze·mie",
        "rozísť": "roz·ísť",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_138_distinguishes_lexical_povraz_from_po_vrazdit():
    expected = {
        "povďakom": "po·vďa·kom",
        "povkladali": "po·vkla·da·li",
        "povodni": "po·vod·ni",
        "povodňou": "po·vod·ňou",
        "povraz": "pov·raz",
        "povrazca": "pov·raz·ca",
        "povraž": "po·vraž",
        "povraždené": "po·vraž·de·né",
        "povraždení": "po·vraž·de·ní",
        "povraždených": "po·vraž·de·ných",
        "povraždí": "po·vraž·dí",
        "povraždia": "po·vraž·dia",
        "povraždil": "po·vraž·dil",
        "povraždili": "po·vraž·di·li",
        "povraždiť": "po·vraž·diť",
        "povraždite": "po·vraž·di·te",
        "povrazníkom": "pov·raz·ní·kom",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("povracal") == "po·vra·cal"
    assert hyphenate("povodiť") == "po·vo·diť"


def test_batch_140_keeps_po_before_nonsyllabic_z_prefix_families():
    expected = {
        "pozháňal": "po·zhá·ňal",
        "pozhovárajme": "po·zho·vá·raj·me",
        "pozhovárali": "po·zho·vá·ra·li",
        "pozhovárať": "po·zho·vá·rať",
        "pozhŕňa": "po·zhŕ·ňa",
        "pozhŕňali": "po·zhŕ·ňa·li",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("pozvanie") == "po·zva·nie"
    assert hyphenate("požičať") == "po·ži·čať"
    assert hyphenate("pozhasínal") == "po·zha·sí·nal"


def test_podrobnost_inflections_do_not_trigger_drobno_compounds():
    expected = {
        "podrobnosti": "po·drob·nos·ti",
        "podrobností": "po·drob·nos·tí",
        "podrobnostiach": "po·drob·nos·tiach",
        "podrobnostiam": "po·drob·nos·tiam",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_syllabification_and_typographic_hyphenation_are_separate_layers():
    assert get_syllables("Evanjeliá") == ["e", "van", "je", "li", "á"]
    assert hyphenate("Evanjeliá") == "Evan·je·liá"
    assert get_syllables("Opatrnosť") == ["o", "pa", "tr", "nosť"]
    assert get_syllables("dychtivosťou") == ["dych", "ti", "vos", "ťou"]
    assert hyphenate("dychtivosťou") == "dych·ti·vos·ťou"
    assert get_syllables("ženou") == ["že", "nou"]
    assert get_syllables("použiť") == ["po", "u", "žiť"]
    assert get_syllables("pakľúč") == ["pa", "kľúč"]
    assert get_syllables("ohrada") == ["o", "hra", "da"]
    assert get_syllables("ohradený") == ["o", "hra", "de", "ný"]
    assert get_syllables("ohradzovať") == ["o", "hra", "dzo", "vať"]
    assert get_syllables("ohradným") == ["o", "hrad", "ným"]
    assert get_syllables("ohraničený") == ["o", "hra", "ni", "če", "ný"]
    assert get_syllables("neohraničený") == ["ne", "o", "hra", "ni", "če", "ný"]
    assert get_syllables("ohrádka") == ["o", "hrád", "ka"]
    assert get_syllables("ohrádzať") == ["o", "hrá", "dzať"]
    assert get_syllables("obohraných") == ["o", "bo", "hra", "ných"]
    assert get_syllables("obohratá") == ["o", "bo", "hra", "tá"]
    assert get_syllables("rozohrať") == ["ro", "zo", "hrať"]
    assert get_syllables("neohrabaný") == ["ne", "o", "hra", "ba", "ný"]
    assert get_syllables("porkpie") == ["pork", "pie"]
    assert get_syllables("pornograf") == ["por", "no", "graf"]
    assert get_syllables("pornografickej") == ["por", "no", "gra", "fic", "kej"]
    assert get_syllables("porisko") == ["po", "ris", "ko"]
    assert get_syllables("porota") == ["po", "ro", "ta"]
    assert get_syllables("ihrisko") == ["i", "hris", "ko"]
    assert get_syllables("robota") == ["ro", "bo", "ta"]
    assert get_syllables("choroba") == ["cho", "ro", "ba"]
    assert get_syllables("Slovensko") == ["slo", "ven", "sko"]
    assert get_syllables("odpornosťou") == ["od", "por", "nos", "ťou"]
    assert get_syllables("akciami") == ["ak", "ci", "a", "mi"]
    assert get_syllables("aeronauti") == ["a", "e", "ro", "nau", "ti"]

    # The same spelling can have a sonority boundary and a different PSP break.
    assert get_syllables("maslo") == ["ma", "slo"]
    assert hyphenate("maslo") == "mas·lo"
    assert get_syllables("okno") == ["o", "kno"]
    assert hyphenate("okno") == "ok·no"
    assert get_syllables("mydlo") == ["my", "dlo"]
    assert hyphenate("mydlo") == "myd·lo"
    assert get_syllables("jedla") == ["je", "dla"]
    assert hyphenate("jedla") == "jed·la"
    assert get_syllables("modla") == ["mo", "dla"]
    assert hyphenate("modla") == "mod·la"
    assert get_syllables("advokát") == ["a", "dvo", "kát"]
    assert hyphenate("advokát") == "ad·vo·kát"


def test_a_cluster_that_rises_towards_the_nucleus_opens_the_next_syllable():
    """The onset takes everything that still rises and can open a word.

    ``maslo`` and ``sestra`` are the two halves of the same rule: sl rises from
    obstruent to liquid and opens ``slovo``, so it is an onset; st does not
    rise, so the s is left behind to close the syllable before it.
    """
    expected = {
        "žena": "že·na",
        "maslo": "ma·slo",
        "láska": "lás·ka",
        "mašlička": "ma·šlič·ka",
        "sestra": "ses·tra",
        "Angličan": "an·gli·čan",
        "lingvistika": "ling·vis·ti·ka",
        "špendlík": "špen·dlík",
    }

    assert {word: "·".join(get_syllables(word)) for word in expected} == expected


def test_psp_cluster_boundaries_are_independent_of_syllabification():
    expected = {
        # 2a: one consonant — before it
        "žena": "že·na",
        # 2b: two consonants — between them
        "maslo": "mas·lo",
        "mašlička": "maš·lič·ka",
        "okno": "ok·no",
        "advokát": "ad·vo·kát",
        # 2c: three or more — after the first
        "sestra": "ses·tra",
        "lingvistika": "lin·gvis·ti·ka",
        "špendlík": "špen·dlík",
    }

    assert {word: hyphenate(word) for word in expected} == expected


def test_typographic_nost_seam_preserves_syllabic_r():
    expected = {
        "absurdnosť": "ab·surd·nosť",
        "počestnosť": "po·čest·nosť",
        "počestnosťou": "po·čest·nos·ťou",
        "opatrnosť": "opa·tr·nosť",
        "opatrnosti": "opa·tr·nos·ti",
    }

    assert {word: hyphenate(word) for word in expected} == expected
    assert get_syllables("opatrnosť") == ["o", "pa", "tr", "nosť"]
    assert hyphenate("mäsovosť") == "mä·so·vosť"


def test_psp_doublets_offer_both_break_points():
    expected = {
        "lietadlo": {5, 6},
        "baníctvo": {4, 5},
        "laoský": {3, 4},
        "komerčný": {5, 6},
        "funkčný": {4, 5},
        "jednotlivý": {5, 6},
        "funkcia": {3, 4},
    }

    for word, points in expected.items():
        assert points <= set(break_points(word, all_points=True))
        assert len(points & set(break_points(word))) == 1


def test_dlo_suffix_keeps_both_psp_seams_through_inflection():
    expected = {
        "páčidlo": "pá·čid·lo",
        "páčidla": "pá·čid·la",
        "páčidlu": "pá·čid·lu",
        "páčidle": "pá·čid·le",
        "páčidlom": "pá·čid·lom",
        "páčidlá": "pá·čid·lá",
        "páčidiel": "pá·či·diel",
        "páčidlám": "pá·čid·lám",
        "páčidlách": "pá·čid·lách",
        "páčidlami": "pá·čid·la·mi",
    }

    assert {word: hyphenate(word) for word in expected} == expected
    assert ["pá", "či", "dlá"] == get_syllables("páčidlá")
    for word in ("páčidlo", "páčidla", "páčidlá"):
        assert {4, 5} <= set(break_points(word, all_points=True))
    assert 5 in break_points("páčidlá")
    assert 4 not in break_points("páčidlá")


def test_section_43_leaves_only_the_first_consonant_on_the_left():
    """PSP 4.3 does not move the point according to a possible onset."""
    expected = {
        "alžbetínska": "alž·be·tín·ska",
        "ústna": "úst·na",
        "zamestnáva": "za·mest·ná·va",
        "gangster": "gan·gster",
        "očistca": "očist·ca",
        "veštba": "vešt·ba",
        "avantgardu": "avant·gar·du",
        "sestra": "ses·tra",
        "pastva": "pas·tva",
        "zajtra": "zaj·tra",
        "lingvistika": "lin·gvis·ti·ka",
        "abstinencia": "ab·sti·nen·cia",
        "monštrancie": "mon·štran·cie",
        "najvľúdnejšou": "naj·vľúd·nej·šou",
        "chrbtica": "chrb·ti·ca",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_a_prefix_seam_outranks_the_consonant_count():
    """3.1 decides before 4.3 does, even when the base opens with a consonant.

    ``vždy`` is a word, so ``navždy`` is ``na`` before it and the seam is the
    division point. Counting consonants instead offers ``nav|ždy`` — a reading
    of a boundary that is not there.
    """
    assert hyphenate("navždy") == "na·vždy"
    assert hyphenate("povždy") == "po·vždy"


def test_tva_is_a_cluster_the_rules_handle_and_not_a_suffix():
    """``pas|tva`` is 4.3 already: tv- opens ``tvoj``, so the point never moves.

    Listing ``tva`` as a suffix bought that one word and cost two families. It
    outranked the real suffix in the genitive of ``·stvo`` (``mužs|tva`` for
    ``muž|stva``, while ``muž|stvo`` was right all along), and it overrode 4.2
    wherever tv is the whole cluster between two nuclei (``bri|tva``).
    """
    assert hyphenate("pastva") == "pas·tva"
    assert hyphenate("mužstva") == hyphenate("mužstvo").replace("stvo", "stva")
    expected = {
        "mužstva": "muž·stva",
        "božstva": "bož·stva",
        "bohatstva": "bo·hat·stva",
        "majstrovstva": "maj·strov·stva",
        "britva": "brit·va",
        "mŕtva": "mŕt·va",
        "plytvala": "plyt·va·la",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_two_consonants_are_untouched_by_the_opening_test():
    """4.2 leaves one consonant on each side and 4.3 never reaches that case."""
    for word, expected in (("láska", "lás·ka"), ("maslo", "mas·lo"), ("okno", "ok·no")):
        assert hyphenate(word) == expected


def test_bound_greek_second_member_divides_at_its_seam():
    """3.4 with the recognisability test of 3.5: -krat/-krac alternate visibly."""
    expected = {
        "aristokrat": "aris·to·krat",
        "aristokraciu": "aris·to·kra·ciu",
        "demokrat": "de·mo·krat",
        "demokracia": "de·mo·kra·cia",
        "byrokratickými": "by·ro·kra·tic·ký·mi",
        "teokracia": "teo·kra·cia",
    }
    assert {word: hyphenate(word) for word in expected} == expected

    # No first part of its own, or none that a reader would see — no seam.
    untouched = {
        "Sokrata": "Sok·ra·ta",
        "kratochvíle": "kra·to·chví·le",
        "skracovanie": "skra·co·va·nie",
        "Demokrita": "De·mok·ri·ta",
        "demontovali": "de·mon·to·va·li",
        "demolačnej": "de·mo·lač·nej",
    }
    assert {word: hyphenate(word) for word in untouched} == untouched


def test_default_output_never_isolates_a_single_letter():
    """The doublet of 3.5 is two readings of one boundary, not two boundaries.

    Offered together they read as a stray letter — ``lie·ta·d·lo`` — which is
    what a typesetter wants and a human never does.
    """
    for word in ("lietadlo", "celistvej", "naskladať", "funkčný", "audienčnej"):
        parts = hyphenate(word, separator="-").split("-")
        assert all(len(part) > 1 for part in parts), (word, parts)


def test_all_points_is_a_superset_of_the_preferred_reading():
    for word in ("lietadlo", "celistvej", "naskladať", "funkčný", "prekladateľský"):
        assert set(break_points(word)) <= set(break_points(word, all_points=True))


def test_the_three_levels_of_section_9_are_kept_apart():
    """Basic, variant and contextual are three grades, not two.

    Section 9 lists the variant rules exhaustively — the three classes of 3.5
    and the doubled foreign consonants — so neither of the two rules phrased as
    "spravidla nie, ale niekedy áno" belongs there. ``pou|čiť`` (3.4) and the
    one-letter opening syllable (step 7 of section 8) are legal points the norm
    tells the typesetter to leave alone unless the measure forces his hand.
    """
    for word in ("poučiť", "neužil", "trojuholník", "všeobecne", "ideál"):
        assert break_points(word) == break_points(word, all_points=True), word
        assert set(break_points(word)) < set(break_points(word, contextual=True)), word

    assert hyphenate("poučiť") == "po·učiť"
    assert hyphenate("poučiť", contextual=True) == "po·u·čiť"
    assert hyphenate("všeobecne") == "vše·obec·ne"
    assert hyphenate("všeobecne", contextual=True) == "vše·o·bec·ne"
    assert hyphenate("ideál") == "ide·ál"
    assert hyphenate("ideál", contextual=True) == "i·de·ál"


def test_a_one_letter_syllable_is_contextual_at_the_start_and_barred_at_the_end():
    """The two edges are graded differently and the code must not blur them.

    Section 9 puts "neoddeliť jednopísmenovú koncovú slabiku" among the basic
    rules — an outright ban — while the opening syllable is only "spravidla"
    avoided. So no level may end a word on a lone vowel, and only the
    contextual level may start one on it.
    """
    for word in ("ideál", "Mária", "rádio", "štúdio"):
        for flags in ({}, {"all_points": True}, {"contextual": True},
                      {"all_points": True, "contextual": True}):
            points = break_points(word, **flags)
            assert len(word) - 1 not in points, (word, flags)


def test_divisions_writes_out_every_permitted_break():
    assert divisions("lietadlo") == ["lie-tadlo", "lieta-dlo", "lietad-lo"]
    assert divisions("niekto") == ["nie-kto"]
    assert divisions("niektorý") == ["nie-ktorý", "niekto-rý"]
    assert divisions("pes") == []


def test_variant_reading_is_closed_to_the_three_classes_of_35():
    """A prefix seam is not one of them, whatever the TeX patterns offer.

    ``nas|kladať`` has no footing in PSP: what follows na· is the base, and skl·
    is the root's own onset, not a suffix spelled alike.
    """
    for word in ("naskladať", "neposkytla", "naskakovali", "doskočiť"):
        assert break_points(word) == break_points(word, all_points=True), word


def test_compound_seam_of_the_multiplicative_numeral():
    expected = {
        "dvakrát": "dva·krát",
        "stokrát": "sto·krát",
        "obakrát": "oba·krát",
        "koľkokrát": "koľ·ko·krát",
        "dvanásťkrát": "dva·násť·krát",
        "desaťstokrát": "de·sať·sto·krát",
        "tristošesťdesiatpäťkrát": "tri·sto·šesť·de·siat·päť·krát",
        "štyristokrát": "šty·ri·sto·krát",
        "štyristotisíckrát": "šty·ri·sto·ti·síc·krát",
        "podruhýkrát": "po·dru·hý·krát",
        "šestnásťkrát": "šest·násť·krát",
        "nekonečnekrát": "ne·ko·neč·ne·krát",
    }

    assert {word: hyphenate(word) for word in expected} == expected


def test_liang_vocabulary_includes_inferred_forms_but_not_open_reviews(tmp_path):
    database = tmp_path / "words.sqlite"
    with sqlite3.connect(database) as connection:
        connection.execute(
            "CREATE TABLE forms ("
            "form TEXT PRIMARY KEY, "
            "casing_status TEXT NOT NULL, "
            "proposed_canonical_form TEXT)"
        )
        connection.execute(
            "CREATE TABLE adjudications ("
            "form TEXT PRIMARY KEY, "
            "review_status TEXT NOT NULL, "
            "reason TEXT NOT NULL DEFAULT '')"
        )
        connection.executemany(
            "INSERT INTO forms VALUES (?, ?, NULL)",
            (
                ("Meno", "inferred"),
                ("meno", "resolved"),
                ("slovo", "resolved"),
                ("Otvorené", "needs_review"),
                ("najprí", "resolved"),
            ),
        )
        # An OCR fragment the reviewer struck out. It cannot be deleted -- the
        # inventory is append-only where it has been reviewed -- so it is
        # retired, and a retired form must not reach the training set.
        connection.execute(
            "INSERT INTO adjudications VALUES ('najprí', 'invalid', 'Human review: fragment.')"
        )

    words, stats = load_words(database)

    assert words == ["meno", "slovo"]
    assert stats["resolved_or_inferred_source_rows"] == 3
    assert stats["duplicates_after_casefold"] == 1


def test_operator_decisions_from_the_liang_conflict_review():
    """Pairs the Liang analysis found divided two ways (operator 2026-10-08)."""
    expected = {
        "nerozhodlo": "ne·roz·hod·lo",
        "rozhodlo": "roz·hod·lo",
        "dohodlo": "do·hod·lo",
        "lietadlo": "lie·tad·lo",
        "lietadla": "lie·tad·la",
        "usporia": "uspo·ria",
        "usporiadať": "uspo·ria·dať",
        "neusporiadanej": "ne·uspo·ria·da·nej",
        "rozostrené": "roz·os·tre·né",
        "rozostavanej": "ro·zo·sta·va·nej",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # lietad|lo is the preferred doublet; lieta|dlo stays a permitted variant.
    assert {3, 5, 6} <= set(break_points("lietadlo", all_points=True))


def test_dlo_nouns_split_alike_through_the_whole_paradigm():
    """-dlo nouns prefer d·l; families the operator divided ·dl keep it (2026-10-08)."""
    syllabic = {
        "zrkadlo": "zr·kad·lo", "zrkadla": "zr·kad·la",
        "tlačidlo": "tla·či·dlo", "tlačidla": "tla·či·dla",
        "razidlo": "ra·zid·lo", "razidlá": "ra·zid·lá",
        "dúchadlo": "dú·cha·dlo", "dúchadlom": "dú·cha·dlom",
        "divadlo": "di·va·dlo", "divadlami": "di·va·dla·mi",
        "sedadlo": "se·da·dlo", "sedadlá": "se·da·dlá",
        "vodidlo": "vo·di·dlo", "vodidlom": "vo·di·dlom",
        "ležadlo": "le·ža·dlo", "ležadla": "le·ža·dla", "ležadlami": "le·ža·dla·mi",
        "stvrdlo": "stvrd·lo", "zatvrdlo": "za·tvrd·lo",
    }
    assert {word: hyphenate(word) for word in syllabic} == syllabic
    assert {4, 5} <= set(break_points("zrkadlo", all_points=True))


def test_operator_foreign_corrections_from_the_liang_exceptions():
    expected = {
        "Buckingham": "Buck·ing·ham",
        "buckinghamský": "buck·ing·ham·ský",
        "Rockefeller": "Roc·ke·fel·ler",
        "Rockefellerovi": "Roc·ke·fel·le·ro·vi",
        "superintendent": "su·per·in·ten·dent",
        "superintendenta": "su·per·in·ten·den·ta",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_published_liang_file_lists_the_words_its_patterns_miss(tmp_path):
    raw = tmp_path / "patterns.raw"
    raw.write_text("e1t\n", encoding="utf-8")
    tex = tmp_path / "hyph.tex"
    write_tex_patterns(raw, tex, "preferred")

    # e1t alone gives lie·tadlami; meno has no point inside the 2/3 window.
    exceptions = _exception_words(["lietadlami", "meno"], tex, "preferred")
    write_tex_patterns(raw, tex, "preferred", exceptions)
    patterns, loaded = load_tex(tex)

    assert exceptions == ["lie-tad-lami"]
    assert tex_break_points("lietadlami", patterns, loaded) == [3, 6]
    assert tex_break_points("meno", patterns, loaded) == []


def test_every_cardinal_through_one_thousand_keeps_its_component_seams():
    for number in range(1, 1001):
        parts = cardinal_parts(number)
        word = cardinal_word(number)
        expected = "·".join(hyphenate(part) for part in parts)
        assert hyphenate(word) == expected, (number, word, parts, hyphenate(word))
    assert hyphenate("dvestopätnástky") == "dve·sto·pät·nást·ky"


def test_generated_numerals_cover_decimal_places_through_milliards():
    words = generate_numeral_training_words()

    assert len(words) == 1035
    assert {cardinal_word(number) for number in range(1, 1001)} <= words
    for place in (1, 10, 100):
        for digit in range(1, 10):
            count = digit * place
            expected = "tisíc" if count == 1 else cardinal_word(count) + "tisíc"
            assert expected in words
            if count != 1:
                parts = cardinal_parts(count) + ("tisíc",)
                assert hyphenate(expected) == "·".join(hyphenate(part) for part in parts)
    assert {
        "jedna", "jedno", "dve",
        "milión", "milióny", "miliónov",
        "miliarda", "miliardy", "miliárd",
    } <= words
    assert {
        word: hyphenate(word)
        for word in ("miliarda", "miliardy", "miliárd")
    } == {
        "miliarda": "mi·li·ar·da",
        "miliardy": "mi·li·ar·dy",
        "miliárd": "mi·li·árd",
    }


def test_grammatical_suffix_precedes_a_compound_lookalike():
    assert hyphenate("autormi") == "au·tor·mi"


def test_noun_stem_ending_stm_is_not_mistaken_for_the_me_suffix():
    assert hyphenate("astme") == "as·tme"


def test_lexical_stems_and_suffixes_outweigh_prefix_lookalikes():
    expected = {
        "problém": "prob·lém",
        "bezproblémovejšie": "bez·prob·lé·mo·vej·šie",
        "bezpríkladným": "bez·prí·klad·ným",
        "súcna": "súc·na",
        "súdmi": "súd·mi",
        "súdnictvo": "súd·nic·tvo",
        "súdnosť": "súd·nosť",
        "bezsúdnosť": "bez·súd·nosť",
        "súkna": "súk·na",
        "súprava": "súp·ra·va",
        "súdržný": "sú·drž·ný",
        "súhrnný": "sú·hrn·ný",
        "súkmeňovci": "sú·kme·ňov·ci",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_suffix_precedes_a_vowel_final_prefix_lookalike():
    expected = {
        "bezdôvodná": "bez·dô·vod·ná",
        "bezdôvodne": "bez·dô·vod·ne",
        "bezdôvodného": "bez·dô·vod·né·ho",
        "bezodný": "be·zo·dný",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_arci_is_a_prefix_and_arch_lexicalizes_before_a_borrowed_stem():
    expected = {
        "arcikňazov": "ar·ci·kňa·zov",
        "arcizloduch": "ar·ci·zlo·duch",
        "arciaristokrat": "ar·ci·aris·to·krat",
        "arciesejca": "ar·ci·esej·ca",
        "archanjel": "arch·an·jel",
        "krátkozraký": "krát·ko·zra·ký",
        "kratochvíle": "kra·to·chví·le",
    }

    assert {word: hyphenate(word) for word in expected} == expected


def test_arch_keeps_its_seam_only_where_the_second_part_is_a_word():
    assert hyphenate("archívu") == "ar·chí·vu"
    assert hyphenate("archeológ") == "ar·che·o·lóg"


def test_productive_morpheme_boundaries_from_reviewed_families():
    expected = {
        "Nebzučala": "Ne·bzu·ča·la",
        "mäsožravce": "mä·so·žrav·ce",
        "mäsožravé": "mä·so·žra·vé",
        "múdrostkársky": "múd·rost·kár·sky",
        "nebzučalo": "ne·bzu·ča·lo",
        "nezabzučí": "ne·za·bzu·čí",
        "nostkárstvo": "nost·kár·stvo",
        "pobožnostkári": "po·bož·nost·ká·ri",
        "pobožnostkárov": "po·bož·nost·ká·rov",
        "pobožnostkárske": "po·bož·nost·kár·ske",
        "pobzukovať": "po·bzu·ko·vať",
        "tajnostkár": "taj·nost·kár",
        "tajnostkársky": "taj·nost·kár·sky",
        "tajnostkárskym": "taj·nost·kár·skym",
        "tajnostkárskymi": "taj·nost·kár·sky·mi",
        "tajnostkárstve": "taj·nost·kár·stve",
        "tajnostkárstvo": "taj·nost·kár·stvo",
        "tajnostkárstvom": "taj·nost·kár·stvom",
        "zabzučal": "za·bzu·čal",
        "zabzučali": "za·bzu·ča·li",
        "zabzučalo": "za·bzu·ča·lo",
        "zabzučať": "za·bzu·čať",
        "Šťastkár": "Šťast·kár",
    }

    assert {word: hyphenate(word) for word in expected} == expected


def test_cakat_prefixed_allomorph_keeps_the_prefix_boundary():
    expected = {
        "dočkať": "do·čkať",
        "počkajme": "po·čkaj·me",
        "prečkali": "pre·čka·li",
        "vyčkávanie": "vy·čká·va·nie",
        "počtár": "poč·tár",
        "počte": "poč·te",
    }

    assert {word: hyphenate(word) for word in expected} == expected


def test_short_nut_and_sk_grammatical_suffixes_keep_the_stem_boundary():
    expected = {
        "písknuť": "písk·nuť",
        "rozlúsknuť": "roz·lúsk·nuť",
        "Pleskni": "Plesk·ni",
        "pľaskla": "pľask·la",
        "plesklo": "plesk·lo",
    }

    assert {word: hyphenate(word) for word in expected} == expected


def test_foreign_one_nucleus_spellings_are_not_split_as_hiatuses():
    assert get_syllables("flauta") == ["flau", "ta"]
    assert get_syllables("leukémia") == ["leu", "ké", "mia"]
    assert get_syllables("Sieur") == ["sieur"]
    assert break_points("Sieur", all_points=True, contextual=True) == []
    assert hyphenate("Sieur") == "Sieur"

    expected = {
        "flauta": (4, 3),
        "leukémia": (3, 2),
    }

    for word, (required, forbidden) in expected.items():
        points = break_points(word)
        assert required in points
        assert forbidden not in points


def test_ai_is_one_nucleus_in_a_borrowed_stem():
    assert get_syllables("medaila") == ["me", "dai", "la"]


def test_a_lexical_compound_seam_does_not_turn_into_a_productive_prefix():
    assert get_syllables("šéflekár") == ["šéf", "le", "kár"]
    assert hyphenate("šéflekár") == "šéf·le·kár"
    assert get_syllables("šéfovať") == ["šé", "fo", "vať"]
    assert hyphenate("šéfovať") == "šé·fo·vať"


def test_an_onset_rises_in_sonority_and_opens_some_slovak_word():
    """Both halves of the test are needed, and each one alone gives a wrong answer.

    Sonority alone would make anjel a·njel, because nj rises — but no Slovak
    word opens with nj. Attestation alone would make sestra se·stra, because
    stôl opens with st — but st falls, and what opens a word need not open a
    syllable inside one.
    """
    assert get_syllables("Abrahám") == ["a", "bra", "hám"]
    assert get_syllables("Agricola") == ["a", "gri", "co", "la"]
    assert get_syllables("Ahriman") == ["a", "hri", "man"]
    assert get_syllables("adresa") == ["a", "dre", "sa"]
    assert get_syllables("akonáhle") == ["a", "ko", "ná", "hle"]
    assert get_syllables("ohryzok") == ["o", "hry", "zok"]
    assert get_syllables("okno") == ["o", "kno"]
    assert get_syllables("dobre") == ["do", "bre"]
    assert get_syllables("zebra") == ["ze", "bra"]
    # ...and where nothing rises, the cluster is divided.
    assert get_syllables("matka") == ["mat", "ka"]
    assert get_syllables("kapsa") == ["kap", "sa"]
    assert get_syllables("Alžbetou") == ["alž", "be", "tou"]
    assert get_syllables("rovnako") == ["rov", "na", "ko"]
    assert get_syllables("anjel") == ["an", "jel"]
    # A doubled consonant is two of the same sonority, so it never opens one.
    assert get_syllables("Agrippa") == ["a", "grip", "pa"]
    assert get_syllables("Abba") == ["ab", "ba"]


def test_a_short_r_or_l_is_a_nucleus_only_between_consonants():
    """It is a nucleus where no vowel can be one, and nowhere else.

    At the end of a word it is the coda of the syllable before it: Annamierl
    has three nuclei, not four, and an·na·mie·rl invents one.
    """
    assert get_syllables("vlk") == ["vlk"]
    assert get_syllables("prst") == ["prst"]
    assert get_syllables("Opatrnosť") == ["o", "pa", "tr", "nosť"]
    assert get_syllables("Annamierl") == ["an", "na", "mierl"]


def test_latin_qu_is_an_onset_and_not_a_syllable_of_its_own():
    assert get_syllables("aliquid") == ["a", "li", "quid"]
    assert get_syllables("quido") == ["qui", "do"]


def test_a_foreign_spelling_is_refused_rather_than_guessed_at():
    """What §5.4 forbids is applying the rules without knowing the pronunciation.

    Unknown foreign letters are refused rather than assigned a guessed sound.
    The refusal is about the sound value, not about the word being foreign —
    see the test below for the letters whose value is known.
    """
    with pytest.raises(ValueError, match="not spelled in Slovak"):
        get_syllables("Ærø")


@pytest.mark.parametrize("word", ["rāqîaʿ", "RĀQÎAʿ", "Ærø", "šālôm", "λόγος", "שלום", "ra\u0304qi\u0302aʿ", "a\u0304na"])
def test_unsupported_unicode_is_preserved_without_guessed_breaks(word):
    with pytest.raises(UnsupportedSpellingError):
        get_syllables(word)
    for all_points in (False, True):
        for contextual in (False, True):
            assert hyphenate(word, all_points=all_points, contextual=contextual) == word


def test_a_foreign_letter_with_a_known_sound_is_divided_by_slovak_rules():
    """§5.4 is a prohibition, not a referral to the foreign norm.

    The listed letters each occupy one known vowel or consonant slot, so there
    is no group to tear apart; the word is then divided by §3 and §4 like any
    other word in a Slovak sentence. This is not a Czech hyphenator — ÚJČ would print
    ak-cio-nář where §4.4 gives ak·ci·o·nář, and PSP is what binds here.
    """
    assert get_syllables("měsíc") == ["mě", "síc"]
    assert get_syllables("vůle") == ["vů", "le"]
    assert hyphenate("Dvořák") == "Dvo·řák"
    assert hyphenate("auflösen") == "auf·lö·sen"
    assert get_syllables("auflösen") == ["auf", "lö", "sen"]
    assert hyphenate("Alençon") == "Alen·çon"
    assert get_syllables("Alençon") == ["a", "len", "çon"]
    assert hyphenate("München") == "Mün·chen"
    assert hyphenate("Straße") == "Stra·ße"
    assert hyphenate("Noël") == "No·ël"
    # French /kɔ̃.pjɛɲ/: iè belongs to one syllable and gn spells /ɲ/.
    # PSP §5.4 preserves both groups rather than applying Slovak vowel slots.
    assert hyphenate("Compiègne") == "Com·piègne"
    # French neuf and eau: one vowel each (human + AI 2026-10-02).
    assert hyphenate("Neufchâteau") == "Neuf·châ·teau"

    # ř fills the r slot, so a cluster containing it divides where the one
    # written with r does — the tables list what Slovak words are written with.
    assert hyphenate("bratře") == "brat·ře"
    assert hyphenate("bratre") == "brat·re"

    # PSP §5.4 second sentence: a vowel group read as one syllable stays whole.
    assert hyphenate("koupě") == "kou·pě"


def test_a_french_final_gne_spells_one_consonant_and_stays_whole():
    """§5.4: gn in French -gne is /ɲ/, one sound, so the group is not torn."""
    assert hyphenate("Bourgogne") == "Bour·gogne"
    assert hyphenate("Champagne") == "Cham·pagne"
    assert hyphenate("Sologne") == "So·logne"

    # A Slovak -gne is a stem-final g meeting the -ne ending, not a group: a
    # consonant stands before the g, and the point between them holds.
    assert hyphenate("preglgne") == "pre·glg·ne"
    assert hyphenate("glgne") == "glg·ne"

    # gn elsewhere is two sounds and divides normally.
    assert hyphenate("signál") == "sig·nál"
    assert hyphenate("magnet") == "mag·net"
    assert hyphenate("Agnes") == "Ag·nes"


def test_a_foreign_ou_is_not_split_behind_a_prefix_shaped_opening():
    assert hyphenate("Proust") == "Proust"
    assert hyphenate("Prousta") == "Prous·ta"
    assert hyphenate("Souci") == "Sou·ci"
    assert hyphenate("soused") == "sou·sed"


def test_a_productive_prefix_keeps_its_seam_in_front_of_u():
    assert hyphenate("poučka") == "po·uč·ka"
    assert hyphenate("naučiť") == "na·učiť"
    assert hyphenate("neuveriteľný") == "ne·uve·ri·teľ·ný"


@pytest.mark.xfail(
    strict=True,
    reason="do- is a real prefix that does take u- roots (do·učiť), so nothing "
           "but knowing douglaska is a loan refuses the seam",
)
def test_a_lexicalized_ou_survives_a_prefix_shaped_opening():
    assert hyphenate("douglaska") == "doug·las·ka"
    assert hyphenate("douglasky") == "doug·las·ky"


def test_a_prefix_before_a_u_root_keeps_its_seam():
    assert hyphenate("doučiť") == "do·učiť"


def test_german_and_french_vowel_letters_are_hyphenation_nuclei():
    for vowel in "àâæèêëěîïöœùûüůÿ":
        assert is_vowel(vowel)
        assert hyphenate(f"b{vowel}ba") == f"b{vowel}·ba"

    assert is_vowel("ä")
    assert hyphenate("mäkký") == "mäk·ký"


def test_batch_103_keeps_distinct_ob_lookalike_families_apart():
    expected = {
        "obúchal": "obú·chal",
        "obušok": "obu·šok",
        "obuškami": "obuš·ka·mi",
        "obvyklý": "ob·vyk·lý",
        "obvyklého": "ob·vyk·lé·ho",
        "obvyklejšie": "ob·vyk·lej·šie",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("obujte") == "obuj·te"
    assert hyphenate("obuvníckeho") == "obuv·níc·ke·ho"
    assert hyphenate("obvyklopil") == "ob·vy·klo·pil"


def test_batch_105_odieť_and_odev_are_not_split_as_the_prefix_od():
    expected = {
        "odeje": "ode·je",
        "odejte": "odej·te",
        "odela": "ode·la",
        "odený": "ode·ný",
        "odetého": "ode·té·ho",
        "odetejší": "ode·tej·ší",
        "odetie": "ode·tie",
        "odeve": "ode·ve",
        "odevmi": "odev·mi",
        "odevné": "odev·né",
        "odevnej": "odev·nej",
        "odevnými": "odev·ný·mi",
        "odevoch": "ode·voch",
        "odevu": "ode·vu",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("odetymologizovať") == "od·ety·mo·lo·gi·zo·vať"


def test_batch_106_keeps_odol_and_odovod_lexical_but_odtn_prefixal():
    expected = {
        "odolá": "odo·lá",
        "odolný": "odol·ný",
        "odolnosťou": "odol·nos·ťou",
        "odôvodnenie": "odô·vod·ne·nie",
        "odôvodniť": "odô·vod·niť",
        "odôvodňovali": "odô·vod·ňo·va·li",
        "odtnú": "od·tnú",
        "Odtnite": "Od·tni·te",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("odopierať") == "odo·pie·rať"
    assert hyphenate("odtínať") == "od·tí·nať"


def test_batch_107_keeps_od_lookalikes_and_vyknut_paradigm_apart():
    expected = {
        "oduševnená": "odu·šev·ne·ná",
        "oduševniť": "odu·šev·niť",
        "oduševňovať": "odu·šev·ňo·vať",
        "oduté": "odu·té",
        "oduto": "odu·to",
        "Odvyknite": "Od·vyk·ni·te",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("oduhličiť") == "od·uh·li·čiť"
    assert hyphenate("odumierať") == "od·umie·rať"
    assert hyphenate("vyknísať") == "vy·kní·sať"


def test_terminal_dz_is_one_phoneme():
    assert split_into_phonemes("dž") == ["dž"]


def test_uncertain_non_slovak_tokens_are_not_hyphenated():
    for token in ("d’Arc", "L'Arbre"):
        assert hyphenate(token) == token


def test_break_points_agree_with_hyphenate():
    for word in ("Prekladateľský", "rozdeľovanie", "podzemie", "trojuholník"):
        offsets = break_points(word)
        rebuilt = []
        prev = 0
        for pos in offsets:
            rebuilt.append(word[prev:pos])
            prev = pos
        rebuilt.append(word[prev:])
        assert "\u00b7".join(rebuilt) == hyphenate(word)


def test_left_and_right_min_only_drop_points_near_the_edges():
    assert break_points("ideál", contextual=True) == [1, 3]
    assert break_points("ideál", contextual=True, left_min=2) == [3]
    assert break_points("Prekladateľský", left_min=3, right_min=3) == [3, 6, 8, 11]
    assert break_points("Prekladateľský", left_min=4, right_min=4) == [6, 8]
    assert hyphenate("Prekladateľský", left_min=4, right_min=4) == "Prekla·da·teľský"
    assert hyphenate("lietadlo", all_points=True, right_min=3) == "lie·ta·dlo"
    assert hyphenate("ideál", left_min=9, right_min=9) == "ideál"
    with pytest.raises(ValueError):
        break_points("ideál", left_min=0)


def test_separator_is_configurable():
    assert hyphenate("podzemie", separator="-") == "pod-ze-mie"
    assert hyphenate("podzemie", separator="\u00ad") == "pod\u00adze\u00admie"


def test_unbreakable_words_have_no_break_points():
    for word in ("vlk", "prst", "d’Arc"):
        assert break_points(word) == []
        assert hyphenate(word) == word


@pytest.mark.parametrize('word, expected', [
    ('jazdca', 'jazd·ca'),
    ('jazdcami', 'jazd·ca·mi'),
    ('jazdci', 'jazd·ci'),
    ('jazdcoch', 'jazd·coch'),
    ('jazdcom', 'jazd·com'),
    ('jazdcov', 'jazd·cov'),
    ('jazdcovi', 'jazd·co·vi'),
    ('jazdcu', 'jazd·cu'),
    ('Jazdcovi', 'Jazd·co·vi'),
    ('jazdec', 'jaz·dec'),
    ('jazda', 'jaz·da'),
    ('jazdami', 'jaz·da·mi'),
])
def test_jazdec_oblique_forms_keep_the_agent_suffix_seam(word, expected):
    assert hyphenate(word) == expected
    assert hyphenate(word, all_points=True, contextual=True) == expected


def test_rozarium_is_a_lexical_stem_and_not_the_roz_prefix():
    assert hyphenate("rozárium") == "ro·zá·ri·um"
    assert hyphenate("rozáriu") == "ro·zá·riu"


def test_productive_nost_derivatives_keep_their_morpheme_seam():
    expected = {
        "uprednostnení": "upred·nost·ne·ní",
        "uprednostnený": "upred·nost·ne·ný",
        "uprednostníš": "upred·nost·níš",
        "uprednostniť": "upred·nost·niť",
        "uprednostňoval": "upred·nost·ňo·val",
        "uprednostňovanie": "upred·nost·ňo·va·nie",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("nostalgia") == "nos·tal·gia"


def test_batch_161_distinguishes_rozo_allomorph_from_nested_roz_prefixes():
    expected = {
        "rozochvieť": "ro·zo·chvieť",
        "rozodnieva": "ro·zo·dnie·va",
        "rozodraté": "ro·zo·dra·té",
        "rozohnať": "ro·zo·hnať",
        "rozoklaný": "ro·zo·kla·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("rozohniť") == "roz·oh·niť"
    # PSP prints the vocalized prefix whole (odo-brať, predo-strieť), so the
    # seam is after its -o- when the root opens with a cluster: rozo|hrať,
    # rozo|hriať. Only a vowel-initial root keeps the bare roz- (roz-ísť sa),
    # which is why rozohniť (ohn- of oheň) stays roz·oh·niť.
    assert hyphenate("rozohrať") == "ro·zo·hrať"
    assert hyphenate("rozohriať") == "ro·zo·hriať"


def test_batch_162_expands_rozo_allomorph_and_keeps_vowel_initial_bases():
    expected = {
        "rozoklaných": "ro·zo·kla·ných",
        "rozomelie": "ro·zo·me·lie",
        "rozomletý": "ro·zo·mle·tý",
        "rozopnúť": "ro·zo·pnúť",
        "rozopretie": "ro·zo·pre·tie",
        "rozosadení": "ro·zo·sa·de·ní",
        "rozosiať": "ro·zo·siať",
        "rozoslali": "ro·zo·sla·li",
        "rozošle": "ro·zo·šle",
        "rozosmial": "ro·zo·smial",
        "rozosmutnil": "ro·zo·smut·nil",
        "rozospaté": "ro·zo·spa·té",
        "rozospievalo": "ro·zo·spie·va·lo",
        "rozostlaná": "ro·zo·stla·ná",
        "rozostrú": "ro·zo·strú",
        "rozoštváva": "ro·zo·štvá·va",
        "rozotnem": "ro·zo·tnem",
        "rozotrie": "ro·zo·trie",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("rozorvať").startswith("ro·zo·")
    assert hyphenate("rozorala") == "roz·ora·la"
    assert hyphenate("rozostrené") == "roz·os·tre·né"
    assert hyphenate("rozostril") == "roz·os·tril"


def test_batch_163_completes_attested_rozo_root_alternants():
    expected = {
        "rozovrel": "ro·zo·vrel",
        "rozovretie": "ro·zo·vre·tie",
        "rozoženie": "ro·zo·že·nie",
        "rozoženiete": "ro·zo·že·nie·te",
        "rozožlčili": "ro·zo·žl·či·li",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("rozplakať") == "roz·pla·kať"
    assert hyphenate("rozpoznať") == "roz·po·znať"


def test_nested_ne_pri_prefixes_keep_the_snit_root_seam():
    expected = {
        "neprisnilo": "ne·pri·sni·lo",
        "neprisní": "ne·pri·sní",
        "neprisnívalo": "ne·pri·sní·va·lo",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("prisnilo") == "pri·sni·lo"


def test_clear_plec_compounds_keep_their_compositional_seam():
    expected = {
        "širokoplecí": "ši·ro·ko·ple·cí",
        "širokoplecím": "ši·ro·ko·ple·cím",
        "úzkoplecý": "úz·ko·ple·cý",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("plecia") == "ple·cia"
    assert hyphenate("protiplechu") == "pro·ti·ple·chu"


def test_clear_slabo_zrak_compounds_keep_their_compositional_seam():
    assert hyphenate("slabozraký") == "sla·bo·zra·ký"
    assert hyphenate("slabozrakým") == "sla·bo·zra·kým"
    assert hyphenate("slabosť") == "sla·bosť"


def test_smrs_noun_forms_do_not_gain_a_false_imperative_suffix():
    expected = {
        "smršte": "smrš·te",
        "smršti": "smrš·ti",
        "smrští": "smrš·tí",
        "smrštiam": "smrš·tiam",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("urobte") == "urob·te"


def test_so_initial_lexical_stems_do_not_gain_a_false_prefix_seam():
    expected = {
        "sodného": "sod·né·ho",
        "Sokrates": "Sok·ra·tes",
        "somnambul": "som·nam·bul",
        "sopliak": "sop·liak",
        "soška": "soš·ka",
        "sotva": "sot·va",
        "výsosti": "vý·sos·ti",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("zobrať") == "zo·brať"


def test_batch_175_keeps_clear_spolu_compounds_and_spohan_st_derivatives():
    expected = {
        "spohanštiť": "spo·han·štiť",
        "spohanštených": "spo·han·šte·ných",
        "spolublaženým": "spo·lu·bla·že·ným",
        "spoluchvenia": "spo·lu·chve·nia",
        "spolučlovek": "spo·lu·člo·vek",
        "spolukmitajúca": "spo·lu·kmi·ta·jú·ca",
        "spolukrúžiace": "spo·lu·krú·žia·ce",
        "spolupráca": "spo·lu·prá·ca",
        "spoluprečistenie": "spo·lu·pre·čis·te·nie",
        "spoluprecítená": "spo·lu·pre·cí·te·ná",
        "spolupreciťovania": "spo·lu·pre·ci·ťo·va·nia",
        "spoluprežiť": "spo·lu·pre·žiť",
        "spolupríčinou": "spo·lu·prí·či·nou",
        "spolusluha": "spo·lu·slu·ha",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("spolok") == "spo·lok"


def test_batch_176_extends_clear_spolu_compounds_without_splitting_s_z_vz_prefixes():
    expected = {
        "spoluslužobníci": "spo·lu·slu·žob·ní·ci",
        "spolusmrťou": "spo·lu·smr·ťou",
        "spolusprisahanec": "spo·lu·spri·sa·ha·nec",
        "spolustvoreniach": "spo·lu·stvo·re·niach",
        "spoluvšemohúcim": "spo·lu·vše·mo·hú·cim",
        "spoluvzbudením": "spo·lu·vzbu·de·ním",
        "spoluzachránená": "spo·lu·za·chrá·ne·ná",
        "spoluzachvátenie": "spo·lu·za·chvá·te·nie",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("spolok") == "spo·lok"


def test_batch_177_keeps_clear_staro_compounds_and_cina_language_suffixes():
    expected = {
        "staroamerická": "sta·ro·ame·ric·ká",
        "staroarabčine": "sta·ro·arab·či·ne",
        "staroaristokratická": "sta·ro·aris·to·kra·tic·ká",
        "staroegyptčine": "sta·ro·egypt·či·ne",
        "staroegyptská": "sta·ro·egypt·ská",
        "starogréčtiny": "sta·ro·gréč·ti·ny",
        "Hindčina": "Hind·či·na",
        "Urdčina": "Urd·či·na",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("staroosvedčenými") == "sta·ro·os·ved·če·ný·mi"
    # German ober- before a consonant (oberšpekulant, human + AI 2026-10-02).
    assert hyphenate("oberlerchenfeldčiny") == "ober·ler·chen·feld·či·ny"


def test_batch_178_keeps_the_steto_skop_compound_seam():
    expected = {
        "stetoskop": "ste·to·skop",
        "stetoskopom": "ste·to·sko·pom",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("Stetson") == "Stet·son"


def test_batch_180_keeps_the_stvor_uhol_compound_seam():
    expected = {
        "štvoruhlej": "štvor·uh·lej",
        "štvoruholník": "štvor·uhol·ník",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("štvorité") == "štvo·ri·té"


def test_batch_179_keeps_inflectional_i_a_hiatus_distinct_from_native_ia():
    expected = {
        "gymnáziách": "gym·ná·zi·ách",
        "médiách": "mé·di·ách",
        "štúdiách": "štú·di·ách",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("uliciach") == "uli·ciach"


def test_batch_182_does_not_mistake_lexical_syn_stems_for_a_prefix():
    expected = {
        "synáčik": "sy·ná·čik",
        "synagóga": "sy·na·gó·ga",
        "synekdochu": "sy·nek·do·chu",
        "synovec": "sy·no·vec",
        "synovskou": "sy·nov·skou",
        "prasynami": "pra·sy·na·mi",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("symptómy") == "sym·ptó·my"
    assert hyphenate("synchrónny") == "syn·chrón·ny"


def test_batch_184_keeps_nested_numeral_and_tisic_compound_seams():
    expected = {
        "tisícdvesto": "ti·síc·dve·sto",
        "tisícdvestom": "ti·síc·dve·stom",
        "tisíchlavá": "ti·síc·hla·vá",
        "tisíchlavej": "ti·síc·hla·vej",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("tisíckráľom") == "ti·síc·krá·ľom"
    assert hyphenate("tisícosemsto") == "ti·síc·osem·sto"


def test_batch_185_keeps_clear_compound_seams_and_triumf_hiatus():
    expected = {
        "trasochvost": "tra·so·chvost",
        "tretidňová": "tre·ti·dňo·vá",
        "trištvrte": "tri·štvr·te",
        "triumf": "tri·umf",
        "triumfálne": "tri·um·fál·ne",
        "triumfálnymi": "tri·um·fál·ny·mi",
        "triumfoval": "tri·um·fo·val",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("trhnutie") == "trh·nu·tie"
    assert hyphenate("trieskami") == "tries·ka·mi"


def test_batch_186_distinguishes_troj_derivatives_from_true_compounds():
    expected = {
        "trojaký": "tro·ja·ký",
        "trojica": "tro·ji·ca",
        "trojitý": "tro·ji·tý",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("trojosobný") == "troj·osob·ný"
    assert hyphenate("trojuholník") == "troj·uhol·ník"


def test_batch_188_keeps_u_bud_prefix_and_past_tense_seams():
    assert hyphenate("ubudlo") == "ubud·lo"
    assert hyphenate("neubudne") == "ne·ubud·ne"
    assert hyphenate("pribudlo") == "pri·bud·lo"
    assert hyphenate("zabudlo") == "za·bud·lo"
    assert hyphenate("nezabudlo") == "ne·za·bud·lo"
    assert hyphenate("nenadobudlo") == "ne·na·do·bud·lo"
    assert hyphenate("páčidlo") == "pá·čid·lo"
    assert hyphenate("zrkadlo") == "zr·kad·lo"


def test_batch_183_keeps_clear_tele_telo_teplo_seams_and_lexical_termosk_stems():
    expected = {
        "telegramom": "te·le·gra·mom",
        "teleskop": "te·le·skop",
        "telocvičné": "te·lo·cvič·né",
        "teplovzdušný": "tep·lo·vzduš·ný",
        "termoska": "ter·mos·ka",
        "termoskou": "ter·mos·kou",
        "termosky": "ter·mos·ky",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("teológia") == "teo·ló·gia"
    assert hyphenate("termostatom") == "ter·mo·sta·tom"


def test_batch_167_keeps_vod_stems_and_clear_samo_compound_seams():
    expected = {
        "rozvodnená": "roz·vod·ne·ná",
        "rozvodnenom": "roz·vod·ne·nom",
        "rozvodnený": "roz·vod·ne·ný",
        "rozvodní": "roz·vod·ní",
        "rozvodňuje": "roz·vod·ňu·je",
        "rozvodných": "roz·vod·ných",
        "samochvála": "sa·mo·chvá·la",
        "samovzdelávaniu": "sa·mo·vzde·lá·va·niu",
        "samovznietenia": "sa·mo·vznie·te·nia",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_199_suppresses_one_letter_u_prefix_seams_only_in_clear_families():
    expected = {
        "uspôsobené": "uspô·so·be·né",
        "ustajniť": "ustaj·niť",
        "ustal": "ustal",
        "ustať": "ustať",
        "ustatý": "usta·tý",
        "ustania": "usta·nia",
        "ustáliť": "ustá·liť",
        "ustaľuje": "usta·ľu·je",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("úsporná") == "úspor·ná"
    assert hyphenate("ústach") == "ús·tach"
    assert hyphenate("ustarostený") == "usta·ros·te·ný"


def test_batch_201_suppresses_one_letter_u_prefix_seams_in_clear_verb_families():
    expected = {
        "ustelú": "uste·lú",
        "ustlal": "ustlal",
        "ustojíme": "usto·jí·me",
        "ustrápi": "ustrá·pi",
        "ustrážili": "ustrá·ži·li",
        "ustrnúť": "ustr·núť",
        "ustrnutie": "ustr·nu·tie",
        "ustrojenie": "ustro·je·nie",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("ustráchaný") == "ustrá·cha·ný"
    assert hyphenate("ustrašený") == "ustra·še·ný"
    assert hyphenate("ústranie") == "ústra·nie"
    assert hyphenate("ústredný") == "ústred·ný"
    assert hyphenate("ústrižok") == "ústri·žok"
    assert hyphenate("ústrojenstvo") == "ústro·jen·stvo"


def test_batch_202_suppresses_one_letter_u_prefix_seams_in_clear_families():
    expected = {
        "uštudovať": "uštu·do·vať",
        "ustúpi": "ustú·pi",
        "ustupoval": "ustu·po·val",
        "utiahnutá": "utiah·nu·tá",
        "utíchnutie": "utích·nu·tie",
        "utkajú": "utka·jú",
        "utkaných": "utka·ných",
        "utkáva": "utká·va",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("uštvať") == "uštvať"
    assert hyphenate("usvedčiť") == "usved·čiť"
    assert hyphenate("úsvit") == "úsvit"
    assert hyphenate("utkvejú") == "utkve·jú"


def test_batch_203_suppresses_one_letter_u_prefix_seams_in_clear_families():
    expected = {
        "utláčateľovi": "utlá·ča·te·ľo·vi",
        "utlačil": "utla·čil",
        "útlakom": "útla·kom",
        "utrápeného": "utrá·pe·né·ho",
        "utrasie": "utra·sie",
        "utrela": "utre·la",
        "utreté": "utre·té",
        "utŕhačstva": "utŕ·hač·stva",
        "utrhnúť": "utrh·núť",
        "utriediť": "utrie·diť",
        "utrúsenými": "utrú·se·ný·mi",
        "utrusovali": "utru·so·va·li",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # u-|tratiť (human + AI 2026-10-02).
    assert hyphenate("utratil") == "utra·til"
    assert hyphenate("utvárať") == "utvá·rať"
    assert hyphenate("útrpný") == "útrp·ný"
    assert hyphenate("utkvejú") == "utkve·jú"


def test_batch_204_suppresses_one_letter_u_prefix_seams_in_clear_families():
    expected = {
        "utváraného": "utvá·ra·né·ho",
        "utvárneného": "utvár·ne·né·ho",
        "utvorenie": "utvo·re·nie",
        "Utvorme": "Utvor·me",
        "utvrdenie": "utvr·de·nie",
        "uvravené": "uvra·ve·né",
        "uvrešťanou": "uvreš·ťa·nou",
        "uzamkla": "uza·mkla",
        "uzamknúť": "uza·mknúť",
        "uzdravené": "uzdra·ve·né",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("uvrhnuté") == "uvrh·nu·té"
    assert hyphenate("Uzbečtina") == "Uz·beč·ti·na"
    assert hyphenate("uzdou") == "uz·dou"


def test_batch_206_preserves_clear_compound_seams():
    expected = {
        "vajcohlavý": "vaj·co·hla·vý",
        "vďakyvzdávaní": "vďa·ky·vzdá·va·ní",
        "veľactený": "ve·ľa·cte·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("poctivý") == "poc·ti·vý"
    assert hyphenate("doctrina") == "doc·tri·na"


def test_batch_207_preserves_clear_compound_seams():
    expected = {
        "veľavážený": "ve·ľa·vá·že·ný",
        "veľavedomí": "ve·ľa·ve·do·mí",
        "veľavýznamnými": "ve·ľa·vý·znam·ný·mi",
        "veľavznešený": "ve·ľa·vzne·še·ný",
        "veľkočloveka": "veľ·ko·člo·ve·ka",
        "veľkošťastní": "veľ·ko·šťast·ní",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_208_preserves_clear_native_morpheme_and_diphthong_boundaries():
    expected = {
        "vládlo": "vlád·lo",
        "ovládlo": "ovlád·lo",
        "neovládlo": "ne·ovlád·lo",
        "zvládlo": "zvlád·lo",
        "vlákienkami": "vlá·kien·ka·mi",
        "vlákienok": "vlá·kie·nok",
        "vlasoštiepnych": "vla·so·štiep·nych",
        "vodlivosť": "vod·li·vosť",
        "vodlivý": "vod·li·vý",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("meradlo") == "me·rad·lo"
    assert hyphenate("pradienko") == "pra·dien·ko"
    assert hyphenate("vlasový") == "vla·so·vý"
    assert hyphenate("zvodlivý") == "zvod·li·vý"


def test_batch_209_preserves_lexical_stems_suffixes_and_foreign_nuclei():
    expected = {
        "Voltaira": "Vol·tai·ra",
        "Voltaire": "Vol·taire",
        "vonkajškovo": "von·kajš·ko·vo",
        "vonkajškovosť": "von·kajš·ko·vosť",
        "vonkajškovosti": "von·kajš·ko·vos·ti",
        "vonkajškovostí": "von·kajš·ko·vos·tí",
        "neviestkovosti": "ne·viest·ko·vos·ti",
        "voška": "voš·ka",
        "voskovaným": "vos·ko·va·ným",
        "vozmi": "voz·mi",
        "vozne": "voz·ne",
        "vozni": "voz·ni",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("vohnal") == "vo·hnal"
    assert hyphenate("votkal") == "vo·tkal"
    assert hyphenate("voviedlo") == "vo·vied·lo"


def test_batch_210_preserves_abdrushin_and_abeundi_pronunciation():
    expected = {
        "Abdrushin": "Abd·ru·shin",
        "Abdrushina": "Abd·ru·shi·na",
        "Abdrushinov": "Abd·ru·shi·nov",
        "Abdrushinovej": "Abd·ru·shi·no·vej",
        "Abdrushinovi": "Abd·ru·shi·no·vi",
        "Abdrushinovo": "Abd·ru·shi·no·vo",
        "Abdrushinovu": "Abd·ru·shi·no·vu",
        "Abdrushinových": "Abd·ru·shi·no·vých",
        "Abdrushinovým": "Abd·ru·shi·no·vým",
        "abeundi": "abe·un·di",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert get_syllables("Abdrushin") == ["Abd", "ru", "shin"]
    assert get_syllables("abeundi") == ["a", "be", "un", "di"]


def test_reviewed_foreign_names_and_alzbeta_family():
    expected = {
        "Action": "Ac·tion",
        "Addition": "Ad·di·tion",
        "Allbright": "All·bright",
        "Allbrighta": "All·brighta",
        "Allgemeine": "All·ge·mei·ne",
        "Alžbeta": "Alž·be·ta",
        "Alžbete": "Alž·be·te",
        "Alžbetin": "Alž·be·tin",
        "Alžbetinho": "Alž·be·tin·ho",
        "Alžbetinom": "Alž·be·ti·nom",
        "Alžbetou": "Alž·be·tou",
        "Alžbetu": "Alž·be·tu",
        "Alžbety": "Alž·be·ty",
        "Ambivius": "Am·bi·vi·us",
        "Antonius": "An·to·ni·us",
        "Archelaus": "Ar·che·la·us",
        "Aucklandskom": "Auck·land·skom",
        "Beaujolais": "Beau·jo·lais",
        "drugstore": "drug·store",
        "Jones": "Jones",
        "Mahalaleel": "Ma·ha·la·leel",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    expected_syllables = {
        word: division.split("·") for word, division in expected.items()
    }
    expected_syllables["Allbrighta"] = ["All", "bright", "a"]
    for word in expected:
        if word.startswith("Alž"):
            expected_syllables[word] = [
                part.casefold() for part in expected_syllables[word]
            ]
    assert {word: get_syllables(word) for word in expected} == expected_syllables


def test_operator_approved_foreign_divisions_are_pronunciation_guarded():
    expected = {
        "Adrienne": "Ad·rienne",
        "Blackburna": "Black·bur·na",
        "Blake": "Blake",
        "Cypress": "Cyp·ress",
        "Department": "De·part·ment",
        "Elenore": "Ele·nore",
        "Fahrenheita": "Fah·ren·hei·ta",
        "Fahrenheitovho": "Fah·ren·hei·tov·ho",
        "Fairfaxe": "Fair·fa·xe",
        "Fairfaxovci": "Fair·fa·xov·ci",
        "Fallbrook": "Fall·brook",
        "Fallbrookovej": "Fall·broo·ko·vej",
        "Fallbrooková": "Fall·broo·ko·vá",
        "Fallbrooku": "Fall·broo·ku",
        "Falls": "Falls",
        "Gleisdorf": "Gleis·dorf",
        "Gleisdorfu": "Gleis·dor·fu",
        "Glendower": "Glen·dower",
        "Glenview": "Glen·view",
        "Grossglockner": "Gross·glock·ner",
        "Grossglocknera": "Gross·glock·ne·ra",
        "Grossglockneru": "Gross·glock·ne·ru",
        "Großglockner": "Groß·glock·ner",
        "Großglocknera": "Groß·glock·ne·ra",
        "Großglockneri": "Groß·glock·ne·ri",
        "Großglocknerom": "Groß·glock·ne·rom",
        "Großglocknerov": "Groß·glock·ne·rov",
        "Jacques": "Jacques",
        "Jacquesa": "Ja·cquesa",
        "Jaira": "Jai·ra",
        "Joea": "Joea",
        "Joeom": "Joe·om",
        "Joeovi": "Joe·o·vi",
        "Johnnie": "John·nie",
        "Joinvilla": "Join·vil·la",
        "Joinville": "Join·ville",
        "Joinvillovcov": "Join·vil·lov·cov",
        "Jonesa": "Jone·sa",
        "Jonesovi": "Jone·so·vi",
        "Jonesovia": "Jone·so·via",
        "Jowette": "Jo·wette",
        "Joyce": "Joyce",
        "Joycea": "Joy·cea",
        "Lockridge": "Lock·ridge",
        "Loire": "Loire",
        "Loira": "Loi·ra",
        "Lois": "Lois",
        "Loua": "Loua",
        "Louis": "Louis",
        "Louisa": "Lou·i·sa",
        "Louisovi": "Lou·i·so·vi",
        "Lounge": "Lounge",
        "Lowry": "Low·ry",
        "Loyoly": "Lo·yo·ly",
        "Loyseleura": "Loy·se·leu·ra",
        "Loyseleurovi": "Loy·se·leu·ro·vi",
        "Loyseleurovo": "Loy·se·leu·ro·vo",
        "MAINE": "MAINE",
        "Macquarie": "Mac·qua·rie",
        "Maelströme": "Mael·strö·me",
        "Maelströmu": "Mael·strö·mu",
        "Magoon": "Ma·goon",
        "Magoona": "Ma·goo·na",
        "Magoonom": "Ma·goo·nom",
        "Magoonovi": "Ma·goo·no·vi",
        "Mahalaleela": "Ma·ha·la·le·e·la",
        "Mahalaleelom": "Ma·ha·la·le·e·lom",
        "Mahalaleelov": "Ma·ha·la·le·e·lov",
        "Mahalaleelovi": "Ma·ha·la·le·e·lo·vi",
        "Mahalaleelovmu": "Ma·ha·la·le·e·lov·mu",
        "Main": "Main",
        "Maioranos": "Ma·io·ra·nos",
        "Maioranosa": "Ma·io·ra·no·sa",
        "Maisie": "Mai·sie",
        "Marlene": "Mar·lene",
        "Oglethorpe": "Ogle·thorpe",
        "Teufelsbrücke": "Teu·fels·brüc·ke",
        "Teufelsgalgen": "Teu·fels·gal·gen",
        "Teufelsritt": "Teu·fels·ritt",
        "Teufelsstein": "Teu·fels·stein",
        "Teufelswand": "Teufels·wand",
        "advienne": "ad·vienne",
        "aequata": "ae·qua·ta",
        "again": "again",
        "against": "against",
        "albastone": "al·ba·stone",
        "aliquandiu": "ali·quan·diu",
        "aliquid": "ali·quid",
        "ambagesque": "am·ba·ges·que",
        "applausit": "ap·plau·sit",
        "excellence": "ex·cel·lence",
        "hornblende": "horn·blende",
        "immense": "im·mense",
        "loquantut": "lo·quan·tut",
        "maiorem": "ma·io·rem",
        "salvatorque": "sal·va·torque",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # Folding ß to ss would put both spellings of the mountain on one key.
    assert hyphenate("Großglockner") != hyphenate("Grossglockner")


def test_paradigm_batch_compound_seams_the_operator_kept():
    """The families left open by the 2026-09-11 batch, once he ruled on them.

    Each of the three is a seam neither the engine nor the syllable rule
    found on its own: the engine cut svet·lop·la·chá after the first
    consonant, the rule moved it to sve·tlo·, and the division the review
    settled on -- svet·lo·pla·chá -- is the compound boundary both missed.
    """
    expected = {
        "svetloplachá": "svet·lo·pla·chá",
        "svetloplaché": "svet·lo·pla·ché",
        "svetloplachí": "svet·lo·pla·chí",
        "svetloplavé": "svet·lo·pla·vé",
        "perzštine": "perz·šti·ne",
        "perzština": "perz·šti·na",
        "nanebovstupujúcich": "na·ne·bo·vstu·pu·jú·cich",
        "nanebovstúpenie": "na·ne·bo·vstú·pe·nie",
        "nanebovzatia": "na·ne·bo·vza·tia",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # Refused in the same review, and still refused: the point the engine
    # already has sits on the compound seam itself.
    assert hyphenate("samovrah") == "sa·mo·vrah"
    assert hyphenate("zosvetštenie") == "zo·svet·šte·nie"
    assert hyphenate("odľudštení") == "od·ľud·šte·ní"
    assert hyphenate("predobrý") == "pre·dob·rý"
    assert hyphenate("predobraz") == "pred·ob·raz"


def test_miestn_paradigm_holds_when_the_stem_palatalises():
    """The -miestň- verbs and samovražda, from the same review.

    The instability detector cannot report these: it compares forms that share
    a stem, and -miestň- never meets -miestn- in one family, so the two spellings
    were free to disagree without contradicting each other. samovražda is the
    samo|vrah seam the operator kept in the batch, carried onto the noun.
    """
    expected = {
        "umiestňuje": "umiest·ňu·je",
        "umiestňujú": "umiest·ňu·jú",
        "umiestňoval": "umiest·ňo·val",
        "premiestňuje": "pre·miest·ňu·je",
        "premiestňovať": "pre·miest·ňo·vať",
        "premiestňovania": "pre·miest·ňo·va·nia",
        "rozmiestňovaní": "roz·miest·ňo·va·ní",
        "samovražda": "sa·mo·vraž·da",
        "samovrážd": "sa·mo·vrážd",
        "samovraždou": "sa·mo·vraž·dou",
        "samovražedná": "sa·mo·vra·žed·ná",
        "nadranc": "na·dranc",
        "nadrogovaný": "na·dro·go·va·ný",
        "nadratého": "na·dra·té·ho",
        "nenadrel": "ne·na·drel",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # nadr- is not a family: these keep the nad- prefix and must not move.
    for word, division in {
        "nadradený": "nad·ra·de·ný",
        "nadriadený": "nad·ria·de·ný",
        "nadrozmerné": "nad·roz·mer·né",
        "nadrajské": "nad·raj·ské",
        "nadránom": "nad·rá·nom",
    }.items():
        assert hyphenate(word) == division
    # The unpalatalised forms keep the division the earlier batch pinned.
    assert hyphenate("umiestnia") == "umiest·nia"
    assert hyphenate("miestny") == "miest·ny"


def test_batch_211_preserves_d_final_past_tense_stems():
    assert hyphenate("vyhladlo") == "vy·hlad·lo"
    assert hyphenate("vyhliadlo") == "vy·hliad·lo"


def test_batch_212_preserves_native_prefixes_and_the_mrstit_paradigm():
    expected = {
        "vylhané": "vy·lha·né",  # no vowelless syllable (blind4000g, operator 2026-10-08)
        "vymrštená": "vy·mrš·te·ná",
        "vymrští": "vy·mrš·tí",
        "odmrštenie": "od·mrš·te·nie",
        "vynadajú": "vy·na·da·jú",
        "vynadíva": "vy·na·dí·va",
        "vynadivil": "vy·na·di·vil",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("Mrštne") == "Mršt·ne"
    assert hyphenate("vynadhodiť") == "vy·nad·ho·diť"


def test_batch_213_keeps_the_lexical_vysk_family_intact():
    expected = {
        "výška": "výš·ka",
        "výškach": "výš·kach",
        "výšková": "výš·ko·vá",
        "výškových": "výš·ko·vých",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("výskok") == "vý·skok"


def test_batch_214_preserves_clear_vy_prefix_seams():
    expected = {
        "vysťahoval": "vy·sťa·ho·val",
        "vysťahovanými": "vy·sťa·ho·va·ný·mi",
        "vysťahujte": "vy·sťa·huj·te",
        "vytnem": "vy·tnem",
        "vytne": "vy·tne",
        "vytnite": "vy·tni·te",
        "vytnú": "vy·tnú",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("vystihnúť") == "vy·stih·núť"


def test_batch_216_preserves_compound_and_suffix_boundaries():
    expected = {
        "vzduchoprázdny": "vzdu·cho·prázd·ny",
        "vzhliadlo": "vzhliad·lo",
        "vzrastlý": "vzrast·lý",
        "vzrastlých": "vzrast·lých",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("smelý") == "sme·lý"
    assert hyphenate("rastlina") == "rast·li·na"


def test_batch_218_preserves_clear_za_prefix_seams():
    expected = {
        "zábradlia": "zá·brad·lia",
        "zábradliami": "zá·brad·lia·mi",
        "zábradlie": "zá·brad·lie",
        "zábradlí": "zá·brad·lí",
        "zábradlíčko": "zá·brad·líč·ko",
        "zábran": "zá·bran",
        "Zábrana": "Zá·bra·na",
        "zábranami": "zá·bra·na·mi",
        "zábranou": "zá·bra·nou",
        "zábranu": "zá·bra·nu",
        "zábrany": "zá·bra·ny",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("zábrus") == "záb·rus"


def test_batch_219_preserves_the_clear_zahlavie_prefix_seam():
    expected = {
        "záhlavia": "zá·hla·via",
        "záhlavie": "zá·hla·vie",
        "záhlavných": "zá·hlav·ných",
        "záhlaví": "zá·hla·ví",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("záchrana") == "zá·chra·na"


def test_batch_224_preserves_the_clear_za_tn_prefix_seam():
    assert hyphenate("Zatnete") == "Za·tne·te"


def test_batch_226_preserves_the_zazrak_alternant_prefix_seam():
    expected = {
        "zavďak": "za·vďak",
        "zavdať": "zav·dať",
        "zavdávajú": "zav·dá·va·jú",
        "zázračik": "záz·ra·čik",
        "zázračnejších": "záz·rač·nej·ších",
        "zázračnosti": "záz·rač·nos·ti",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("prízračný") == "prí·zrač·ný"


def test_batch_227_preserves_the_zazraku_chtiv_compound_seam():
    expected = {
        "zázrakuchtivého": "záz·ra·ku·chti·vé·ho",
        "zázrakuchtivejší": "záz·ra·ku·chti·vej·ší",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("vládychtivý") == "vlá·dy·chti·vý"


def test_batch_228_preserves_clear_compound_seams():
    expected = {
        "zhrubohmotnenia": "zhru·bo·hmot·ne·nia",
        "zmrštené": "zmrš·te·né",
        "zmrštenosti": "zmrš·te·nos·ti",
        "zmrštia": "zmrš·tia",
        "zmrštili": "zmrš·ti·li",
        "žiaruvzdornej": "žia·ru·vzdor·nej",
        "žiaruvzdorné": "žia·ru·vzdor·né",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("smršti") == "smrš·ti"
    # Superseded by the author's review of 2026-09-10: -hlav- is a recognised
    # bound second member, so the seam beats the section 4.3 cluster count.
    assert hyphenate("zlatohlavu") == "zla·to·hla·vu"


def test_batch_229_preserves_the_zmurkat_past_tense_stem():
    expected = {
        "žmurkla": "žmurk·la",
        "žmurkli": "žmurk·li",
        "žmurklo": "žmurk·lo",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("žmurkol") == "žmur·kol"


def test_batch_230_preserves_clear_zo_and_znovu_seams():
    expected = {
        "nezotne": "ne·zo·tne",
        "znovusmrti": "zno·vu·smr·ti",
        "zotne": "zo·tne",
        "zotnem": "zo·tnem",
        "zotnúc": "zo·tnúc",
        "zotnúť": "zo·tnúť",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("zotol") == "zo·tol"


def test_znovu_recognizes_attested_second_member_without_pair_list():
    expected = {
        "znovustaviteľ": "zno·vu·sta·vi·teľ",
        "znovuprekážka": "zno·vu·pre·káž·ka",
        "znovuspojenie": "zno·vu·spo·je·nie",
        "znovustvorenia": "zno·vu·stvo·re·nia",
        "znovuvteleniach": "zno·vu·vte·le·niach",
        "znovunastolená": "zno·vu·na·sto·le·ná",
        "znovupostavení": "zno·vu·po·sta·ve·ní",
        "znovuzoslaný": "zno·vu·zo·sla·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert get_syllables("znovustaviteľ") == ["zno", "vu", "sta", "vi", "teľ"]
    assert hyphenate("znovuzoslať") == "zno·vu·zo·slať"
    assert get_syllables("znovuzoslaný") == ["zno", "vu", "zo", "sla", "ný"]


def test_znovu_with_z_prefixed_second_member_preserves_compound_seam():
    expected = {
        "Znovuzroď": "Zno·vu·zroď",
        "Znovuzroditeľa": "Zno·vu·zro·di·te·ľa",
        "znovuzjednotenia": "zno·vu·zjed·no·te·nia",
        "znovuzrenie": "zno·vu·zre·nie",
        "znovuzrodenými": "zno·vu·zro·de·ný·mi",
        "znovuzvolenie": "zno·vu·zvo·le·nie",
        "znovuzapáleným": "zno·vu·za·pá·le·ným",
        "znovuzoslaný": "zno·vu·zo·sla·ný",
        "znovuzískanie": "zno·vu·zís·ka·nie",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_batch_223_preserves_clear_za_prefix_seams():
    expected = {
        "zardievajúc": "za·rdie·va·júc",
        "zarmucuje": "za·rmu·cu·je",
        "zarmútenými": "za·rmú·te·ný·mi",
        "zarmútiť": "za·rmú·tiť",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("rmútiť") == "rmú·tiť"
    assert hyphenate("zarmu") == "zar·mu"
    assert hyphenate("zarputilo") == "zar·pu·ti·lo"


def test_calibration_verdicts_keep_the_one_letter_vowel_prefix_seam():
    """Operator PSP verdicts of 2026-09-05 on the 200-form calibration sample.

    A word-initial o-/u- prefix is a morpheme seam, and section 6.2 drops the
    point after it outright. Without that seam the whole-word rule of section
    4.2 placed a point inside the root's own onset instead: oz|načte, oh|lávku,
    up|rime, uk|ráť. The root families below are attested, so the seam is found
    and the invalid point disappears.
    """
    expected = {
        "uprime": "upri·me",
        "ukráť": "ukráť",
        "označte": "označ·te",
        "ohlávku": "ohláv·ku",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    family = {
        "označiť": "ozna·čiť",
        "označ": "označ",
        "ohlávka": "ohláv·ka",
        "upriamiť": "upria·miť",
        "ukrátiť": "ukrá·tiť",
    }
    assert {word: hyphenate(word) for word in family} == family
    # The o and u inside a root are no prefix; their point stays where 4.2 puts it.
    guarded = {
        "okno": "ok·no",
        "ostrov": "os·trov",
        "otrok": "ot·rok",
        "ovca": "ov·ca",
        "značka": "znač·ka",
        "hlávka": "hláv·ka",
    }
    assert {word: hyphenate(word) for word in guarded} == guarded


def test_a_one_letter_vowel_prefix_is_not_left_standing_alone():
    """A vowel prefix has a seam on both sides; taking both isolates the letter.

    Section 9 grades this the same way as the word-initial case: the point that
    would strand the vowel is legal but discouraged, so it lives at the
    contextual level and never in the default output.
    """
    expected = {
        "neukladajú": "ne·ukla·da·jú",
        "neohrada": "ne·ohra·da",
        "najutajenejšia": "naj·uta·je·nej·šia",
        "podopreli": "po·do·pre·li",
        "pootočil": "po·oto·čil",
        "obohraných": "obo·hra·ných",
        "neúnavný": "ne·únav·ný",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # Discouraged, not barred: a narrow measure may still take the point.
    assert hyphenate("neukladajú", all_points=True, contextual=True) == "ne·u·kla·da·jú"
    assert hyphenate("najutajenejšia", all_points=True, contextual=True) == (
        "naj·u·ta·je·nej·šia"
    )

    # Rules r3, §3.4: a compound's first part ending in a hiatus vowel keeps
    # its seam; the hiatus point inside that part (te|o) yields to the
    # contextual level. This reverses the 2026-09-05 reading (te·o·ló·gia).
    compounds = {
        "teológia": "teo·ló·gia",
        "geológia": "geo·ló·gia",
        "biológmi": "bio·lóg·mi",
        "choreografiek": "cho·reo·gra·fiek",
        "videopožičovňa": "vi·deo·po·ži·čov·ňa",
        # zoo- added by operator 2026-10-01 after the 71-word AI recheck.
        "zoológ": "zoo·lóg",
        "zoologický": "zoo·lo·gic·ký",
        # fyzio-, epidemio- (operator 2026-10-02, blind3000 AI agreement).
        "fyziognomické": "fy·zio·gno·mic·ké",
        "fyziológ": "fy·zio·lóg",
        "epidemiológa": "epi·de·mio·ló·ga",
        # Operator 2026-10-01: the protection holds only at the word start.
        "predgeologických": "pred·ge·o·lo·gic·kých",
        "antizoologičky": "an·ti·zo·o·lo·gič·ky",
        "antibiotikami": "an·ti·bi·o·ti·ka·mi",
        "mikrobiológ": "mik·ro·bi·o·lóg",
    }
    assert {word: hyphenate(word) for word in compounds} == compounds
    assert hyphenate("biológmi", all_points=True, contextual=True) == "bi·o·lóg·mi"
    # No compound first part, no reweighting: a hiatus inside a stem or before
    # a suffix seam keeps both points.
    assert hyphenate("archeológ") == "ar·che·o·lóg"
    assert hyphenate("pionier") == "pi·o·nier"
    assert hyphenate("akcionár") == "ak·ci·o·nár"
    assert hyphenate("situácia") == "si·tu·á·cia"
    # One sankci- family, one division of the stem (operator 2026-10-02).
    assert hyphenate("sankcionuje") == "sank·ci·o·nu·je"
    assert hyphenate("sankcií") == "sank·cií"
    # po-|účať like po-|učiť (operator + AI 2026-10-02).
    assert hyphenate("nepoúča") == "ne·po·úča"
    assert hyphenate("poúčať") == "po·účať"
    assert hyphenate("nepoúča", all_points=True, contextual=True) == "ne·po·ú·ča"


def test_blind1000_v5_operator_verdicts_2026_10_01():
    # Rules r3 §3.1: a consonant cluster opening the base after a prefix is not
    # split, even where §6.2 blocks the one-letter prefix seam itself.
    expected = {
        "ustálil": "ustá·lil",
        "otrávený": "otrá·ve·ný",
        "usmerňovateľom": "usmer·ňo·va·te·ľom",
        "uškŕňa": "uškŕ·ňa",
        "oslabujem": "osla·bu·jem",
        "ovplyvňujúc": "ovplyv·ňu·júc",
        "ihrá": "ihrá",
        "ihrisko": "ihris·ko",
        "prístroji": "prí·stro·ji",
        "otvoríme": "ot·vo·rí·me",
        "otvárať": "ot·vá·rať",
        # okraj: o-|kraj, the root stays whole (operator 2026-10-01).
        "okraj": "okraj",
        "okrajový": "okra·jo·vý",
        "okrajmi": "okraj·mi",
        "okradli": "okrad·li",
        "okrádať": "okrá·dať",
        "okrasami": "okra·sa·mi",
        "okrášlení": "okráš·le·ní",
        "neusmrtil": "ne·usmr·til",
        "usmrcovať": "usmr·co·vať",
        "neusvedčili": "ne·usved·či·li",
        "neuštval": "ne·uštval",
        "uštvaný": "uštva·ný",
        "ukradla": "ukrad·la",
        "ukrajovať": "ukra·jo·vať",
        "oštvať": "oštvať",
        "osmrtiť": "osmr·tiť",
        "omráčiť": "omrá·čiť",
        "uplatnenie": "uplat·ne·nie",
        "Ukrajina": "Uk·ra·ji·na",
        "ostrojazyčnou": "os·tro·ja·zyč·nou",
        "obrúsiť": "obrú·siť",
        "pootvoriť": "po·ot·vo·riť",
        "novoprišlá": "no·vo·pri·šlá",
        "novoprišlého": "no·vo·pri·šlé·ho",
        # The fiala family is read fi-ja- (hiatus), inside compounds too.
        "fialovú": "fi·a·lo·vú",
        "fialka": "fi·al·ka",
        "svetlofialovo": "svet·lo·fi·a·lo·vo",
        "tmavofialovomodrej": "tma·vo·fi·a·lo·vo·mod·rej",
        # blind2000 supersedes the earlier dia-|krit- reading.
        "diakritickom": "di·ak·ri·tic·kom",
        "diakritika": "di·ak·ri·ti·ka",
        "diakritickými": "di·ak·ri·tic·ký·mi",
        # pažravý: pa- + žrať (operator 2026-10-01).
        "pažravca": "pa·žrav·ca",
        "pažravý": "pa·žra·vý",
        "najpažravejšej": "naj·pa·žra·vej·šej",
        "dialóg": "dia·lóg",
        "neserte": "ne·ser·te",
        "prostrediu": "pro·stre·diu",
        "Wadeovou": "Wade·o·vou",
        "Escamillo": "Es·ca·mi·llo",
        "nadejde": "na·dej·de",
        "Coeli": "Coe·li",
        "Capehartom": "Cape·har·tom",
        "Quirina": "Qui·ri·na",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    assert hyphenate("ihrer") == "ih·rer"


def test_johanka_translation_ai_verdicts_2026_10_01():
    # Divisions flagged in the Johanka translation, decided by the AI run
    # blind21-20261001T123203Z (rules r3, prompt v6), approved by the operator.
    expected = {
        "Prozreteľnosti": "Pro·zre·teľ·nos·ti",
        "Zástavníkom": "Zá·stav·ní·kom",
        "zástavy": "zá·sta·vy",
        "Záujem": "Zá·u·jem",
        # Operator 2026-10-01: the whole záujem family has u as its own syllable.
        "zaujímavý": "za·u·jí·ma·vý",
        "nezaujímať": "ne·za·u·jí·mať",
        "zaujať": "za·u·jať",
        "zaujme": "za·uj·me",
        "Nezostalo": "Ne·zo·sta·lo",
        "zostať": "zo·stať",
        "zostávať": "zo·stá·vať",
        "pozostatok": "po·zo·sta·tok",
        "pokladník": "po·klad·ník",
        "pokladov": "po·kla·dov",
        "priestore": "pries·to·re",
        "uznala": "uzna·la",
        "úsmevy": "úsme·vy",
        "usmievala": "usmie·va·la",
        "zadný": "zad·ný",
        "žoldnierov": "žold·nie·rov",
        "Poitiers": "Poi·tiers",
        "Marguerieho": "Mar·gue·rie·ho",
        "Bertrand": "Ber·trand",
        "Domrémy": "Dom·ré·my",
        "Domremi": "Dom·re·mi",
        "domrémyjský": "dom·ré·myj·ský",
        "Jargeau": "Jar·geau",
        "Lagny": "La·gny",
        "Montmartre": "Mont·mar·tre",
        "Cognac": "Co·gnac",
        # Case forms keep the reviewed stem points; only the ending is Slovak.
        "Domrémyho": "Dom·ré·my·ho",
        "Domrémom": "Dom·ré·mom",
        "Lagnyho": "La·gny·ho",
        "Montmartri": "Mont·mar·tri",
        "Cognacu": "Co·gna·cu",
        "albastonu": "al·ba·sto·nu",
        "Anglicku": "An·glic·ku",
        # u-|znášať: the one-letter prefix cannot stand alone, zn stays together.
        "uznášaniaschopnosť": "uzná·ša·nia·schop·nosť",
        # Operator 2026-10-01: zá·u·jem; the záujm- forms keep uj·m.
        "záujem": "zá·u·jem",
        "nezáujem": "ne·zá·u·jem",
        "záujmy": "zá·uj·my",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_blind3331_human_and_ai_agree_2026_10_02():
    """Roots and stems where human review and the blind3331 AI consensus agree."""
    expected = {
        # o-/u- shared roots: brať, brániť, brúsiť, trepať, triasť, trieť, prieť,
        # upratať, pražiť, štedriť.
        "obrana": "obra·na",
        "obranca": "obran·ca",
        "obraňovať": "obra·ňo·vať",
        "obráň": "obráň",
        # Operator 2026-10-02: obra·tý; the noun obrat keeps ob·ra·ty.
        "obratý": "obra·tý",
        "obratá": "obra·tá",
        "neobratý": "ne·obra·tý",
        "obraty": "ob·ra·ty",
        "obratom": "ob·ra·tom",
        "obratisko": "ob·ra·tis·ko",
        "obrať": "obrať",
        "obratím": "obra·tím",
        "ubrániť": "ubrá·niť",
        "obrus": "obrus",
        "obrúsok": "obrú·sok",
        "obrusovať": "obru·so·vať",
        "otrepaný": "otre·pa·ný",
        "otriasla": "otrias·la",
        "otrú": "otrú",
        "uprú": "uprú",
        "upratovačka": "upra·to·vač·ka",  # -čka preferred č|k (operator 2026-10-08)
        "upražiť": "upra·žiť",
        "neuštedrili": "ne·ušted·ri·li",
        "úprava": "úpra·va",
        "vycpanej": "vy·cpa·nej",
        "pôstny": "pôst·ny",
        "pôstnymi": "pôst·ny·mi",
        "postenie": "pos·te·nie",
        "poste": "pos·te",
        "neste": "nes·te",
        "brnkať": "brn·kať",
        "brnká": "brn·ká",
        "brnknúť": "brnk·núť",
        # Lookalikes keep their own analysis.
        "obrat": "ob·rat",
        "obratný": "ob·rat·ný",
        "obraz": "ob·raz",
        "obrátiť": "ob·rá·tiť",
        "otrúb": "ot·rúb",
        "obruč": "ob·ruč",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_blind3331_worklist_human_and_ai_agree_against_engine_2026_10_02():
    """Operator 2026-10-02: where Human and the blind3331 AI agree, fix the engine.

    Each fix sits on a stem, prefix or spelling, so the family follows.
    """
    expected = {
        # French eau is one vowel unless a prefix stands before it.
        "Beaulieu": "Beau·lieu",
        "Beauperovi": "Beau·pe·ro·vi",
        "Beaupèra": "Beau·pè·ra",
        "Bureau": "Bu·reau",
        "Chateau": "Cha·teau",
        "Rabateau": "Ra·ba·teau",
        "Neufchâteau": "Neuf·châ·teau",
        "Pipeau": "Pi·peau",
        "Beauce": "Beauce",
        "neautorizované": "ne·au·to·ri·zo·va·né",
        # Foreign spellings for one sound, and their Slovak case forms.
        "boogie": "boo·gie",
        "Boolovi": "Boo·lo·vi",
        "steaku": "stea·ku",
        "steaky": "stea·ky",
        "Rashi": "Ra·shi",
        "Rashiho": "Ra·shi·ho",
        "Bischofových": "Bi·scho·fo·vých",
        "Brighta": "Brigh·ta",
        "Brightovej": "Brigh·to·vej",
        "Jacksona": "Jack·so·na",
        "Jacksonom": "Jack·so·nom",
        "Jacksonovi": "Jack·so·no·vi",
        "Jacka": "Jac·ka",
        "Boyle": "Boyle",
        "Apelles": "Apel·les",
        "consumendi": "con·su·men·di",
        "Contents": "Con·tents",
        "lengua": "len·gua",
        "Maplewood": "Ma·ple·wood",
        "ribeye": "rib·eye",
        # German -er names before a Slovak ending.
        "Böhnera": "Böh·ne·ra",
        "Hüttenbrennera": "Hüt·ten·bren·ne·ra",
        # Slovak readings of loans.
        "facke": "fac·ke",
        "hortenzie": "hor·ten·zie",
        # Stems and prefixes.
        "Antiochia": "An·ti·o·chia",
        "Antiochii": "An·ti·o·chii",
        "bejzbal": "bejz·bal",
        "bejzbalový": "bejz·ba·lo·vý",
        "bejzbalista": "bejz·ba·lis·ta",
        "bezectný": "be·ze·ctný",
        "bezectnosť": "be·ze·ctnosť",
        "bezelstného": "be·ze·lstné·ho",
        "bezelstní": "be·ze·lstní",
        "Bezemek": "Be·ze·mek",
        "Bezemková": "Be·zem·ko·vá",
        "ihneď": "ihneď",
        "oberšpekulant": "ober·špe·ku·lant",
        "oberajú": "obe·ra·jú",
        "Obišovce": "Obi·šov·ce",
        "utratil": "utra·til",
        "neutratil": "ne·utra·til",
        "útrata": "útra·ta",
        "Voznica": "Voz·ni·ca",
        "vozne": "voz·ne",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_blind3000_operator_accepts_ai_consensus_2026_10_02():
    """blind3000 forms where both AI models agreed against the engine and the
    operator accepted the AI division (2026-10-02)."""
    expected = {
        "diagnóza": "di·a·gnó·za",  # di·ag·nó·za until operator 2026-11-29 (-gnóza)
        "epidemiológa": "epi·de·mio·ló·ga",
        "exaudi": "ex·au·di",
        "fotosky": "fo·tos·ky",
        "fyziognomické": "fy·zio·gno·mic·ké",
        "hierarchie": "hi·e·rar·chie",
        "Lerchenfeldčanky": "Ler·chen·feld·čan·ky",
        "miniatúrnymi": "mi·ni·a·túr·ny·mi",
        "Miriam": "Mi·ri·am",
        "nactiutŕhačským": "na·cti·utŕ·hač·ským",
        "najneúprosnejšie": "naj·ne·úpros·nej·šie",
        "najohromnejšiu": "naj·ohrom·nej·šiu",
        "najukrutnejším": "naj·ukrut·nej·ším",
        "naobedovať": "na·obe·do·vať",
        "neohýbal": "ne·ohý·bal",
        "neopantala": "ne·opan·ta·la",
        "nepoúča": "ne·po·úča",
        "neublíž": "ne·ublíž",
        "neuctieval": "ne·uctie·val",
        "neuctievať": "ne·uctie·vať",
        "neurochirurg": "neu·ro·chi·rurg",
        "neuzatvárame": "ne·uza·tvá·ra·me",
        "neviestčia": "ne·viest·čia",
        "nezhynuli": "ne·zhy·nu·li",
        "nezneuctil": "ne·zne·uc·til",
        "neúnosnej": "ne·únos·nej",
        "neúprosnosť": "ne·úpros·nosť",
        "neúrodnejších": "ne·úrod·nej·ších",
        "nákres": "ná·kres",
        "nástrahy": "ná·stra·hy",
        "nástrojov": "ná·stro·jov",
        "oblaženého": "obla·že·né·ho",
        "oblúdia": "oblú·dia",
        "oboznamuje": "obo·zna·mu·je",
        "obula": "obu·la",
        "obšťastňovať": "ob·šťast·ňo·vať",
        "ohlodaná": "ohlo·da·ná",
        "ohlušujúca": "ohlu·šu·jú·ca",
        "ohlúpnutie": "ohlúp·nu·tie",
        "ohrievač": "ohrie·vač",
        "ohromená": "ohro·me·ná",
        "ohromne": "ohrom·ne",
        "ohromujúcej": "ohro·mu·jú·cej",
        "okliešťovanie": "oklieš·ťo·va·nie",
        "omniprezentná": "om·ni·pre·zent·ná",
        "oplývať": "oplý·vať",
        "osamostatnenie": "osa·mo·stat·ne·nie",
        "ospalosti": "ospa·los·ti",
        "ospalý": "ospa·lý",
        "ozdobe": "ozdo·be",
        "ozrejmilo": "ozrej·mi·lo",
        "ošmekli": "ošmek·li",
        "ožratý": "ožra·tý",
        "poctievaš": "po·ctie·vaš",
        "podotknúť": "po·dot·knúť",
        "poúčania": "po·úča·nia",
        "prieskumnou": "prie·skum·nou",
        "priestranstvu": "pries·tran·stvu",  # overturned by blind3000c (2026-10-04)
        "príštipkári": "prí·štip·ká·ri",
        "sankcionuje": "sank·ci·o·nu·je",
        "spoluoživená": "spo·lu·oži·ve·ná",
        "tiarou": "ti·a·rou",
        "ukrižovaním": "ukri·žo·va·ním",
        "ukrutníkom": "ukrut·ní·kom",
        "uskutočni": "usku·toč·ni",
        "uskutoční": "usku·toč·ní",
        "uskutočňovala": "usku·toč·ňo·va·la",
        "uspejem": "uspe·jem",
        "usque": "us·que",
        "ustarostení": "usta·ros·te·ní",
        "ustrašený": "ustra·še·ný",
        "vyjdením": "vyj·de·ním",
        "zadosťučinenia": "za·dosť·uči·ne·nia",
        "zamdleli": "za·mdle·li",
        "zaoberala": "za·obe·ra·la",
        "zohla": "zo·hla",
        "zohľadním": "zo·hľad·ním",
        "záchvevov": "zá·chve·vov",
        "úskočný": "úskoč·ný",
        "ústrojenstve": "ústro·jen·stve",
        "úškľabkom": "úškľab·kom",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_blind3000_operator_overrides_ai_2026_10_02():
    """blind3000 forms where the operator kept or chose a division against the
    AI consensus (2026-10-02); -l- of the past tense split off per our §3.3."""
    expected = {
        "praskla": "prask·la",
        "nesplaskli": "ne·splask·li",
        "vlastnú": "vlast·nú",
        "prázdnych": "prázd·nych",
        "štyridsaťročnou": "šty·rid·sať·roč·nou",
        "úzkostlivo": "úz·kost·li·vo",
        "úzkostlivosť": "úz·kost·li·vosť",
        "pseudozázrakmi": "pseu·do·záz·rak·mi",
        "zázrakotvorná": "záz·ra·ko·tvor·ná",
        "podozrievala": "po·doz·rie·va·la",
    }
    assert {word: hyphenate(word) for word in expected} == expected


@pytest.mark.parametrize("word, expected", [
    ("cédre", "céd·re"),
    ("diakritickou", "di·ak·ri·tic·kou"),
    ("homeopatia", "ho·meo·pa·tia"),
    ("hračky", "hrač·ky"),
    ("kovadliny", "ko·va·dli·ny"),
    ("lesknúcich", "lesk·nú·cich"),
    ("monoklov", "mo·nok·lov"),
    ("nadvihovať", "na·dvi·ho·vať"),
    ("najúspornejšie", "naj·úspor·nej·šie"),
    ("napredovali", "na·pre·do·va·li"),
    ("napájadlách", "na·pá·ja·dlách"),
    ("neopúšťajte", "ne·opúš·ťaj·te"),
    ("nespoznajú", "ne·spo·zna·jú"),
    ("nezaoberajte", "ne·za·obe·raj·te"),
    ("náprotiv", "ná·pro·tiv"),
    ("oberlerchenfeldčiny", "ober·ler·chen·feld·či·ny"),
    ("okliesnených", "oklies·ne·ných"),
    ("oplácaš", "oplá·caš"),
    ("patriarchov", "pat·ri·ar·chov"),
    ("patriarchátu", "pat·ri·ar·chá·tu"),
    ("podlžnosti", "po·dlž·nos·ti"),
    ("pomstí", "po·mstí"),
    ("praskutočnosť", "pra·sku·toč·nosť"),
    ("prilne", "pri·lne"),
    ("prízračné", "prí·zrač·né"),
    ("speleológoch", "spe·leo·ló·goch"),
    ("stereotypnej", "ste·reo·typ·nej"),
    ("teoretickou", "te·o·re·tic·kou"),
    ("teoretický", "te·o·re·tic·ký"),
    ("transcendentálno", "tran·scen·den·tál·no"),
    ("transcendentálnom", "tran·scen·den·tál·nom"),
    ("uvrešťanou", "uvreš·ťa·nou"),
    ("viaduktu", "vi·a·duk·tu"),
    ("vodidlami", "vo·di·dla·mi"),
    ("vonkajškom", "von·kajš·kom"),
    ("Weldová", "Wel·do·vá"),
    ("zavdalo", "zav·da·lo"),
    ("zaúčinkovala", "za·účin·ko·va·la"),
    ("zneutralizovať", "zneut·ra·li·zo·vať"),
    ("úcty", "úcty"),
    ("úslužne", "úsluž·ne"),
    ("útvarov", "útva·rov"),
])
def test_blind2000_operator_accepts_ai_2026_10_03(word, expected):
    assert hyphenate(word) == expected
    assert hyphenate(word.upper()) == expected.upper()


@pytest.mark.parametrize("word, expected", [
    ("cédrov", "céd·rov"),
    ("diakritika", "di·ak·ri·ti·ka"),
    ("homeopatický", "ho·meo·pa·tic·ký"),
    ("hračkami", "hrač·ka·mi"),
    ("kovadlín", "ko·va·dlín"),
    ("vodidlom", "vo·di·dlom"),
    ("leskneme", "lesk·ne·me"),
    ("monokle", "mo·nok·le"),
    ("nadvihnúť", "na·dvih·núť"),
    ("úsporná", "úspor·ná"),
    ("napredovanie", "na·pre·do·va·nie"),
    ("napájadlo", "na·pá·ja·dlo"),
    ("neopúšťať", "ne·opúš·ťať"),
    ("spoznali", "spo·zna·li"),
    ("nezaoberaj", "ne·za·obe·raj"),
    ("oberlerchenfeldčinou", "ober·ler·chen·feld·či·nou"),
    ("okliesniť", "oklies·niť"),
    ("oplácať", "oplá·cať"),
    ("veľkopatriarcha", "veľ·ko·pat·ri·ar·cha"),
    ("podlžnosť", "po·dlž·nosť"),
    ("pomstiť", "po·mstiť"),
    ("praskutočnosti", "pra·sku·toč·nos·ti"),
    ("prilnúť", "pri·lnúť"),
    ("prízračný", "prí·zrač·ný"),
    ("speleológia", "spe·leo·ló·gia"),
    ("stereotypný", "ste·reo·typ·ný"),
    ("teoretika", "te·o·re·ti·ka"),
    ("transcendentný", "tran·scen·dent·ný"),
    ("uvrešťať", "uvreš·ťať"),
    ("viadukt", "vi·a·dukt"),
    ("vonkajškovo", "von·kajš·ko·vo"),
    ("Weldovej", "Wel·do·vej"),
    ("Weldovú", "Wel·do·vú"),
    ("Weldovho", "Wel·dov·ho"),
    ("zavdávajú", "zav·dá·va·jú"),
    ("zaúčinkuje", "za·účin·ku·je"),
    ("zneutralizoval", "zneut·ra·li·zo·val"),
    ("úslužný", "úsluž·ný"),
    ("útvar", "útvar"),
    # Different roots and previously rejected AI proposals stay unchanged.
    ("pomsta", "po·msta"),
    ("pomstychtivý", "po·msty·chti·vý"),
    ("prasknúť", "prask·núť"),
    ("praskla", "prask·la"),
    ("špecializovali", "špe·cia·li·zo·va·li"),
    ("Danielova", "Da·nie·lo·va"),
    ("teológia", "teo·ló·gia"),
    ("monografia", "mo·no·gra·fia"),
    ("monoklonálny", "mo·no·klo·nál·ny"),
    ("diaľnica", "diaľ·ni·ca"),
    ("predovšetkým", "pre·do·všet·kým"),
    ("predovšet", "pre·do·všet"),
])
def test_blind2000_families_and_neighboring_roots_2026_10_03(word, expected):
    assert hyphenate(word) == expected


@pytest.mark.parametrize("word, expected", [
    ("armagnac", "ar·ma·gnac"),
    ("búriace", "bú·ria·ce"),
    ("diametrálnom", "di·a·met·rál·nom"),
    ("embryológ", "em·bryo·lóg"),
    ("genealógov", "ge·nea·ló·gov"),
    ("Haeretice", "Hae·re·ti·ce"),
    ("jednotlivec", "jed·not·li·vec"),
    ("jednotlivej", "jed·not·li·vej"),
    ("kardiológovia", "kar·dio·ló·go·via"),
    ("litografmi", "li·to·graf·mi"),
    ("materializmu", "ma·te·ri·a·liz·mu"),
    ("mieriac", "mie·riac"),
    ("Mitchellovom", "Mi·tchel·lo·vom"),
    ("najzatrpknutejších", "naj·za·trpk·nu·tej·ších"),
    ("neidentifikovateľnou", "ne·iden·ti·fi·ko·va·teľ·nou"),
    ("neohne", "ne·ohne"),
    ("neoháňajú", "ne·ohá·ňa·jú"),
    ("neopieraj", "ne·opie·raj"),
    ("neopýtam", "ne·opý·tam"),
    ("neurokybernetická", "neu·ro·ky·ber·ne·tic·ká"),
    ("následkom", "ná·sled·kom"),
    ("následkov", "ná·sled·kov"),
    ("následnými", "ná·sled·ný·mi"),
    ("obujú", "obu·jú"),
    ("ohlupovali", "ohlu·po·va·li"),
    ("okružných", "okruž·ných"),
    ("okrúhlica", "okrúh·li·ca"),
    ("omladzujúcim", "omla·dzu·jú·cim"),
    ("osmeľujem", "osme·ľu·jem"),
    ("podoprú", "po·do·prú"),
    ("poplach", "po·plach"),
    ("predošlého", "pre·do·šlé·ho"),
    ("priľnuli", "pri·ľnu·li"),
    ("protiargumenty", "pro·ti·ar·gu·men·ty"),
    ("reumatickej", "reu·ma·tic·kej"),
    ("Sebastiána", "Se·bas·ti·á·na"),
    ("seizmická", "seiz·mic·ká"),
    ("siamský", "si·am·ský"),
    ("skostnatenej", "skost·na·te·nej"),
    ("sociológa", "so·cio·ló·ga"),
    ("Straußa", "Strau·ßa"),
    ("stúpadla", "stú·pa·dla"),
    ("upchatá", "upcha·tá"),
    ("uschopňovaní", "uschop·ňo·va·ní"),
    ("uspí", "uspí"),
    ("uzavretá", "uza·vre·tá"),
    ("uštipačné", "ušti·pač·né"),
    ("viacero", "via·ce·ro"),
    ("víriace", "ví·ria·ce"),
    ("Wilsonovi", "Wil·so·no·vi"),
    ("zaodelo", "za·ode·lo"),
    ("zelektrizovaných", "zelek·tri·zo·va·ných"),
    ("zostrení", "zos·tre·ní"),
    ("zákruta", "zá·kru·ta"),
    ("úskokoch", "úsko·koch"),
    ("ústave", "ústa·ve"),
    ("ústraní", "ústra·ní"),
])
def test_blind3000b_operator_accepts_ai_2026_10_03(word, expected):
    assert hyphenate(word) == expected
    if "ß" not in word:
        assert hyphenate(word.upper()) == expected.upper()


@pytest.mark.parametrize("word, expected", [
    ("jednotlivý", "jed·not·li·vý"),
    ("reumatizmus", "reu·ma·tiz·mus"),
    ("kardiovaskulárny", "kar·dio·vas·ku·lár·ny"),
    ("embryonálny", "em·bry·o·nál·ny"),
    ("zúriaci", "zú·ria·ci"),
    ("tváriac", "tvá·riac"),
    ("uzavrieť", "uza·vrieť"),
    ("podopierať", "po·do·pie·rať"),
    ("zostriť", "zos·triť"),
    ("zostrihaným", "zo·stri·ha·ným"),
    ("zostrelil", "zo·stre·lil"),
    ("zatrpknutosťou", "za·trpk·nu·tos·ťou"),
    ("ústav", "ústav"),
    ("ústami", "ús·ta·mi"),
    ("okruhy", "okru·hy"),
    ("uspávanka", "uspá·van·ka"),
    ("neohnivý", "ne·oh·ni·vý"),
    ("rozohnený", "roz·oh·ne·ný"),
    ("predošleme", "pre·do·šle·me"),
    ("viacerí", "via·ce·rí"),
    ("neurobil", "ne·uro·bil"),
    ("diskusiami", "dis·ku·si·a·mi"),
    ("počasiam", "po·ča·siam"),
    ("Sebastiánom", "Se·bas·ti·á·nom"),
    ("Wilsonovej", "Wil·so·no·vej"),
    ("Armagnacu", "Ar·ma·gna·cu"),
    # Operator kept these against the blind3000b AI consensus, except the
    # vonkajškov- and úctyhodn- families switched to the AI division.
    ("špecialistami", "špe·ci·a·lis·ta·mi"),
    ("prázdnejších", "prázd·nej·ších"),
    ("vonkajškovo", "von·kajš·ko·vo"),
    ("vonkajškový", "von·kajš·ko·vý"),
    ("vonkajškom", "von·kajš·kom"),
    ("úctyhodnejšími", "úcty·hod·nej·ší·mi"),
    ("úctyhodný", "úcty·hod·ný"),
    ("úctivý", "úcti·vý"),
    ("stotridsaťštyri", "sto·trid·sať·šty·ri"),
    ("štyridsiatideviati", "šty·rid·sia·ti·de·via·ti"),
])
def test_blind3000b_families_and_kept_operator_divisions_2026_10_03(word, expected):
    assert hyphenate(word) == expected

@pytest.mark.parametrize("word, expected", [
    ("diapozitívy", "di·a·po·zi·tí·vy"),
    ("divadlami", "di·va·dla·mi"),
    ("grapefruite", "grape·frui·te"),
    ("hackovania", "ha·cko·va·nia"),
    ("ideológiou", "ideo·ló·gi·ou"),
    ("Indiami", "In·di·a·mi"),
    ("jemnosti", "jem·nos·ti"),
    ("kadidlu", "ka·di·dlu"),
    ("kozmonauta", "koz·mo·nau·ta"),
    ("leydenská", "ley·den·ská"),
    ("miniaturista", "mi·ni·a·tu·ris·ta"),
    ("muzeológ", "mu·zeo·lóg"),
    ("neobetovali", "ne·obe·to·va·li"),
    ("neovoniavate", "ne·ovo·nia·va·te"),
    ("neozýva", "ne·ozý·va"),
    ("neudrú", "ne·udrú"),
    ("neuhla", "ne·uhla"),
    ("neurobiológ", "neu·ro·bi·o·lóg"),
    ("obalili", "oba·li·li"),
    ("odíď", "od·íď"),
    ("ohľade", "ohľa·de"),
    ("ozveš", "ozveš"),
    ("poobedoval", "po·obe·do·val"),
    ("poobedovať", "po·obe·do·vať"),
    ("pozdĺžne", "poz·dĺž·ne"),
    ("predsavzatiach", "pred·sa·vza·tiach"),
    ("preosievať", "pre·osie·vať"),
    ("prádlu", "prá·dlu"),
    ("quilibet", "qui·li·bet"),
    ("requiescamus", "re·qui·es·ca·mus"),
    ("srdcervúcich", "srd·ce·rvú·cich"),
    ("ustavičný", "usta·vič·ný"),
    ("ustráchaná", "ustrá·cha·ná"),
    ("uzmierili", "uzmie·ri·li"),
    ("uzretého", "uzre·té·ho"),
    ("Varleym", "Var·leym"),
    ("veľkostatkami", "veľ·ko·stat·ka·mi"),
    ("viceprezidentom", "vi·ce·pre·zi·den·tom"),
    ("zaodiať", "za·odiať"),
    ("zaopatruje", "za·opat·ru·je"),
    ("záclonky", "zá·clon·ky"),
    ("zášklbov", "zá·škl·bov"),
    ("ústretovosti", "ústre·to·vos·ti"),
    ("úškrnom", "úškr·nom"),
])
def test_blind3000c_operator_accepts_ai_2026_10_04(word, expected):
    assert hyphenate(word) == expected
    assert hyphenate(word.upper()) == expected.upper()


@pytest.mark.parametrize("word, expected", [
    ("ozvena", "ozve·na"),
    ("udialo", "udia·lo"),
    ("bezohľadný", "bez·ohľad·ný"),
    ("uhol", "uhol"),
    ("obal", "obal"),
    ("astronauta", "as·tro·nau·ta"),
    ("Indiou", "In·di·ou"),
    ("záclona", "zá·clo·na"),
    ("veľkostatok", "veľ·ko·sta·tok"),
    ("srdcervúci", "srd·ce·rvú·ci"),
    ("predsavzatie", "pred·sa·vza·tie"),
    ("lietadlami", "lie·tad·la·mi"),
    ("opatrný", "opa·tr·ný"),
    ("jemnosť", "jem·nosť"),
    ("nautešovať", "na·ute·šo·vať"),
    ("ústretový", "ústre·to·vý"),
    ("obetovať", "obe·to·vať"),
    ("odísť", "od·ísť"),
])
def test_blind3000c_families_and_neighboring_roots_2026_10_04(word, expected):
    assert hyphenate(word) == expected


# The operator accepted these blind3000c AI divisions over earlier pins and
# Human confirmations of the same families (2026-10-04).
@pytest.mark.parametrize("word, expected", [
    ("otvorí", "ot·vo·rí"),
    ("najotvorenejším", "naj·ot·vo·re·nej·ším"),
    ("otvárajúca", "ot·vá·ra·jú·ca"),
    ("utvoriť", "utvo·riť"),
    ("utvára", "utvá·ra"),
    ("pomstychtivej", "po·msty·chti·vej"),
    ("pomstou", "po·mstou"),
    ("odopierajú", "odo·pie·ra·jú"),
    ("podopierať", "po·do·pie·rať"),
    ("opierať", "opie·rať"),
    ("tancovačky", "tan·co·vač·ky"),
    ("tancovať", "tan·co·vať"),
    ("zasadačke", "za·sa·dač·ke"),
    ("upratovačky", "upra·to·vač·ky"),
    ("upratoval", "upra·to·val"),
    ("očistca", "očist·ca"),
    ("očistec", "očis·tec"),
    ("zamestnanci", "za·mest·nan·ci"),
    ("nezamestnaný", "ne·za·mest·na·ný"),
    ("zázrakoch", "záz·ra·koch"),
    ("zázrakotvorná", "záz·ra·ko·tvor·ná"),
    ("prízrak", "prí·zrak"),
    ("priezračný", "prie·zrač·ný"),
    ("vynašla", "vy·naš·la"),
    ("našli", "naš·li"),
    ("našliapnuť", "na·šliap·nuť"),
    ("prišla", "pri·šla"),
    ("divadlách", "di·va·dlách"),
])
def test_blind3000c_overrides_of_earlier_pins_2026_10_04(word, expected):
    assert hyphenate(word) == expected


@pytest.mark.parametrize("word, expected", [
    # blind3000c retry batches, operator accepted the AI division (2026-10-04).
    ("nejdete", "nej·de·te"),
    ("nejdú", "nej·dú"),
    ("vojdete", "voj·de·te"),
    ("nájdete", "náj·de·te"),
    ("šnurovačky", "šnu·ro·vač·ky"),
    ("vyšnurovali", "vy·šnu·ro·va·li"),
    ("priestranným", "pries·tran·ným"),
    ("priestranstvo", "pries·tran·stvo"),
    ("najpriestrannejšie", "naj·pries·tran·nej·šie"),
    ("priestor", "pries·tor"),
    ("zúčastňovali", "zú·čast·ňo·va·li"),
    ("zúčastním", "zú·čast·ním"),
    ("nezúčastňuje", "ne·zú·čast·ňu·je"),
    ("zúčastniť", "zú·čast·niť"),
    # Not accepted: the engine division stays.
    ("potkýnajú", "pot·ký·na·jú"),
    ("navrstvené", "na·vrst·ve·né"),
])
def test_blind3000c_retry_batch_decisions_2026_10_04(word, expected):
    assert hyphenate(word) == expected


# blind3000d chat review (2026-10-04/05): the operator accepted the AI
# division in groups 1-4 except where noted, and unified whole families
# (nej·de, vyj·de, zač·ne, pred·chnúť, kost·na·tý, ost·na·tý, úcty·hod·ný).
def test_blind3000d_operator_decisions_2026_10_05():
    expected = {
        "kostnici": "kost·ni·ci",
        "fialkám": "fi·al·kám",
        "predošlé": "pre·do·šlé",
        "predošlí": "pre·do·šlí",
        "vonkajška": "von·kajš·ka",
        "vonkajšky": "von·kajš·ky",
        "diskusiami": "dis·ku·si·a·mi",
        "nadchlo": "nad·chlo",
        "navnivoč": "na·vni·voč",
        "neoblbuj": "ne·obl·buj",
        "neúctyhodné": "ne·úcty·hod·né",
        "ostňami": "ost·ňa·mi",
        "ozvenami": "ozve·na·mi",
        "úctivá": "úcti·vá",
        "úctou": "úctou",
        "neprízvučných": "ne·prí·zvuč·ných",
        "niekoľkoposchodovom": "nie·koľ·ko·po·scho·do·vom",
        "náprahu": "ná·pra·hu",
        "nástojila": "ná·sto·ji·la",
        "nášľapnú": "ná·šľap·nú",
        "podujala": "po·du·ja·la",
        "podvojnej": "po·dvoj·nej",
        "poklopy": "po·klo·py",
        "poslucháčka": "po·slu·cháč·ka",
        "pospolitostí": "po·spo·li·tos·tí",
        "prísvit": "prí·svit",
        "prítmie": "prí·tmie",
        "spolunásledok": "spo·lu·ná·sle·dok",
        "zohnem": "zo·hnem",
        "zovšadiaľ": "zo·vša·diaľ",
        "zákroky": "zá·kro·ky",
        "zápcha": "zá·pcha",
        "záplavami": "zá·pla·va·mi",
        "zásluhe": "zá·slu·he",
        "zástrčiek": "zá·str·čiek",
        "závrati": "zá·vra·ti",
        "záznamu": "zá·zna·mu",
        "Douro": "Dou·ro",
        "Nellie": "Nel·lie",
        "Vyškovce": "Vyš·kov·ce",
        "dohňupená": "do·hňu·pe·ná",
        "dookola": "do·oko·la",
        "nadešiel": "na·de·šiel",
        "nadizajnovať": "na·di·zaj·no·vať",
        "naokolo": "na·oko·lo",
        "naolejoval": "na·ole·jo·val",
        "neanalyzoval": "ne·ana·ly·zo·val",
        "nechtíkoch": "nech·tí·koch",
        "nectností": "ne·ctnos·tí",
        "neetické": "ne·etic·ké",
        "neeximuješ": "ne·exi·mu·ješ",
        "nenapla": "ne·na·pla",
        "neoceňujú": "ne·oce·ňu·jú",
        "neodetý": "ne·ode·tý",
        "neohovárali": "ne·oho·vá·ra·li",
        "neokúpal": "ne·okú·pal",
        "neolit": "neo·lit",
        "neonacistickou": "neo·na·cis·tic·kou",
        "neopijem": "ne·opi·jem",
        "neorie": "ne·orie",
        "neoseje": "ne·ose·je",
        "neotehotneli": "ne·ote·hot·ne·li",
        "neovinuli": "ne·ovi·nu·li",
        "neošívajte": "ne·oší·vaj·te",
        "neoťažie": "ne·oťa·žie",
        "neožení": "ne·ože·ní",
        "nesprostredkuje": "ne·spro·stred·ku·je",
        "neuroendokrinnou": "neu·ro·en·do·krin·nou",
        "neuschli": "ne·uschli",
        "nevciťoval": "ne·vci·ťo·val",
        "nevdeli": "ne·vde·li",
        "nevmestil": "ne·vmes·til",
        "nevypne": "ne·vy·pne",
        "nezačnú": "ne·zač·nú",
        "nezhadzujú": "ne·zha·dzu·jú",
        "neúderom": "ne·úde·rom",
        "neútulne": "ne·útul·ne",
        "predchnutného": "pred·chnut·né·ho",
        "preosiali": "pre·osia·li",
        "presní": "pres·ní",
        "reprezentačnou": "re·pre·zen·tač·nou",
        "reverend": "re·ve·rend",
        "reštartuj": "re·štar·tuj",
        "vyjdúc": "vyj·dúc",
        "zaiskrí": "za·is·krí",
        "zaobaľte": "za·obaľ·te",
        "zaoceánske": "za·oce·án·ske",
        "zaodeté": "za·ode·té",
        "zaolejovanou": "za·ole·jo·va·nou",
        "zaorie": "za·orie",
        "Umneymu": "Um·ney·mu",
        "neofrankovaný": "ne·ofran·ko·va·ný",
        "neomdlel": "ne·omdlel",
        "obarených": "oba·re·ných",
        "obutý": "obu·tý",
        "obuvníckeho": "obuv·níc·ke·ho",
        "ochlasta": "ochlas·ta",
        "ochválený": "ochvá·le·ný",
        "ohliadať": "ohlia·dať",
        "okoloidúcemu": "oko·lo·idú·ce·mu",
        "okvetí": "okve·tí",
        "okľuke": "okľu·ke",
        "omdletím": "omdle·tím",
        "oprská": "oprs·ká",
        "oschol": "oschol",
        "osprostejú": "ospros·te·jú",
        "osteológ": "os·teo·lóg",
        "osvalení": "osva·le·ní",
        "osťažená": "osťa·že·ná",
        "ovládacia": "ovlá·da·cia",
        "ovracal": "ovra·cal",
        "ovzdušie": "ovzdu·šie",
        "ozdôb": "ozdôb",
        "oškreli": "oškre·li",
        "ošľahovaný": "ošľa·ho·va·ný",
        "pookriali": "po·okria·li",
        "uchlácholiť": "uchlá·cho·liť",
        "uhlami": "uh·la·mi",
        "uhnať": "uhnať",
        "uhnietenej": "uhnie·te·nej",
        "uklebetený": "ukle·be·te·ný",
        "ukrivdili": "ukriv·di·li",
        "ukrojený": "ukro·je·ný",
        "umdlení": "umdle·ní",
        "upgrade": "up·grade",
        "upneš": "upneš",
        "upnúť": "upnúť",
        "upresnenie": "upres·ne·nie",
        "uschni": "uschni",
        "uskladnila": "usklad·ni·la",
        "uskočí": "usko·čí",
        "uskromňujú": "uskrom·ňu·jú",
        "uslintaného": "uslin·ta·né·ho",
        "usnuli": "usnu·li",
        "uspatom": "uspa·tom",
        "ustarane": "usta·ra·ne",
        "utkvelá": "utkve·lá",
        "uzavretejší": "uza·vre·tej·ší",
        "uškrtím": "uškr·tím",
        "ušpinilo": "ušpi·ni·lo",
        "úchvatné": "úchvat·né",
        "úklade": "úkla·de",
        "úschovy": "úscho·vy",
        "úskalia": "úska·lia",
        "úsloví": "úslo·ví",
        "úsluhu": "úslu·hu",
        "ústnu": "úst·nu",
        "úsvitom": "úsvi·tom",
        "širokouhlý": "ši·ro·ko·uh·lý",
        "Auxerre": "Au·xerre",
        "Barmčania": "Barm·ča·nia",
        "Bloodgoodovou": "Blood·goo·do·vou",
        "Buckminster": "Buck·min·ster",
        "Coolidgeovho": "Coo·li·dgeov·ho",
        "Crestline": "Crest·line",
        "Efrem": "Ef·rem",
        "Ennsu": "Enn·su",
        "Fifty": "Fif·ty",
        "Fillmore": "Fill·more",
        "Floydom": "Floy·dom",
        "Galbraithom": "Gal·brai·thom",
        "Geigerovho": "Gei·ge·rov·ho",
        "Goldeck": "Gol·deck",
        "Hicksa": "Hick·sa",
        "Hooverovom": "Hoo·ve·ro·vom",
        "Hvozdnica": "Hvozd·ni·ca",
        "Kamptal": "Kamp·tal",
        "Lairda": "Lair·da",
        "Leicou": "Lei·cou",
        "Leitnera": "Leit·ne·ra",
        "Lerchenfelderke": "Ler·chen·fel·der·ke",
        "Lisztovej": "Lisz·to·vej",
        "Morningstarovi": "Mor·ning·sta·ro·vi",
        "Morrison": "Mor·ri·son",
        "Peacocku": "Pea·co·cku",
        "Petersburgu": "Pe·ters·bur·gu",
        "Pischelsdorfu": "Pi·schels·dor·fu",
        "Pittsburghu": "Pitts·bur·ghu",
        "Podolie": "Po·do·lie",
        "Pozdišovce": "Poz·di·šov·ce",
        "Rastislavice": "Ras·ti·sla·vi·ce",
        "Rhadamanthys": "Rha·da·man·thys",
        "Rothschilda": "Roth·schil·da",
        "Salzburska": "Salz·bur·ska",
        "Saturnčania": "Sa·turn·ča·nia",
        "Schöckli": "Schöck·li",
        "Shakespearov": "Shake·spea·rov",
        "Stickney": "Stick·ney",
        "Suramericano": "Sur·ame·ri·ca·no",
        "Thorndyke": "Thorn·dyke",
        "Záriečie": "Zá·rie·čie",
        "bezoár": "be·zo·ár",
        "bledlo": "bled·lo",
        "cinklo": "cink·lo",
        "concernit": "con·cer·nit",
        "deviate": "de·via·te",
        "dezinfekciou": "dez·in·fek·ci·ou",
        "dirigent": "di·ri·gent",
        "drozdca": "drozd·ca",
        "ektoplazma": "ek·to·plaz·ma",
        "entièrement": "en·tière·ment",
        "exstinguitur": "ex·stin·gui·tur",
        "extraktov": "ex·trak·tov",
        "fleret": "fle·ret",
        "guineí": "gui·neí",
        "hardtop": "hard·top",
        "hrubostí": "hru·bos·tí",
        "hustnúcom": "hust·nú·com",
        "identity": "iden·ti·ty",
        "influencer": "in·flu·en·cer",
        "inorodosti": "ino·ro·dos·ti",
        "jasnosti": "jas·nos·ti",
        "jemností": "jem·nos·tí",
        "kokteilových": "kok·tei·lo·vých",
        "kontraproduktívne": "kon·tra·pro·duk·tív·ne",
        "krutostí": "kru·tos·tí",
        "legiend": "le·giend",
        "lístkového": "líst·ko·vé·ho",
        "milostpán": "mi·lost·pán",
        "mueve": "mue·ve",
        "nebonzni": "ne·bonz·ni",
        "nejasnosti": "ne·jas·nos·ti",
        "nepočnem": "ne·poč·nem",
        "nervydrásajúceho": "ner·vy·drá·sa·jú·ce·ho",
        "nešťastnice": "ne·šťast·ni·ce",
        "nordhausenská": "nord·hau·sen·ská",
        "pazvuky": "pa·zvu·ky",
        "piskľavo": "pisk·ľa·vo",
        "poloprázdny": "po·lo·prázd·ny",
        "ponadňo": "po·nad·ňo",
        "porkpie": "pork·pie",
        "possidentes": "pos·si·den·tes",
        "pozaunami": "po·zau·na·mi",
        "praarcizlých": "pra·ar·ci·zlých",
        "pracne": "prac·ne",
        "praiskry": "pra·is·kry",
        "praoporný": "pra·opor·ný",
        "prasličkou": "pras·lič·kou",
        "prievlaku": "prie·vla·ku",
        "pripozdilo": "pri·poz·di·lo",
        "prischlo": "pri·schlo",
        "protioheň": "pro·ti·oheň",
        "päťnásťsekundovým": "päť·násť·se·kun·do·vým",
        "rozrdvil": "roz·rd·vil",
        "sebestačný": "se·be·stač·ný",
        "sedadlom": "se·da·dlom",
        "senzáciachtivosti": "sen·zá·ci·a·chti·vos·ti",
        "sieťotlačiar": "sie·ťo·tla·čiar",
        "situáciach": "si·tu·á·ci·ach",
        "srdciami": "srd·cia·mi",
        "stereoskopická": "ste·reo·sko·pic·ká",
        "tacuisses": "ta·cu·is·ses",
        "taxislužbu": "ta·xi·služ·bu",
        "teaku": "tea·ku",
        "telegram": "te·le·gram",
        "temperament": "tem·pe·ra·ment",
        "teskno": "tesk·no",
        "teurgiu": "te·ur·giu",
        "tmavookého": "tma·vo·oké·ho",
        "transcendencií": "tran·scen·den·cií",
        "trojjedinosti": "troj·je·di·nos·ti",
        "vetchšími": "vetch·ší·mi",
        "veštbami": "vešt·ba·mi",
        "vidlochvost": "vid·lo·chvost",
        "všehovšudy": "vše·ho·všu·dy",
        "všestravujúcom": "vše·stra·vu·jú·com",
        "zanevreli": "za·nev·re·li",
        "zdegradovať": "zde·gra·do·vať",
        "zetlieť": "ze·tlieť",
        "zhodlo": "zhod·lo",
        "zhorkla": "zhork·la",
        "zjednotvárnením": "zjed·no·tvár·ne·ním",
        "zneste": "znes·te",
        "znovunastolenie": "zno·vu·na·sto·le·nie",
        "zosterami": "zos·te·ra·mi",
        "Írskom": "Ír·skom",
        "Übelbachu": "Übel·ba·chu",
        "Šikmooký": "Šik·mo·oký",
        "šesťdesiatštyrizastávkový": "šesť·de·siat·šty·ri·za·stáv·ko·vý",
        "Židogréci": "Ži·do·gré·ci",
        # Families unified with the decided words.
        "nejde": "nej·de",
        "nejdem": "nej·dem",
        "nejdeme": "nej·de·me",
        "nejdete": "nej·de·te",
        "nejdi": "nej·di",
        "nejdite": "nej·di·te",
        "nejdú": "nej·dú",
        "vyjde": "vyj·de",
        "vyjdem": "vyj·dem",
        "vyjdi": "vyj·di",
        "nevyjde": "ne·vyj·de",
        "vyjdúc": "vyj·dúc",
        "začne": "zač·ne",
        "začnem": "zač·nem",
        "začni": "zač·ni",
        "nezačne": "ne·zač·ne",
        "nezačnú": "ne·zač·nú",
        "predchnúť": "pred·chnúť",
        "predchnutý": "pred·chnu·tý",
        "kostnatý": "kost·na·tý",
        "kostnica": "kost·ni·ca",
        "ostnatý": "ost·na·tý",
        "ostňom": "ost·ňom",
        "ostňov": "ost·ňov",
        "ostňu": "ost·ňu",
        "úctyhodný": "úcty·hod·ný",
        "najúctyhodnejší": "naj·úcty·hod·nej·ší",
        "úcta": "úcta",
        "úctivý": "úcti·vý",
        "nadchnúť": "nad·chnúť",
        "ovláda": "ovlá·da",
        "zovšeobecní": "zo·vše·obec·ní",
        "bezodný": "be·zo·dný",
        "bezodnejšie": "be·zo·dnej·šie",
        "nevraživý": "ne·vra·ži·vý",
        "zanevrieť": "za·nev·rieť",
        "poklop": "po·klop",
        "zákrok": "zá·krok",
        "nepotkne": "ne·pot·kne",
        "potkla": "pot·kla",
    }
    assert {word: hyphenate(word) for word in expected} == expected


# blind3000e chat review (2026-10-06): the operator accepted the proposal for
# groups A-D, B3 by AI, and in D3 ne·dôs·toj·nom, al·geb·ra, met·re, rif·le,
# zne·uc·ti·lo by AI but an·gi·o·lóg, anes·te·zi·o·lóg, upo·doz·rie·vať by the
# engine; mi·si·a·mi and di·men·zi·a·mi follow dis·ku·si·a·mi.
def test_blind3000e_operator_accepts_ai_2026_10_06():
    expected = {
        "algebra": "al·geb·ra",
        "Ambroise": "Amb·roise",
        "Ampoule": "Am·poule",
        "autre": "autre",
        "Barmčanom": "Barm·ča·nom",
        "cavalièrement": "ca·va·lière·ment",
        "Cochrane": "Coch·rane",
        "Cookoch": "Coo·koch",
        "Cooneyho": "Coo·ney·ho",
        "daktyloskopie": "dak·ty·lo·sko·pie",
        "dezorganizuje": "dez·or·ga·ni·zu·je",
        "dezorganizácia": "dez·or·ga·ni·zá·cia",
        "dezorientácia": "dez·ori·en·tá·cia",
        "dimenziami": "di·men·zi·a·mi",
        "Edrei": "Ed·rei",
        "energie": "ener·gie",
        "Fitzgeralda": "Fitz·ge·ral·da",
        "Frankfurtu": "Frank·fur·tu",
        "Galbraitha": "Gal·brai·tha",
        "Galbraithovi": "Gal·brai·tho·vi",
        "Glocknera": "Glock·ne·ra",
        "Hastingsovú": "Has·ting·so·vú",
        "Highland": "High·land",
        "Hoovera": "Hoo·ve·ra",
        "Hviezdoslavov": "Hviez·do·sla·vov",
        "infraštruktúru": "in·fra·štruk·tú·ru",
        "Innsbrucku": "Inns·bru·cku",
        "inteligentno": "in·te·li·gent·no",
        "jüngste": "jüng·ste",
        "Kingsleyho": "King·sley·ho",
        "krasojazdcami": "kra·so·jazd·ca·mi",
        "krasojazdcov": "kra·so·jazd·cov",
        "Lexingtonom": "Le·xing·to·nom",
        "listnatých": "list·na·tých",
        "Liszta": "Lisz·ta",
        "Livingstone": "Li·ving·stone",
        "lusknúc": "lusk·núc",
        "Lymingtonovej": "Ly·ming·to·no·vej",
        "metre": "met·re",
        "Miloslavov": "Mi·lo·sla·vov",
        "misiami": "mi·si·a·mi",
        "Morningstarom": "Mor·ning·sta·rom",
        "naaranžovala": "na·aran·žo·va·la",
        "naaranžované": "na·aran·žo·va·né",
        "nadžezovaní": "na·dže·zo·va·ní",
        "najpodozrivejším": "naj·po·doz·ri·vej·ším",
        "nanoskladača": "na·no·skla·da·ča",
        "nasladlo": "na·slad·lo",
        "Nathalie": "Na·tha·lie",
        "nedôstojnom": "ne·dôs·toj·nom",
        "nedôstojných": "ne·dôs·toj·ných",
        "nenavrstvilo": "ne·na·vrst·vi·lo",
        "neobehla": "ne·obeh·la",
        "neobesia": "ne·obe·sia",
        "neobomkne": "ne·obo·mkne",
        "neobávajme": "ne·obá·vaj·me",
        "neokatolík": "neo·ka·to·lík",
        "neokorenili": "ne·oko·re·ni·li",
        "neokúňala": "ne·okú·ňa·la",
        "neolúpil": "ne·olú·pil",
        "neolúpili": "ne·olú·pi·li",
        "neomámil": "ne·omá·mil",
        "neonemelo": "ne·one·me·lo",
        "neopomeň": "ne·opo·meň",
        "neopomína": "ne·opo·mí·na",
        "neorezanými": "ne·ore·za·ný·mi",
        "neosožia": "ne·oso·žia",
        "neosožil": "ne·oso·žil",
        "neosožila": "ne·oso·ži·la",
        "neosožili": "ne·oso·ži·li",
        "neosožilo": "ne·oso·ži·lo",
        "neosoží": "ne·oso·ží",
        "neotáľajme": "ne·otá·ľaj·me",
        "neotáľajte": "ne·otá·ľaj·te",
        "neoverených": "ne·ove·re·ných",
        "neočisťuje": "ne·očis·ťu·je",
        "neoľutovali": "ne·oľu·to·va·li",
        "neošidili": "ne·oši·di·li",
        "neožarovali": "ne·oža·ro·va·li",
        "nezmúdrieme": "ne·zmúd·rie·me",
        "neúrekom": "ne·úre·kom",
        "neúčinkuje": "ne·účin·ku·je",
        "neúčinná": "ne·účin·ná",
        "neúžerníčil": "ne·úžer·ní·čil",
        "nástrčný": "ná·strč·ný",
        "násťročného": "násť·roč·né·ho",
        "obelstiť": "obe·lstiť",
        "obidva": "obi·dva",
        "obidve": "obi·dve",
        "obidvoch": "obi·dvoch",
        "obohraných": "obo·hra·ných",
        "obohratá": "obo·hra·tá",
        "Oceanside": "Ocean·side",
        "ohnúť": "ohnúť",
        "ohrýzal": "ohrý·zal",
        "ohrýzať": "ohrý·zať",
        "okľúk": "okľúk",
        "omnoho": "omno·ho",
        "onostranstve": "ono·stran·stve",
        "opriadlo": "opriad·lo",
        "osprchoval": "ospr·cho·val",
        "osprchovať": "ospr·cho·vať",
        "ovdovela": "ovdo·ve·la",
        "ovdovelej": "ovdo·ve·lej",
        "ovlaženie": "ovla·že·nie",
        "ovlažiť": "ovla·žiť",
        "ovlažovali": "ovla·žo·va·li",
        "oškrabovať": "oškra·bo·vať",
        "oškretá": "oškre·tá",
        "ošpliechali": "ošplie·cha·li",
        "patnásťsekundovej": "pat·násť·se·kun·do·vej",
        "pištci": "pišt·ci",
        "pištcov": "pišt·cov",
        "Podolínec": "Po·do·lí·nec",
        "podusila": "po·du·si·la",
        "praotec": "pra·otec",
        "pravosti": "pra·vos·ti",
        "pražriedlo": "pra·žried·lo",
        "prenajdôstojnejší": "pre·naj·dôs·toj·nej·ší",
        "preohavného": "pre·ohav·né·ho",
        "preoral": "pre·oral",
        "preútešný": "pre·úteš·ný",
        "prieplavu": "prie·pla·vu",
        "prizmatické": "priz·ma·tic·ké",
        "prizmatickú": "priz·ma·tic·kú",
        "protiotázke": "pro·ti·otáz·ke",
        "protiotázok": "pro·ti·otá·zok",
        "príkras": "prí·kras",
        "psychoanalýze": "psy·cho·ana·lý·ze",
        "reštrukturalizácia": "re·štruk·tu·ra·li·zá·cia",
        "rifle": "rif·le",
        "réunion": "ré·union",
        "Salzburgu": "Salz·bur·gu",
        "Saturnčanmi": "Sa·turn·čan·mi",
        "Saturnčanov": "Sa·turn·ča·nov",
        "seanse": "se·an·se",
        "Seinu": "Sei·nu",
        "Shakespeara": "Shake·spea·ra",
        "softvéri": "soft·vé·ri",
        "spoluutečenec": "spo·lu·ute·če·nec",
        "Telegraph": "Te·le·graph",
        "Terstčanmi": "Terst·čan·mi",
        "translation": "trans·la·tion",
        "transoch": "tran·soch",
        "uchmatnúť": "uchmat·núť",
        "uchvacuje": "uchva·cu·je",
        "uhládzajte": "uhlá·dzaj·te",
        "uhládzané": "uhlá·dza·né",
        "uhniesť": "uhniesť",
        "uhniezďovať": "uhniez·ďo·vať",
        "uhrešiť": "uhre·šiť",
        "uhreší": "uhre·ší",
        "ukracujem": "ukra·cu·jem",
        "ukričať": "ukri·čať",
        "ukľudnite": "ukľud·ni·te",
        "upliesť": "upliesť",
        "uplietla": "upliet·la",
        "uplietli": "upliet·li",
        "uskakoval": "uska·ko·val",
        "uskakovať": "uska·ko·vať",
        "usmažiť": "usma·žiť",
        "usniesli": "usnies·li",
        "utkvie": "utkvie",
        "utkvielo": "utkvie·lo",
        "uvravené": "uvra·ve·né",
        "uvraveným": "uvra·ve·ným",
        "uzavrite": "uza·vri·te",
        "uzrite": "uzri·te",
        "uzrozumený": "uzro·zu·me·ný",
        "uzrozumených": "uzro·zu·me·ných",
        "uškľabil": "uškľa·bil",
        "veľadôstojní": "ve·ľa·dôs·toj·ní",
        "Veľaty": "Ve·ľa·ty",
        "Veľopolie": "Ve·ľo·po·lie",
        "Yorkshiru": "York·shi·ru",
        "zaksichtil": "za·ksich·til",
        "zaodenej": "za·ode·nej",
        "zaodeniu": "za·ode·niu",
        "zmúdriete": "zmúd·rie·te",
        "zneuctilo": "zne·uc·ti·lo",
        "znovuupadnutá": "zno·vu·upad·nu·tá",
        "zvädlo": "zväd·lo",
        "úspechoch": "úspe·choch",
        "úspechy": "úspe·chy",
        "úspešní": "úspeš·ní",
        "ústrižkov": "ústriž·kov",
        "ústrižku": "ústriž·ku",
        "čochvíľa": "čo·chví·ľa",
        "žriedlo": "žried·lo",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_blind3000e_engine_divisions_the_operator_kept_2026_10_06():
    expected = {
        "anesteziológ": "anes·te·zi·o·lóg",
        "angiológ": "an·gi·o·lóg",
        "cnidariológ": "cni·da·ri·o·lóg",
        "gangstermi": "gan·gster·mi",
        "jackete": "jac·ke·te",
        "Lundgrena": "Lund·gre·na",
        "nadchli": "nad·chli",
        "najneúctivejším": "naj·ne·úcti·vej·ším",
        "navrstvenou": "na·vrst·ve·nou",
        "navrstvená": "na·vrst·ve·ná",
        "našlo": "naš·lo",
        "Nebraske": "Ne·bras·ke",
        "niekdajšej": "niek·daj·šej",
        "návnadu": "ná·vna·du",
        "Popradom": "Po·pra·dom",
        "Poproč": "Po·proč",
        "poslaniu": "pos·la·niu",
        "poslanému": "pos·la·né·mu",
        "poslať": "pos·lať",
        "potkne": "pot·kne",
        "potknutia": "pot·knu·tia",
        "potknutiu": "pot·knu·tiu",
        "potknú": "pot·knú",
        "potknúť": "pot·knúť",
        "potkol": "pot·kol",
        "potkýnam": "pot·ký·nam",
        "potkýnať": "pot·ký·nať",
        "počneme": "poč·ne·me",
        "počnete": "poč·ne·te",
        "počnú": "poč·nú",
        "počnúc": "poč·núc",
        "predošlú": "pre·do·šlú",
        "prospešného": "pro·speš·né·ho",
        "prázdnosť": "prázd·nosť",
        "prázdnotu": "prázd·no·tu",
        "reprezentáciami": "re·pre·zen·tá·ci·a·mi",
        "rozvrstvenie": "roz·vrst·ve·nie",
        "sexuológovia": "se·xu·o·ló·go·via",
        "upodozrievať": "upo·doz·rie·vať",
        "vrstvami": "vrst·va·mi",
        "vrstvou": "vrst·vou",
        "vyjdime": "vyj·di·me",
        "vyjdú": "vyj·dú",
        "vyprázdnite": "vy·prázd·ni·te",
        "vytkli": "vyt·kli",
        "vytkni": "vyt·kni",
        "vytknite": "vyt·kni·te",
        "vytknutý": "vyt·knu·tý",
        "vytknúť": "vyt·knúť",
        "vytkol": "vyt·kol",
        "vzduchoprázdny": "vzdu·cho·prázd·ny",
        "zaneprázdnené": "za·ne·prázd·ne·né",
        "zatkli": "zat·kli",
        "zatknite": "zat·kni·te",
        "zatknúť": "zat·knúť",
        "zatkol": "zat·kol",
        "začneme": "zač·ne·me",
        "začneš": "zač·neš",
        "začnite": "zač·ni·te",
        "začnúc": "zač·núc",
        "zneuctia": "zne·uc·tia",
        "úctivom": "úcti·vom",
        "úctivým": "úcti·vým",
        "úctyhodná": "úcty·hod·ná",
        "úctyplný": "úcty·pl·ný",
        "šarkskinu": "šark·ski·nu",
        "štyridsaťosemlibrových": "šty·rid·sať·osem·lib·ro·vých",
        "štyridsiatyštvrtý": "šty·rid·sia·tyš·tvr·tý",
    }
    assert {word: hyphenate(word) for word in expected} == expected


# blind3000e open words, operator 2026-10-06. antikvára, teorému and propria
# were left to the assistant and stay consistent with the blind3000d decisions.
def test_blind3000e_open_words_2026_10_06():
    expected = {
        "antikvára": "an·ti·kvá·ra",
        "antikvároch": "an·ti·kvá·roch",
        "teorému": "teo·ré·mu",
        "teorémy": "teo·ré·my",
        "propria": "pro·pria",
        "proprium": "pro·pri·um",
        "zanešvári": "za·ne·švá·ri",
        "znežnieť": "znež·nieť",
        "napospas": "na·po·spas",
        "kreuje": "kre·u·je",
        "kreujú": "kre·u·jú",
        "lamely": "la·me·ly",
        "lamela": "la·me·la",
        "niktošoch": "nik·to·šoch",
        "niktoš": "nik·toš",
        "nezanedbávate": "ne·za·ne·dbá·va·te",
    }
    assert {word: hyphenate(word) for word in expected} == expected


# blind4000f, operator 2026-10-08: AI consensus accepted (incl. -čka č|k).
def test_blind4000f_ai_divisions_the_operator_accepted_2026_10_08():
    expected = {
        "neokúsia": "ne·okú·sia",
        "neokúsite": "ne·okú·si·te",
        "neokúsiš": "ne·okú·siš",
        "neokúša": "ne·okú·ša",
        "neokúšaj": "ne·okú·šaj",
        "neokúšajú": "ne·okú·ša·jú",
        "posluhou": "po·slu·hou",
        "posluhujú": "po·slu·hu·jú",
        "posluhujúcim": "po·slu·hu·jú·cim",
        "preexistencia": "pre·exis·ten·cia",
        "preexistencie": "pre·exis·ten·cie",
        "preexistenciu": "pre·exis·ten·ciu",
        "neobieha": "ne·obie·ha",
        "neobiehal": "ne·obie·hal",
        "neobiehalo": "ne·obie·ha·lo",
        "neopovažuje": "ne·opo·va·žu·je",
        "neopovažujte": "ne·opo·va·žuj·te",
        "neopovážte": "ne·opo·váž·te",
        "neúmerne": "ne·úmer·ne",
        "neúmerné": "ne·úmer·né",
        "neúmerným": "ne·úmer·ným",
        "neúčelnou": "ne·účel·nou",
        "neúčelná": "ne·účel·ná",
        "neúčelnú": "ne·účel·nú",
        "neurofyziológia": "neu·ro·fy·zi·o·ló·gia",
        "neurofyziológov": "neu·ro·fy·zi·o·ló·gov",
        "poučnejšia": "po·uč·nej·šia",
        "poučnejší": "po·uč·nej·ší",
        "neefektívna": "ne·efek·tív·na",
        "neefektívnosti": "ne·efek·tív·nos·ti",
        "neopáli": "ne·opá·li",
        "neopálila": "ne·opá·li·la",
        "neúmyselne": "ne·úmy·sel·ne",
        "neúmyselné": "ne·úmy·sel·né",
        "zaodel": "za·odel",
        "neotlčie": "ne·otl·čie",
        "uchvatitelia": "uchva·ti·te·lia",
        "uchvatiteľa": "uchva·ti·te·ľa",
        "uchvatiteľovi": "uchva·ti·te·ľo·vi",
        "omlátené": "omlá·te·né",
        "omláteného": "omlá·te·né·ho",
        "omlátený": "omlá·te·ný",
        "ostaň": "ostaň",
        "ostaňme": "ostaň·me",
        "ostaňte": "ostaň·te",
        "uklonil": "uklo·nil",
        "uklonili": "uklo·ni·li",
        "ukloniť": "uklo·niť",
        "ukláňa": "uklá·ňa",
        "ukláňajúc": "uklá·ňa·júc",
        "ukláňal": "uklá·ňal",
        "obostreté": "obo·stre·té",
        "obostretú": "obo·stre·tú",
        "ušliapali": "ušlia·pa·li",
        "ušliapanej": "ušlia·pa·nej",
        "úhľadnom": "úhľad·nom",
        "úhľadnú": "úhľad·nú",
        "Barmčan": "Barm·čan",
        "Barmčanov": "Barm·ča·nov",
        "Severoameričan": "Se·ve·ro·ame·ri·čan",
        "Severoameričanov": "Se·ve·ro·ame·ri·ča·nov",
        "Pravno": "Prav·no",
        "Frankfurt": "Frank·furt",
        "Dobroč": "Dob·roč",
        "Saturnčan": "Sa·turn·čan",
        "Pittsburgh": "Pitts·burgh",
        "neprivlastňuje": "ne·pri·vlast·ňu·je",
        "obšťastňuje": "ob·šťast·ňu·je",
        "obšťastňujete": "ob·šťast·ňu·je·te",
        "obšťastňujúcu": "ob·šťast·ňu·jú·cu",
        "privlastňuje": "pri·vlast·ňu·je",
        "privlastňujete": "pri·vlast·ňu·je·te",
        "privlastňujú": "pri·vlast·ňu·jú",
        "hračkách": "hrač·kách",
        "hračkárska": "hrač·kár·ska",
        "hračkárskych": "hrač·kár·skych",
        "napreduje": "na·pre·du·je",
        "napredujeme": "na·pre·du·je·me",
        "nenapreduje": "ne·na·pre·du·je",
        "rozprostrenia": "roz·pro·stre·nia",
        "rozprostrení": "roz·pro·stre·ní",
        "rozprostrením": "roz·pro·stre·ním",
        "spoluučeníci": "spo·lu·uče·ní·ci",
        "spoluučeník": "spo·lu·uče·ník",
        "spoluučeníkov": "spo·lu·uče·ní·kov",
        "najozajstnejší": "naj·ozaj·stnej·ší",
        "najozajstnejších": "naj·ozaj·stnej·ších",
        "kaleidoskop": "ka·lei·do·skop",
        "kaleidoskopické": "ka·lei·do·sko·pic·ké",
        "kryštalografi": "kryš·ta·lo·gra·fi",
        "kryštalografov": "kryš·ta·lo·gra·fov",
        "zreprodukoval": "zre·pro·du·ko·val",
        "zreprodukovať": "zre·pro·du·ko·vať",
        "kládlo": "klád·lo",
        "nakládlo": "na·klád·lo",
        "uschnutej": "uschnu·tej",
        "uschnutú": "uschnu·tú",
        "najbojazlivejšieho": "naj·bo·jaz·li·vej·šie·ho",
        "zasadačka": "za·sa·dač·ka",
        "tancovačku": "tan·co·vač·ku",
        "highball": "high·ball",
        "kormidlo": "kor·mid·lo",
        "legenda": "le·gen·da",
        "prípravovni": "prí·pra·vov·ni",
        "neprivlastňoval": "ne·pri·vlast·ňo·val",
        "uschnúť": "uschnúť",
        "jerseyských": "jer·sey·ských",
    }
    assert {word: hyphenate(word) for word in expected} == expected

# blind4000f, operator 2026-10-08: engine kept.
def test_blind4000f_engine_divisions_the_operator_kept_2026_10_08():
    expected = {
        "vyjde": "vyj·de",
        "vyjdeme": "vyj·de·me",
        "vyjdení": "vyj·de·ní",
        "vyjdeš": "vyj·deš",
        "vytkne": "vyt·kne",
        "vytknem": "vyt·knem",
        "vytkneme": "vyt·kne·me",
        "vytknú": "vyt·knú",
        "zatknutia": "zat·knu·tia",
        "zatknutá": "zat·knu·tá",
        "zatknutí": "zat·knu·tí",
        "zatknú": "zat·knú",
        "poslaní": "pos·la·ní",
        "poslaním": "pos·la·ním",
        "poslanú": "pos·la·nú",
        "pomstychtivou": "po·msty·chti·vou",
        "pomstychtivému": "po·msty·chti·vé·mu",
        "začni": "zač·ni",
        "začnime": "zač·ni·me",
        "nadvihnúť": "na·dvih·núť",
        "prekvapia": "pre·kva·pia",
        "reprezentáciách": "re·pre·zen·tá·ci·ách",
        "prospešnú": "pro·speš·nú",
        "predošlou": "pre·do·šlou",
        "predošlému": "pre·do·šlé·mu",
        "predošlými": "pre·do·šlý·mi",
        "potkla": "pot·kla",
        "potkýna": "pot·ký·na",
        "pozdĺž": "poz·dĺž",
        "počne": "poč·ne",
        "súkromnú": "súk·rom·nú",
        "vyjdi": "vyj·di",
        "zavdali": "zav·da·li",
        "zavdáva": "zav·dá·va",
        "začnete": "zač·ne·te",
        "zázrakuchtivejší": "záz·ra·ku·chti·vej·ší",
        "zorientuješ": "zo·ri·en·tu·ješ",
        "úctivej": "úcti·vej",
        "úctivejší": "úcti·vej·ší",
        "úctivosti": "úcti·vos·ti",
        "úctivosťou": "úcti·vos·ťou",
        "úctivou": "úcti·vou",
        "úctivé": "úcti·vé",
        "úctivého": "úcti·vé·ho",
        "úctivý": "úcti·vý",
        "úctyhodní": "úcty·hod·ní",
        "úctyhodnú": "úcty·hod·nú",
        "úctyplne": "úcty·pl·ne",
        "úctyplnou": "úcty·pl·nou",
        "úctyplné": "úcty·pl·né",
        "ostatnou": "ostat·nou",
        "opotrebovania": "o·po·tre·bo·va·nia",
        "Poprad": "Po·prad",
        "najúctivejšie": "naj·úcti·vej·šie",
        "najúctivejšieho": "naj·úcti·vej·šie·ho",
        "najúctivejšom": "naj·úcti·vej·šom",
        "neúctivo": "ne·úcti·vo",
        "neúctivé": "ne·úcti·vé",
        "prázdnení": "prázd·ne·ní",
        "zaneprázdnene": "za·ne·prázd·ne·ne",
        "zaneprázdnenej": "za·ne·prázd·ne·nej",
        "zaneprázdnená": "za·ne·prázd·ne·ná",
        "antikvárom": "an·ti·kvá·rom",
        "antikvárov": "an·ti·kvá·rov",
        "antikvárovi": "an·ti·kvá·ro·vi",
        "stoštyridsaťdva": "sto·šty·rid·sať·dva",
        "tristoštyridsaťštyritisíc": "tri·sto·šty·rid·sať·šty·ri·ti·síc",
        "štyridsaťtri": "šty·rid·sať·tri",
        "navrstvia": "na·vrst·via",
        "navrstvite": "na·vrst·vi·te",
        "navrstviť": "na·vrst·viť",
        "vyprázdnili": "vy·prázd·ni·li",
        "vyprázdnilo": "vy·prázd·ni·lo",
        "vyprázdnime": "vy·prázd·ni·me",
        "pažravcami": "pa·žrav·ca·mi",
        "pažravé": "pa·žra·vé",
        "nezobrazil": "ne·zo·bra·zil",
        "nezobrazuje": "ne·zo·bra·zu·je",
        "najpomstychtivejší": "naj·po·msty·chti·vej·ší",
        "najpomstychtivejším": "naj·po·msty·chti·vej·ším",
        "vrstvená": "vrst·ve·ná",
        "vrstvení": "vrst·ve·ní",
        "teorémach": "teo·ré·mach",
        "teorémou": "teo·ré·mou",
        "prázdnota": "prázd·no·ta",
        "prázdnoty": "prázd·no·ty",
        "najotvorenejšej": "naj·ot·vo·re·nej·šej",
        "najotvorenejšími": "naj·ot·vo·re·nej·ší·mi",
        "ftizeológa": "fti·ze·o·ló·ga",
        "ftizeológmi": "fti·ze·o·lóg·mi",
        "pretransportoval": "pre·trans·por·to·val",
        "centnárov": "cent·ná·rov",
        "gangstra": "gan·gstra",
        "názvoslovia": "náz·vo·slo·via",
        "pookrial": "po·okrial",
        "hardvérovej": "har·dvé·ro·vej",
        "tridsaťdeväťtisíctristodvadsaťsedem": "trid·sať·de·väť·ti·síc·tri·sto·dvad·sať·se·dem",
        "najúspešnejšom": "naj·úspeš·nej·šom",
        "fialovomodrých": "fi·a·lo·vo·mod·rých",
    }
    assert {word: hyphenate(word) for word in expected} == expected


# -čka after a vowel-final base: hrač|ka preferred, hra|čka kept as the
# section 3.5 variant (operator 2026-10-08).
def test_cka_suffix_prefers_syllabic_point_and_keeps_suffix_variant():
    assert hyphenate("hračka") == "hrač·ka"
    assert hyphenate("hračka", all_points=True) == "hra·č·ka"
    assert hyphenate("tancovačky", all_points=True) == "tan·co·va·č·ky"
    assert hyphenate("počkať", all_points=True) == "po·čkať"


# blind4000g, operator 2026-10-08: AI consensus accepted, including the three
# words the operator decided (zá·snu·ba·mi, Ni·a·gar·ský, ná·klon·nos·ťa·mi).
def test_blind4000g_ai_divisions_the_operator_accepted_2026_10_08():
    expected = {
        "vylhané": "vy·lha·né", "vylhaný": "vy·lha·ný", "vylhať": "vy·lhať",
        "vylhala": "vy·lha·la", "Lhasa": "Lha·sa",
        "nevykla": "ne·vyk·la", "nevykli": "ne·vyk·li", "vykla": "vyk·la",
        "uzrú": "uzrú", "neuzrú": "ne·uzrú",
        "oslovského": "os·lov·ské·ho", "oslovskej": "os·lov·skej", "oslovským": "os·lov·ským",
        "Interpret": "In·ter·pret", "interpret": "in·ter·pret",
        "Dunois": "Du·nois", "Dunoisa": "Du·noi·sa",
        "stereometria": "ste·reo·met·ria", "stereometrické": "ste·reo·met·ric·ké",
        "stereometrických": "ste·reo·met·ric·kých",
        "fotografiami": "fo·to·gra·fi·a·mi",
        "spoluvyslanec": "spo·lu·vy·sla·nec", "spoluvyslanca": "spo·lu·vy·slan·ca",
        "zásnubami": "zá·snu·ba·mi", "zásnuby": "zá·snu·by", "zásnub": "zá·snub",
        "zásnubná": "zá·snub·ná",
        "Niagarský": "Ni·a·gar·ský", "niagarských": "ni·a·gar·ských",
        "Niagara": "Ni·a·ga·ra", "Niagaru": "Ni·a·ga·ru",
        "náklonnosťami": "ná·klon·nos·ťa·mi", "náklonnosť": "ná·klon·nosť",
        "náklon": "ná·klon",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # Neighbours that must not move.
    kept = {
        "nevykladaj": "ne·vy·kla·daj", "vyklonil": "vy·klo·nil", "zvykla": "zvyk·la",
        "uzrel": "uzrel", "oslovila": "oslo·vi·la", "vyslanec": "vy·sla·nec",
        "zasnubujú": "za·snu·bu·jú", "vyšplhal": "vy·špl·hal", "dlhá": "dl·há",
    }
    assert {word: hyphenate(word) for word in kept} == kept


# blind4000g, operator 2026-10-08: engine kept.
def test_blind4000g_engine_divisions_the_operator_kept_2026_10_08():
    expected = {
        "pomstychtivá": "po·msty·chti·vá", "poslanie": "pos·la·nie",
        "zatknutie": "zat·knu·tie", "nadvihnutý": "na·dvih·nu·tý",
        "predošlá": "pre·do·šlá", "prospechárstvo": "pro·spe·chár·stvo",
        "zorientujú": "zo·ri·en·tu·jú", "priestranstvá": "pries·tran·stvá",
        "popruhmi": "pop·ruh·mi", "neutrálna": "ne·ut·rál·na",
        "úctyhodné": "úcty·hod·né", "úctivo": "úcti·vo", "ostatnú": "ostat·nú",
        "najprázdnejší": "naj·prázd·nej·ší", "dvadsaťosem": "dvad·sať·osem",
        "najbezectnejší": "naj·be·ze·ctnej·ší", "gangsterského": "gan·gster·ské·ho",
        "ftizeológ": "fti·ze·o·lóg", "teorém": "teo·rém", "antikvár": "an·ti·kvár",
        "praarchanjel": "pra·arch·an·jel", "pažravým": "pa·žra·vým",
        "transportérov": "trans·por·té·rov", "deštrukciu": "deš·truk·ciu",
    }
    assert {word: hyphenate(word) for word in expected} == expected


# blind4000h, operator 2026-10-09: AI consensus accepted for whole families,
# including en·tu·zi·az·mus and Mur·ray·ho, which the operator decided.
def test_blind4000h_ai_divisions_the_operator_accepted_2026_10_09():
    expected = {
        "zástena": "zá·ste·na", "zástene": "zá·ste·ne", "zástenou": "zá·ste·nou",
        "záštita": "zá·šti·ta", "záštitu": "zá·šti·tu", "záštitnú": "zá·štit·nú",
        "nectia": "ne·ctia", "nectil": "ne·ctil", "nectili": "ne·cti·li",
        "nectí": "ne·ctí", "nectím": "ne·ctím", "nectností": "ne·ctnos·tí",
        "ušľapané": "ušľa·pa·né", "ušľapaný": "ušľa·pa·ný",
        "úžľabina": "úžľa·bi·na", "úžľabine": "úžľa·bi·ne", "úžľabín": "úžľa·bín",
        "Brooklyn": "Brook·lyn", "Brooklyne": "Brook·ly·ne",
        "Brooklynskej": "Brook·lyn·skej", "brooklynských": "brook·lyn·ských",
        "karierizmom": "ka·ri·e·riz·mom", "karieristický": "ka·ri·e·ris·tic·ký",
        "kariéra": "ka·ri·é·ra",
        "entuziazmus": "en·tu·zi·az·mus", "entuziazmom": "en·tu·zi·az·mom",
        "entuziasti": "en·tu·zi·as·ti", "entuziastický": "en·tu·zi·as·tic·ký",
        "Murray": "Mur·ray", "Murrayho": "Mur·ray·ho",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # Neighbours that must not move.
    kept = {
        "zásterka": "zás·ter·ka", "zástanca": "zás·tan·ca", "zaštítiť": "za·ští·tiť",
        "poctivý": "poc·ti·vý", "diamant": "dia·mant", "materiál": "ma·te·ri·ál",
        "neuctieval": "ne·uctie·val",
    }
    assert {word: hyphenate(word) for word in kept} == kept


# blind4000h, operator 2026-10-09: engine kept.
def test_blind4000h_engine_divisions_the_operator_kept_2026_10_09():
    expected = {
        "úctyhodnejšie": "úcty·hod·nej·šie", "úctyplnom": "úcty·pl·nom",
        "ftizeológovia": "fti·ze·o·ló·go·via", "vlastnoručné": "vlast·no·ruč·né",
        "vyprázdnenej": "vy·prázd·ne·nej", "najprázdnejšia": "naj·prázd·nej·šia",
        "štyridsiata": "šty·rid·sia·ta", "osemstodvadsaťštyri": "osem·sto·dvad·sať·šty·ri",
        "nezobrazujú": "ne·zo·bra·zu·jú", "ostatného": "ostat·né·ho",
        "pažravosťou": "pa·žra·vos·ťou", "pomstychtiví": "po·msty·chti·ví",
        "poslaniami": "pos·la·nia·mi", "zorientovala": "zo·ri·en·to·va·la",
        "bejzbalisti": "bejz·ba·lis·ti", "uschla": "uschla", "dotknutých": "dot·knu·tých",
        "neprospešné": "ne·pro·speš·né", "chodidla": "cho·did·la", "odreniny": "od·re·ni·ny",
        "sračka": "srač·ka", "prospejú": "pro·spe·jú", "niekdajšieho": "niek·daj·šie·ho",
        "nezanedbateľnú": "ne·za·ne·dba·teľ·nú", "oktaéder": "ok·ta·é·der",
        "gangsterský": "gan·gster·ský", "predošlý": "pre·do·šlý",
    }
    assert {word: hyphenate(word) for word in expected} == expected


# blind4000i, operator 2026-10-09: AI accepted (families included).
def test_blind4000i_ai_divisions_the_operator_accepted_2026_10_09():
    expected = {
        "vyhní": "vyh·ní", "vyhniach": "vyh·niach", "vyhňa": "vyh·ňa", "vyhňou": "vyh·ňou",
        "uzavrú": "uza·vrú", "neuzavrú": "ne·uza·vrú",
        "armagnackí": "ar·ma·gnac·kí", "armagnackých": "ar·ma·gnac·kých",
        "semiotika": "se·mi·o·ti·ka", "semiotik": "se·mi·o·tik",
        "semiotikov": "se·mi·o·ti·kov", "semiotikmi": "se·mi·o·tik·mi",
        "diadém": "di·a·dém", "diadémy": "di·a·dé·my", "diadémové": "di·a·dé·mo·vé",
        "varieté": "va·ri·e·té",
        # French Rouen [rwɑ̃] is one syllable, like Du·nois.
        "Rouen": "Rouen", "Rouene": "Roue·ne", "Rouenu": "Roue·nu",
        "rouenský": "rouen·ský", "rouenského": "rouen·ské·ho", "rouenskému": "rouen·ské·mu",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # Neighbours that must not move.
    kept = {
        "vyhne": "vy·hne", "vyhnal": "vy·hnal", "nevyhnutný": "ne·vy·hnut·ný",
        "uzavrel": "uza·vrel", "uzavrite": "uza·vri·te",
        "diamant": "dia·mant", "Herodiada": "He·ro·dia·da", "varietných": "va·riet·ných",
        "pietista": "pie·tis·ta", "Dunois": "Du·nois",
    }
    assert {word: hyphenate(word) for word in kept} == kept


# blind4000i, operator 2026-10-09: engine kept.
def test_blind4000i_engine_divisions_the_operator_kept_2026_10_09():
    expected = {
        "pomstychtivé": "po·msty·chti·vé", "neuškodí": "ne·uš·ko·dí",
        "úctyhodnej": "úcty·hod·nej", "preúbohý": "pre·ú·bo·hý", "prejdúc": "prej·dúc",
        "dvojposchodový": "dvoj·pos·cho·do·vý", "nedotknutú": "ne·dot·knu·tú",
        "špecializovaná": "špe·cia·li·zo·va·ná", "chápadlá": "chá·pad·lá",
        "otvoreniami": "ot·vo·re·nia·mi", "príznačnej": "príz·nač·nej",
        "ostatne": "ostat·ne", "prospešná": "pro·speš·ná", "rastlinstve": "rast·lin·stve",
        "zázrak": "záz·rak", "protiútok": "pro·ti·ú·tok", "otváraš": "ot·vá·raš",
        "úžľabín": "úžľa·bín", "zástancom": "zás·tan·com", "gangster": "gan·gster",
        "pietistického": "pie·tis·tic·ké·ho", "bejzbalistom": "bejz·ba·lis·tom",
        "poctách": "poc·tách", "podrobné": "pod·rob·né", "stotridsaťdva": "sto·trid·sať·dva",
        "podozrievaniu": "po·doz·rie·va·niu", "softvérových": "soft·vé·ro·vých",
        "vyprázdnil": "vy·prázd·nil", "poslaný": "pos·la·ný", "uškieral": "uš·kie·ral",
        "poľovačka": "po·ľo·vač·ka", "kyvadlá": "ky·vad·lá", "vydry": "vy·dry",
        "priestranstve": "pries·tran·stve", "nezanedbateľných": "ne·za·ne·dba·teľ·ných",
    }
    assert {word: hyphenate(word) for word in expected} == expected


# blind4000i, operator 2026-10-09: Slovak forms spelled like English or French
# words are divided as Slovak (Human ba·be, lo·ne, pa·ce).
def test_slovak_homographs_of_foreign_words_divide_as_slovak():
    expected = {
        "hore": "ho·re", "Hore": "Ho·re", "more": "mo·re", "pole": "po·le",
        "role": "ro·le", "rose": "ro·se", "tete": "te·te", "babe": "ba·be",
        "kine": "ki·ne", "hale": "ha·le", "lone": "lo·ne", "nore": "no·re",
        "fare": "fa·re", "vine": "vi·ne", "pere": "pe·re", "mise": "mi·se",
        "tone": "to·ne", "lane": "la·ne", "pace": "pa·ce", "nose": "no·se",
        "base": "ba·se", "rope": "ro·pe", "type": "ty·pe", "state": "sta·te",
    }
    assert {word: hyphenate(word) for word in expected} == expected


def test_genuine_english_words_stay_with_the_english_route():
    # Without the optional runtime the English route abstains and these fall back to Slovak.
    pytest.importorskip("slabika_pronunciation")
    kept = {"case": "case", "place": "place", "mole": "mole", "Blake": "Blake"}
    assert {word: hyphenate(word) for word in kept} == kept


# blind4000j, operator 2026-10-10: AI accepted (families included).
def test_blind4000j_ai_divisions_the_operator_accepted_2026_10_10():
    expected = {
        "predráždená": "pre·dráž·de·ná", "predráždený": "pre·dráž·de·ný",
        "predráždení": "pre·dráž·de·ní", "predráždením": "pre·dráž·de·ním",
        "predráždených": "pre·dráž·de·ných", "predráždenými": "pre·dráž·de·ný·mi",
        "nezhypnotizoval": "ne·zhyp·no·ti·zo·val",
        "vierovyznanie": "vie·ro·vy·zna·nie", "vierovyznania": "vie·ro·vy·zna·nia",
        "vierovyznaní": "vie·ro·vy·zna·ní",
        # Genitive plural of ob·lu·da.
        "oblúd": "ob·lúd",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # Neighbours that must not move.
    kept = {
        "predraždiť": "pre·draž·diť", "predražený": "pre·dra·že·ný", "predrahý": "pre·dra·hý",
        "zhypnotizoval": "zhyp·no·ti·zo·val", "nezhoda": "ne·zho·da",
        "vyznanie": "vy·zna·nie", "vierouka": "vie·ro·uka",
        "oblúdia": "oblú·dia", "oblúdenému": "oblú·de·né·mu",
        "obluda": "ob·lu·da", "najobludnejší": "naj·ob·lud·nej·ší",
    }
    assert {word: hyphenate(word) for word in kept} == kept


# blind4000j, operator 2026-10-10: engine kept.
def test_blind4000j_engine_divisions_the_operator_kept_2026_10_10():
    expected = {
        "prospešnejšie": "pro·speš·nej·šie", "prospechár": "pro·spe·chár",
        "priestranný": "pries·tran·ný", "pomstychtivosťou": "po·msty·chti·vos·ťou",
        "zástancu": "zás·tan·cu", "prekvapujú": "pre·kva·pu·jú",
        "priezračnejší": "prie·zrač·nej·ší", "ostatný": "ostat·ný",
        "úctyhodnejší": "úcty·hod·nej·ší", "Mucius": "Mu·cius",
        "nezanedbá": "ne·za·ne·dbá", "zanedbateľnú": "za·ne·dba·teľ·nú",
        "vyprázdnenými": "vy·prázd·ne·ný·mi",
        "najbezprostrednejšie": "naj·bez·pro·stred·nej·šie", "meradlom": "me·rad·lom",
        "dráždidla": "dráž·did·la", "šidlom": "šid·lom", "audienciu": "au·dien·ciu",
        "aliancii": "alian·cii", "komediantstvom": "ko·me·diant·stvom",
        "vlastných": "vlast·ných", "transakcie": "trans·ak·cie",
        "hojdačkou": "hoj·dač·kou", "vyobrazeniami": "vy·ob·ra·ze·nia·mi",
        "neudrite": "ne·ud·ri·te",
        "tristoštyridsaťpäť": "tri·sto·šty·rid·sať·päť",
        "deväťstodvadsaťdva": "de·väť·sto·dvad·sať·dva",
    }
    assert {word: hyphenate(word) for word in expected} == expected


# Operator 2026-11-29: the recurring Greek members -gram, -graf, -gnóza keep
# their seam (PSP V.1, rules §3.4) even after pro-, dia-; PSP Note 1 keeps the
# syllabic point as a variant where the analysis had not seen the seam.
def test_greek_second_members_divide_at_their_seam_2026_11_29():
    expected = {
        "program": "pro·gram", "programy": "pro·gra·my",
        "programátor": "pro·gra·má·tor", "naprogramoval": "na·pro·gra·mo·val",
        "podprogram": "pod·pro·gram", "diagram": "di·a·gram",
        "epigram": "epi·gram", "anagram": "ana·gram", "monogram": "mo·no·gram",
        "histogram": "his·to·gram", "fonogram": "fo·no·gram",
        "telegram": "te·le·gram", "kilogramu": "ki·lo·gra·mu",
        "paragraf": "pa·ra·graf", "fotograf": "fo·to·graf",
        "prognóza": "pro·gnó·za", "diagnóza": "di·a·gnó·za",
        "diagnostiku": "di·a·gnos·ti·ku", "prognostik": "pro·gnos·tik",
        "morbognostické": "mor·bo·gnos·tic·ké",
        # No first part in front of the member.
        "gramatika": "gra·ma·ti·ka", "negramotná": "ne·gra·mot·ná",
        "tigrami": "tig·ra·mi", "cognoscitur": "cog·nos·ci·tur",
    }
    assert {word: hyphenate(word) for word in expected} == expected
    # The syllabic point stays admitted where the seam is new ...
    assert 4 in break_points("program", all_points=True)
    assert 4 in break_points("diagnóza", all_points=True)
    # ... but not where the first part was already clear.
    assert 3 not in break_points("fotograf", all_points=True)
