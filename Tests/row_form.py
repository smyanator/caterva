"""What a BRENDA row measured, beyond its value: the facts that decide
whether it may stand for the enzyme's own constant.

WHY THIS EXISTS
---------------
The adversarial round of 2026-11-11 read every carried row back against
BRENDA, as a professor would, and found numbers that were real rows and still
the wrong ones to carry:

- an apparent Km measured with an inhibitor in the assay (xanthine oxidase,
  ref 766313: 0.0167 mM "in the presence of 0.0005 mM (E)-5-(3-nitrophenyl)-
  ...", while the same paper's "in the absence of inhibitor" row is 0.01208);
- a K0.5 with a Hill coefficient of 1.8 (glucokinase, ref 739603) put into a
  hyperbolic Michaelis-Menten law as if it were a Km;
- constants of constructs: ACE's isolated C-domain (ref 650001), a chimeric
  ACE (ref 678511), a benzoate-modified glucose oxidase (ref 742144), an
  immobilised LDH (ref 741355), trypsin in 20% methanol (ref 95437);
- the minus-K+ control of pyruvate kinase (ref 674499, kcat 3.2 1/s against
  1182 with K+, its essential activator) taken because K+ looked "added";
- a glucokinase row (UniProt P35557) carried for HK2, and a CYP3A5/CYP3A43
  row (P20815, Q9HB55) for CYP2B6, because only the commentary was read.

Each function here reads one of those facts from the row and says it in
words a reader can check against the row. None changes a value; the
resolver (fallback_logic._best_evidenced) decides what to prefer.
"""
from __future__ import annotations

import functools
import re
from typing import Iterable, Optional

# -- K0.5 / Hill ---------------------------------------------------------------

_HALF_SATURATION = re.compile(
    r"\b[KS]\s*\(?\s*0\.5\s*\)?(?=[\s,;:)]|$)|\b[KS]0\.5\b|\[S\]\s*0\.5|\bS50\b"
    r"|\bHill[\s-]+(?:coefficient|constant|value|number)\b|\bnH\s*[=:]?\s*\d"
    r"|\bhalf[- ]saturation\b|\bsigmoid(?:al)?\s+kinetics\b",
    re.IGNORECASE,
)
_HILL_VALUE = re.compile(r"\bHill[\s-]+coefficient\s*(?:of|=|:)?\s*(\d+(?:\.\d+)?)", re.IGNORECASE)


def half_saturation(commentary: Optional[str]) -> Optional[str]:
    """How the row says its constant is a K0.5 (cooperative half-saturation
    constant) rather than a Michaelis-Menten Km, or None. "K0.5 value, Hill
    coefficient 1.8" gives "a K0.5 with a Hill coefficient of 1.8"."""
    text = commentary or ""
    if not _HALF_SATURATION.search(text):
        return None
    hill = _HILL_VALUE.search(text)
    if hill:
        return f"a K0.5 with a Hill coefficient of {hill.group(1)}"
    return "a K0.5 (half-saturation constant of cooperative kinetics)"


# -- Constructs and preparations -------------------------------------------------

_NEGATED = re.compile(r"\b(?:without|absence\s+of|no)\b[^,;]*$", re.IGNORECASE)
#: "non-immobilized enzyme", "non-truncated", "un-tagged": the plain enzyme,
#: usually a paper's own control beside the altered row (EC 1.5.8.3, ref
#: 655081: "pH 7.5, 37°C, non-immobilized enzyme" beside its immobilized row).
_NOT_THIS = re.compile(r"\b(?:non|not|un)[- ]?$", re.IGNORECASE)
#: A tag or fusion partner the row says the enzyme does not have.
_ABSENT = re.compile(r"\b(?:lacking|devoid\s+of|free\s+of|minus|after\s+removal\s+of)\b[^,;]*$"
                     r"|\b(?:cleaved|released|eluted|separated)\s+from\s*$", re.IGNORECASE)
#: "His-tagged enzyme, tag removed": said in a later clause of the row.
_TAG_REMOVED_LATER = re.compile(
    r"\b(?:tags?|fusion\s+partners?)\s+(?:was\s+|were\s+|is\s+|are\s+|has\s+been\s+)?"
    r"(?:\w+ly\s+)?(?:removed|cleaved|cut\s+off|deleted)\b", re.IGNORECASE)
#: "after removal of the His-tag": an untagged enzyme again. Read for a tag or
#: a fusion partner only: "after removal of the C-terminal domain" is a
#: truncated enzyme, and the removal is what made it one.
_TAKEN_OFF = re.compile(r"\b(?:removal|cleavage|removing|cleaving)\s+(?:of\s+)?[^,;]*$", re.IGNORECASE)
#: What follows a tag's name when it is no longer there.
TAG_IS_GONE = (r"(?![- ](?:(?:was\s+|is\s+|has\s+been\s+)?(?:\w+ly\s+)?"
               r"(?:removed|cleaved|cut\s+off|deleted)|free)\b)")
#: The rest of the clause makes the words a substrate's: "with GST fusion
#: c-Jun as substrate", "acid-treated protein substrate".
_NOT_A_SUBSTRATE = r"(?![^,;]*\bsubstrate)"
#: "mock-treated enzyme" is the control.
_CONTROL = r"(?!(?:not|non|never|mock|sham|buffer|vehicle|control|un)[- ])"

_COSOLVENTS = (r"methanol|ethanol|DMSO|dimethyl\s*sulfoxide|dimethylsulfoxide|glycerol|acetonitrile"
               r"|(?:iso)?propanol|dioxane|acetone|trifluoroethanol|dimethylformamide|DMF|formamide"
               r"|ethylene\s+glycol|sucrose|trehalose|urea|guanidin\w*")

#: Ionic-liquid cations (imidazolium, pyridinium, pyrrolidinium, ...).
_IONIC_LIQUIDS = (r"[\w,()-]*(?:imidazolium|pyridinium|pyrrolidinium|piperidinium|phosphonium"
                  r"|morpholinium)[\w-]*")
#: Surfactants and detergents, and the ionic liquids, named as present.
_SURFACTANTS = (r"cetyltrimethylammonium\w*|CTAB\b|CTAC\b|sodium\s+dodecyl\s+sulfate|SDS\b(?!-PAGE)"
                r"|dodecyltrimethylammonium\w*|DTAB\b|AOT\b|Aerosol[- ]OT|Triton\s*X-?\d+|Tween[- ]?\d+"
                r"|Brij[- ]?\d+|CHAPSO?\b|(?:n-?)?dodecyl[- ](?:sulfate|maltoside|beta-D-maltoside)"
                r"|DDM\b|Nonidet(?:\s*P-?40)?|NP-?40\b"
                r"|(?:n-?)?(?:beta-)?octyl[- ]?(?:beta-(?:D-)?)?gluco(?:pyrano)?side|digitonin\b"
                r"|(?:sodium\s+)?(?:deoxy)?cholate\b|lauryl\s+maltose\s+neopentyl\s+glycol|"
                + _IONIC_LIQUIDS)

#: (pattern, what the row measured). First match decides.
#: The label of a row measured on the sulfated form of an enzyme whose paper
#: also measured the nonsulfated form.
SULFATED_FORM = "the sulfated form of the enzyme"

#: Labels saying what was in the assay, not what the protein was. The enzyme
#: can be the native one, so its note says that instead (`construct_sentence`),
#: and a preference reads the two apart (`altered_protein`, `altered_assay`).
ASSAY_LABELS = frozenset({
    "an assay with a cosolvent or denaturant added", "an assay with a compound added",
    "an assay with a surfactant or ionic liquid added", "a solvent-isotope assay (in D2O)",
    "the enzyme with another protein present", "the enzyme inside permeabilised cells"})

#: Labels a preference puts after a plain row, for which the row may still be
#: the enzyme itself, so a row of one is carried with its note when it is all
#: there is (ADR 0184). Trypsin is secreted sulfated; "cleaved" is the active
#: form of a zymogen; a refolded enzyme has the native sequence; the enzyme of
#: a treated animal or plant is that organism's own; "nucleotide binding domain
#: 1" can be one site of the whole protein.
MAY_BE_THE_ENZYME = frozenset({
    SULFATED_FORM, "a modification state of the enzyme", "a refolded preparation",
    "the enzyme of animals treated in vivo",
    "the enzyme of an organism under an experimental treatment",
    "a named domain of the enzyme", "a named subtype of the enzyme"})

_CONSTRUCTS = (
    (re.compile(r"\bchimer(?:a|ic)\w*|\bdomain[- ]swap\w*|\b\w+dom-\w+", re.IGNORECASE),
     "a chimeric construct"),
    (re.compile(r"\b(?:[NC]|carboxyl|amino)-?(?:terminal\s+)?(?:half|domain)\b|\b[NC]dom\b|\b(?:isolated|catalytic|catalyctic|single)"
                r"\s+domain\b|\bdomain\s+(?:construct|only)\b"
                # "isolated NBD1/NBD2 mixture", "the NBF1+R segment" (human
                # CFTR, EC 5.6.1.6): fragments whose Km for ATP is 80 times
                # below the full-length protein's, read as the native enzyme.
                r"|\bisolated\s+NB[DF]\d|\bNB[DF]\d(?:\+R)?\s+(?:segment|fragment|domain)\b", re.IGNORECASE),
     "an isolated domain"),
    # "pH 7.5, nucleotide binding domain 1 and 2" (the same page, ref 656248):
    # whether as a fragment or as one site of the whole, it does not say.
    (re.compile(r"(?:^|(?<=[,;]\s))nucleotide[- ]binding\s+(?:domain|fold)s?\s+\d(?:\s+and\s+\d)?(?=\s*(?:[,;]|$))",
                re.IGNORECASE),
     "a named domain of the enzyme"),
    # "wild-type lacking C-terminal 40 amino acids" (EC 7.1.2.1, ref 688065)
    # and "catalytically active 51 kDa C fragment of hexokinase" (EC 2.7.1.1,
    # ref 640236) are truncations too, and were read as the whole enzyme.
    (re.compile(r"\b[NC]-terminal\b[^,;]{0,30}\b(?:addition|extension|deletion|truncation)\b|\btruncat\w+|\bdeletion\s+(?:mutant|construct|variant)\b"
                r"|\black(?:s|ing)\b[^,;]{0,40}\b(?:residues|amino\s+acids|terminus|the\s+[NC][- ]terminal)\b"
                r"|\b\d+(?:\.\d+)?\s*kDa\s+(?:[NC]\s+|[NC][- ](?:terminal\s+)?)?fragment\b"
                r"|\b[NC][- ]terminal\s+fragment\b|\bproteolytic\s+fragment\b", re.IGNORECASE),
     "a truncated or extended construct"),
    # "recombinant wild-type enzyme in fusion with Aga2" (glucose oxidase,
    # ref 743744): yeast surface display, the enzyme tethered to a protein.
    # "recombinant wild-type enzyme in fusion with Aga2" (glucose oxidase,
    # ref 743744): yeast surface display, the enzyme tethered to a protein.
    # "GST fusion UMP-CMP kinase" (human CMPK1/UMP-CMP kinase, EC 2.7.4.14,
    # ref 645162): the partner named BEFORE the word, with the enzyme's own
    # name after it, so none of the other forms reached it and four of the
    # first held-out benchmark's eleven tagged answers carried no note at all
    # (ADR 0183). It is chosen as the native row over a His-tagged one.
    (re.compile(r"\bfusion\s+(?:protein|enzyme|construct)\b|\bfused\s+(?:to|with)\b"
                r"|\b(?:GST|MBP|His\d*|FLAG|Strep|SUMO|GFP|CBD|thioredoxin|Trx|NusA"
                r"|glutathione\s+S-transferase"
                r"|maltose[- ]binding\s+protein)[- ]?(?:fusion|fused)\b" + _NOT_A_SUBSTRATE +
                r"|\bin\s+fusion\s+with\b|\bfusion\s+with\b|\bsurface[- ]displayed\b", re.IGNORECASE),
     "a fusion construct"),
    # "in complex with monomer from Trypanosoma cruzi, pH 7.4, 25°C"
    # (triosephosphate isomerase, T. brucei, ref 682787, beside the same
    # paper's "wild-type, pH 7.4, 25°C"): an interspecies heterodimer, carried
    # as T. brucei TIM in the review of the second round (2026-11-12). A
    # complex with a ligand or a regulatory protein is not one.
    # A complex with the enzyme's OWN other subunit is the holoenzyme, so a
    # subunit must be named as another protein's (review of ADR 0184).
    (re.compile(r"\bin\s+complex\s+with\s+(?:an?\s+|the\s+)?(?:intact\s+|wild[- ]type\s+"
                r"|mutant\s+\S+\s+(?:of\s+)?)?monomers?\b"
                r"|\bin\s+complex\s+with\s+(?:an?\s+|the\s+)?(?:intact\s+|wild[- ]type\s+"
                r"|mutant\s+\S+\s+(?:of\s+)?)?(?:subunit|protomer)s?\s+(?:of|from)\s+[A-Z][a-z]+\s+[a-z]+\b"
                r"|\bin\s+complex\s+with\s+(?:an?\s+|the\s+)?(?:mutant\s+\S+\s+)?of\s+"
                r"[A-Z][a-z]+\s+[a-z]+\b|\bhybrid\s+(?:enzyme|dimer|tetramer|protein)\b"
                r"|\b(?:interspecies|hybrid)\s+heterodimer\b", re.IGNORECASE),
     "a hybrid enzyme (subunits of two proteins)"),
    (re.compile(r"\bimmobi(?:li[sz]|iz)ed\b|\bimmobili[sz]ation\b|\bcross[- ]?linked\s+"
                r"(?:enzyme|crystal|aggregate)", re.IGNORECASE),
     "an immobilised enzyme"),
    (re.compile(r"\b[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-modified\b|\bchemically\s+modified\b"
                # "S-nitrosoglutathione treated enzyme" (EC 1.11 series).
                r"|(?<!non-)(?<!non )(?<!not )\b" + _CONTROL + r"[A-Za-z][\w-]*[- ]treated\s+(?:enzyme|protein)\b"
                + _NOT_A_SUBSTRATE +
                r"|\bmodified\s+enzyme\b|\bpegylat\w+|\bglycated\b"
                # enzyme_preparation.classify already calls these modified;
                # altered_enzyme did not, so the two readers disagreed. Its
                # "attachment of polyethylene glycol side chains" is left to
                # classify alone: the AChE row saying that attachment does not
                # alter the Km value is the native enzyme's Km (ADR 0092).
                r"|\b(?:acetylated|biotinylated|carbamylated|succinylated|nitrated|methylated"
                r"|maleylated|citraconylated)\s+(?:wild[- ]type\s+|recombinant\s+)?(?:enzyme|protein)\b"
                r"|\b[\w-]+[- ]label(?:l?ed)\s+(?:enzyme|protein)\b"
                # "enzyme with O-carboxymethyl-poly-beta-cyclodextrin attached
                # to surface" (bovine trypsin and BAEE, ref 668032, beside its
                # "wild-type" row): a polymer conjugate.
                r"|\battached\s+to\s+(?:the\s+)?(?:enzyme\s+|protein\s+)?surface\b"
                # The enzyme conjugated, not a substrate: "glycine-conjugated
                # bile acid" and "bile acids conjugated to taurine" are
                # substrates (review, 2026-11-12).
                r"|\b(?:enzyme|protein)\s+(?:was\s+|is\s+)?conjugated\s+(?:to|with)\b"
                r"|\b(?:enzyme|protein)[- ]conjugates?\b"
                r"|\bgrafted\s+(?:to|onto|with)\b|\bencapsulated\b|\bentrapped\b",
                re.IGNORECASE),
     "a chemically modified enzyme"),
    # "human serum albumin-bound enzyme, pH 5.2, 37°C" (hen lysozyme, ref
    # 718362, beside the same paper's "free enzyme"): the enzyme bound to a
    # carrier protein or surface (third round's review).
    (re.compile(r"\b[\w-]*albumin[- ]bound\b|\b(?:antibody|heparin|matrix|bead|resin|support|surface"
                r"|nanoparticle|polymer|chitosan|silica)s?-bound\b"
                r"|\b(?:enzyme|protein)\s+(?:was\s+|is\s+)?adsorbed\s+(?:to|on|onto)\b"
                r"|\bbound\s+to\s+(?:\w+\s+){0,2}(?:albumin|nanoparticles?"
                r"|beads?|resin|support|matrix)\b", re.IGNORECASE),
     "an enzyme bound to a carrier"),
    # "uncleaved enzyme, nonsulfated" (human trypsin-2, ref 772843: four
    # rows, cleaved or not by autolysis, sulfated or not), beside the same
    # compound's "wild type enzyme" rows (refs 678332, 682760): a paper's
    # series over modification states, not the enzyme as isolated.
    # "Uncleaved" and "nonsulfated" are the intact, unmodified enzyme, not a
    # modification of it: ref 772843's "uncleaved enzyme, nonsulfated" pair
    # (0.0361 mM / 154 1/s) is the native enzyme's, and plain "trypsin" was
    # modelled on the mesotrypsin paper instead (sixth round, R5A2-04).
    (re.compile(r"\bcleaved\s+(?:enzyme|form|protein)\b"
                r"|\bautolys(?:ed|is)\s+(?:enzyme|form)\b", re.IGNORECASE),
     "a modification state of the enzyme"),
    # The sulfated row is passed over for the same paper's nonsulfated row,
    # and is NOT called an alteration of a "native" enzyme: human trypsin as
    # the pancreas secretes it is sulfated on Tyr154, and the nonsulfated
    # form is the recombinant one. The label says which form the row is and
    # nothing about which is native (sixth round's polish, R6A1-02).
    (re.compile(r"(?<!non-)(?<!un-)\b(?:de-?)?sulfated\b(?!\s+(?!enzyme\b|form\b|protein\b)[A-Za-z])",
                re.IGNORECASE),
     SULFATED_FORM),
    (re.compile(rf"\b\d+(?:\.\d+)?\s*%\s*(?:\(?[vw]/[vw]\)?\s*)?(?:{_COSOLVENTS})\b"
                rf"|\b\d+(?:\.\d+)?\s*M\s+(?:urea|guanidin\w*)\b", re.IGNORECASE),
     "an assay with a cosolvent or denaturant added"),
    # "addition of aluminium lactate during measurement of activity" (mouse
    # AChE, ref 650742, beside plain native rows): a compound added to the
    # assay, an apparent constant (fifth round of the real-values review).
    (re.compile(r"\b(?:addition|presence)\s+of\s+[^,;]{1,60}?\s+(?:during|in)\s+(?:the\s+)?"
                r"(?:measurement|assay|activity\s+(?:measurement|assay)|reaction\s+mixture)\b"
                r"|\b[^,;\s]+\s+added\s+(?:during|to)\s+(?:the\s+)?(?:measurement|assay)\b"
                # "post-translational activation of human cDNA-expressed PAH,
                # activator: H2O2 (0.1 mM)" (human phenylalanine hydroxylase,
                # ref 713593: twelve rows, one per activator). An ion named as
                # the activator is the assay's cofactor, not a treatment.
                r"|\bactivator:\s+(?!(?:Mg|Mn|Ca|Zn|Co|Fe|Ni|Cu|K|Na)(?:\d?[+-]|\(II\))?(?![A-Za-z]))[A-Za-z0-9(][^,;]{0,40}",
                re.IGNORECASE),
     "an assay with a compound added"),
    # "Co-ADH", "Cu-ADH" (yeast ADH, ref 655741): the zinc enzyme with its
    # metal replaced, counted among native rows (fifth round's review).
    # Only a STATED substitution, or the ADH series the label was written
    # for. A bare metal prefix is often the native cofactor: "Cu-NIR" and
    # "Cu-SOD" are copper enzymes as found (review of ADR 0184).
    (re.compile(r"\b(?:Co|Cu|Cd|Ni|Hg)(?:\(II\)|2\+)?-(?:substituted\s+)?ADH\b"
                r"|\b(?:Co|Cu|Cd|Ni|Hg)(?:\(II\)|2\+)?-substituted\b"
                r"|\b(?:metal|cobalt|copper|cadmium|nickel|apo)[- ]substituted\b"
                r"|\b(?:cobalt|copper|cadmium|nickel)[- ]reconstituted\b", 0),
     "a metal-substituted enzyme"),
    # "after treatment with NaCl for 3 months" (the same paper): the enzyme
    # of animals treated in vivo, not the native enzyme.
    (re.compile(r"\bafter\s+(?:in\s+vivo\s+)?treatment\s+(?:of\s+(?:the\s+)?(?:animals|mice|rats)\s+)?"
                r"with\s+[^,;]{1,60}?\s+for\s+\d+\s*(?:days?|weeks?|months?)\b"
                r"|\b(?:animals|mice|rats)\s+(?:were\s+)?treated\s+with\b", re.IGNORECASE),
     "the enzyme of animals treated in vivo"),
    # "enzyme purified from plants exposed to simulated acid rain" (EC
    # 7.1.2.1): the enzyme of a stressed organism, returned without a word.
    (re.compile(r"\b(?:plants?|seedlings?|cells?|leaves|roots|animals|mice|rats|cultures?)\s+"
                r"(?:were\s+)?(?:exposed|subjected)\s+to\b", re.IGNORECASE),
     "the enzyme of an organism under an experimental treatment"),
    # "enzyme in situ, toluene-treated cells" (EC 4.2.1.30): assayed inside
    # cells whose membrane was opened, not as the isolated enzyme.
    (re.compile(r"(?<!non-)(?<!not )\b(?:toluene|detergent|digitonin|saponin|Triton(?:\s*X-?\d+)?)[- ]treated\s+cells\b"
                r"|(?<!non-)(?<!not )\bpermeabili[sz]ed\s+(?:\w+\s+){0,2}cells\b", re.IGNORECASE),
     "the enzyme inside permeabilised cells"),
    # "catalytic alliinase-specific variable domain of the heavy chain of a
    # heavy-chain antibody" (EC 4.4.1.4): BRENDA files a catalytic antibody
    # beside the enzyme it imitates.
    (re.compile(r"\bcatalytic\s+(?:monoclonal\s+|polyclonal\s+)?antibod(?:y|ies)\b|\babzymes?\b"
                r"|\bvariable\s+domain\b[^,;]{0,60}\bantibod(?:y|ies)\b", re.IGNORECASE),
     "a catalytic antibody"),
    # "wild-type Dicer-2 in presence of protein R2D2 at equimolar level"
    # (EC 3.1.26.3): the enzyme with a partner protein, not the enzyme alone.
    (re.compile(r"\b(?:in\s+(?:the\s+)?)?presence\s+of\s+(?:\S+\s+){0,2}?(?:partner\s+|accessory\s+"
                r"|regulatory\s+|binding\s+)?protein\s+[A-Z][A-Za-z0-9-]*\d[A-Za-z0-9-]*\b"),
     "the enzyme with another protein present"),
    # "recombinant His12-tagged wild type enzyme" (Streptomyces xylose
    # isomerase, ref 728730) beside the same paper's "native wild type
    # enzyme", whose kcat is 7-fold higher: a tagged construct (fifth
    # round, R5V1-12).
    # "His-taggged" (sic; human CES1, ref 752090) is a tag too: BRENDA's
    # typos are read, not trusted to miss (sixth round, NEW-08).
    # "N-terminal polyhistidine tag" (EC 1.13.12.22) and "C-term tagged
    # enzyme" (EC 1.1.1.200) are tags too, and were returned with no word of it.
    # Any named tag, not only the common six: "GFP-tagged", "StrepII-tagged",
    # "Myc-tagged", "epitope-tagged" were returned with no word of it, so
    # whether a tagged row was refused depended on which tag it carried
    # (the adversarial review of this ADR, 2026-12-26).
    (re.compile(r"\b(?:poly-?|hexa-?|deca-?|\d+x?-?)?(?:His|histidine|GST|MBP|FLAG|Strep|SUMO)"
                r"\)?(?:x?\d+)?[- ]?(?:tag+(?:g*ed)?)\b" + TAG_IS_GONE +
                r"|\b(?!un|non|not|no|double|single|dual|without)[A-Za-z][\w]{1,14}(?:-[A-Za-z]\w*)?"
                r"[- ]tag+(?:g*ed)?\b" + TAG_IS_GONE +
                r"|\b(?:affinity|epitope|peptide|protein)[- ]tag+(?:g*ed)?\b" + TAG_IS_GONE +
                # "isoenzyme His-SULT2B1a" (human SULT2B1, ref 645739): the
                # tag, then the gene's name in capitals.
                r"|(?-i:\bHis\d{0,2}-[A-Z]{2,}\w*)" +
                r"|\b[NC]-?term(?:inal(?:ly)?|inus)?\.?[- ]+(?:[\w()-]+[- ])?tag(?:s|g*ed)?\b" + TAG_IS_GONE +
                # "Sf/YCF1-His vesicles" (EC 7.2.2.2): the gene's name, then the tag.
                # Capitals only: "Arg8-His9" is a peptide.
                r"|(?<!substrate )(?<!peptide )(?-i:\b[A-Z]{2,5}\d{1,3}-His\d{0,2}\b)(?!-)"
                # "tagged at the N-terminus": the end named after the word
                # (ADR 0183, the first held-out benchmark's unread forms).
                r"|(?<!un)\btag+(?:g*ed)?\s+at\s+(?:the\s+)?[NC]-?term\w*" + TAG_IS_GONE,
                re.IGNORECASE),
     "a tagged construct"),
    # "recombinant refolded His-taggged wild-type enzyme" (CES1, ref 752090):
    # an enzyme refolded from inclusion bodies is a preparation of its own,
    # beside a paper's native or untagged rows (sixth round, NEW-08).
    (re.compile(r"\b(?:re-?folded|renatured)\b", re.IGNORECASE),
     "a refolded preparation"),
    # "in D2O, 24 mM imidazole buffer" (Streptomyces xylose isomerase, ref
    # 726953): a solvent-isotope experiment, carried over the native H2O
    # row of ref 728730 and never named (sixth round, NEW-10).
    (re.compile(r"\b(?:in|with)\s+(?:\d+(?:\.\d+)?\s*%\s*)?D2O\b|\bD2O[- ](?:buffer|solution)\b"
                r"|\bdeuterium\s+oxide\b|\bheavy\s+water\b|\bdeuterated\s+(?:buffer|solvent|water)\b",
                re.IGNORECASE),
     "a solvent-isotope assay (in D2O)"),
    # "presence of 2 mM cetyltrimethylammonium bromide, 0.1 M
    # 1-butyl-4-methylpyridinium chloride" (bovine chymotrypsin, ref 731678):
    # a surfactant and an ionic liquid in the assay, every row of the paper,
    # carried as chymotrypsin's own Km (sixth round, VR2-01).
    (re.compile(r"\b(?:presence|addition)\s+of\s+(?:\d+(?:\.\d+)?\s*(?:[mµu]?M|%)\s*"
                r"(?:\(?[vw]/[vw]\)?\s*)?)?(?:" + _SURFACTANTS + r")"
                r"|\b\d+(?:\.\d+)?\s*(?:[mµu]?M|%)\s*(?:\(?[vw]/[vw]\)?\s*)?(?:" + _IONIC_LIQUIDS + r")"
                r"|\bin\s+(?:an?\s+|the\s+)?ionic\s+liquids?\b"
                # "50 mM Tris-HCl, 0.2% octyl-beta-D-glucopyranoside" (EC
                # 5.1.99.4), "purified enzyme in amphipol" (5.6.1.6),
                # "amphiphilic system" (1.14.18.2): the surfactant as one item
                # of the conditions, with no "presence of" (second held-out
                # benchmark, 2026-12-26).
                # "0%" is the control. A molar amount is read for the ones no
                # enzyme here has as its substrate (cholate and SDS can be).
                r"|(?<![\d.])(?!0+(?:\.0*)?\s*%)\d+(?:\.\d+)?\s*%\s*(?:\(?[vw]/[vw]\)?\s*)?(?:" + _SURFACTANTS + r")"
                r"|(?<![\d.])(?!0+(?:\.0*)?\s*[mµu]?M)\d+(?:\.\d+)?\s*[mµu]?M\s+(?:CHAPSO?\b|DDM\b|Triton\s*X-?\d+|Tween[- ]?\d+|Brij[- ]?\d+)"
                r"|\bin\s+(?:Triton\s*X-?\d+|deoxycholate|cholate|CHAPSO?)/\w+"
                r"|\bin\s+(?:an?\s+)?amphipols?\b|\bamphiphilic\s+system\b"
                r"|\bin\s+[^,;]{0,60}\bdetergent\s+micelles\b", re.IGNORECASE),
     "an assay with a surfactant or ionic liquid added"),
    # "subtype B" of HIV-1 protease is a natural enzyme; the one from a
    # "drug-resistant" isolate carries the mutations that made it so.
    # It must qualify the ENZYME. "enzyme from a multidrug-resistant
    # Staphylococcus aureus" is a strain's resistance, which usually lies in
    # another gene (review of ADR 0184).
    (re.compile(r"\b(?:multi)?drug[- ]resistant\s+(?:(?:clinical\s+|viral\s+)?"
                r"(?:enzyme|protease|variant|mutant|isolate|strain\s+enzyme|form)\b"
                r"|(?:HIV|HBV|HCV|influenza|M\.|Mycobacterium)\b)"
                r"|\b(?:enzyme|protease|variant)\s+(?:of|from)\s+(?:a\s+)?(?:multi)?drug[- ]resistant\s+"
                r"(?:variant|mutant|isolate)\b", re.IGNORECASE),
     "a drug-resistant variant of the enzyme"),
    (re.compile(r"\bsubtype\s+[A-Z0-9]{1,3}\b|\bclade\s+[A-Z]\b", re.IGNORECASE),
     "a named subtype of the enzyme"),
)


#: "gallic 0.02 g/l", "free SO2 25 mg/l", "ethanol 12%": a named addition and
#: its dose, as one clause of a commentary.
_DOSED = re.compile(
    r"(?:^|[,;]\s*)(?P<name>[A-Za-z][A-Za-z0-9 ()+-]{1,30}?)\s+(?P<dose>\d+(?:\.\d+)?)\s*"
    r"(?P<unit>g/l|mg/l|mg/ml|µg/ml|ug/ml|%|mM|µM|uM|nM)(?=\s*(?:,|;|$))", re.IGNORECASE)
_NOT_AN_ADDITIVE = re.compile(r"^(?:at|ph|and|with|in|of|to|approx\w*|about)$", re.IGNORECASE)


def dosed_additives(commentary: Optional[str]) -> dict:
    """{name (lower case): dose} for each clause of a commentary that is a
    named addition and its amount ("gallic 0.02 g/l", "ethanol 0%").

    Pineapple stem bromelain, BRENDA ref 717695: a study of wine components
    as inhibitors, with rows "gallic 0.02 g/l", "free SO2 25 mg/l", "skin
    0.99 g/l" beside its controls "without gallic", "without free SO2",
    "ethanol 0%". The dosed rows were counted as the enzyme's own, and the
    pair carried was the one with gallic acid added (sixth round's polish,
    R6V1-08). A dose alone decides nothing: `fallback_logic._added_compounds`
    reads a dosed row as a treated arm only when the same paper has the
    control without that addition."""
    out = {}
    for m in _DOSED.finditer(commentary or ""):
        name = " ".join(m.group("name").split())
        if _NOT_AN_ADDITIVE.match(name):
            continue
        out[name.lower()] = float(m.group("dose"))
    return out


#: "8-HETE formation", "formation of 5-HPETE": the row followed one product.
_ONE_PRODUCT = re.compile(
    r"(?<![A-Za-z0-9])(?P<a>[A-Za-z0-9][A-Za-z0-9(),'-]{2,40})\s+formation\b"
    r"|\bformation\s+of\s+(?P<b>[A-Za-z0-9][A-Za-z0-9(),'-]{2,40})")
_NOT_A_PRODUCT = re.compile(r"^(?:product|products|complex|the|for|during|by|and|of|rate|bond|dimer"
                            r"|aggregate|intermediate|adduct)$", re.IGNORECASE)


def one_product_formed(commentary: Optional[str]) -> Optional[str]:
    """The one product a row says it followed ("8-HETE" for "HPLC analysis,
    8-HETE formation"), or None. An enzyme that makes several products has a
    turnover into each, and none of them is its kcat."""
    for m in _ONE_PRODUCT.finditer(commentary or ""):
        name = m.group("a") or m.group("b")
        name = (name or "").rstrip(",'(")
        if name and not _NOT_A_PRODUCT.match(name):
            return name
    return None


def construct_of(commentary: Optional[str]) -> Optional[str]:
    """What non-native form of the enzyme, or what added cosolvent, the row
    names, with the words that say so: "an isolated domain ('C-domain')".
    None for a row naming none. The protein before the assay, when a row names
    both. A mention after "without" / "absence of" ("without addition of
    methanol") is the control, not the construct."""
    return altered_protein(commentary) or altered_assay(commentary)


def altered_protein(commentary: Optional[str]) -> Optional[str]:
    """`construct_of`, for alterations of the protein alone."""
    return _first_construct(commentary, assay=False)


def altered_assay(commentary: Optional[str]) -> Optional[str]:
    """`construct_of`, for what the assay had in it alone. Kept apart from the
    protein: every row of one paper on EC 5.1.99.4 is in octyl glucoside, and
    counted together with the tag, the detergent made its His-tagged row
    (358 1/s) as good as its untagged one (450 1/s)."""
    return _first_construct(commentary, assay=True)


def construct_sentence(commentary: Optional[str]) -> Optional[str]:
    """What a report says beside a value whose row names a construct or an
    altered assay. A detergent in the buffer does not make the enzyme another
    one, so only an altered protein is called "not the native enzyme"."""
    protein, assay = altered_protein(commentary), altered_assay(commentary)
    if not protein and not assay:
        return None
    if not protein:
        return f"the row measured {assay}, and the constant can differ without that"
    return (f"the row measured {protein}, not the native enzyme"
            + (f", in {assay}" if assay and assay.startswith("an assay") else ""))


#: "variant I22/S175" (human methionine synthase reductase, EC 1.16.1.8) is a
#: natural polymorphism; "enzyme variant D9" (Aspergillus niger monoamine
#: oxidase, ref 764280) is an evolved mutant. The commentary does not say which
#: it is, so neither does the note. A splice variant is an isoform, and a
#: deletion variant a construct, read elsewhere.
_NAMED_VARIANT = re.compile(
    r"(?<!splice )(?<!splicing )(?<!deletion )\bvariant\s+"
    r"[ACDEFGHIKLMNPQRSTVWY]\d{1,4}(?:/[ACDEFGHIKLMNPQRSTVWY]\d{1,4})*\b(?!-)")


def named_variant(commentary: Optional[str]) -> Optional[str]:
    """"variant I22/S175" for a row naming a variant by residue and position
    with no replacement, or None."""
    m = _NAMED_VARIANT.search(commentary or "")
    return m.group(0) if m else None


def named_variant_sentence(commentary: Optional[str]) -> Optional[str]:
    """What a report says beside such a row's value."""
    name = named_variant(commentary)
    return name and (f"the row measured one named variant of the enzyme ({name!r}); BRENDA does not say "
                     "whether it is natural or engineered, and other forms can differ")


def altered_enzyme(commentary: Optional[str], variants: bool = False) -> Optional[str]:
    """Why a row measured something other than the enzyme as found ("a tagged
    construct ('His-tagged')", "variant I22/S175"), or None: what the resolver
    refuses to carry unless told `allow_altered` (ADR 0184). Narrower than
    `altered_protein`, which also ranks `MAY_BE_THE_ENZYME`. With `variants`
    (mutants asked for or allowed), a named variant is not a reason."""
    return (_first_construct(commentary, assay=False, skip=MAY_BE_THE_ENZYME)
            or (None if variants else named_variant(commentary)))


#: "wild type enzyme and histidine-tagged enzyme" (Arabidopsis H+-ATPase, EC
#: 7.1.2.1, ref 246931): one value given for both, so it is the plain enzyme's
#: too. "wild-type and mutant His-tagged enzyme" is not this: both are tagged.
#: Labels for which an absent or removed partner means the plain enzyme.
_DETACHABLE = ("a tagged construct", "a fusion construct", "an enzyme bound to a carrier",
               "an immobilised enzyme")
#: "with GST-tagged c-Jun as substrate", "in the presence of His-tagged cyclin
#: A": the tag is on something else. One real row says only "His-tagged
#: substrate" (EC 2.4.1.68, ref 441442).
_OF_ANOTHER_PROTEIN = re.compile(r"\bsubstrates?\b|\bcosubstrates?\b|\bacceptors?\b|\bdonors?\b",
                                 re.IGNORECASE)
_PARTNER_FIRST = re.compile(r"\b(?:in\s+the\s+presence\s+of|presence\s+of|with|using|plus|and)\s+$",
                            re.IGNORECASE)
#: What follows the label when the tagged or truncated thing is a partner
#: protein rather than the enzyme: a protein's name, capitalised or one of
#: these nouns. "with a His-tag at the C-terminus" is the enzyme's own.
_ANOTHER_PROTEINS_NAME = re.compile(
    r"^[- ]?(?:[A-Z][\w-]*|(?:co)?substrates?|peptides?|cyclins?|ubiquitins?|partners?"
    r"|antibod(?:y|ies)|inhibitors?|activators?|acceptors?|donors?)\b")
#: The partner named as no longer attached, after the label: "GST fusion
#: protein cleaved with thrombin".
_GONE_AFTER = re.compile(r"^[- ,]?\s*(?:\w+\s+){0,2}?(?:was\s+|is\s+|has\s+been\s+)?"
                         r"(?:\w+ly\s+)?(?:removed|cleaved|cut\s+off|deleted)\b", re.IGNORECASE)


def _clause_around(text: str, start: int, end: int) -> str:
    left = max(text.rfind(",", 0, start), text.rfind(";", 0, start)) + 1
    right = min((i for i in (text.find(",", end), text.find(";", end)) if i != -1), default=len(text))
    return text[left:right]


_AND_THE_PLAIN_ENZYME = re.compile(
    r"\b(?:(?:wild[- ]?type|native|free|untagged)\s+(?:enzyme|protein|form)|untagged|tag-free)\s+and\s+"
    r"(?:(?:the|a|an|recombinant|[NC]-terminal(?:ly)?)\s+)*$", re.IGNORECASE)


def _first_construct(commentary: Optional[str], assay: bool,
                     skip: frozenset = frozenset()) -> Optional[str]:
    text = commentary or ""
    for pattern, what in _CONSTRUCTS:
        if (what in ASSAY_LABELS) != assay or what in skip:
            continue
        for m in pattern.finditer(text):
            before = text[max(0, m.start() - 40):m.start()]
            if _NEGATED.search(before) or _NOT_THIS.search(before) or _AND_THE_PLAIN_ENZYME.search(before):
                continue
            if what in _DETACHABLE and (_TAKEN_OFF.search(before) or _ABSENT.search(before)):
                continue
            clause = _clause_around(text, m.start(), m.end())
            after = clause[clause.find(m.group(0)) + len(m.group(0)):]
            if what in _DETACHABLE and (_GONE_AFTER.search(after) or _TAG_REMOVED_LATER.search(text)):
                continue
            if not assay and (_OF_ANOTHER_PROTEIN.search(after)
                              or (_PARTNER_FIRST.search(before) and _ANOTHER_PROTEINS_NAME.search(after))):
                continue
            return f"{what} ({m.group(0).strip()!r})"
    return None


_PHOSPHO_STATE = re.compile(
    r"\b(?P<no>not\s+|un[- ]?|non[- ]?|de[- ]?)?(?:hyper|auto)?phosphorylated\s+"
    r"(?:(?:wild[- ]type|recombinant|native)\s+)?(?:enzyme|kinase|form\s+of\s+the\s+(?:enzyme|kinase))\b"
    + _NOT_A_SUBSTRATE, re.IGNORECASE)


def phosphorylation_state(commentary: Optional[str]) -> Optional[str]:
    """"phosphorylated" or "unphosphorylated" when the row says which form of
    the enzyme it measured, else None. Said, never preferred: neither is "the
    native enzyme". RNase III is isolated without the phosphate (EC 3.1.26.3),
    and a protein kinase is often active only with it, so setting the
    phosphorylated row aside carried a kinase's dead form."""
    m = _PHOSPHO_STATE.search(commentary or "")
    return None if not m else "unphosphorylated" if m.group("no") else "phosphorylated"


#: A value computed, not measured: "predicted Ki value" (zanamivir and
#: influenza neuraminidase, ref 699433, 0.000133 mM beside measured rows
#: 1000-fold lower, counted as a literature value; fifth round's review).
_PREDICTED = re.compile(
    r"\b(?:predicted|(?:calculated|computed|estimated)\s+(?:by|from|with)\s+(?:molecular\s+)?"
    r"(?:docking|modell?ing|simulations?)|in\s+silico|docking|molecular\s+dynamics|QSAR)\b",
    re.IGNORECASE)


def predicted(commentary: Optional[str]) -> Optional[str]:
    """The words saying a row's value was computed rather than measured
    ("predicted Ki value", "docking"), or None. A kcat "calculated" from a
    measured Vmax is a measurement, and is not read as one."""
    m = _PREDICTED.search(commentary or "")
    return m.group(0) if m else None


# -- Ions --------------------------------------------------------------------------

_ION = re.compile(
    r"^(?:\(?NH4\)?\d?\+?|[A-Z][a-z]?\d?[+-]|[A-Z][a-z]?\d*\+{1,3}|[A-Z][a-z]?(?:Cl|Br|I|F)\d?"
    r"|[A-Z][a-z]?\d?\(?(?:SO4|NO3|PO4|CO3|OAc|acetate)\)?\d?|\(NH4\)2SO4|NH4Cl"
    r"|(?:potassium|sodium|lithium|rubidium|caesium|cesium|ammonium|magnesium|manganese|calcium"
    r"|zinc|cobalt|nickel|iron|copper)(?:\s+(?:ions?|chloride|sulfate|acetate|nitrate))?)$",
    re.IGNORECASE,
)


#: A salt whose cation is a stand-in for an activating one: thrombin's
#: Na+-free slow form is measured in choline chloride at the ionic strength
#: of the NaCl rows (BRENDA ref 709074). A row naming one is the paper's
#: minus-cation control.
_CATION_STAND_IN = re.compile(
    r"\b(?:choline|tetramethylammonium|tetraethylammonium|tetrabutylammonium|TMA|"
    r"N-methyl-D-glucamine)\s*(?:chloride|Cl|acetate|bromide)?\b", re.IGNORECASE)


def cation_stand_in(commentary: Optional[str]) -> Optional[str]:
    """The stand-in salt a row was measured in, or None."""
    m = _CATION_STAND_IN.search(commentary or "")
    return m.group(0) if m else None


def is_ion(compound: Optional[str]) -> bool:
    """A metal or inorganic ion, or its simple salt: K+, Mg2+, NaCl, MgCl2,
    (NH4)2SO4, potassium. These are cofactors and activators (K+ for pyruvate
    kinase, Na+ for thrombin's fast form, Zn2+ for carbonic anhydrase); a row
    measured without one is a minus-activator control, never the enzyme's
    physiological constant."""
    return bool(compound and _ION.match(compound.strip()))


# -- Isoform from the UniProt column ----------------------------------------------

_ACCESSION = re.compile(r"\b(?:[OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9](?:[A-Z][A-Z0-9]{2}[0-9]){1,2})\b")


def accessions(cell: Optional[str]) -> tuple:
    """The UniProt accessions a row's own accession cell lists, in order."""
    return tuple(dict.fromkeys(_ACCESSION.findall(cell or "")))


@functools.lru_cache(maxsize=512)
def _labels_of_ec(ec: str) -> tuple:
    """((accession, label, organism code), ...) the enzyme index files under
    `ec`, or () where the caterva package (and its index) is not importable."""
    try:
        from caterva.enzymes.index import load_index
    except ImportError:
        return ()
    try:
        entry = load_index().get(ec)
    except Exception:  # an index that cannot be read names nothing
        return ()
    if entry is None:
        return ()
    return tuple((p.accession, p.label, code)
                 for code, proteins in entry.proteins.items() for p in proteins)


def isoforms_of_accessions(ec: Optional[str], cell: Optional[str]) -> tuple:
    """The gene symbols (as the enzyme index labels them) of the proteins a
    row's own UniProt cell names under `ec`, or () when any accession is not
    one the index files under that EC (then the column cannot say which
    protein the row measured) or the cell names none.

    P35557 under EC 2.7.1.1 is ("GCK",); "P20815,Q9HB55" under 1.14.14.1 is
    ("CYP3A5", "CYP3A43")."""
    found = accessions(cell)
    if not ec or not found:
        return ()
    labels = {acc: label for acc, label, _ in _labels_of_ec(ec)}
    if not all(a in labels for a in found):
        return ()
    return tuple(dict.fromkeys(labels[a] for a in found))


def sole_protein(ec: Optional[str], organism: Optional[str]) -> Optional[str]:
    """The gene symbol of the one protein the enzyme index files under `ec`
    in `organism`, or None when it files none or several (or the index is
    not importable).

    "isoform CELA1, at pH 8.0 and 22°C" (pig pancreatic elastase, ref
    754151) names CELA1, the only pig protein of EC 3.4.21.36: the row is
    the enzyme, not an isozyme of it, and was withheld as "a named isozyme"
    while 4-nitrophenyl acetate's esterase rows were modelled (fourth round
    of the real-values review)."""
    if not ec or not organism:
        return None
    try:
        from caterva.enzymes.index import load_index, organism_code
    except ImportError:  # pragma: no cover - the flat layout
        return None
    code = organism_code(organism)
    entry = load_index().get(ec) if code else None
    proteins = (entry.proteins.get(code, ()) if entry else ())
    return proteins[0].symbol if len(proteins) == 1 else None


def is_sole_protein(ec: Optional[str], organism: Optional[str], reading: Optional[str]) -> bool:
    """Whether an isoform `reading` names the only protein of `ec` in
    `organism` (`sole_protein`), by the isoform reader's comparison."""
    sole = sole_protein(ec, organism)
    if not (sole and reading):
        return False
    try:
        from caterva.bind.core import same_isoform
    except ImportError:  # pragma: no cover
        return False
    return same_isoform(reading, sole)


def proteins_in_organism_of(ec: Optional[str], cell: Optional[str]) -> int:
    """How many proteins the index files under `ec` in the organism of the
    row's first accession: a row naming GCK is worth naming when the EC is
    five human proteins."""
    found = accessions(cell)
    if not ec or not found:
        return 0
    entries = _labels_of_ec(ec)
    code = next((c for acc, _, c in entries if acc == found[0]), None)
    return sum(1 for _, _, c in entries if c == code) if code else 0


#: A subunit gene symbol: a family and one subunit letter ("frdA", "sdhB",
#: "SDHA").
_SUBUNIT_SYMBOL = re.compile(r"^([A-Za-z]{3})([A-Z])$")


@functools.lru_cache(maxsize=512)
def _enzyme_name_of(ec: str) -> str:
    try:
        from caterva.enzymes.index import load_index
        entry = load_index().get(ec)
    except Exception:  # noqa: BLE001 - no index, no name
        return ""
    return (getattr(entry, "name", None) or "") if entry else ""


def other_enzyme(ec: Optional[str], cell: Optional[str]) -> Optional[str]:
    """The gene symbol of the protein a row's own UniProt cell names when it
    is a subunit of ANOTHER enzyme filed under `ec`, else None.

    EC 1.3.5.1 holds four E. coli entries, frdA and frdB (fumarate
    reductase) and sdhA and sdhB (succinate dehydrogenase). A malonate Ki
    row naming P00363 (FrdA, ref 674532) was carried beside succinate:quinone
    reductase's Km and kcat as "the row measured isoform frdA", and made E.
    coli the organism that "covers 3 of 3" constants (fifth round of the
    real-values review). Read only where the organism's entries under the EC
    are two or more subunit families ("frd", "sdh") and exactly one family's
    letters begin the initials of the EC's name ("succinate dehydrogenase":
    "sd"); a row of another family is another enzyme's, not an isoform."""
    found = accessions(cell)
    if not ec or not found:
        return None
    entries = _labels_of_ec(ec)
    labels = {acc: (label, code) for acc, label, code in entries}
    if not all(a in labels for a in found):
        return None
    code = labels[found[0]][1]
    families = {}
    for _, label, c in entries:
        m = _SUBUNIT_SYMBOL.match(label or "")
        if c == code and m:
            families.setdefault(m.group(1).lower(), []).append(label)
    if len(families) < 2:
        return None
    words = re.findall(r"[a-z]+", _enzyme_name_of(ec).lower())
    initials = "".join(w[0] for w in words)
    own = [f for f in families if initials and (f.startswith(initials) or initials.startswith(f))]
    if len(own) != 1:
        return None
    mine = {(_SUBUNIT_SYMBOL.match(labels[a][0]) or [None, None])[1] for a in found}
    mine = {f.lower() for f in mine if f}
    if mine and own[0] not in mine:
        return " and ".join(dict.fromkeys(labels[a][0] for a in found))
    return None


#: The isoforms of an EC that a tissue names: "muscle" pyruvate kinase is
#: PKM. `caterva compose` reads a description's tissue word by this table,
#: and the resolver a row's ("heart phosphorylase").
TISSUE_ISOFORMS = {
    "2.7.1.40": {"muscle": ("PKM", " (PKM1 and PKM2 are its splice forms)"),
                 "liver": ("PKLR", " (the L form)"), "erythrocyte": ("PKLR", " (the R form)"),
                 "red cell": ("PKLR", " (the R form)")},
    "4.1.2.13": {"muscle": ("ALDOA", " (aldolase A)"), "liver": ("ALDOB", " (aldolase B)"),
                 "brain": ("ALDOC", " (aldolase C)")},
    "1.1.1.27": {"muscle": ("LDHA", " (the M subunit, LDH-5 as the tetramer)"),
                 "heart": ("LDHB", " (the H subunit, LDH-1 as the tetramer)")},
    "2.7.3.2": {"muscle": ("CKM", " (CK-M)"), "brain": ("CKB", " (CK-B)")},
    "2.4.1.1": {"muscle": ("PYGM", ""), "liver": ("PYGL", ""), "brain": ("PYGB", "")},
    "2.7.1.11": {"muscle": ("PFKM", ""), "liver": ("PFKL", ""), "platelet": ("PFKP", "")},
    # "wild-type muscle enzyme" and "wild-type liver enzyme" (human FBPase,
    # ref 664962) both carry the UniProt cell P09467 (FBP1); the muscle row
    # was carried as "the row measured isoform FBP1" (sixth round, NEW-07).
    "3.1.3.11": {"muscle": ("FBP2", " (muscle FBPase)"), "liver": ("FBP1", " (liver FBPase)"),
                 "kidney": ("FBP1", " (liver FBPase, also the kidney's)")},
    # "placental alkaline phosphatase with p-nitrophenyl phosphate": the
    # word was not read, and the advice offered the germ-cell enzyme (sixth
    # round's polish, R6V1-09). Liver, bone and kidney share one gene.
    "3.1.3.1": {"placental": ("ALPP", " (placental alkaline phosphatase)"),
                "placenta": ("ALPP", " (placental alkaline phosphatase)"),
                "intestinal": ("ALPI", " (intestinal alkaline phosphatase)"),
                "intestine": ("ALPI", " (intestinal alkaline phosphatase)"),
                "liver": ("ALPL", " (the tissue-nonspecific enzyme of liver, bone and kidney)"),
                "bone": ("ALPL", " (the tissue-nonspecific enzyme of liver, bone and kidney)"),
                "kidney": ("ALPL", " (the tissue-nonspecific enzyme of liver, bone and kidney)")},
}

#: The forms of an EC that a row names in words the isoform reader does not
#: read, and the isoform each is. Checked first, most specific first.
#: Human hexosaminidase rows read "hexosaminidase A" and "form A"; creatine
#: kinase rows read "muscle-type cytosolic isozyme" and "wild-type hMMCK",
#: and the MB hybrid ("hybrid form consisting of muscle and brain creatine
#: kinase isoforms", ref 722398) was read as the brain enzyme by its last
#: tissue word (sixth round's polish, R6V1-09).
NAMED_FORMS = {
    "3.2.1.52": (("hexosaminidase A", "HEXA"), ("Hex A", "HEXA"), ("form A", "HEXA"),
                 ("hexosaminidase B", "HEXB"), ("Hex B", "HEXB"), ("form B", "HEXB")),
    "2.7.3.2": (("hybrid form consisting of muscle and brain", "CK-MB"), ("CK-MB", "CK-MB"),
                ("hMBCK", "CK-MB"), ("muscle-type", "CKM"), ("hMMCK", "CKM"),
                ("brain-type", "CKB"), ("hBBCK", "CKB")),
}


def _isoform_aliases(ec: Optional[str]) -> dict:
    """{alias: isoform} for the short names `TISSUE_ISOFORMS` gives an EC's
    isoforms in its notes: "aldolase B" for ALDOB, "CK-M" for CKM. A row
    naming one names that isoform, before its UniProt cell is read: human
    "aldolase B" (ref 4945) was read as naming no isoform beside ALDOB's own
    rows (sixth round, NEW-03)."""
    out = dict(NAMED_FORMS.get(ec or "") or ())
    for isoform, note in (TISSUE_ISOFORMS.get(ec or "") or {}).values():
        found = re.fullmatch(r"\s*\(([A-Za-z]+[ -][A-Z0-9]{1,2})\)\s*", note or "")
        if found:
            out[found.group(1)] = isoform
    return out


_ROW_TISSUE = re.compile(
    r"\b(skeletal\s+muscle|muscle|liver|heart|cardiac|brain|erythrocyte|red\s+cell|platelet|kidney"
    r"|placental|placenta|intestinal|intestine|bone)"
    r"\s+(?:\w+\s+){0,1}?(?:enzyme|isozymes?|isoenzymes?|isoforms?|form|phosphorylases?|kinases?"
    r"|aldolases?|dehydrogenases?)\b", re.IGNORECASE)


def tissue_isoform_of_row(ec: Optional[str], commentary: Optional[str]) -> Optional[str]:
    """The isoform a row's commentary names by its tissue ("heart
    phosphorylase I and III", "liver enzyme"), for an EC whose tissue
    isoforms are listed: the listed isoform, or "the <tissue> form" for a
    tissue the table does not list. None for a row naming no tissue's
    enzyme, or an EC with no listed tissue isoforms.

    Rabbit glycogen phosphorylase, asked for as "from rabbit muscle" (PYGM):
    the Km carried was 6.0 mM, "heart phosphorylase I and III" (ref 488283),
    said to name no isoform (fifth round of the real-values review)."""
    for alias, isoform in _isoform_aliases(ec).items():
        if re.search(rf"(?<![A-Za-z0-9-]){re.escape(alias)}(?![A-Za-z0-9])", commentary or ""):
            return isoform
    if not commentary:
        return None
    table = TISSUE_ISOFORMS.get(ec or "")
    if not table:
        return None
    m = _ROW_TISSUE.search(commentary or "")
    if not m:
        return None
    tissue = " ".join(m.group(1).lower().split())
    tissue = {"skeletal muscle": "muscle", "cardiac": "heart"}.get(tissue, tissue)
    if tissue in table:
        return table[tissue][0]
    return f"the {tissue} form"


# -- Isoform from the paper's other entries -------------------------------------------

#: The tables of a BRENDA page whose rows say which protein one reference
#: studied: the synonyms a paper used, the organism table's accessions, and
#: the commentary of its other measurements.
_PAPER_TABLES = ("Synonyms", "Organisms", "KM Values", "Turnover Numbers", "kcat/KM Values",
                 "Ki Values", "IC50 Values", "Specific Activity", "Protein Variants")
_REFERENCES = re.compile(r"^\d{1,7}(?:\s*,\s*\d{1,7})*$")
_BINOMIAL = re.compile(r"[A-Z][a-z]+ [a-z][a-z.-]+(?: [a-z.-]+)?")


#: Mutations that mark a paper as one isoform's, per EC number: a paper
#: whose rows study them measured that protein. Human trypsin refs 678332
#: and 682760 hold the R193G/A/F/Y series, Arg193 being what sets
#: mesotrypsin (PRSS3) apart (cationic trypsin has Gly193), and their
#: wild-type row was carried under --isoform PRSS1 (fifth round, S5-01).
#: Ref 672188's "mutant enzyme Y214C" is a glucokinase (GCK) mutation, and
#: its wild-type kcat was paired with HK1's Km (R5V1-3).
ISOFORM_MUTATIONS = {
    "3.4.21.4": ((re.compile(r"\bR193[A-Z]\b"), "PRSS3"),),
    "2.7.1.1": ((re.compile(r"\b(?:Y214C|T228M|V455M|A456V|G261R|E300K|R186X|W99R)\b"), "GCK"),),
}


def paper_isoforms(ec: Optional[str], html: str) -> dict:
    """{(organism, reference): (isoform, ...)}: the isoforms each reference's
    rows name anywhere among `_PAPER_TABLES` of the page, by their words
    (caterva's isoform reader) or by their own UniProt cell, one organism at
    a time (the organism lower-cased as its row cell spells it).

    A row naming no isoform is not thereby of unknown protein: BRENDA's
    "67.6 | D-glucose | Homo sapiens | - | wild-type, 37°C | 722237" names
    none, and the same paper's synonyms ("hGK", "glucokinase") and its
    mutants (T228M, the MODY mutation) are glucokinase's. That row was
    carried as HK1's and HK2's kcat with "names no isoform" (the second
    adversarial round's review, 2026-11-12). {} where the page or caterva's
    isoform reader cannot be read."""
    try:
        from caterva.bind.core import read_isoform
        from brenda_client import _find_table_container, page_soup
    except ImportError:
        return {}
    try:
        soup = page_soup(html)
    except Exception:
        return {}
    found: dict = {}
    for label in _PAPER_TABLES:
        table = _find_table_container(soup, label)
        if table is None:
            continue
        for row in table.find_all("div", id=re.compile(r"r\d+(?:sr\d+)?$")):
            cells = [c.get_text(" ", strip=True) for c in row.find_all("div", recursive=False)]
            refs_cell = next((c for c in reversed(cells) if _REFERENCES.match(c or "")), None)
            if not refs_cell:
                continue
            refs = [r.strip() for r in refs_cell.split(",") if r.strip()]
            organism = next((c for c in cells if _BINOMIAL.fullmatch(c or "")), None)
            if organism is None:
                continue
            readings = []
            cell = next((c for c in cells if accessions(c) and not _REFERENCES.match(c)), None)
            if cell and len(accessions(cell)) == 1 and proteins_in_organism_of(ec, cell) > 1:
                readings.extend(isoforms_of_accessions(ec, cell))
            texts = [c for c in cells if c not in (refs_cell, organism, cell)]
            if label not in ("Synonyms", "Organisms"):
                # The commentary only: a kinetic row's first cells are its
                # value and its compound.
                texts = texts[2:]
            for text in texts:
                try:
                    reading = read_isoform(text)
                except Exception:
                    reading = None
                if reading:
                    readings.append(reading)
                for marker, isoform in ISOFORM_MUTATIONS.get(ec or "", ()):
                    if marker.search(text or "") and isoform not in readings:
                        readings.append(isoform)
            for ref in refs:
                kept = found.setdefault((organism.lower(), ref), [])
                for reading in readings:
                    if reading not in kept:
                        kept.append(reading)
    return {key: tuple(value) for key, value in found.items()}


def distinct_isoforms(readings, same) -> list:
    """`readings` with each isoform once, by `same` (an isoform comparison),
    in the order first named."""
    distinct: list = []
    for reading in readings or ():
        if not any(reading == kept or same(reading, kept) for kept in distinct):
            distinct.append(reading)
    return distinct


def one_isoform(readings, same) -> Optional[str]:
    """The one isoform `readings` name, by `same` (an isoform comparison),
    or None when they name none or several."""
    distinct = distinct_isoforms(readings, same)
    return distinct[0] if len(distinct) == 1 else None


# -- Matching a Km row with a kcat row ---------------------------------------------

_WORD = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")
#: Words that say which table a row is in, not what was measured.
_TABLE_WORDS = frozenset({"km", "kcat", "value", "values", "turnover", "number", "numbers",
                          "s", "mm", "min", "sec", "the", "for", "of", "and", "at", "in", "c",
                          "degrees", "a", "an", "with", "constant", "michaelis",
                          # "enzyme ALDH-2, pH 9.5" and "enzyme form ALDH-2, pH
                          # 9.5" (ref 348688) are one assay (fifth round).
                          "form"})


_HALF_SATURATION_STATEMENT = re.compile(
    r"\b[ks]\s*\(?\s*0\.5\s*\)?(?:\s+values?)?(?![\w.])"
    r"|\bhill\s+coefficient\s*(?:of|=|:)?\s*\d+(?:\.\d+)?|\bnh\s*[=:]?\s*\d+(?:\.\d+)?")
#: A name and its number written apart ("Adh 1"), not a pH or a temperature.
_NAME_NUMBER = re.compile(r"\b(?!pH\b)([A-Z][A-Za-z]+)\s+(\d+)\b(?![.\d])")


def condition_words(conditions: Optional[str], substrate: Optional[str] = None) -> frozenset:
    """The words of a row's commentary that say what was measured, for
    comparing a Km row with a kcat row of one paper: "pH 8, 25°C, 200 mM NaCl"
    and "pH 8, 25°C, 200 mM choline chloride" differ (thrombin's fast and slow
    forms, ref 709074); "recombinant enzyme, pH 7.5" and "pH 7.5, recombinant
    enzyme" do not."""
    # "Adh 1" and "Adh1" are one name (horse liver ADH, ref 285647): a
    # capitalised name and its number written apart.
    text = _NAME_NUMBER.sub(r"\1\2", conditions or "")
    text = text.lower().replace("°", " ")
    # How the constant is reported is not what was measured: BRENDA copies
    # "K0.5 value, Hill coefficient 1.8" onto only some of a paper's rows of
    # one assay (glucokinase, ref 739603).
    text = _HALF_SATURATION_STATEMENT.sub(" ", text)
    words = set(_WORD.findall(text)) - _TABLE_WORDS
    if substrate:
        words -= set(_WORD.findall(substrate.lower()))
    return frozenset(words)


#: A pH BRENDA printed with a typo in its decimal ("pH 4.u", HIV-1 protease,
#: ref 648156): the units digit is read, the decimal is not.
_GARBLED_PH = re.compile(r"\bpH\s*(\d{1,2})\.(?![\d\s])[^\s,;]*", re.IGNORECASE)
_STATED_PH = re.compile(r"\bpH\s*\d{1,2}(?:\.\d+)?", re.IGNORECASE)


def garbled_ph(conditions: Optional[str]) -> Optional[int]:
    """The units digit of a pH whose decimal is unreadable ("pH 4.u" is 4),
    or None when the commentary states none so garbled."""
    m = _GARBLED_PH.search(conditions or "")
    return int(m.group(1)) if m else None


def same_measurement(a: dict, b: dict, substrate: Optional[str] = None) -> bool:
    """Whether two rows (dicts with conditions, ph, temperature_c) were
    measured under one set of stated conditions: the same pH and temperature
    (both stated alike, or both unstated) and the same remaining words.

    A pH whose decimal BRENDA printed unreadably ("pH 4.u") is unknown, not
    different: it matches a stated pH with the same units digit when the
    remaining words agree. HIV-1 protease, ref 648156: Km 0.0152 mM "pH 4.u,
    0.1 M NaCl" and kcat 5.8 1/s "pH 4.8, 0.1 M NaCl" were never paired, and
    the 1.0 M NaCl pair was carried (fifth round of the real-values review)."""
    def close(x, y, tol):
        if x is None or y is None:
            return x is None and y is None
        return abs(float(x) - float(y)) <= tol
    ph_a, ph_b = a.get("ph"), b.get("ph")
    words_a, words_b = a.get("conditions"), b.get("conditions")
    for theirs, text, other in ((ph_b, words_a, words_b), (ph_a, words_b, words_a)):
        # The parser may read "pH 4.u" as 4.0 or as nothing: either way the
        # garbled row's own pH is not compared.
        digit = garbled_ph(text)
        if (digit is not None and theirs is not None and garbled_ph(other) is None
                and int(float(theirs)) == digit):
            ph_a = ph_b = theirs
            words_a = _STATED_PH.sub("pH", _GARBLED_PH.sub("pH", words_a or ""))
            words_b = _STATED_PH.sub("pH", _GARBLED_PH.sub("pH", words_b or ""))
            break
    return (close(ph_a, ph_b, 0.05)
            and close(a.get("temperature_c"), b.get("temperature_c"), 0.5)
            and condition_words(words_a, substrate)
            == condition_words(words_b, substrate))


def mutant_twins(rows: Iterable[dict]) -> set:
    """The indices of rows that say nothing about the enzyme form and are a
    mutant's row entered a second time.

    BRENDA sometimes files one measurement as two rows, each with half of
    its commentary: MurA's fosfomycin Ki in E. coli (EC 2.5.1.7, ref 637598)
    is listed as 1 mM "mutant C115D" and again as 1 mM "at pH 8.0", beside
    0.0086 mM "wild-type enzyme". The "at pH 8.0" row is the mutant's, and
    was carried as the enzyme's Ki (sixth round of the real-values review).

    A row (dict with reference, compound, organism, value, status, kind) is
    such a twin when, in one paper, for one compound and organism: its
    status is "unstated"; a mutant's row has exactly its value; and the
    paper states the wild type's value in a row of its own, which differs.
    At most as many twins as there are mutant rows with that value. Without
    the wild-type row nothing is claimed: an unlabelled row is then the
    usual way a wild-type value is filed."""
    groups: dict = {}
    for i, r in enumerate(rows):
        if r.get("reference") in (None, "") or r.get("value") is None:
            continue
        key = (str(r["reference"]), " ".join(str(r.get("compound") or "").lower().split()),
               r.get("organism"))
        groups.setdefault(key, []).append((i, r))
    out: set = set()
    for members in groups.values():
        wild = {float(r["value"]) for _, r in members if r.get("status") == "wild_type"}
        mutant: dict = {}
        for _, r in members:
            if r.get("status") == "variant" and r.get("kind") == "mutant":
                mutant[float(r["value"])] = mutant.get(float(r["value"]), 0) + 1
        if not wild or not mutant:
            continue
        for i, r in members:
            value = float(r["value"])
            if r.get("status") == "unstated" and mutant.get(value, 0) > 0 and value not in wild:
                mutant[value] -= 1
                out.add(i)
    return out


def distinct_values(rows: Iterable[dict]) -> set:
    return {float(r["value"]) for r in rows}


__all__ = [
    "accessions", "condition_words", "altered_assay", "altered_enzyme", "altered_protein", "construct_of", "construct_sentence", "half_saturation", "is_ion",
    "isoforms_of_accessions", "mutant_twins", "proteins_in_organism_of", "same_measurement",
]
