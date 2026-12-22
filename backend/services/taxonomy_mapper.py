"""Taxonomic and semantic classification helper for model detection labels.

Preserves exact identification levels (species, genus, family, higher taxon, or
non-biological object) without ever fabricating a finer species name.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Optional, Tuple


@dataclass(frozen=True)
class TaxonMetadata:
    """Structured taxonomic interpretation of a raw YOLO class label."""

    raw_label: str
    common_name: Optional[str]
    scientific_name: Optional[str]
    taxonomic_rank: str
    category: str
    is_biological: bool
    taxon_query: Optional[str]
    provenance_note: Optional[str] = None


# Explicit mapping for custom research model labels (marine_detection_v1.pt)
CUSTOM_MODEL_MAP: Dict[str, TaxonMetadata] = {
    "Deepsea Sole": TaxonMetadata(
        raw_label="Deepsea Sole",
        common_name="Deepsea Sole",
        scientific_name="Embassichthys bathybius",
        taxonomic_rank="species",
        category="Ray-finned Fish",
        is_biological=True,
        taxon_query="Embassichthys bathybius",
        provenance_note="Custom YOLO11n pilot model trained on FathomNet Embassichthys bathybius imagery.",
    ),
    "Sea Urchin": TaxonMetadata(
        raw_label="Sea Urchin",
        common_name="Fragile Sea Urchin",
        scientific_name="Strongylocentrotus fragilis",
        taxonomic_rank="species",
        category="Echinoderm",
        is_biological=True,
        taxon_query="Strongylocentrotus fragilis",
        provenance_note="Custom YOLO11n pilot model trained on FathomNet Strongylocentrotus fragilis imagery (class label: Sea Urchin).",
    ),
}

MARINE_WORLD_METADATA: Dict[str, Tuple[str, str]] = {
    "sea turtle": ("Sea turtle", "Marine Reptile"),
    "shark": ("Shark", "Cartilaginous Fish"),
    "dolphin": ("Dolphin", "Marine Mammal"),
    "whale": ("Whale", "Marine Mammal"),
    "fish": ("Fish", "Marine Fish"),
    "seahorse": ("Seahorse", "Marine Fish"),
    "octopus": ("Octopus", "Cephalopod"),
    "squid": ("Squid", "Cephalopod"),
    "jellyfish": ("Jellyfish", "Cnidarian"),
    "stingray": ("Stingray", "Cartilaginous Fish"),
    "crab": ("Crab", "Crustacean"),
    "lobster": ("Lobster", "Crustacean"),
    "shrimp": ("Shrimp", "Crustacean"),
    "starfish": ("Starfish", "Echinoderm"),
    "sea urchin": ("Sea urchin", "Echinoderm"),
    "eel": ("Eel", "Marine Fish"),
    "coral": ("Coral", "Cnidarian"),
}

# Known non-animal / gear / substrate / detritus labels in MBARI 315k
NON_ANIMAL_LABELS = {
    "equipment",
    "detritus sampler",
    "suction sampler",
    "anchor",
    "bone",
    "carapace",
    "carcass",
    "detritus",
    "eggcase",
    "geologic",
    "ink",
    "inner filter",
    "marine snow",
    "medusa carcass",
    "molt",
    "krill molt",
    "mung",
    "outer filter",
    "salp chain",
    "salp detritus",
    "sand",
    "shell",
    "ship container",
    "sinker",
    "stalk",
    "trash",
    "tube",
    "wood",
    "amphipod tube mat",
    "bacterial mat",
    "plantae detritus",
    "phyllospadix-zostera detritus",
    "pyrosoma detritus",
    "kelp",
    "akoya platinum",
    "lrj complex",
}

# Curated scientific metadata for prominent MBARI taxa (never invented — strictly verified)
KNOWN_MBARI_METADATA: Dict[str, Tuple[Optional[str], str, str]] = {
    # label: (common_name, taxonomic_rank, category)
    "Enteroctopus dofleini": ("Giant Pacific Octopus", "species", "Cephalopod"),
    "Embassichthys bathybius": ("Deepsea Sole", "species", "Ray-finned Fish"),
    "Strongylocentrotus fragilis": ("Fragile Pink Sea Urchin", "species", "Echinoderm"),
    "Microstomus pacificus": ("Dover Sole", "species", "Ray-finned Fish"),
    "Glyptocephalus zachirus": ("Rex Sole", "species", "Ray-finned Fish"),
    "Eopsetta jordani": ("Petrale Sole", "species", "Ray-finned Fish"),
    "Lyopsetta exilis": ("Slender Sole", "species", "Ray-finned Fish"),
    "Anoplopoma fimbria": ("Sablefish", "species", "Ray-finned Fish"),
    "Albatrossia pectoralis": ("Giant Grenadier", "species", "Ray-finned Fish"),
    "Alepisaurus ferox": ("Longnose Lancetfish", "species", "Ray-finned Fish"),
    "Anarrhichthys ocellatus": ("Wolf-eel", "species", "Ray-finned Fish"),
    "Antimora microlepis": ("Pacific Flatnose", "species", "Ray-finned Fish"),
    "Anoplogaster cornuta": ("Common Fangtooth", "species", "Ray-finned Fish"),
    "Macropinna microstoma": ("Barreleye Fish", "species", "Ray-finned Fish"),
    "Mola mola": ("Ocean Sunfish", "species", "Ray-finned Fish"),
    "Hydrolagus colliei": ("Spotted Ratfish", "species", "Cartilaginous Fish"),
    "Beringraja rhina": ("Longnose Skate", "species", "Cartilaginous Fish"),
    "Amblyraja hyperborea": ("Arctic Skate", "species", "Cartilaginous Fish"),
    "Apristurus": ("Catshark (genus Apristurus)", "genus", "Cartilaginous Fish"),
    "Squalus suckleyi": ("Pacific Spiny Dogfish", "species", "Cartilaginous Fish"),
    "Tetronarce californica": ("Pacific Electric Ray", "species", "Cartilaginous Fish"),
    "Aurelia aurita": ("Moon Jellyfish", "species", "Cnidarian (Jellyfish)"),
    "Periphylla periphylla": ("Helmet Jellyfish", "species", "Cnidarian (Jellyfish)"),
    "Phacellophora camtschatica": ("Fried Egg Jellyfish", "species", "Cnidarian (Jellyfish)"),
    "Stygiomedusa gigantea": ("Giant Phantom Jelly", "species", "Cnidarian (Jellyfish)"),
    "Tiburonia granrojo": ("Big Red Jellyfish", "species", "Cnidarian (Jellyfish)"),
    "Vampyroteuthis infernalis": ("Vampire Squid", "species", "Cephalopod"),
    "Dosidicus gigas": ("Humboldt Squid", "species", "Cephalopod"),
    "Doryteuthis opalescens": ("California Market Squid", "species", "Cephalopod"),
    "Octopus rubescens": ("East Pacific Red Octopus", "species", "Cephalopod"),
    "Octopus californicus": ("North Pacific Bigeye Octopus", "species", "Cephalopod"),
    "Grimpoteuthis": ("Dumbo Octopus (genus Grimpoteuthis)", "genus", "Cephalopod"),
    "Benthoctopus": ("Deep-sea Octopus (genus Benthoctopus)", "genus", "Cephalopod"),
    "Octopus": ("Octopus (genus Octopus)", "genus", "Cephalopod"),
    "Sebastolobus": ("Thornyhead Rockfish (genus Sebastolobus)", "genus", "Ray-finned Fish"),
    "Sebastes": ("Rockfish (genus Sebastes)", "genus", "Ray-finned Fish"),
    "Riftia pachyptila": ("Giant Tube Worm", "species", "Annelid Worm"),
    "Chionoecetes tanneri": ("Grooved Tanner Crab", "species", "Crustacean"),
    "Pandalus platyceros": ("Spot Prawn", "species", "Crustacean"),
    "Pleuroncodes planipes": ("Pelagic Red Crab", "species", "Crustacean"),
    "Zalophus californianus": ("California Sea Lion", "species", "Marine Mammal"),
    "Lagenorhynchus obliquidens": ("Pacific White-sided Dolphin", "species", "Marine Mammal"),
    "Uria aalge": ("Common Murre", "species", "Seabird"),
    "Pyrosoma atlanticum": ("Atlantic Pyrosome", "species", "Tunicate"),
    "Ophiuroidea": ("Brittle Stars (class Ophiuroidea)", "class", "Echinoderm"),
    "Asteroidea": ("Sea Stars (class Asteroidea)", "class", "Echinoderm"),
    "Echinoidea": ("Sea Urchins (class Echinoidea)", "class", "Echinoderm"),
    "Holothuroidea": ("Sea Cucumbers (class Holothuroidea)", "class", "Echinoderm"),
    "Crinoidea": ("Sea Lilies & Feather Stars (class Crinoidea)", "class", "Echinoderm"),
    "Actiniaria": ("Sea Anemones (order Actiniaria)", "order", "Cnidarian (Anemone)"),
    "Actinopterygii": ("Ray-finned Fishes (class Actinopterygii)", "class", "Ray-finned Fish"),
    "Pleuronectiformes": ("Flatfishes (order Pleuronectiformes)", "order", "Ray-finned Fish"),
    "Anguilliformes": ("Eels (order Anguilliformes)", "order", "Ray-finned Fish"),
    "Rajiformes": ("Skates (order Rajiformes)", "order", "Cartilaginous Fish"),
    "Cnidaria": ("Cnidarians (phylum Cnidaria)", "phylum", "Cnidarian"),
    "Ctenophora": ("Comb Jellies (phylum Ctenophora)", "phylum", "Ctenophore"),
    "Porifera": ("Sponges (phylum Porifera)", "phylum", "Sponge"),
    "Hexactinellida": ("Glass Sponges (class Hexactinellida)", "class", "Sponge"),
    "Demospongiae": ("Demosponges (class Demospongiae)", "class", "Sponge"),
    "Polychaeta": ("Bristle Worms (class Polychaeta)", "class", "Annelid Worm"),
    "Crustacea": ("Crustaceans (subphylum Crustacea)", "subphylum", "Crustacean"),
    "Decapoda": ("Decapod Crustaceans (order Decapoda)", "order", "Crustacean"),
    "Gastropoda": ("Gastropod Molluscs (class Gastropoda)", "class", "Mollusc"),
    "Bivalvia": ("Bivalve Molluscs (class Bivalvia)", "class", "Mollusc"),
    "Nudibranchia": ("Nudibranchs (order Nudibranchia)", "order", "Mollusc"),
    "Siphonophorae": ("Siphonophores (order Siphonophorae)", "order", "Cnidarian"),
    "Pennatulacea": ("Sea Pens (order Pennatulacea)", "order", "Cnidarian (Coral)"),
    "Scleractinia": ("Stony Corals (order Scleractinia)", "order", "Cnidarian (Coral)"),
    "Antipatharia": ("Black Corals (order Antipatharia)", "order", "Cnidarian (Coral)"),
    "Octocorallia": ("Octocorals (subclass Octocorallia)", "subclass", "Cnidarian (Coral)"),
    "Tunicata": ("Tunicates (subphylum Tunicata)", "subphylum", "Tunicate"),
    "Salpida": ("Salps (order Salpida)", "order", "Tunicate"),
    "Animalia": ("Unidentified Animal (kingdom Animalia)", "kingdom", "Unidentified Animal"),
    "Chromista": ("Chromista (kingdom Chromista)", "kingdom", "Protist / Chromist"),
    "marine organism": ("Unclassified Marine Organism", "unclassified", "Marine Organism"),
}

CLASS_WORDS = {
    "Asteroidea",
    "Echinoidea",
    "Holothuroidea",
    "Ophiuroidea",
    "Crinoidea",
    "Actinopterygii",
    "Gastropoda",
    "Bivalvia",
    "Polyplacophora",
    "Scaphopoda",
    "Polychaeta",
    "Hirudinea",
    "Demospongiae",
    "Hexactinellida",
    "Hydrozoa",
    "Enteropneusta",
    "Pycnogonida",
    "Appendicularia",
    "Larvacea",
    "Thaliacea",
}

ORDER_PHYLUM_WORDS = {
    "Actiniaria",
    "Alcyonacea",
    "Amphipoda",
    "Anguilliformes",
    "Antipatharia",
    "Brisingida",
    "Calycophorae",
    "Caridea",
    "Ceriantharia",
    "Chaetognatha",
    "Cnidaria",
    "Copepoda",
    "Crustacea",
    "Ctenophora",
    "Cydippida",
    "Decapoda",
    "Echiura",
    "Foraminifera",
    "Gymnosomata",
    "Hemichordata",
    "Hexacorallia",
    "Hydromedusae",
    "Hydroidolina",
    "Isopoda",
    "Lobata",
    "Medusae",
    "Mysida",
    "Nemertea",
    "Neoloricata",
    "Nudibranchia",
    "Octocorallia",
    "Pennatulacea",
    "Physonectae",
    "Pleuronectiformes",
    "Porifera",
    "Pteropoda",
    "Radiozoa",
    "Rajiformes",
    "Salpida",
    "Scleractinia",
    "Siphonophorae",
    "Teuthoidea",
    "Thecosomata",
    "Tunicata",
    "Zoantharia",
    "Brachiopoda",
    "Bryozoa",
}


def _infer_category_from_taxon(label: str) -> str:
    lower = label.lower()
    if any(k in lower for k in ["octopus", "teuth", "squids", "vampyroteuth", "doryteuthis", "dosidicus", "grimpoteuthis"]):
        return "Cephalopod"
    if any(k in lower for k in ["raja", "apristurus", "hydrolagus", "squalus", "tetronarce", "pentanch", "cephalus", "rajiformes"]):
        return "Cartilaginous Fish"
    if any(k in lower for k in ["sole", "sebast", "careproctus", "lycodes", "coryphaenoides", "bathy", "microstomus", "actinopterygii", "pleuronect", "macrouridae", "liparidae", "cottidae", "zoarcidae", "myctophidae"]):
        return "Ray-finned Fish"
    if any(k in lower for k in ["strongylocentrotus", "echin", "aster", "ophiur", "holothur", "crino", "brising", "solaster", "mediaster", "peniagone", "scotoplanes"]):
        return "Echinoderm"
    if any(k in lower for k in ["gorgia", "corall", "pennatul", "actini", "antho", "medusa", "atolla", "aurelia", "chrysaora", "aequorea", "siphon", "cnidaria", "hydro", "nanomia", "praya"]):
        return "Cnidarian"
    if any(k in lower for k in ["ctenophor", "beroe", "bolinopsis", "lampocteis", "hormiphora", "cydippida"]):
        return "Ctenophore"
    if any(k in lower for k in ["porifera", "sponge", "hexactinellida", "demospong", "euplectell", "farrea", "asbestopluma", "cladorhiz", "staurocalyptus"]):
        return "Sponge"
    if any(k in lower for k in ["crustac", "decapod", "pandal", "chionoecetes", "munid", "amphipod", "isopod", "copepod", "euphausia", "lithod", "paralomis", "pasiphaea"]):
        return "Crustacean"
    if any(k in lower for k in ["gastropod", "bivalv", "nudibranch", "pteropod", "clione", "clio", "calyptogena", "acesta", "pectinidae"]):
        return "Mollusc"
    if any(k in lower for k in ["polychaet", "riftia", "osedax", "worm", "tomopteris", "sabell", "serpul", "terebell", "siboglin"]):
        return "Marine Worm"
    if any(k in lower for k in ["tunicat", "salp", "pyrosoma", "oikopleura", "appendicularia", "doliol", "ascid", "styelidae"]):
        return "Tunicate"
    return "Marine Taxon"


def interpret_label(raw_label: str, model_id: str) -> TaxonMetadata:
    """Interpret a raw YOLO class name conservatively without inventing finer taxonomy."""
    label = raw_label.strip()
    lower = label.lower()

    if model_id == "marine_detection_v1" and label in CUSTOM_MODEL_MAP:
        return CUSTOM_MODEL_MAP[label]

    if lower in NON_ANIMAL_LABELS or lower.endswith(" eggs") or lower.endswith(" eggcase") or lower.endswith(" detritus"):
        return TaxonMetadata(
            raw_label=label,
            common_name=label,
            scientific_name=None,
            taxonomic_rank="non_organism_or_part",
            category="Non-Organism / Substrate / Detritus / Gear",
            is_biological=False,
            taxon_query=None,
            provenance_note="Model detected non-organism class, gear, detritus, or eggcase.",
        )

    if lower in MARINE_WORLD_METADATA:
        common_name, category = MARINE_WORLD_METADATA[lower]
        return TaxonMetadata(
            raw_label=label,
            common_name=common_name,
            scientific_name=None,
            taxonomic_rank="broad_group",
            category=category,
            is_biological=True,
            taxon_query=None,
            provenance_note=(
                "Open-vocabulary marine category; exact species identification is not asserted."
            ),
        )

    if label in KNOWN_MBARI_METADATA:
        common_name, rank, category = KNOWN_MBARI_METADATA[label]
        is_bio = label not in {"marine organism"}
        sci_name = None if rank == "unclassified" else label
        query = sci_name if rank in {"species", "genus", "family", "order", "class", "phylum", "subclass", "subphylum"} else None
        return TaxonMetadata(
            raw_label=label,
            common_name=common_name,
            scientific_name=sci_name,
            taxonomic_rank=rank,
            category=category,
            is_biological=is_bio,
            taxon_query=query,
        )

    # Complex / provisional names (e.g. "Opisthoteuthis cf. californiana", "Cladorhizidae sp. A", "Funiculina-Balticina complex")
    if " complex" in lower or " sp." in lower or " cf." in lower:
        genus_or_base = label.split()[0].split("-")[0]
        rank = "species_complex" if "complex" in lower else "provisional_taxon"
        return TaxonMetadata(
            raw_label=label,
            common_name=None,
            scientific_name=label,
            taxonomic_rank=rank,
            category=_infer_category_from_taxon(label),
            is_biological=True,
            taxon_query=genus_or_base if genus_or_base[:1].isupper() else None,
            provenance_note="Provisional taxon or species complex; exact species identification is not asserted.",
        )

    # Binomial scientific name: "Genus species" (or "Genus (Subgenus) species")
    binomial_match = re.match(r"^[A-Z][a-z]+(?:\s+\([A-Z][a-z]+\))?\s+[a-z][a-z-]+$", label)
    if binomial_match:
        clean_sci = re.sub(r"\s+\([A-Z][a-z]+\)\s+", " ", label)
        return TaxonMetadata(
            raw_label=label,
            common_name=None,
            scientific_name=label,
            taxonomic_rank="species",
            category=_infer_category_from_taxon(label),
            is_biological=True,
            taxon_query=clean_sci,
        )

    # Single Latin taxon word
    if re.match(r"^[A-Z][a-zA-Z-]+$", label):
        if label.endswith("idae"):
            rank = "family"
        elif label.endswith("inae"):
            rank = "subfamily"
        elif label in CLASS_WORDS:
            rank = "class"
        elif label in ORDER_PHYLUM_WORDS:
            rank = "higher_taxon"
        elif label.endswith("oidea"):
            rank = "superfamily"
        elif label.endswith("iformes") or label.endswith("acea") or label.endswith("aria"):
            rank = "order"
        else:
            rank = "genus"
        return TaxonMetadata(
            raw_label=label,
            common_name=None,
            scientific_name=label,
            taxonomic_rank=rank,
            category=_infer_category_from_taxon(label),
            is_biological=True,
            taxon_query=label,
            provenance_note=f"Model identified organism at {rank} level ({label}); exact species is not asserted.",
        )

    # Fallback for any other label (e.g., "Worm")
    return TaxonMetadata(
        raw_label=label,
        common_name=label,
        scientific_name=None,
        taxonomic_rank="broad_group",
        category=_infer_category_from_taxon(label),
        is_biological=True,
        taxon_query=None,
        provenance_note="Broad vernacular group label from model; species-level identity is unknown.",
    )
