"""One catalogue drives both the Blender scenes and the game exports."""

from typing import Callable, NamedTuple

from . import aurean, katuri, ozuun, ozuun_large, syrrith, syrrith_large, terran
from .model import Ship


class Design(NamedTuple):
    faction: str
    role: str
    length_m: float
    recipe: Callable[[Ship], None]


DESIGNS = {
    # Terran United Fleet (15 vessels)
    "hornet": Design("Terran", "Assault fighter", 12, terran.hornet),
    "petrel": Design("Terran", "Shuttle", 13, terran.petrel),
    "kestrel": Design("Terran", "Interceptor", 14, terran.kestrel),
    "dart": Design("Terran", "Light interceptor", 15, terran.dart),
    "corsair": Design("Terran", "Strike fighter", 20, terran.corsair),
    "anvil": Design("Terran", "Heavy bomber", 22, terran.anvil),
    "bulwark": Design("Terran", "Heavy fighter", 23, terran.bulwark),
    "twinboom": Design("Terran", "Heavy laser interceptor", 24, terran.twinboom),
    "atlas": Design("Terran", "Transport", 28, terran.atlas),
    "halberd": Design("Terran", "Frigate", 58, terran.halberd),
    "lancer": Design("Terran", "Destroyer", 74, terran.lancer),
    "bastion": Design("Terran", "Capital ship", 128, terran.bastion),
    "haven": Design("Terran", "Fleet carrier", 136, terran.haven),
    "outpost": Design("Terran", "Orbital outpost", 155, terran.outpost),
    "fortress": Design("Terran", "Orbital starbase", 210, terran.fortress),
    # Katuri Empire (13 vessels)
    "mite": Design("Katuri", "Scout interceptor", 12, katuri.mite),
    "nymph": Design("Katuri", "Courier", 13, katuri.nymph),
    "wasp": Design("Katuri", "Rammer", 15, katuri.wasp),
    "vesper": Design("Katuri", "Pilot fighter", 16, katuri.vesper),
    "scarab": Design("Katuri", "Light fighter", 17, katuri.scarab),
    "talon": Design("Katuri", "Heavy striker", 24, katuri.talon),
    "sickle": Design("Katuri", "Heavy fighter", 25, katuri.sickle),
    "manta": Design("Katuri", "Battleship", 81, katuri.manta),
    "nautilus": Design("Katuri", "Cruiser", 88, katuri.nautilus),
    "calyx": Design("Katuri", "Escort carrier", 96, katuri.calyx),
    "citadel": Design("Katuri", "Orbital defender", 140, katuri.citadel),
    "chrysalis": Design("Katuri", "Carrier", 146, katuri.chrysalis),
    "starbase": Design("Katuri", "Orbital starbase", 195, katuri.starbase),
    # Syrrith Conclave (10 vessels)
    "thorn": Design("Syrrith", "Scout interceptor", 11, syrrith.thorn),
    "thistle": Design("Syrrith", "Light fighter", 16, syrrith.thistle),
    "foxglove": Design("Syrrith", "Torpedo bomber", 21, syrrith.foxglove),
    "briar": Design("Syrrith", "Heavy lancer", 25, syrrith.briar),
    "samara": Design("Syrrith", "Transport", 30, syrrith.samara),
    "willow": Design("Syrrith", "Frigate", 62, syrrith_large.willow),
    "yew": Design("Syrrith", "Destroyer", 84, syrrith_large.yew),
    "hemlock": Design("Syrrith", "Battleship", 118, syrrith_large.hemlock),
    "lotus": Design("Syrrith", "Carrier", 150, syrrith_large.lotus),
    "banyan": Design("Syrrith", "Orbital starbase", 190, syrrith_large.banyan),
    # Ozuun Synod (10 vessels)
    "flint": Design("Ozuun", "Scout interceptor", 10, ozuun.flint),
    "beryl": Design("Ozuun", "Light fighter", 15, ozuun.beryl),
    "jasper": Design("Ozuun", "Torpedo bomber", 22, ozuun.jasper),
    "garnet": Design("Ozuun", "Heavy lancer", 26, ozuun.garnet),
    "galena": Design("Ozuun", "Transport", 32, ozuun.galena),
    "obsidian": Design("Ozuun", "Frigate", 60, ozuun_large.obsidian),
    "basalt": Design("Ozuun", "Destroyer", 90, ozuun_large.basalt),
    "onyx": Design("Ozuun", "Battleship", 124, ozuun_large.onyx),
    "geode": Design("Ozuun", "Carrier", 152, ozuun_large.geode),
    "monolith": Design("Ozuun", "Orbital starbase", 200, ozuun_large.monolith),
    # Aurean Dominion (11 vessels)
    "glint": Design("Aurean", "Scout interceptor", 12, aurean.glint),
    "shard": Design("Aurean", "Light fighter", 15, aurean.shard),
    "lumen": Design("Aurean", "Courier", 16, aurean.lumen),
    "halo": Design("Aurean", "Strike fighter", 20, aurean.halo),
    "scepter": Design("Aurean", "Lance bomber", 26, aurean.scepter),
    "eclipse": Design("Aurean", "Heavy fighter", 27, aurean.eclipse),
    "obelisk": Design("Aurean", "Frigate", 64, aurean.obelisk),
    "corona": Design("Aurean", "Cruiser", 86, aurean.corona),
    "zenith": Design("Aurean", "Battleship", 124, aurean.zenith),
    "solstice": Design("Aurean", "Carrier", 148, aurean.solstice),
    "helios": Design("Aurean", "Orbital starbase", 200, aurean.helios),
}


def build_pair(key):
    design = DESIGNS[key]
    ships = [Ship(key.title(), design.faction, design.role, design.length_m, i) for i in range(2)]
    for ship in ships:
        design.recipe(ship)
    reference = ships[0].extent
    for ship in ships:
        ship.fit(reference)
    return tuple(ships)
