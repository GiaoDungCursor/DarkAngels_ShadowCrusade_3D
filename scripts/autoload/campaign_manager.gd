extends Node

signal campaign_changed
signal settings_changed

const SAVE_PATH: String = "user://save_crusade.json"

var has_save: bool = false
var requisition_points: int = 120
var mission_records: Dictionary = {}
var unlocked_relic_ids: Array[String] = []
var hero_progress: Dictionary = {}
var settings: Dictionary = {}

# Active mission handoff fields
var pending_mission_index: int = 0
var pending_active_hero_ids: Array[String] = ["azrael_varro", "iolan", "marek", "rusk"]
var pending_reserve_hero_ids: Array[String] = ["soren", "galen"]
var pending_drop_zone: Vector2i = Vector2i(2, 6)
var last_mission_result: Dictionary = {}
var cutscene_preview_request: Dictionary = {}

var _game_data_override: Node = null


func _init() -> void:
	_reset_defaults()


func _ready() -> void:
	load_save()


func set_game_data_ref(gd: Node) -> void:
	_game_data_override = gd
	_ensure_hero_progress_entries()


func _get_gd() -> Node:
	if _game_data_override != null:
		return _game_data_override
	var tree: SceneTree = Engine.get_main_loop() as SceneTree
	if tree != null and tree.root != null and tree.root.has_node("GameData"):
		return tree.root.get_node("GameData")
	return null


func _reset_defaults() -> void:
	has_save = false
	requisition_points = 120
	mission_records = {}
	unlocked_relic_ids = []
	hero_progress = {}
	settings = {
		"difficulty": "scout",
		"master_volume": 0.85,
		"bgm_volume": 0.65,
		"sfx_volume": 0.90,
		"muted": false,
		"show_grid": true,
		"show_threat": true,
		"show_intents": true,
		"camera_shake": true,
		"auto_cutscenes": true,
		"show_tutorial": true
	}
	pending_mission_index = 0
	pending_active_hero_ids = ["azrael_varro", "iolan", "marek", "rusk"]
	pending_reserve_hero_ids = ["soren", "galen"]
	pending_drop_zone = Vector2i(2, 6)
	last_mission_result = {}
	_ensure_hero_progress_entries()


func _ensure_hero_progress_entries() -> void:
	var default_ids: Array[String] = ["azrael_varro", "iolan", "marek", "rusk", "soren", "galen"]
	var gd: Node = _get_gd()
	if gd != null and gd.has_method("get_heroes"):
		var hero_list: Array = gd.call("get_heroes")
		if not hero_list.is_empty():
			default_ids.clear()
			for h: Variant in hero_list:
				if h is Dictionary:
					default_ids.append(str((h as Dictionary).get("id", "")))

	for hid: String in default_ids:
		if hid.is_empty():
			continue
		if not hero_progress.has(hid):
			hero_progress[hid] = {
				"xp": 0,
				"rank": 1,
				"weapon": "",
				"armor": "",
				"wargear": ""
			}


static func xp_to_rank(xp: int) -> int:
	if xp >= 700:
		return 5
	if xp >= 450:
		return 4
	if xp >= 250:
		return 3
	if xp >= 100:
		return 2
	return 1


func new_crusade() -> void:
	_reset_defaults()
	save_game()
	campaign_changed.emit()
	settings_changed.emit()


func load_save(path: String = SAVE_PATH) -> bool:
	if not FileAccess.file_exists(path):
		has_save = false
		_ensure_hero_progress_entries()
		return false

	var file: FileAccess = FileAccess.open(path, FileAccess.READ)
	if file == null:
		has_save = false
		return false

	var raw_text: String = file.get_as_text()
	file.close()

	var parsed: Variant = JSON.parse_string(raw_text)
	if not (parsed is Dictionary):
		has_save = false
		return false

	var data: Dictionary = parsed as Dictionary
	requisition_points = int(data.get("requisition_points", 120))
	mission_records = (data.get("mission_records", {}) as Dictionary).duplicate(true)

	unlocked_relic_ids.clear()
	var raw_relics: Variant = data.get("unlocked_relic_ids", [])
	if raw_relics is Array:
		for rid: Variant in (raw_relics as Array):
			unlocked_relic_ids.append(str(rid))

	hero_progress = (data.get("hero_progress", {}) as Dictionary).duplicate(true)
	_ensure_hero_progress_entries()

	var raw_settings: Variant = data.get("settings", {})
	if raw_settings is Dictionary:
		for key: Variant in (raw_settings as Dictionary).keys():
			settings[str(key)] = (raw_settings as Dictionary)[key]

	pending_mission_index = int(data.get("pending_mission_index", 0))
	var raw_active: Variant = data.get("pending_active_hero_ids", [])
	if raw_active is Array and not (raw_active as Array).is_empty():
		pending_active_hero_ids.clear()
		for hid: Variant in (raw_active as Array):
			pending_active_hero_ids.append(str(hid))
	var raw_reserve: Variant = data.get("pending_reserve_hero_ids", [])
	if raw_reserve is Array:
		pending_reserve_hero_ids.clear()
		for hid: Variant in (raw_reserve as Array):
			pending_reserve_hero_ids.append(str(hid))

	var dz_x: int = int(data.get("pending_drop_zone_x", 2))
	var dz_y: int = int(data.get("pending_drop_zone_y", 6))
	pending_drop_zone = Vector2i(dz_x, dz_y)

	has_save = true
	campaign_changed.emit()
	settings_changed.emit()
	return true


func save_game(path: String = SAVE_PATH) -> bool:
	var payload: Dictionary = {
		"version": 1,
		"requisition_points": requisition_points,
		"mission_records": mission_records,
		"unlocked_relic_ids": unlocked_relic_ids,
		"hero_progress": hero_progress,
		"settings": settings,
		"pending_mission_index": pending_mission_index,
		"pending_active_hero_ids": pending_active_hero_ids,
		"pending_reserve_hero_ids": pending_reserve_hero_ids,
		"pending_drop_zone_x": pending_drop_zone.x,
		"pending_drop_zone_y": pending_drop_zone.y
	}

	var json_str: String = JSON.stringify(payload, "\t")
	var file: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		push_warning("CampaignManager: failed to save crusade to %s (err=%d)" % [path, FileAccess.get_open_error()])
		return false
	file.store_string(json_str)
	file.close()
	has_save = true
	return true


func get_hero_effective_stats(hero_id: String) -> Dictionary:
	var gd: Node = _get_gd()
	var base: Dictionary = {}
	if gd != null and gd.has_method("get_hero"):
		base = gd.call("get_hero", hero_id)
	if base.is_empty():
		return {}

	_ensure_hero_progress_entries()
	var prog: Dictionary = hero_progress.get(hero_id, {"xp": 0, "rank": 1, "weapon": "", "armor": "", "wargear": ""})
	var rank: int = max(1, int(prog.get("rank", 1)))
	var rank_levels: int = rank - 1

	var max_hp: int = int(base.get("max_hp", 100)) + rank_levels * 8
	var armor: int = int(base.get("armor", 0))
	var move_range: int = int(base.get("move_range", 4))
	var weapon_range: int = int(base.get("weapon_range", 4))
	var base_damage: int = int(base.get("base_damage", 18)) + rank_levels * 2
	var crit_chance: int = int(base.get("crit_chance", 10)) + rank_levels * 2
	var armor_pierce_bonus: int = 0

	var slots: Array[String] = ["weapon", "armor", "wargear"]
	for slot: String in slots:
		var relic_id: String = str(prog.get(slot, ""))
		if relic_id.is_empty() or gd == null or not gd.has_method("get_relic"):
			continue
		var relic: Dictionary = gd.call("get_relic", relic_id)
		if relic.is_empty():
			continue
		max_hp += int(relic.get("hp_bonus", 0))
		armor += int(relic.get("armor_bonus", 0))
		move_range += int(relic.get("move_bonus", 0))
		weapon_range += int(relic.get("range_bonus", 0))
		base_damage += int(relic.get("damage_bonus", 0))
		crit_chance += int(relic.get("crit_bonus", 0))
		armor_pierce_bonus += int(relic.get("armor_pierce_bonus", 0))

	base["max_hp"] = max_hp
	base["armor"] = armor
	base["move_range"] = move_range
	base["weapon_range"] = weapon_range
	base["base_damage"] = base_damage
	base["crit_chance"] = clampi(crit_chance, 0, 95)
	base["armor_pierce_bonus"] = armor_pierce_bonus
	base["xp"] = int(prog.get("xp", 0))
	base["rank"] = rank
	base["weapon"] = str(prog.get("weapon", ""))
	base["armor_relic"] = str(prog.get("armor", ""))
	base["wargear"] = str(prog.get("wargear", ""))
	return base


func buy_and_equip_relic(hero_id: String, relic_id: String) -> bool:
	var gd: Node = _get_gd()
	if gd == null or not gd.has_method("get_relic"):
		return false
	var relic: Dictionary = gd.call("get_relic", relic_id)
	if relic.is_empty():
		return false

	_ensure_hero_progress_entries()
	if not hero_progress.has(hero_id):
		return false

	if not unlocked_relic_ids.has(relic_id):
		var cost: int = int(relic.get("cost", 0))
		if requisition_points < cost:
			return false
		requisition_points -= cost
		unlocked_relic_ids.append(relic_id)

	var ok: bool = equip_relic(hero_id, relic_id)
	if ok:
		save_game()
	return ok


func equip_relic(hero_id: String, relic_id: String) -> bool:
	if not unlocked_relic_ids.has(relic_id):
		return false
	var gd: Node = _get_gd()
	if gd == null or not gd.has_method("get_relic"):
		return false
	var relic: Dictionary = gd.call("get_relic", relic_id)
	if relic.is_empty():
		return false

	_ensure_hero_progress_entries()
	if not hero_progress.has(hero_id):
		return false

	var slot: String = str(relic.get("slot", ""))
	if slot != "weapon" and slot != "armor" and slot != "wargear":
		return false

	# Unequip from any other hero holding the same unique relic
	for other_id: Variant in hero_progress.keys():
		var other_prog: Dictionary = hero_progress[other_id]
		if str(other_prog.get(slot, "")) == relic_id:
			other_prog[slot] = ""

	var prog: Dictionary = hero_progress[hero_id]
	prog[slot] = relic_id
	hero_progress[hero_id] = prog
	save_game()
	campaign_changed.emit()
	return true


func record_mission_result(result: Dictionary) -> void:
	last_mission_result = result.duplicate(true)
	var mission_id: String = str(result.get("mission_id", ""))
	var mission_index: int = int(result.get("mission_index", 0))
	var victory: bool = bool(result.get("victory", false))
	var earned_rp: int = int(result.get("earned_rp", 0))
	var earned_stars: int = int(result.get("earned_stars", 0))
	var turns: int = int(result.get("turns", 0))

	requisition_points += earned_rp

	if not mission_id.is_empty():
		var prev: Dictionary = mission_records.get(mission_id, {
			"index": mission_index,
			"cleared": false,
			"best_stars": 0,
			"best_turns": 999
		})
		if victory:
			prev["cleared"] = true
			prev["best_stars"] = maxi(int(prev.get("best_stars", 0)), earned_stars)
			prev["best_turns"] = mini(int(prev.get("best_turns", 999)), turns)
		prev["index"] = mission_index
		mission_records[mission_id] = prev

	var xp_awards: Variant = result.get("xp_awards", {})
	if xp_awards is Dictionary:
		_ensure_hero_progress_entries()
		for hid_var: Variant in (xp_awards as Dictionary).keys():
			var hid: String = str(hid_var)
			if not hero_progress.has(hid):
				continue
			var prog: Dictionary = hero_progress[hid]
			var new_xp: int = int(prog.get("xp", 0)) + int((xp_awards as Dictionary)[hid_var])
			prog["xp"] = new_xp
			prog["rank"] = xp_to_rank(new_xp)
			hero_progress[hid] = prog

	if victory and mission_index + 1 < 4:
		pending_mission_index = maxi(pending_mission_index, mission_index + 1)

	save_game()
	campaign_changed.emit()


func update_setting(key: String, value: Variant) -> void:
	settings[key] = value
	save_game()
	settings_changed.emit()


func is_mission_unlocked(idx: int) -> bool:
	if idx <= 0:
		return true
	var gd: Node = _get_gd()
	if gd != null and gd.has_method("get_map"):
		var prev_map: Dictionary = gd.call("get_map", idx - 1)
		var prev_id: String = str(prev_map.get("id", ""))
		if not prev_id.is_empty() and mission_records.has(prev_id):
			return bool((mission_records[prev_id] as Dictionary).get("cleared", false))
	for rec_val: Variant in mission_records.values():
		if rec_val is Dictionary:
			var rec: Dictionary = rec_val as Dictionary
			if int(rec.get("index", -1)) == idx - 1 and bool(rec.get("cleared", false)):
				return true
	return false


func get_total_stars() -> int:
	var total: int = 0
	for rec_val: Variant in mission_records.values():
		if rec_val is Dictionary:
			total += int((rec_val as Dictionary).get("best_stars", 0))
	return total
