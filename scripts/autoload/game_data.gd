extends Node

const MAP_WIDTH: int = 18
const MAP_HEIGHT: int = 14
const RESERVE_DROP_CP_COST: int = 2
const TILE_SIZE_3D: float = 2.0
const ELEV_STEP_3D: float = 0.95

var heroes: Array[Dictionary] = []
var enemies: Array[Dictionary] = []
var relics: Array[Dictionary] = []
var maps: Array[Dictionary] = []
var codex_entries: Array[Dictionary] = []
var difficulties: Dictionary = {}

var _hero_map: Dictionary = {}
var _enemy_map: Dictionary = {}
var _relic_map: Dictionary = {}


func _init() -> void:
	_build_difficulties()
	_build_heroes()
	_build_enemies()
	_build_relics()
	_build_maps()
	_build_codex()


static func grid_to_world(pos: Vector2i, elev: int = 0) -> Vector3:
	return Vector3(
		(float(pos.x) - 8.5) * TILE_SIZE_3D,
		float(elev) * ELEV_STEP_3D,
		(float(pos.y) - 6.5) * TILE_SIZE_3D
	)


static func world_to_grid(world_pos: Vector3) -> Vector2i:
	var gx: int = int(round((world_pos.x / TILE_SIZE_3D) + 8.5))
	var gy: int = int(round((world_pos.z / TILE_SIZE_3D) + 6.5))
	return Vector2i(gx, gy)


static func tile_char_to_kind(ch: String) -> String:
	match ch:
		"#":
			return "wall"
		"v":
			return "chasm"
		"b":
			return "bridge"
		"C":
			return "cover"
		"P":
			return "pillar"
		"h":
			return "hazard"
		"O":
			return "objective"
		"B":
			return "enemy_base"
		"X":
			return "extraction"
		"D":
			return "drop_zone"
		"E":
			return "enemy_spawn"
		"W":
			return "boss_spawn"
		_:
			return "floor"


static func elev_char_to_int(ch: String) -> int:
	match ch:
		"-", "v":
			return -1
		"0":
			return 0
		"1":
			return 1
		"2":
			return 2
		"3":
			return 3
		_:
			if ch.is_valid_int():
				return ch.to_int()
			return 0


func get_heroes() -> Array[Dictionary]:
	return heroes


func get_hero(id: String) -> Dictionary:
	if _hero_map.has(id):
		return (_hero_map[id] as Dictionary).duplicate(true)
	return {}


func get_enemies() -> Array[Dictionary]:
	return enemies


func get_enemy_template(kind: String) -> Dictionary:
	if _enemy_map.has(kind):
		return (_enemy_map[kind] as Dictionary).duplicate(true)
	return {}


func get_relics() -> Array[Dictionary]:
	return relics


func get_relic(id: String) -> Dictionary:
	if _relic_map.has(id):
		return (_relic_map[id] as Dictionary).duplicate(true)
	return {}


func get_maps() -> Array[Dictionary]:
	return maps


func get_map(index: int) -> Dictionary:
	if index >= 0 and index < maps.size():
		return maps[index].duplicate(true)
	return maps[0].duplicate(true) if not maps.is_empty() else {}


func get_codex_entries() -> Array[Dictionary]:
	return codex_entries


func get_difficulty_mult(diff_id: String) -> Dictionary:
	if difficulties.has(diff_id):
		return (difficulties[diff_id] as Dictionary).duplicate(true)
	return (difficulties["veteran"] as Dictionary).duplicate(true)


func _build_difficulties() -> void:
	difficulties = {
		"scout": {
			"id": "scout",
			"name": "Scout (Easy)",
			"enemy_hp": 0.60,
			"enemy_dmg": 0.45,
			"hero_hp_mult": 1.35,
			"start_cp_bonus": 2,
			"rp_mult": 1.00,
			"aegis_free_cp": true,
			"desc": "Heroic Crusade mode (+35% Hero HP, 0-CP Aegis Shield, forgiving enemy damage)."
		},
		"veteran": {
			"id": "veteran",
			"name": "Veteran",
			"enemy_hp": 0.80,
			"enemy_dmg": 0.68,
			"hero_hp_mult": 1.20,
			"start_cp_bonus": 0,
			"rp_mult": 1.00,
			"aegis_free_cp": false,
			"desc": "Balanced tactical crusade — 3 AP, Stun Executions & Pod AP Refills."
		},
		"deathwing": {
			"id": "deathwing",
			"name": "Deathwing",
			"enemy_hp": 1.10,
			"enemy_dmg": 1.00,
			"hero_hp_mult": 1.00,
			"start_cp_bonus": 0,
			"rp_mult": 1.35,
			"aegis_free_cp": false,
			"desc": "Relentless elite enemies & lethal bosses for +35% Requisition."
		}
	}


func _make_skill(
	id: String,
	name_str: String,
	description: String,
	hotkey: String,
	ap_cost: int,
	cp_cost: int,
	range_val: int,
	cooldown: int,
	target_type: String,
	shape: String,
	effect_kind: String,
	base_damage: int,
	heal_amount: int,
	armor_pierce: int,
	ignores_cover: bool,
	status_applied: String,
	status_turns: int,
	status_potency: float,
	color: Color
) -> Dictionary:
	return {
		"id": id,
		"name": name_str,
		"description": description,
		"hotkey": hotkey,
		"ap_cost": ap_cost,
		"cp_cost": cp_cost,
		"range": range_val,
		"cooldown": cooldown,
		"target_type": target_type,
		"shape": shape,
		"effect_kind": effect_kind,
		"base_damage": base_damage,
		"heal_amount": heal_amount,
		"armor_pierce": armor_pierce,
		"ignores_cover": ignores_cover,
		"status_applied": status_applied,
		"status_turns": status_turns,
		"status_potency": status_potency,
		"color": color
	}


func _build_heroes() -> void:
	heroes = [
		{
			"id": "azrael_varro",
			"name": "Azrael Varro",
			"title": "Master of the Strike Force",
			"wing": "deathwing",
			"portrait": "res://assets/images/portraits/azrael_varro.png",
			"primary_color": Color(0.11, 0.30, 0.18),
			"accent_color": Color(0.84, 0.72, 0.38),
			"max_hp": 140,
			"armor": 6,
			"move_range": 4,
			"weapon_range": 5,
			"base_damage": 26,
			"crit_chance": 20,
			"passive_name": "Lion's Aura",
			"passive_desc": "Allies within 2 tiles gain +10% crit chance and steady resolve.",
			"lore": "Keeper of the Fourth Company's obsidian standard, Varro breaks fortified xenos ridges with synchronized orbital fire.",
			"skills": [
				_make_skill(
					"plasma_volley", "Plasma Volley",
					"High-intensity armor-piercing plasma salvo (32 dmg, Pierce 6). Shatters weak pillars.",
					"Q", 1, 0, 5, 1, "enemy", "single", "plasma_shot",
					32, 0, 6, false, "", 0, 0.0, Color(0.28, 0.90, 1.0)
				),
				_make_skill(
					"lions_litany", "Lion's Litany",
					"Battle oath granting self and allies within radius 3 +25% damage (2t), +1 AP, and +15 Shield.",
					"E", 1, 2, 3, 2, "self", "radius3", "aura_litany",
					0, 0, 0, true, "litany", 2, 0.25, Color(0.95, 0.80, 0.32)
				),
				_make_skill(
					"orbital_lance", "Orbital Cannon",
					"Strike Cruiser beam anywhere on map (65 dmg, Pierce 10) in a 3-tile cross pattern. Destroys Bases & cover.",
					"R", 1, 3, 18, 3, "enemy_or_tile", "cross3", "orbital_lance",
					65, 0, 10, true, "", 0, 0.0, Color(1.0, 0.84, 0.26)
				)
			]
		},
		{
			"id": "iolan",
			"name": "Brother Iolan",
			"title": "Hellblaster Purifier",
			"wing": "greenwing",
			"portrait": "res://assets/images/portraits/iolan.png",
			"primary_color": Color(0.10, 0.28, 0.16),
			"accent_color": Color(0.25, 0.88, 0.96),
			"max_hp": 110,
			"armor": 4,
			"move_range": 4,
			"weapon_range": 6,
			"base_damage": 28,
			"crit_chance": 18,
			"passive_name": "Volatile Coils",
			"passive_desc": "Basic plasma attacks ignore 2 points of enemy armor.",
			"lore": "Entrusted with an unstable relic plasma incinerator, Iolan bathes bunkers in blue-white solar fire.",
			"skills": [
				_make_skill(
					"overcharge_blast", "Overcharge Blast",
					"Detonate superheated plasma in radius 1, dealing 38 damage and inflicting Burning (10/t, 2t).",
					"Q", 1, 1, 6, 1, "enemy_or_tile", "radius1", "plasma_aoe",
					38, 0, 4, false, "burning", 2, 10.0, Color(0.24, 0.92, 1.0)
				),
				_make_skill(
					"thermal_vent", "Thermal Vent",
					"Purge reactor heat in a ring1 wave: 26 damage, knockback 1, Burning (10/t), and +20 personal Shield.",
					"E", 1, 1, 0, 2, "self", "ring1", "thermal_vent",
					26, 0, 3, true, "burning", 2, 10.0, Color(1.0, 0.56, 0.18)
				)
			]
		},
		{
			"id": "marek",
			"name": "Brother Marek",
			"title": "Apothecary of the Inner Circle",
			"wing": "deathwing",
			"portrait": "res://assets/images/portraits/marek.png",
			"primary_color": Color(0.76, 0.74, 0.67),
			"accent_color": Color(0.18, 0.62, 0.36),
			"max_hp": 115,
			"armor": 5,
			"move_range": 5,
			"weapon_range": 5,
			"base_damage": 22,
			"crit_chance": 14,
			"passive_name": "Gene-Seed Vigil",
			"passive_desc": "Starts each turn restoring +12 HP to self and wounded allies within radius 2.",
			"lore": "Sworn to safeguard both flesh and the Chapter's secrets, Marek marches where boltfire is thickest.",
			"skills": [
				_make_skill(
					"narthecium_mend", "Narthecium Mend",
					"Restore 55 HP, grant +15 Shield, and cleanse all negative status effects (self or ally).",
					"Q", 1, 0, 4, 1, "ally", "single", "heal_cleanse",
					0, 55, 0, true, "", 0, 0.0, Color(0.28, 0.96, 0.58)
				),
				_make_skill(
					"stimm_surge", "Stimm Surge",
					"Combat stimm injection: grants target ally +1 AP, +2 Move, and +20% Crit for 2 turns.",
					"E", 1, 1, 4, 2, "ally", "single", "stimm_surge",
					0, 0, 0, true, "stimm", 2, 20.0, Color(0.45, 1.0, 0.70)
				)
			]
		},
		{
			"id": "rusk",
			"name": "Sergeant Rusk",
			"title": "Ravenwing Shadowblade",
			"wing": "ravenwing",
			"portrait": "res://assets/images/portraits/rusk.png",
			"primary_color": Color(0.08, 0.09, 0.11),
			"accent_color": Color(0.75, 0.22, 0.22),
			"max_hp": 110,
			"armor": 4,
			"move_range": 6,
			"weapon_range": 4,
			"base_damage": 30,
			"crit_chance": 28,
			"passive_name": "Flanking Predator",
			"passive_desc": "Gains +20% damage when attacking flanked targets.",
			"lore": "A phantom of the Second Company who strikes from choking shroud clouds before vanishing into ruin.",
			"skills": [
				_make_skill(
					"shadow_leap", "Shadow Leap",
					"Teleport within range 5, gain +20 Shield, and slash the highest-HP adjacent enemy for 48 damage (Pierce 6).",
					"Q", 1, 1, 5, 2, "tile", "single", "shadow_leap",
					48, 0, 6, true, "", 0, 0.0, Color(0.78, 0.32, 0.96)
				),
				_make_skill(
					"shroud_grenade", "Shroud Grenade",
					"Deploy dense 3x3 smoke veil for 2 turns (-45% ranged dmg taken inside).",
					"E", 1, 1, 5, 2, "enemy_or_tile", "radius1", "smoke_grenade",
					0, 0, 0, true, "", 2, 0.0, Color(0.68, 0.74, 0.80)
				)
			]
		},
		{
			"id": "soren",
			"name": "Brother Soren",
			"title": "Heavy Intercessor Bastion",
			"wing": "greenwing",
			"portrait": "res://assets/images/portraits/soren.png",
			"primary_color": Color(0.11, 0.29, 0.17),
			"accent_color": Color(0.82, 0.56, 0.22),
			"max_hp": 130,
			"armor": 6,
			"move_range": 4,
			"weapon_range": 6,
			"base_damage": 26,
			"crit_chance": 18,
			"passive_name": "Unbreakable Wall",
			"passive_desc": "Takes 2 less damage from ranged attacks while in cover.",
			"lore": "Soren anchors elevated firebases with rhythmic heavy bolter storms that pin entire warbands.",
			"skills": [
				_make_skill(
					"suppressing_barrage", "Suppressing Barrage",
					"Fire a sweeping line3 burst dealing 28 damage and applying Suppressed (1 turn).",
					"Q", 1, 1, 6, 1, "enemy_or_tile", "line3", "suppress_line",
					28, 0, 3, false, "suppressed", 1, 0.30, Color(1.0, 0.72, 0.24)
				),
				_make_skill(
					"fortified_overwatch", "Fortified Overwatch",
					"Brace for 2 automatic reaction shots (26 dmg each) and gain +15 Shield.",
					"E", 1, 1, 0, 1, "self", "single", "fortified_overwatch",
					26, 0, 2, false, "overwatch", 1, 2.0, Color(0.95, 0.84, 0.38)
				)
			]
		},
		{
			"id": "galen",
			"name": "Codicier Galen",
			"title": "Librarian of Interromancy",
			"wing": "inner_circle",
			"portrait": "res://assets/images/portraits/galen.png",
			"primary_color": Color(0.09, 0.25, 0.18),
			"accent_color": Color(0.48, 0.86, 1.0),
			"max_hp": 105,
			"armor": 4,
			"move_range": 4,
			"weapon_range": 7,
			"base_damage": 24,
			"crit_chance": 24,
			"passive_name": "Warp Sight",
			"passive_desc": "Psychic bolts suffer zero accuracy penalty from smoke or distance.",
			"lore": "Clad in Calibanite green ceramite and hooded bone robes, Galen unravels enemy minds with cold Calibanite dread.",
			"skills": [
				_make_skill(
					"mind_worm", "Mind Worm",
					"Psychic lance ignoring cover and armor: 36 true damage, Stuns 1t, and cancels Boss charging slam.",
					"Q", 1, 1, 7, 2, "enemy", "single", "mind_worm",
					36, 0, 99, true, "stunned", 1, 1.0, Color(0.42, 0.76, 1.0)
				),
				_make_skill(
					"aversion_hex", "Aversion Hex",
					"Deal 16 psychic dmg in radius 1 and apply Hexed (2t: +25% dmg taken, -25% dmg dealt).",
					"E", 1, 2, 6, 2, "enemy_or_tile", "radius1", "aversion_hex",
					16, 0, 99, true, "hexed", 2, 0.25, Color(0.64, 0.38, 1.0)
				)
			]
		}
	]

	_hero_map.clear()
	for h: Dictionary in heroes:
		_hero_map[str(h["id"])] = h


func _build_enemies() -> void:
	enemies = [
		{
			"kind": "ork_boy",
			"name": "Ork Boy",
			"faction": "orks",
			"is_boss": false,
			"portrait": "",
			"color": Color(0.30, 0.56, 0.22),
			"accent": Color(0.76, 0.22, 0.16),
			"max_hp": 38,
			"armor": 1,
			"max_stun": 2,
			"move_range": 4,
			"weapon_range": 2,
			"base_damage": 10,
			"crit_chance": 8,
			"xp_reward": 20,
			"telegraph_name": "Choppa Charge",
			"telegraph_shape": "single"
		},
		{
			"kind": "ork_loota",
			"name": "Ork Loota",
			"faction": "orks",
			"is_boss": false,
			"portrait": "",
			"color": Color(0.26, 0.48, 0.26),
			"accent": Color(0.92, 0.68, 0.22),
			"max_hp": 40,
			"armor": 1,
			"max_stun": 2,
			"move_range": 3,
			"weapon_range": 5,
			"base_damage": 11,
			"crit_chance": 10,
			"xp_reward": 25,
			"telegraph_name": "Deffgun Spray",
			"telegraph_shape": "single"
		},
		{
			"kind": "ork_nob",
			"name": "Ork Nob",
			"faction": "orks",
			"is_boss": false,
			"portrait": "",
			"color": Color(0.24, 0.46, 0.18),
			"accent": Color(0.88, 0.30, 0.16),
			"max_hp": 64,
			"armor": 2,
			"max_stun": 3,
			"move_range": 3,
			"weapon_range": 3,
			"base_damage": 15,
			"crit_chance": 12,
			"xp_reward": 40,
			"telegraph_name": "Power Klaw Cleave",
			"telegraph_shape": "single"
		},
		{
			"kind": "ork_warboss",
			"name": "Warboss Grimjaw",
			"faction": "orks",
			"is_boss": true,
			"portrait": "res://assets/images/portraits/boss_grimjaw.png",
			"color": Color(0.20, 0.40, 0.14),
			"accent": Color(0.98, 0.42, 0.14),
			"max_hp": 150,
			"armor": 3,
			"max_stun": 5,
			"move_range": 3,
			"weapon_range": 4,
			"base_damage": 20,
			"crit_chance": 16,
			"xp_reward": 120,
			"telegraph_name": "WAAAGH! Seismic Slam",
			"telegraph_shape": "radius1"
		},
		{
			"kind": "cultist",
			"name": "Xenos Cultist",
			"faction": "tyranids",
			"is_boss": false,
			"portrait": "",
			"color": Color(0.46, 0.34, 0.56),
			"accent": Color(0.62, 0.88, 0.32),
			"max_hp": 30,
			"armor": 0,
			"max_stun": 2,
			"move_range": 4,
			"weapon_range": 4,
			"base_damage": 9,
			"crit_chance": 8,
			"xp_reward": 18,
			"telegraph_name": "Autogun Volley",
			"telegraph_shape": "single"
		},
		{
			"kind": "genestealer",
			"name": "Genestealer",
			"faction": "tyranids",
			"is_boss": false,
			"portrait": "",
			"color": Color(0.32, 0.18, 0.48),
			"accent": Color(0.90, 0.24, 0.58),
			"max_hp": 48,
			"armor": 1,
			"max_stun": 3,
			"move_range": 4,
			"weapon_range": 2,
			"base_damage": 15,
			"crit_chance": 18,
			"xp_reward": 35,
			"telegraph_name": "Rending Claws",
			"telegraph_shape": "single"
		},
		{
			"kind": "broodlord",
			"name": "Broodlord Patriarch",
			"faction": "tyranids",
			"is_boss": true,
			"portrait": "res://assets/images/portraits/boss_patriarch.png",
			"color": Color(0.28, 0.10, 0.42),
			"accent": Color(0.42, 1.0, 0.48),
			"max_hp": 150,
			"armor": 3,
			"max_stun": 5,
			"move_range": 4,
			"weapon_range": 3,
			"base_damage": 20,
			"crit_chance": 18,
			"xp_reward": 130,
			"telegraph_name": "Brood Psychic Shriek",
			"telegraph_shape": "cross3"
		},
		{
			"kind": "heretic_astartes",
			"name": "Heretic Astartes",
			"faction": "chaos",
			"is_boss": false,
			"portrait": "",
			"color": Color(0.38, 0.10, 0.14),
			"accent": Color(0.84, 0.62, 0.26),
			"max_hp": 56,
			"armor": 2,
			"max_stun": 3,
			"move_range": 4,
			"weapon_range": 5,
			"base_damage": 14,
			"crit_chance": 14,
			"xp_reward": 38,
			"telegraph_name": "Corrupted Bolter",
			"telegraph_shape": "single"
		},
		{
			"kind": "chaos_havoc",
			"name": "Chaos Havoc",
			"faction": "chaos",
			"is_boss": false,
			"portrait": "",
			"color": Color(0.28, 0.08, 0.20),
			"accent": Color(0.95, 0.34, 0.90),
			"max_hp": 54,
			"armor": 2,
			"max_stun": 3,
			"move_range": 3,
			"weapon_range": 6,
			"base_damage": 16,
			"crit_chance": 16,
			"xp_reward": 45,
			"telegraph_name": "Lascannon Beam",
			"telegraph_shape": "single"
		},
		{
			"kind": "fallen_lord",
			"name": "Fallen Lord Malakor",
			"faction": "chaos",
			"is_boss": true,
			"portrait": "res://assets/images/portraits/boss_malakor.png",
			"color": Color(0.14, 0.08, 0.20),
			"accent": Color(0.94, 0.22, 0.86),
			"max_hp": 185,
			"armor": 4,
			"max_stun": 5,
			"move_range": 4,
			"weapon_range": 5,
			"base_damage": 23,
			"crit_chance": 20,
			"xp_reward": 180,
			"telegraph_name": "Warpfire Cleave",
			"telegraph_shape": "radius1"
		}
	]

	_enemy_map.clear()
	for e: Dictionary in enemies:
		_enemy_map[str(e["kind"])] = e


func _build_relics() -> void:
	relics = [
		# 4 Weapons
		{
			"id": "w_caliban_blade",
			"name": "Calibanite Warblade",
			"slot": "weapon",
			"cost": 45,
			"desc": "+5 Damage, +4% Crit chance.",
			"hp_bonus": 0, "armor_bonus": 0, "move_bonus": 0, "range_bonus": 0,
			"damage_bonus": 5, "crit_bonus": 4, "armor_pierce_bonus": 0
		},
		{
			"id": "w_lion_roar",
			"name": "Lion's Roar Combi-Plasma",
			"slot": "weapon",
			"cost": 95,
			"desc": "+8 Damage, +1 Range, +2 Armor Pierce.",
			"hp_bonus": 0, "armor_bonus": 0, "move_bonus": 0, "range_bonus": 1,
			"damage_bonus": 8, "crit_bonus": 0, "armor_pierce_bonus": 2
		},
		{
			"id": "w_heavenfall_halberd",
			"name": "Heavenfall Glaive",
			"slot": "weapon",
			"cost": 140,
			"desc": "+11 Damage, +10% Crit, +3 Armor Pierce.",
			"hp_bonus": 0, "armor_bonus": 0, "move_bonus": 0, "range_bonus": 0,
			"damage_bonus": 11, "crit_bonus": 10, "armor_pierce_bonus": 3
		},
		{
			"id": "w_blade_of_truth",
			"name": "Sword of Secrets",
			"slot": "weapon",
			"cost": 180,
			"desc": "+15 Damage, +12% Crit, +4 Armor Pierce.",
			"hp_bonus": 0, "armor_bonus": 0, "move_bonus": 0, "range_bonus": 0,
			"damage_bonus": 15, "crit_bonus": 12, "armor_pierce_bonus": 4
		},
		# 4 Armor
		{
			"id": "a_aegis_plate",
			"name": "Reinforced Mk.X Plate",
			"slot": "armor",
			"cost": 40,
			"desc": "+18 Max HP, +1 Armor.",
			"hp_bonus": 18, "armor_bonus": 1, "move_bonus": 0, "range_bonus": 0,
			"damage_bonus": 0, "crit_bonus": 0, "armor_pierce_bonus": 0
		},
		{
			"id": "a_deathwing_tactical",
			"name": "Deathwing Bastion Plate",
			"slot": "armor",
			"cost": 90,
			"desc": "+30 Max HP, +2 Armor.",
			"hp_bonus": 30, "armor_bonus": 2, "move_bonus": 0, "range_bonus": 0,
			"damage_bonus": 0, "crit_bonus": 0, "armor_pierce_bonus": 0
		},
		{
			"id": "a_shroud_mantle",
			"name": "Mantle of Caliban",
			"slot": "armor",
			"cost": 125,
			"desc": "+22 Max HP, +2 Armor, +1 Move.",
			"hp_bonus": 22, "armor_bonus": 2, "move_bonus": 1, "range_bonus": 0,
			"damage_bonus": 0, "crit_bonus": 0, "armor_pierce_bonus": 0
		},
		{
			"id": "a_lions_aegis",
			"name": "Artificer Lion Aegis",
			"slot": "armor",
			"cost": 175,
			"desc": "+45 Max HP, +3 Armor.",
			"hp_bonus": 45, "armor_bonus": 3, "move_bonus": 0, "range_bonus": 0,
			"damage_bonus": 0, "crit_bonus": 0, "armor_pierce_bonus": 0
		},
		# 4 Wargear
		{
			"id": "g_auspex_scope",
			"name": "Preysense Auspex",
			"slot": "wargear",
			"cost": 50,
			"desc": "+1 Weapon Range, +6% Crit.",
			"hp_bonus": 0, "armor_bonus": 0, "move_bonus": 0, "range_bonus": 1,
			"damage_bonus": 0, "crit_bonus": 6, "armor_pierce_bonus": 0
		},
		{
			"id": "g_raven_thrusters",
			"name": "Ravenwing Servo-Boost",
			"slot": "wargear",
			"cost": 85,
			"desc": "+1 Move, +10 Max HP, +5% Crit.",
			"hp_bonus": 10, "armor_bonus": 0, "move_bonus": 1, "range_bonus": 0,
			"damage_bonus": 0, "crit_bonus": 5, "armor_pierce_bonus": 0
		},
		{
			"id": "g_rosarius",
			"name": "Iron Halo Rosarius",
			"slot": "wargear",
			"cost": 130,
			"desc": "+25 Max HP, +1 Armor, +4 Damage.",
			"hp_bonus": 25, "armor_bonus": 1, "move_bonus": 0, "range_bonus": 0,
			"damage_bonus": 4, "crit_bonus": 0, "armor_pierce_bonus": 0
		},
		{
			"id": "g_watch_key",
			"name": "Watcher's Reliquary",
			"slot": "wargear",
			"cost": 165,
			"desc": "+1 Range, +1 Move, +6 Damage, +8% Crit.",
			"hp_bonus": 0, "armor_bonus": 0, "move_bonus": 1, "range_bonus": 1,
			"damage_bonus": 6, "crit_bonus": 8, "armor_pierce_bonus": 0
		}
	]

	_relic_map.clear()
	for r: Dictionary in relics:
		_relic_map[str(r["id"])] = r


func _build_maps() -> void:
	maps = [
		{
			"id": "op1_ashen_landing",
			"index": 0,
			"title": "I. Ashen Landing",
			"subtitle": "Magma Ridge & Warboss Citadel",
			"theme": "ashen_landing",
			"briefing": "Drop onto the western ash ridge, breach the northern slag causeway or twin magma chasm bridges, shatter all 3 Ork Forward Bases, and slay Warboss Grimjaw atop the eastern forge citadel.",
			"objective_type": "destroy_bases_and_boss",
			"objective_summary": "Destroy 3 Ork Bases & Slay Warboss Grimjaw",
			"base_rp": 110,
			"par_turns": 9,
			"boss_kind": "ork_warboss",
			"layout": [
				"#######vv#########",
				"#vv.C..vv..C.B.Cv#",
				"#vP..C.bb.E..P..v#",
				"#..C...bb..C..E..#",
				"#..P.h.vvv..C.P..#",
				"#.DC...vvvC.E..C.#",
				"#.DD..P.bb...B.W.#",
				"#.DD..P.bbC.E..C.#",
				"#.D..h.vvv..C.P..#",
				"#..C...vvv..h....#",
				"#..P.C..bb.E..C..#",
				"#v..C...bb.P.B.Cv#",
				"#vv...h.vv...C.vv#",
				"########vv########"
			],
			"elevation": [
				"0000000--000000000",
				"0--1110--0011111-0",
				"0-11111111111111-0",
				"011111011111111110",
				"0111000---00122110",
				"0111000---01122210",
				"011100000001122220",
				"011100000001122220",
				"0111000---01122210",
				"0011000---00112110",
				"001100000001111100",
				"0-00000000011111-0",
				"0--00000--00011--0",
				"00000000--00000000"
			],
			"spawns": [
				{"pos": Vector2i(10, 2), "kind": "ork_loota"},
				{"pos": Vector2i(14, 3), "kind": "ork_loota"},
				{"pos": Vector2i(12, 5), "kind": "ork_boy"},
				{"pos": Vector2i(12, 7), "kind": "ork_nob"},
				{"pos": Vector2i(11, 10), "kind": "ork_boy"},
				{"pos": Vector2i(15, 6), "kind": "ork_warboss"}
			],
			"ambient_color": Color(0.28, 0.16, 0.11),
			"fog_color": Color(0.14, 0.08, 0.06),
			"sun_color": Color(1.0, 0.72, 0.44),
			"accent_color": Color(1.0, 0.42, 0.12)
		},
		{
			"id": "op2_hive_catacombs",
			"index": 1,
			"title": "II. Hive Catacombs",
			"subtitle": "Acid Refinery & Brood Nest",
			"theme": "hive_catacombs",
			"briefing": "Insert onto the southwest refinery platform and fight diagonally across industrial acid catwalks to shatter the Synaptic Beacon and slay the Broodlord Patriarch inside the northeast brood nest.",
			"objective_type": "destroy_beacon_and_boss",
			"objective_summary": "Destroy Synaptic Beacon & Slay Broodlord Patriarch",
			"base_rp": 140,
			"par_turns": 10,
			"boss_kind": "broodlord",
			"layout": [
				"########vvvv######",
				"#vv.C..Pvvvv.C..v#",
				"#v..P.C.bbbb..C.E#",
				"#v.C..E.vvvv.P.W.#",
				"#..b..h.vvvv.O..C#",
				"#..b.C..C.P..C...#",
				"#vvb..C..E.C.bbbb#",
				"#vvb.P.h...P.vbvv#",
				"#.DC.b..C..C.vbvv#",
				"#.DD.b..P..b.E.C.#",
				"#.DD.vv.C..b..P..#",
				"#.DC.vv..E.C..C.v#",
				"#vv..vvvv...C..vv#",
				"#####vvvv#########"
			],
			"elevation": [
				"00000000----000000",
				"0--11111----1122-0",
				"0-1111111111122220",
				"0-111111----122220",
				"00010000----122220",
				"000100000000112210",
				"0--100000000111110",
				"0--1000000001-1--0",
				"0111000000001-1--0",
				"011100000000001100",
				"01110--00000001100",
				"01110--000000011-0",
				"0--00----000000--0",
				"00000----000000000"
			],
			"spawns": [
				{"pos": Vector2i(6, 3), "kind": "cultist"},
				{"pos": Vector2i(9, 6), "kind": "genestealer"},
				{"pos": Vector2i(9, 11), "kind": "cultist"},
				{"pos": Vector2i(13, 9), "kind": "genestealer"},
				{"pos": Vector2i(16, 2), "kind": "genestealer"},
				{"pos": Vector2i(15, 3), "kind": "broodlord"}
			],
			"ambient_color": Color(0.11, 0.22, 0.14),
			"fog_color": Color(0.05, 0.11, 0.07),
			"sun_color": Color(0.68, 0.94, 0.62),
			"accent_color": Color(0.32, 0.96, 0.42)
		},
		{
			"id": "op3_gothic_basilica",
			"index": 2,
			"title": "III. Gothic Basilica",
			"subtitle": "Grand Nave & Twin Cloisters",
			"theme": "gothic_basilica",
			"briefing": "Ascend the royal crimson nave flanked by sunken mist crypts and arch bridges. Claim the Fallen Cipher from the high altar apse and extract at least 2 heroes via either choir cloister.",
			"objective_type": "recover_cipher_and_extract",
			"objective_summary": "Recover Fallen Cipher & Extract 2 Heroes",
			"base_rp": 165,
			"par_turns": 10,
			"boss_kind": "",
			"layout": [
				"##################",
				"#..C.P..C..P..C..#",
				"#.P..vvbbvv..E.C.#",
				"#..C.vvbbvv.P..XX#",
				"#..P..C..P.C..C..#",
				"#.DD.P...C..E.P..#",
				"#.DD....C..O..C..#",
				"#.DD....C..E..C..#",
				"#.DD.P...C....P..#",
				"#..P..C..P.C..C..#",
				"#..C.vvbbvv.P..XX#",
				"#.P..vvbbvv..E.C.#",
				"#..C.P..C..P..C..#",
				"##################"
			],
			"elevation": [
				"000000000000000000",
				"000011111111111100",
				"00001--11--1111100",
				"00001--11--1111110",
				"000011111122211110",
				"000001111122211110",
				"000001111222211110",
				"000001111222211110",
				"000001111122211110",
				"000011111122211110",
				"00001--11--1111110",
				"00001--11--1111100",
				"000011111111111100",
				"000000000000000000"
			],
			"spawns": [
				{"pos": Vector2i(13, 2), "kind": "chaos_havoc"},
				{"pos": Vector2i(8, 5), "kind": "heretic_astartes"},
				{"pos": Vector2i(12, 5), "kind": "heretic_astartes"},
				{"pos": Vector2i(11, 7), "kind": "heretic_astartes"},
				{"pos": Vector2i(12, 8), "kind": "ork_nob"},
				{"pos": Vector2i(13, 11), "kind": "chaos_havoc"}
			],
			"ambient_color": Color(0.18, 0.16, 0.22),
			"fog_color": Color(0.08, 0.08, 0.13),
			"sun_color": Color(0.96, 0.86, 0.68),
			"accent_color": Color(0.86, 0.72, 0.34)
		},
		{
			"id": "op4_warp_sanctum",
			"index": 3,
			"title": "IV. Warp Sanctum",
			"subtitle": "Shattered Archipelago & Rift Heart",
			"theme": "warp_sanctum",
			"briefing": "Cross runic obsidian bridges uniting five floating islands over the screaming warp abyss. Shatter both northern and southern Warp Relays and execute Fallen Lord Malakor atop his daemon dais.",
			"objective_type": "destroy_relays_and_boss",
			"objective_summary": "Destroy 2 Warp Relays & Slay Fallen Lord Malakor",
			"base_rp": 220,
			"par_turns": 11,
			"boss_kind": "fallen_lord",
			"layout": [
				"##vvvvvvvvvvvvvv##",
				"#vvvvv.C..C.vvvvv#",
				"vvvvvvP.O.E.vvvvvv",
				"vvvvvv.C..C.bbvvvv",
				"vvvvbbbvvvvv..P.v#",
				"v.DD.vvvvvvv.C..C#",
				"v.DDbb.C.E.bbC.W.#",
				"v.DDbb.C.E.bbC...#",
				"v.DD.vvvvvvv.C..C#",
				"vvvvbbbvvvvv..P.v#",
				"vvvvvv.C..C.bbvvvv",
				"vvvvvvP.O.E.vvvvvv",
				"#vvvvv.C..C.vvvvv#",
				"##vvvvvvvvvvvvvv##"
			],
			"elevation": [
				"00--------------00",
				"0-----111111-----0",
				"------111111------",
				"------11111111----",
				"----011-----1111-0",
				"-0000-------112220",
				"-00001111111112220",
				"-00001111111112220",
				"-0000-------112220",
				"----011-----1111-0",
				"------11111111----",
				"------111111------",
				"0-----111111-----0",
				"00--------------00"
			],
			"spawns": [
				{"pos": Vector2i(10, 2), "kind": "heretic_astartes"},
				{"pos": Vector2i(9, 6), "kind": "chaos_havoc"},
				{"pos": Vector2i(9, 7), "kind": "heretic_astartes"},
				{"pos": Vector2i(10, 11), "kind": "chaos_havoc"},
				{"pos": Vector2i(12, 5), "kind": "heretic_astartes"},
				{"pos": Vector2i(15, 6), "kind": "fallen_lord"}
			],
			"ambient_color": Color(0.20, 0.08, 0.28),
			"fog_color": Color(0.09, 0.04, 0.14),
			"sun_color": Color(0.84, 0.62, 1.0),
			"accent_color": Color(0.92, 0.24, 0.90)
		}
	]


func _build_codex() -> void:
	codex_entries = [
		{
			"id": "chapter_lore",
			"category": "Chapter Lore",
			"title": "Sons of the Lion",
			"body": "The Dark Angels are the First Legion, unyielding masters of plasma warfare, Terminator assaults, and clandestine shadow strikes. Beneath solemn robes of forest green and bone white lies a relentless hunt for the Fallen."
		},
		{
			"id": "high_ground_3d",
			"category": "Tactics",
			"title": "High Ground 3D Advantage",
			"body": "Controlling elevated ridges, cathedral steps, and citadel daises grants decisive superiority. Units attacking from higher elevation gain +15% Damage, +10% Crit Chance, and +1 Weapon Range. Adjacent tiles may only be traversed if elevation differs by at most 1 step."
		},
		{
			"id": "cover_and_flanking",
			"category": "Tactics",
			"title": "Directional Cover & Flanking",
			"body": "Sandbags, pillars, walls, Drop Pods, and Shroud Smoke protect defenders along the direction of incoming fire. Advance along perpendicular lanes to flank enemies for full unmitigated damage and crit pressure."
		},
		{
			"id": "destructible_pillars",
			"category": "Tactics",
			"title": "Destructible Cover & Pillars",
			"body": "Gothic pillars block movement and line of sight, but heavy plasma blasts, Orbital Lances, and Melta Bombs shatter them into traversable rubble cover. Orbital Lance strikes obliterate cover entirely."
		},
		{
			"id": "drop_pods",
			"category": "Tactics",
			"title": "Reserve Drop Pods (2 CP)",
			"body": "Keep up to 2 specialists in orbital reserve aboard the strike cruiser. Spend 2 Command Points during any squad turn to slam a Drop Pod into a drop zone or near an active Drop Beacon. The pod persists as hard cover."
		},
		{
			"id": "bestiary_grimjaw",
			"category": "Bestiary",
			"title": "Warboss Grimjaw",
			"body": "An armored juggernaut atop the Ashen Landing citadel. Telegraphs seismic radius-1 slams—reposition or apply Suppressed/Stunned before the blow lands."
		},
		{
			"id": "bestiary_patriarch",
			"category": "Bestiary",
			"title": "Broodlord Patriarch",
			"body": "Alpha bio-horror lurking within the Hive Catacombs. Uses blistering movement and cross3 psychic shrieks across narrow toxic catwalks."
		},
		{
			"id": "bestiary_malakor",
			"category": "Bestiary",
			"title": "Fallen Lord Malakor",
			"body": "A renegade champion wielding corrupted Calibanite relic steel inside the Warp Sanctum. Shatter the Warp Relays while chaining Aversion Hex and Mind Worm to bring him low."
		}
	]
