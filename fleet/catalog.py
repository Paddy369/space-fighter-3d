"""One catalogue drives both the Blender scenes and the game exports."""

from typing import Callable, NamedTuple

from . import terran
from .model import Ship


class Design(NamedTuple):
    faction: str
    role: str
    length_m: float
    recipe: Callable[[Ship], None]


DESIGNS = {
    "kestrel": Design("Terran", "Interceptor", 14, terran.kestrel),
    "bulwark": Design("Terran", "Heavy fighter", 23, terran.bulwark),
    "lancer": Design("Terran", "Destroyer", 74, terran.lancer),
    "bastion": Design("Terran", "Capital ship", 128, terran.bastion),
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
