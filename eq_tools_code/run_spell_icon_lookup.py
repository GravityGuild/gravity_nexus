from spell_icons import SpellIcons
from parse_spells import get_spells
from eq_spells import EQSpells


def run_lookup(spell_name: str):
    icons = SpellIcons("N:\\MachineLearning\\gravity_nexus\\app\\resources\\spell_tga")
    spells = get_spells("C:/Program Files (x86)/P1999/spells_us.txt", spell_icons=icons)
    eq = EQSpells(spells)

    # Access an icon
    spell = eq.all_spells.get(spell_name)
    if spell and spell.icon:
        spell.icon.show()


if __name__ == "__main__":
    run_lookup("Frostreaver's Blessing")
