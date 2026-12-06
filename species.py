"""Native Safari creatures with a room-shortcut path, plus their portrait palettes."""

from typing import NamedTuple


class Species(NamedTuple):
    label: str
    native: str
    shape: str
    body: str
    accent: str
    watcher: bool = False


SLUGCAT_VARIANTS = {
    "White": "Выживший",
    "Yellow": "Монах",
    "Red": "Охотник",
    "Gourmand": "Гурман (Downpour)",
    "Artificer": "Артификатор (Downpour)",
    "Rivulet": "Ручеёк (Downpour)",
    "Spear": "Мастер копья (Downpour)",
    "Saint": "Святой (Downpour)",
    "Slugpup": "Слагпап (Downpour)",
    "Watcher": "Наблюдатель (The Watcher)",
}

FAMILIES = {
    "slugcat": "Слагкэт", "scavenger": "Мусорщик", "lizard": "Ящер",
    "mouse": "Грызун", "frog": "Прыгающее существо", "snail": "Улитка",
    "bug": "Жук", "spider": "Паук", "centipede": "Сороконожка",
    "flyer": "Летающее существо", "worm": "Червь и пиявка",
    "fish": "Рыба и кит", "rot": "Гниль и инспектор",
}


SPECIES = {
    "slugcat": Species("Слагкэт", "", "slugcat", "", ""),
    "scavenger": Species("Мусорщик", "Scavenger", "scavenger", "#7d6757", "#eac18e"),
    "elite_scavenger": Species("Элитный мусорщик", "ScavengerElite", "scavenger", "#624e45", "#e8624c"),
    "chieftain_scavenger": Species("Вождь мусорщиков", "ScavengerKing", "scavenger", "#372f31", "#eeb667"),
    "templar_scavenger": Species("Мусорщик-тамплиер", "ScavengerTemplar", "scavenger", "#4b424b", "#d0a6ea", True),
    "disciple_scavenger": Species("Мусорщик-послушник", "ScavengerDisciple", "scavenger", "#4d4352", "#ac93cf", True),
    "pink_lizard": Species("Розовый ящер", "PinkLizard", "lizard", "#362a3b", "#ef69b4"),
    "green_lizard": Species("Зелёный ящер", "GreenLizard", "lizard", "#263931", "#8bdd36"),
    "blue_lizard": Species("Синий ящер", "BlueLizard", "lizard", "#263651", "#56b9f1"),
    "yellow_lizard": Species("Жёлтый ящер", "YellowLizard", "lizard", "#422e28", "#f0ac40"),
    "white_lizard": Species("Белый ящер", "WhiteLizard", "lizard", "#a9b5b2", "#f2f4e3"),
    "red_lizard": Species("Красный ящер", "RedLizard", "lizard", "#3b222b", "#f24243"),
    "black_lizard": Species("Чёрный ящер", "BlackLizard", "lizard", "#20252d", "#8f969f"),
    "cyan_lizard": Species("Бирюзовый ящер", "CyanLizard", "lizard", "#273941", "#4bf2dd"),
    "salamander": Species("Саламандра", "Salamander", "lizard", "#4a4b60", "#d5a5bf"),
    "caramel_lizard": Species("Карамельный ящер", "SpitLizard", "lizard", "#4a3027", "#ce925b"),
    "eel_lizard": Species("Угревый ящер", "EelLizard", "lizard", "#243d3c", "#75c3a5"),
    "strawberry_lizard": Species("Клубничный ящер", "ZoopLizard", "lizard", "#a67989", "#ffd0de"),
    "train_lizard": Species("Ящер-поезд", "TrainLizard", "lizard", "#38253e", "#c84be7"),
    "blizzard_lizard": Species("Снежный ящер", "BlizzardLizard", "lizard", "#667983", "#e3f2f6", True),
    "basilisk_lizard": Species("Ящер-василиск", "BasiliskLizard", "lizard", "#343a2f", "#accf59", True),
    "indigo_lizard": Species("Ящер индиго", "IndigoLizard", "lizard", "#292b52", "#7377e8", True),
    "peach_lizard": Species("Персиковый ящер", "PeachLizard", "lizard", "#623f49", "#ffc194", True),
    "lantern_mouse": Species("Мышь-фонарь", "LanternMouse", "mouse", "#776171", "#f9ae56"),
    "rat": Species("Крыса", "Rat", "mouse", "#544238", "#ceafa2", True),
    "egg_bug": Species("Яичный жук", "EggBug", "bug", "#3c4d31", "#8ae26e"),
    "fire_bug": Species("Огненный жук", "FireBug", "bug", "#452b30", "#f25e48"),
    "drop_bug": Species("Жук-прыгун", "DropBug", "bug", "#d4d8c6", "#9fbcab"),
    "yeek": Species("Йик", "Yeek", "frog", "#567b43", "#b9d674"),
    "frog": Species("Лягушка", "Frog", "frog", "#446344", "#c0db7b", True),
    "snail": Species("Улитка", "Snail", "snail", "#625272", "#c696d5"),
    "spider": Species("Малый паук", "Spider", "spider", "#3c3841", "#a99dad"),
    "big_spider": Species("Большой паук", "BigSpider", "spider", "#312e32", "#bbba8d"),
    "spitter_spider": Species("Паук-плевун", "SpitterSpider", "spider", "#4c292b", "#ed7358"),
    "mother_spider": Species("Паучиха", "MotherSpider", "spider", "#584042", "#e8a4ad"),
    "ripple_spider": Species("Паук ряби", "RippleSpider", "spider", "#42375c", "#bc8aee", True),
    "centipede": Species("Сороконожка", "Centipede", "centipede", "#724a32", "#e08d45"),
    "small_centipede": Species("Малая сороконожка", "SmallCentipede", "centipede", "#7a5943", "#f0aa61"),
    "red_centipede": Species("Красная сороконожка", "RedCentipede", "centipede", "#592b30", "#f2533f"),
    "centiwing": Species("Крылатая сороконожка", "Centiwing", "centipede", "#4e6441", "#aad47a"),
    "aquapede": Species("Водная сороконожка", "AquaCenti", "centipede", "#284f55", "#55d6cf"),
    "cicada_a": Species("Светлая кальмар-цикада", "CicadaA", "flyer", "#c4c7bc", "#e3e3ed"),
    "cicada_b": Species("Тёмная кальмар-цикада", "CicadaB", "flyer", "#34323e", "#94a9bc"),
    "small_needle_worm": Species("Малый иглочервь", "SmallNeedleWorm", "worm", "#aa6e66", "#f1b6a0"),
    "big_needle_worm": Species("Большой иглочервь", "BigNeedleWorm", "worm", "#86494d", "#ed9e8e"),
    "tube_worm": Species("Трубочервь", "TubeWorm", "worm", "#596e65", "#a3daa6"),
    "jetfish": Species("Реактивная рыба", "JetFish", "fish", "#3d495b", "#a4c4db"),
    "leech": Species("Красная пиявка", "Leech", "worm", "#6a313b", "#d05754"),
    "sea_leech": Species("Морская пиявка", "SeaLeech", "worm", "#263e63", "#6e9bd7"),
    "jungle_leech": Species("Лесная пиявка", "JungleLeech", "worm", "#385844", "#83bb67"),
    "brother_long_legs": Species("Малая гниль", "BrotherLongLegs", "rot", "#574a36", "#ba9755"),
    "daddy_long_legs": Species("Синяя гниль", "DaddyLongLegs", "rot", "#313746", "#5c8dec"),
    "terror_long_legs": Species("Террор-гниль", "TerrorLongLegs", "rot", "#503242", "#db7790"),
    "hunter_daddy": Species("Гниль Охотника", "HunterDaddy", "rot", "#513545", "#c8738b"),
    "inspector": Species("Инспектор", "Inspector", "rot", "#38374b", "#83c9e6"),
    "barnacle": Species("Морской жёлудь", "Barnacle", "bug", "#325962", "#9cc9bc", True),
    "big_moth": Species("Большая моль", "BigMoth", "flyer", "#77647b", "#e9c5d6", True),
    "small_moth": Species("Малая моль", "SmallMoth", "flyer", "#887a87", "#f0d7dc", True),
    "fire_sprite": Species("Огненный дух", "FireSprite", "flyer", "#a44942", "#ffc56b", True),
    "angler": Species("Удильщик", "Angler", "fish", "#464b6a", "#9edfac", True),
    "tardigrade": Species("Тихоходка", "Tardigrade", "bug", "#a18a77", "#dac9ad", True),
    "sky_whale": Species("Небесный кит", "SkyWhale", "fish", "#547481", "#a2dad4", True),
}
