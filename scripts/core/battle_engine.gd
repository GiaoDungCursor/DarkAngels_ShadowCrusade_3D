class_name BattleEngine
extends Node

const TP = preload("res://scripts/core/tactical_pathfinder.gd")

signal state_changed
signal unit_moved(unit_id: String, path: Array, is_hero: bool)
signal vfx_triggered(event: Dictionary)
signal phase_changed(phase: String, turn: int, banner_text: String)
signal mission_ended(victory: bool, summary: Dictionary)
signal log_added(entry: Dictionary)
signal action_rejected(reason: String, tile: Vector2i)
signal pod_activated(pod_id: int, enemy_count: int)
signal unit_executed(hero_uid: String, target_pos: Vector2i, is_kill: bool)
signal story_beat_triggered(beat_id: String)
signal all_enemies_cleared(directive_text: String, focus_pos: Vector2i)

const HERO_BASE_AP: int = 3
const MAX_COMMAND_POINTS: int = 10
const CP_REGEN_PER_TURN: int = 3
const AEGIS_SHIELD_BASE: int = 25
const AEGIS_SHIELD_DEATHWING: int = 35
const AEGIS_CP_COST: int = 1
const AEGIS_CD: int = 1
const FORCE_STRIKE_CP_COST: int = 1
const FORCE_STRIKE_DMG_BONUS: int = 12
const FORCE_STRIKE_STUN_BONUS: int = 2
const EXECUTE_BOSS_DAMAGE: int = 80
const EXECUTE_MAX_RANGE: int = 5
const HIGH_GROUND_DMG_MULT: float = 1.15
const HIGH_GROUND_CRIT_BONUS: int = 10
const HIGH_GROUND_RANGE_BONUS: int = 1
const COVER_DMG_MULT: float = 0.60
const SMOKE_DMG_MULT: float = 0.55
const COVER_HIT_PENALTY: int = 18
const RESERVE_DROP_CP_COST: int = 2
const BASE_HP_MAX: int = 60
const RELAY_HP_MAX: int = 55
const MELTA_BOMB_DAMAGE: int = 120
const MELTA_BOMB_TURNS: int = 1
const MED_STIM_CP_COST: int = 1
const MED_STIM_HEAL: int = 35
const MED_STIM_SHIELD: int = 15
const MED_STIM_CD: int = 2
const AGGRO_RADIUS: int = 9

var mission_index: int = 0
var map_data: Dictionary = {}
var difficulty: String = "veteran"
var tile_overrides: Dictionary = {}

var squad: Array[Dictionary] = []
var reserve_squad: Array[Dictionary] = []
var enemies: Array[Dictionary] = []
var enemy_intents: Array[Dictionary] = []

var objectives: Array[Dictionary] = []
var active_bases: Array[Vector2i] = []
var base_hp: Dictionary = {}
var planted_bombs: Array[Dictionary] = []
var drop_beacons: Array[Vector2i] = []
var drop_pods: Array[Vector2i] = []
var smoke_tiles: Array[Dictionary] = []

var selected_hero_index: int = 0
var selected_reserve_index: int = -1
var selected_skill_id: String = ""
var action_mode: String = "move"
var hovered_tile: Vector2i = Vector2i(-1, -1)

var phase: String = "squad"
var turn_number: int = 1
var command_points: int = 6
var max_command_points: int = MAX_COMMAND_POINTS
var mission_status: String = "active"

var combat_log: Array[Dictionary] = []
var total_damage: int = 0
var enemies_killed: int = 0
var boss_defeated: bool = false
var relic_recovered: bool = false
var extracted_heroes: Array[String] = []
var earned_rp: int = 0
var earned_stars: int = 0
var selected_drop_zone: Vector2i = Vector2i(2, 6)

var _game_data_ref: Node = null
var _campaign_manager_ref: Node = null
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _next_uid: int = 1
var _undo_move_state: Dictionary = {}
var _beacon_deployed_this_turn: bool = false
var _cleared_drop_tiles: Array[Vector2i] = []
var _enemy_turn_hit_counts: Dictionary = {}
var _enemy_overwatch_triggered_this_turn: Dictionary = {}
var _activated_pods: Dictionary = {}
var _triggered_story_beats: Dictionary = {}
var _enemy_clear_announced: bool = false


func _init() -> void:
	_rng.randomize()


func set_game_data_ref(gd: Node) -> void:
	_game_data_ref = gd


func set_deterministic_seed(seed_value: int) -> void:
	_rng.seed = seed_value


func _get_gd() -> Node:
	if _game_data_ref != null:
		return _game_data_ref
	var tree: SceneTree = Engine.get_main_loop() as SceneTree
	if tree != null and tree.root != null and tree.root.has_node("GameData"):
		return tree.root.get_node("GameData")
	if is_inside_tree() and has_node("/root/GameData"):
		return get_node("/root/GameData")
	return null


func _get_cm() -> Node:
	if _campaign_manager_ref != null:
		return _campaign_manager_ref
	var tree: SceneTree = Engine.get_main_loop() as SceneTree
	if tree != null and tree.root != null and tree.root.has_node("CampaignManager"):
		return tree.root.get_node("CampaignManager")
	if is_inside_tree() and has_node("/root/CampaignManager"):
		return get_node("/root/CampaignManager")
	return null


func _new_id(prefix: String) -> String:
	var out: String = "%s_%d" % [prefix, _next_uid]
	_next_uid += 1
	return out


func start_mission(
	mission_idx: int,
	active_ids: Array,
	reserve_ids: Array,
	drop_zone: Vector2i,
	diff: String = "veteran",
	cm: Node = null
) -> void:
	_campaign_manager_ref = cm
	var gd: Node = _get_gd()
	if gd == null:
		push_error("BattleEngine: GameData singleton not found.")
		return

	mission_index = clampi(mission_idx, 0, gd.call("get_maps").size() - 1)
	map_data = gd.call("get_map", mission_index)
	difficulty = diff
	var diff_mult: Dictionary = gd.call("get_difficulty_mult", difficulty)

	tile_overrides.clear()
	squad.clear()
	reserve_squad.clear()
	enemies.clear()
	enemy_intents.clear()
	objectives.clear()
	active_bases.clear()
	base_hp.clear()
	planted_bombs.clear()
	drop_beacons.clear()
	drop_pods.clear()
	smoke_tiles.clear()
	combat_log.clear()
	extracted_heroes.clear()
	_undo_move_state.clear()
	_beacon_deployed_this_turn = false
	_cleared_drop_tiles.clear()
	_enemy_turn_hit_counts.clear()
	_enemy_overwatch_triggered_this_turn.clear()
	_activated_pods.clear()
	_triggered_story_beats.clear()
	_enemy_clear_announced = false

	selected_hero_index = 0
	selected_reserve_index = -1
	selected_skill_id = ""
	action_mode = "move"
	hovered_tile = Vector2i(-1, -1)
	phase = "squad"
	turn_number = 1
	max_command_points = MAX_COMMAND_POINTS
	command_points = mini(max_command_points, 6 + int(diff_mult.get("start_cp_bonus", 0)))
	mission_status = "active"
	total_damage = 0
	enemies_killed = 0
	boss_defeated = false
	relic_recovered = false
	earned_rp = 0
	earned_stars = 0
	selected_drop_zone = drop_zone

	_scan_map_features()
	_spawn_squad(active_ids, reserve_ids, drop_zone, diff_mult, gd)
	_spawn_enemies(diff_mult, gd)
	_update_enemy_engagement(false, false)
	_compute_enemy_intents()

	_add_log("OPERATION %s — %s" % [str(map_data.get("title", "")), str(map_data.get("objective_summary", ""))], Color(0.95, 0.80, 0.35))
	phase_changed.emit("squad", turn_number, "TURN 1 — SQUAD PHASE")
	state_changed.emit()


func _scan_map_features() -> void:
	var obj_type: String = str(map_data.get("objective_type", ""))
	var is_destroy_obj: bool = (obj_type == "destroy_beacon_and_boss" or obj_type == "destroy_relays_and_boss")

	for y: int in range(TP.MAP_HEIGHT):
		for x: int in range(TP.MAP_WIDTH):
			var p: Vector2i = Vector2i(x, y)
			var kind: String = TP.get_tile_kind(map_data, tile_overrides, p)
			if kind == "enemy_base":
				active_bases.append(p)
				base_hp[p] = BASE_HP_MAX
				objectives.append({
					"id": _new_id("base"),
					"type": "base",
					"pos": p,
					"hp": BASE_HP_MAX,
					"max_hp": BASE_HP_MAX,
					"completed": false,
					"label": "Ork Base"
				})
			elif kind == "objective":
				objectives.append({
					"id": _new_id("obj"),
					"type": "destroy_structure" if is_destroy_obj else "cipher",
					"pos": p,
					"hp": RELAY_HP_MAX if is_destroy_obj else 1,
					"max_hp": RELAY_HP_MAX if is_destroy_obj else 1,
					"completed": false,
					"label": "Warp Relay" if obj_type == "destroy_relays_and_boss" else ("Synaptic Beacon" if obj_type == "destroy_beacon_and_boss" else "Fallen Cipher")
				})


func _spawn_squad(active_ids: Array, reserve_ids: Array, drop_zone: Vector2i, diff_mult: Dictionary, gd: Node) -> void:
	var cm: Node = _get_cm()
	var hero_hp_mult: float = float(diff_mult.get("hero_hp_mult", 1.0))
	var dz_tiles: Array[Vector2i] = []
	for y: int in range(TP.MAP_HEIGHT):
		for x: int in range(TP.MAP_WIDTH):
			var p: Vector2i = Vector2i(x, y)
			if TP.get_tile_kind(map_data, tile_overrides, p) == "drop_zone":
				dz_tiles.append(p)

	# Sort drop zone tiles by distance to chosen drop_zone
	dz_tiles.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
		return TP.manhattan(a, drop_zone) < TP.manhattan(b, drop_zone)
	)

	var used: Dictionary = {}
	for i: int in range(active_ids.size()):
		var hid: String = str(active_ids[i])
		var stats: Dictionary = {}
		if cm != null and cm.has_method("get_hero_effective_stats"):
			stats = cm.call("get_hero_effective_stats", hid)
		if stats.is_empty():
			stats = gd.call("get_hero", hid)
		if stats.is_empty():
			continue

		var spawn_pos: Vector2i = Vector2i(2, 6)
		for cand: Vector2i in dz_tiles:
			if not used.has(cand) and TP.is_walkable(map_data, tile_overrides, cand):
				spawn_pos = cand
				break
		if used.has(spawn_pos):
			spawn_pos = _find_nearest_open_tile(spawn_pos, used)
		used[spawn_pos] = true

		squad.append(_build_hero_instance(stats, spawn_pos, true, hero_hp_mult))

	for r_id: Variant in reserve_ids:
		var hid_r: String = str(r_id)
		var stats_r: Dictionary = {}
		if cm != null and cm.has_method("get_hero_effective_stats"):
			stats_r = cm.call("get_hero_effective_stats", hid_r)
		if stats_r.is_empty():
			stats_r = gd.call("get_hero", hid_r)
		if stats_r.is_empty():
			continue
		reserve_squad.append(_build_hero_instance(stats_r, Vector2i(-1, -1), false, hero_hp_mult))


func _build_hero_instance(stats: Dictionary, pos: Vector2i, deployed: bool, hp_mult: float = 1.0) -> Dictionary:
	var cooldowns: Dictionary = {}
	var skills_arr: Array = stats.get("skills", [])
	for s_var: Variant in skills_arr:
		if s_var is Dictionary:
			cooldowns[str((s_var as Dictionary).get("id", ""))] = 0
	var scaled_max_hp: int = maxi(1, int(round(float(stats.get("max_hp", 100)) * hp_mult)))

	return {
		"uid": _new_id("hero"),
		"id": str(stats.get("id", "")),
		"name": str(stats.get("name", "Marine")),
		"title": str(stats.get("title", "")),
		"wing": str(stats.get("wing", "greenwing")),
		"portrait": str(stats.get("portrait", "")),
		"primary_color": stats.get("primary_color", Color(0.11, 0.30, 0.18)),
		"accent_color": stats.get("accent_color", Color(0.84, 0.72, 0.38)),
		"pos": pos,
		"facing": Vector2i(1, 0),
		"hp": scaled_max_hp,
		"max_hp": scaled_max_hp,
		"shield": 0,
		"armor": int(stats.get("armor", 4)),
		"armor_pierce_bonus": int(stats.get("armor_pierce_bonus", 0)),
		"move_range": int(stats.get("move_range", 4)),
		"weapon_range": int(stats.get("weapon_range", 4)),
		"base_damage": int(stats.get("base_damage", 20)),
		"crit_chance": int(stats.get("crit_chance", 15)),
		"passive_name": str(stats.get("passive_name", "")),
		"passive_desc": str(stats.get("passive_desc", "")),
		"skills": skills_arr.duplicate(true),
		"cooldowns": cooldowns,
		"statuses": {},
		"overwatch_shots": 0,
		"overwatch_dmg": 0,
		"ap": HERO_BASE_AP,
		"max_ap": HERO_BASE_AP,
		"aegis_cd": 0,
		"force_strike_armed": false,
		"has_moved": false,
		"has_acted": false,
		"second_wind_used": false,
		"med_stim_cd": 0,
		"alive": true,
		"deployed": deployed,
		"extracted": false
	}


func _spawn_enemies(diff_mult: Dictionary, gd: Node) -> void:
	var hp_mult: float = float(diff_mult.get("enemy_hp", 1.0))
	var dmg_mult: float = float(diff_mult.get("enemy_dmg", 1.0))
	var spawns: Array = map_data.get("spawns", [])
	var occupied: Dictionary = _get_occupied_positions()

	for sp_var: Variant in spawns:
		if not (sp_var is Dictionary):
			continue
		var sp: Dictionary = sp_var as Dictionary
		var kind: String = str(sp.get("kind", "ork_boy"))
		var tpl: Dictionary = gd.call("get_enemy_template", kind)
		if tpl.is_empty():
			continue

		var pos: Vector2i = sp.get("pos", Vector2i(12, 6))
		if not TP.is_walkable(map_data, tile_overrides, pos) or occupied.has(pos):
			pos = _find_nearest_open_tile(pos, occupied)
		occupied[pos] = true

		var max_hp_scaled: int = maxi(10, int(round(float(tpl.get("max_hp", 40)) * hp_mult)))
		var dmg_scaled: int = maxi(4, int(round(float(tpl.get("base_damage", 12)) * dmg_mult)))
		var is_boss_unit: bool = bool(tpl.get("is_boss", false))
		var max_stun_val: int = int(tpl.get("max_stun", 5 if is_boss_unit else 2))
		var pod_id_val: int = 1 if (is_boss_unit or pos.x >= 13) else 0

		enemies.append({
			"uid": _new_id("enemy"),
			"kind": kind,
			"name": str(tpl.get("name", kind)),
			"faction": str(tpl.get("faction", "orks")),
			"is_boss": is_boss_unit,
			"portrait": str(tpl.get("portrait", "")),
			"color": tpl.get("color", Color(0.5, 0.2, 0.2)),
			"accent": tpl.get("accent", Color(0.9, 0.3, 0.2)),
			"pos": pos,
			"facing": Vector2i(-1, 0),
			"hp": max_hp_scaled,
			"max_hp": max_hp_scaled,
			"max_stun": max_stun_val,
			"stun_hp": max_stun_val,
			"pod_id": pod_id_val,
			"armor": int(tpl.get("armor", 2)),
			"move_range": int(tpl.get("move_range", 3)),
			"weapon_range": int(tpl.get("weapon_range", 3)),
			"base_damage": dmg_scaled,
			"crit_chance": int(tpl.get("crit_chance", 10)),
			"xp_reward": int(tpl.get("xp_reward", 20)),
			"telegraph_name": str(tpl.get("telegraph_name", "Strike")),
			"telegraph_shape": str(tpl.get("telegraph_shape", "single")),
			"charged_slam_tiles": [] as Array[Vector2i],
			"slam_cooldown": 0,
			"engaged": false,
			"statuses": {},
			"alive": true
		})


func _find_nearest_open_tile(origin: Vector2i, occupied: Dictionary) -> Vector2i:
	for radius: int in range(0, 8):
		for dy: int in range(-radius, radius + 1):
			for dx: int in range(-radius, radius + 1):
				var p: Vector2i = origin + Vector2i(dx, dy)
				if TP.is_inside(p) and TP.is_walkable(map_data, tile_overrides, p) and not occupied.has(p):
					return p
	return origin


func _get_occupied_positions(ignore_uid: String = "") -> Dictionary:
	var occ: Dictionary = {}
	for h: Dictionary in squad:
		if bool(h.get("alive", false)) and bool(h.get("deployed", false)) and not bool(h.get("extracted", false)):
			if str(h.get("uid", "")) != ignore_uid:
				occ[h["pos"]] = true
	for e: Dictionary in enemies:
		if bool(e.get("alive", false)) and str(e.get("uid", "")) != ignore_uid:
			occ[e["pos"]] = true
	return occ


# ---------- Selection & Query API ----------

func get_selected_hero() -> Dictionary:
	if selected_hero_index >= 0 and selected_hero_index < squad.size():
		return squad[selected_hero_index]
	return {}


func get_selected_skill() -> Dictionary:
	if selected_skill_id.is_empty():
		return {}
	var hero: Dictionary = get_selected_hero()
	if hero.is_empty():
		return {}
	for s_var: Variant in hero.get("skills", []):
		if s_var is Dictionary and str((s_var as Dictionary).get("id", "")) == selected_skill_id:
			return s_var as Dictionary
	return {}


func get_hero_at(pos: Vector2i) -> Dictionary:
	for h: Dictionary in squad:
		if bool(h.get("alive", false)) and bool(h.get("deployed", false)) and not bool(h.get("extracted", false)):
			if h["pos"] == pos:
				return h
	return {}


func get_enemy_at(pos: Vector2i) -> Dictionary:
	for e: Dictionary in enemies:
		if bool(e.get("alive", false)) and e["pos"] == pos:
			return e
	return {}


func get_tile_kind(pos: Vector2i) -> String:
	return TP.get_tile_kind(map_data, tile_overrides, pos)


func get_tile_elevation(pos: Vector2i) -> int:
	return TP.get_elevation(map_data, pos)


func _is_hero_controllable(h: Dictionary) -> bool:
	return not h.is_empty() and bool(h.get("alive", false)) and bool(h.get("deployed", false)) and not bool(h.get("extracted", false))


func _ensure_valid_selected_hero() -> void:
	if selected_hero_index >= 0 and selected_hero_index < squad.size() and _is_hero_controllable(squad[selected_hero_index]):
		return
	var start_idx: int = maxi(0, selected_hero_index)
	var found_idx: int = -1
	for step: int in range(squad.size()):
		var idx: int = (start_idx + step) % squad.size()
		var h: Dictionary = squad[idx]
		if _is_hero_controllable(h) and int(h.get("ap", 0)) > 0:
			found_idx = idx
			break
	if found_idx < 0:
		for step: int in range(squad.size()):
			var idx: int = (start_idx + step) % squad.size()
			if _is_hero_controllable(squad[idx]):
				found_idx = idx
				break
	if found_idx >= 0:
		selected_hero_index = found_idx
		selected_skill_id = ""
		selected_reserve_index = -1
		action_mode = "move"
	elif not reserve_squad.is_empty() and command_points >= RESERVE_DROP_CP_COST:
		selected_skill_id = ""
		selected_reserve_index = 0
		action_mode = "deploy_reserve"


func _count_remaining_extractable_heroes() -> int:
	var count: int = 0
	for h: Dictionary in squad:
		if _is_hero_controllable(h):
			count += 1
	if command_points >= RESERVE_DROP_CP_COST:
		count += reserve_squad.size()
	return count


func are_all_enemies_dead() -> bool:
	return _all_enemies_dead()


func get_remaining_objective_directive() -> Dictionary:
	var focus_pos: Vector2i = Vector2i(-1, -1)
	var obj_type: String = str(map_data.get("objective_type", ""))
	if not active_bases.is_empty():
		focus_pos = active_bases[0]
		var plural: String = "S" if active_bases.size() > 1 else ""
		return {"text": "DESTROY %d ORK BASE%s" % [active_bases.size(), plural], "focus_pos": focus_pos}
	var struct_left: int = 0
	var struct_label: String = "OBJECTIVE"
	for obj: Dictionary in objectives:
		if not bool(obj.get("completed", false)) and str(obj.get("type", "")) == "destroy_structure":
			if focus_pos.x < 0:
				focus_pos = obj.get("pos", Vector2i(-1, -1)) as Vector2i
				struct_label = str(obj.get("label", "OBJECTIVE")).to_upper()
			struct_left += 1
	if struct_left > 0:
		var plural_s: String = "S" if struct_left > 1 else ""
		return {"text": "DESTROY %d %s%s" % [struct_left, struct_label, plural_s], "focus_pos": focus_pos}
	if obj_type == "recover_cipher_and_extract":
		if not relic_recovered:
			for obj: Dictionary in objectives:
				if not bool(obj.get("completed", false)) and str(obj.get("type", "")) == "cipher":
					focus_pos = obj.get("pos", Vector2i(-1, -1)) as Vector2i
					break
			return {"text": "RECOVER FALLEN CIPHER", "focus_pos": focus_pos}
		var sel_h: Dictionary = get_selected_hero()
		var hpos: Vector2i = sel_h.get("pos", Vector2i(0, 0)) as Vector2i
		var best_dist: int = 99999
		for y: int in range(TP.MAP_HEIGHT):
			for x: int in range(TP.MAP_WIDTH):
				var p: Vector2i = Vector2i(x, y)
				if get_tile_kind(p) == "extraction":
					var d: int = TP.manhattan(hpos, p)
					if d < best_dist:
						best_dist = d
						focus_pos = p
		return {"text": "EXTRACT HEROES (%d/2)" % mini(2, extracted_heroes.size()), "focus_pos": focus_pos}
	if not boss_defeated and not str(map_data.get("boss_kind", "")).is_empty():
		for e: Dictionary in enemies:
			if bool(e.get("alive", false)) and bool(e.get("is_boss", false)):
				focus_pos = e.get("pos", Vector2i(-1, -1)) as Vector2i
				return {"text": "SLAY %s" % str(e.get("name", "BOSS")).to_upper(), "focus_pos": focus_pos}
	return {"text": "FINISH REMAINING OBJECTIVES", "focus_pos": focus_pos}


func select_hero(idx: int) -> void:
	if idx < 0 or idx >= squad.size():
		return
	var h: Dictionary = squad[idx]
	if not bool(h.get("alive", false)) or not bool(h.get("deployed", false)) or bool(h.get("extracted", false)):
		return
	selected_hero_index = idx
	selected_reserve_index = -1
	selected_skill_id = ""
	action_mode = "move"
	state_changed.emit()


func has_any_ready_hero() -> bool:
	for h: Dictionary in squad:
		if bool(h.get("alive", false)) and bool(h.get("deployed", false)) and not bool(h.get("extracted", false)):
			if int(h.get("ap", 0)) > 0:
				return true
	return false


func select_next_ready_hero() -> bool:
	if squad.is_empty():
		return false
	for step: int in range(1, squad.size() + 1):
		var idx: int = (selected_hero_index + step) % squad.size()
		var h: Dictionary = squad[idx]
		if bool(h.get("alive", false)) and bool(h.get("deployed", false)) and not bool(h.get("extracted", false)):
			if int(h.get("ap", 0)) > 0:
				select_hero(idx)
				return true
	return false


func cycle_hero() -> void:
	if squad.is_empty():
		return
	for step: int in range(1, squad.size() + 1):
		var idx: int = (selected_hero_index + step) % squad.size()
		var h: Dictionary = squad[idx]
		if bool(h.get("alive", false)) and bool(h.get("deployed", false)) and not bool(h.get("extracted", false)):
			select_hero(idx)
			return


func select_reserve(idx: int) -> void:
	if idx < 0 or idx >= reserve_squad.size():
		return
	selected_reserve_index = idx
	selected_skill_id = ""
	action_mode = "deploy_reserve"
	state_changed.emit()


func set_action_mode(mode: String) -> void:
	action_mode = mode
	if mode != "skill":
		selected_skill_id = ""
	if mode != "deploy_reserve":
		selected_reserve_index = -1
	if mode == "overwatch":
		set_overwatch()
		return
	state_changed.emit()


func select_skill(skill_id: String) -> void:
	var hero: Dictionary = get_selected_hero()
	if hero.is_empty():
		return
	var prev_skill_id: String = selected_skill_id
	selected_skill_id = skill_id
	var skill: Dictionary = get_selected_skill()
	if skill.is_empty():
		selected_skill_id = prev_skill_id
		return
	var hero_pos: Vector2i = hero.get("pos", Vector2i(-1, -1))
	var cds: Dictionary = hero.get("cooldowns", {})
	var cd_left: int = int(cds.get(skill_id, 0))
	if cd_left > 0:
		selected_skill_id = prev_skill_id
		action_rejected.emit("Skill on Cooldown (%dt)" % cd_left, hero_pos)
		return
	var ap_cost: int = int(skill.get("ap_cost", 1))
	if int(hero.get("ap", 0)) < ap_cost:
		selected_skill_id = prev_skill_id
		action_rejected.emit("Not enough AP", hero_pos)
		return
	var cp_cost: int = int(skill.get("cp_cost", 0))
	if command_points < cp_cost:
		selected_skill_id = prev_skill_id
		action_rejected.emit("Need %d CP for %s" % [cp_cost, str(skill.get("name", "Skill"))], hero_pos)
		return
	if str(skill.get("target_type", "")) == "self":
		use_skill(hero["pos"])
		return
	action_mode = "skill"
	state_changed.emit()


func set_hovered_tile(pos: Vector2i) -> void:
	if hovered_tile != pos:
		hovered_tile = pos
		state_changed.emit()


func cancel_action() -> void:
	selected_skill_id = ""
	selected_reserve_index = -1
	action_mode = "move"
	state_changed.emit()


func handle_tile_tap(pos: Vector2i) -> void:
	if mission_status != "active" or phase != "squad":
		return
	if not TP.is_inside(pos):
		return

	if action_mode == "deploy_reserve" and selected_reserve_index >= 0:
		deploy_reserve_at(selected_reserve_index, pos)
		return

	var clicked_hero_idx: int = _find_hero_index_at(pos)
	if action_mode == "skill":
		var sk: Dictionary = get_selected_skill()
		if not sk.is_empty():
			var ttype: String = str(sk.get("target_type", "enemy"))
			if ttype == "self":
				use_skill(get_selected_hero().get("pos", pos))
				return
			use_skill(pos)
			return

	if action_mode == "plant_bomb":
		plant_bomb(pos)
		return

	if action_mode == "deploy_beacon":
		deploy_beacon(pos)
		return

	if clicked_hero_idx >= 0:
		select_hero(clicked_hero_idx)
		return

	if not _is_hero_controllable(get_selected_hero()):
		if not reserve_squad.is_empty() and command_points >= RESERVE_DROP_CP_COST:
			action_rejected.emit("Deploy a Reserve Marine [PODS] (2 CP)!", pos)
		else:
			action_rejected.emit("Select an active Battle-Brother!", pos)
		return

	var enemy: Dictionary = get_enemy_at(pos)
	var is_destructible_tile: bool = _is_destroyable_structure_at(pos)
	if not enemy.is_empty():
		if (action_mode == "move" or action_mode == "attack") and can_execute_enemy(get_selected_hero(), enemy):
			execute_enemy(pos)
			return
		attack_basic(pos)
		return
	if is_destructible_tile:
		attack_basic(pos)
		return

	# Strict target safety in attack mode so missed clicks near a Base never waste AP walking
	if action_mode == "attack":
		action_rejected.emit("No target here — click a crimson-framed target (or [M] to Move)", pos)
		return
	# Smart context-aware move: empty walkable tile moves hero in move mode
	move_hero(selected_hero_index, pos)


func _find_hero_index_at(pos: Vector2i) -> int:
	for i: int in range(squad.size()):
		var h: Dictionary = squad[i]
		if bool(h.get("alive", false)) and bool(h.get("deployed", false)) and not bool(h.get("extracted", false)):
			if h["pos"] == pos:
				return i
	return -1


func _is_destroyable_structure_at(pos: Vector2i) -> bool:
	if active_bases.has(pos):
		return true
	for obj: Dictionary in objectives:
		if not bool(obj.get("completed", false)) and obj.get("pos", Vector2i(-99, -99)) == pos:
			var t: String = str(obj.get("type", ""))
			if t == "base" or t == "destroy_structure":
				return true
	return false


func get_effective_move_range(hero: Dictionary) -> int:
	var m: int = int(hero.get("move_range", 4))
	var sts: Dictionary = hero.get("statuses", {})
	if sts.has("stimm"):
		m += 2
	if sts.has("suppressed"):
		m = maxi(1, m - 2)
	if sts.has("stunned"):
		return 0
	return m


func get_reachable_tiles() -> Array[Vector2i]:
	var hero: Dictionary = get_selected_hero()
	if not _is_hero_controllable(hero) or int(hero.get("ap", 0)) <= 0:
		return []
	var occ: Dictionary = _get_occupied_positions(str(hero.get("uid", "")))
	return TP.get_reachable_tiles(map_data, tile_overrides, hero["pos"], get_effective_move_range(hero), occ)


func get_threat_map() -> Dictionary:
	var reachable: Array[Vector2i] = get_reachable_tiles()
	return TP.compute_threat_map(reachable, enemies, map_data, tile_overrides, drop_pods, smoke_tiles)


func _get_effective_range_to(attacker_pos: Vector2i, base_range: int, target_pos: Vector2i) -> int:
	var att_elev: int = get_tile_elevation(attacker_pos)
	var tgt_elev: int = get_tile_elevation(target_pos)
	if att_elev > tgt_elev:
		return base_range + HIGH_GROUND_RANGE_BONUS
	return base_range


func get_attackable_tiles() -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var hero: Dictionary = get_selected_hero()
	if not _is_hero_controllable(hero) or int(hero.get("ap", 0)) <= 0:
		return out

	var origin: Vector2i = hero["pos"]
	if action_mode == "plant_bomb":
		for y: int in range(TP.MAP_HEIGHT):
			for x: int in range(TP.MAP_WIDTH):
				var p: Vector2i = Vector2i(x, y)
				if TP.manhattan(origin, p) <= 2:
					if not get_enemy_at(p).is_empty() or _is_destroyable_structure_at(p) or TP.is_walkable(map_data, tile_overrides, p):
						out.append(p)
		return out

	if action_mode == "deploy_beacon":
		for y: int in range(TP.MAP_HEIGHT):
			for x: int in range(TP.MAP_WIDTH):
				var p: Vector2i = Vector2i(x, y)
				if TP.manhattan(origin, p) <= 6 and TP.is_walkable(map_data, tile_overrides, p):
					out.append(p)
		return out

	if action_mode == "skill":
		var sk: Dictionary = get_selected_skill()
		if sk.is_empty():
			return out
		var sk_range: int = int(sk.get("range", 0))
		var ttype: String = str(sk.get("target_type", "enemy"))
		var ignores_los: bool = (str(sk.get("effect_kind", "")) == "orbital_lance" or str(sk.get("effect_kind", "")) == "mind_worm" or ttype == "self")
		if ttype == "self":
			out.append(origin)
			return out
		for y: int in range(TP.MAP_HEIGHT):
			for x: int in range(TP.MAP_WIDTH):
				var p: Vector2i = Vector2i(x, y)
				var eff_range: int = _get_effective_range_to(origin, sk_range, p)
				if TP.manhattan(origin, p) > eff_range:
					continue
				if not ignores_los and not TP.has_line_of_sight(map_data, tile_overrides, origin, p):
					continue
				if ttype == "ally":
					if not get_hero_at(p).is_empty():
						out.append(p)
				elif ttype == "tile":
					if TP.is_walkable(map_data, tile_overrides, p) and get_hero_at(p).is_empty() and get_enemy_at(p).is_empty():
						out.append(p)
				elif ttype == "enemy":
					if not get_enemy_at(p).is_empty() or _is_destroyable_structure_at(p):
						out.append(p)
				else:
					if get_tile_kind(p) != "chasm" and get_tile_kind(p) != "wall":
						out.append(p)
		return out

	var base_range: int = int(hero.get("weapon_range", 4))
	for e: Dictionary in enemies:
		if not bool(e.get("alive", false)):
			continue
		var ep: Vector2i = e["pos"]
		var eff_range: int = _get_effective_range_to(origin, base_range, ep)
		if TP.manhattan(origin, ep) <= eff_range and TP.has_line_of_sight(map_data, tile_overrides, origin, ep):
			out.append(ep)
	for bp: Vector2i in active_bases:
		var eff_range_b: int = _get_effective_range_to(origin, base_range, bp)
		if TP.manhattan(origin, bp) <= eff_range_b and TP.has_line_of_sight(map_data, tile_overrides, origin, bp):
			out.append(bp)
	for obj: Dictionary in objectives:
		if not bool(obj.get("completed", false)) and str(obj.get("type", "")) == "destroy_structure":
			var op: Vector2i = obj["pos"]
			var eff_range_o: int = _get_effective_range_to(origin, base_range, op)
			if TP.manhattan(origin, op) <= eff_range_o and TP.has_line_of_sight(map_data, tile_overrides, origin, op):
				out.append(op)
	return out


func get_deployable_drop_tiles() -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var occ: Dictionary = _get_occupied_positions()
	for y: int in range(TP.MAP_HEIGHT):
		for x: int in range(TP.MAP_WIDTH):
			var p: Vector2i = Vector2i(x, y)
			if not TP.is_walkable(map_data, tile_overrides, p) or occ.has(p):
				continue
			var valid: bool = (get_tile_kind(p) == "drop_zone") or _cleared_drop_tiles.has(p)
			if not valid:
				for b_pos: Vector2i in drop_beacons:
					if TP.manhattan(p, b_pos) <= 3:
						valid = true
						break
			if valid:
				out.append(p)
	return out


func get_preview_path(to_pos: Vector2i) -> Array[Vector2i]:
	var hero: Dictionary = get_selected_hero()
	if hero.is_empty() or not TP.is_inside(to_pos):
		return []
	var occ: Dictionary = _get_occupied_positions(str(hero.get("uid", "")))
	return TP.find_path(map_data, tile_overrides, hero["pos"], to_pos, occ, get_effective_move_range(hero))


func get_preview_aoe(target_pos: Vector2i) -> Array[Vector2i]:
	var hero: Dictionary = get_selected_hero()
	if hero.is_empty() or not TP.is_inside(target_pos):
		return []
	if action_mode == "skill":
		var sk: Dictionary = get_selected_skill()
		if not sk.is_empty():
			return TP.get_aoe_tiles(map_data, hero["pos"], target_pos, str(sk.get("shape", "single")))
	return [target_pos]


func get_shielded_heroes() -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for h: Dictionary in squad:
		if bool(h.get("alive", false)) and bool(h.get("deployed", false)) and int(h.get("shield", 0)) > 0:
			out.append(h["pos"])
	return out


func preview_attack(target_pos: Vector2i) -> Dictionary:
	var hero: Dictionary = get_selected_hero()
	if hero.is_empty():
		return {}
	var enemy: Dictionary = get_enemy_at(target_pos)
	var is_struct: bool = _is_destroyable_structure_at(target_pos)
	if enemy.is_empty() and not is_struct:
		return {}

	var origin: Vector2i = hero["pos"]
	var sk: Dictionary = get_selected_skill() if action_mode == "skill" else {}
	var is_skill: bool = not sk.is_empty()

	var base_dmg: float = float(sk.get("base_damage", 0)) if is_skill else float(hero.get("base_damage", 20))
	var force_armed: bool = (not is_skill) and bool(hero.get("force_strike_armed", false)) and command_points >= FORCE_STRIKE_CP_COST
	if force_armed:
		base_dmg += float(FORCE_STRIKE_DMG_BONUS)
	var armor_pierce: int = (int(sk.get("armor_pierce", 0)) if is_skill else 0) + int(hero.get("armor_pierce_bonus", 0))
	if not is_skill and str(hero.get("id", "")) == "iolan":
		armor_pierce += 2
	var ignores_cover: bool = bool(sk.get("ignores_cover", false)) if is_skill else false
	var target_armor: int = int(enemy.get("armor", 0)) if not enemy.is_empty() else 2
	var eff_armor: int = maxi(0, target_armor - armor_pierce)

	var att_elev: int = get_tile_elevation(origin)
	var tgt_elev: int = get_tile_elevation(target_pos)
	var high_ground: bool = att_elev > tgt_elev

	var in_cover: bool = false
	if not ignores_cover and not enemy.is_empty():
		in_cover = TP.has_directional_cover(map_data, tile_overrides, drop_pods, smoke_tiles, target_pos, origin)
	var is_flanking: bool = (not in_cover and not enemy.is_empty() and not ignores_cover)

	var dmg_mult: float = 1.0
	var statuses: Dictionary = hero.get("statuses", {})
	if statuses.has("litany"):
		dmg_mult *= 1.25
	if statuses.has("suppressed"):
		dmg_mult *= 0.70
	if high_ground:
		dmg_mult *= HIGH_GROUND_DMG_MULT
	if in_cover:
		dmg_mult *= COVER_DMG_MULT
	if is_flanking and str(hero.get("id", "")) == "rusk":
		dmg_mult *= 1.20
	if not enemy.is_empty() and (enemy.get("statuses", {}) as Dictionary).has("hexed"):
		dmg_mult *= 1.25

	var raw_avg: float = maxf(2.0, (base_dmg * dmg_mult) - float(eff_armor))
	var min_dmg: int = maxi(1, int(floor(raw_avg * 0.90)))
	var max_dmg: int = maxi(min_dmg, int(ceil(raw_avg * 1.10)))

	# Chaos Gate deterministic 100% hit guarantee (cover mitigates damage, never whiffs shots!)
	var hit_chance: int = 100

	var crit_chance: int = int(hero.get("crit_chance", 15))
	if high_ground:
		crit_chance += HIGH_GROUND_CRIT_BONUS
	if statuses.has("stimm"):
		crit_chance += 20
	if _has_adjacent_leader_aura(hero):
		crit_chance += 10
	crit_chance = clampi(crit_chance, 0, 95)

	var stun_damage: int = 0
	if is_skill:
		var ek: String = str(sk.get("effect_kind", ""))
		if ek == "mind_worm":
			stun_damage = int(enemy.get("max_stun", 5)) if not enemy.is_empty() else 5
		elif ek == "thermal_vent" or ek == "shadow_leap" or ek == "suppress_line" or ek == "orbital_lance":
			stun_damage = 2
		elif base_dmg > 0.0:
			stun_damage = 1
	else:
		stun_damage = 1 + (FORCE_STRIKE_STUN_BONUS if force_armed else 0)

	var status_label: String = ""
	if is_skill:
		var sa: String = str(sk.get("status_applied", ""))
		if not sa.is_empty():
			status_label = "%s (%dt)" % [sa.capitalize(), int(sk.get("status_turns", 1))]

	return {
		"min_dmg": min_dmg,
		"max_dmg": max_dmg,
		"avg_dmg": int(round(raw_avg)),
		"hit_chance": hit_chance,
		"crit_chance": crit_chance,
		"stun_damage": stun_damage,
		"force_strike": force_armed,
		"can_execute": (not enemy.is_empty()) and can_execute_enemy(hero, enemy),
		"cover_label": "In Cover" if in_cover else ("Flanked" if is_flanking else "Open"),
		"high_ground": high_ground,
		"is_flanking": is_flanking,
		"armor_pierce": armor_pierce,
		"ignores_cover": ignores_cover,
		"status_label": status_label,
		"target_name": str(enemy.get("name", "Structure")) if not enemy.is_empty() else _get_structure_name(target_pos),
		"skill_name": str(sk.get("name", "Force Strike" if force_armed else "Basic Attack")) if (is_skill or force_armed) else "Basic Attack"
	}


func _has_adjacent_leader_aura(hero: Dictionary) -> bool:
	var h_pos: Vector2i = hero["pos"]
	for other: Dictionary in squad:
		if not bool(other.get("alive", false)) or not bool(other.get("deployed", false)):
			continue
		if str(other.get("id", "")) == "azrael_varro" and str(other.get("uid", "")) != str(hero.get("uid", "")):
			if TP.manhattan(h_pos, other["pos"]) <= 2:
				return true
	return false


func _get_structure_name(pos: Vector2i) -> String:
	for obj: Dictionary in objectives:
		if obj.get("pos", Vector2i(-99, -99)) == pos:
			return str(obj.get("label", "Objective"))
	if active_bases.has(pos):
		return "Ork Base"
	return "Structure"


# ---------- Hero Actions ----------

func move_hero(hero_idx: int, dest: Vector2i) -> bool:
	if mission_status != "active" or phase != "squad":
		return false
	if hero_idx < 0 or hero_idx >= squad.size():
		return false
	var hero: Dictionary = squad[hero_idx]
	if not bool(hero.get("alive", false)) or not bool(hero.get("deployed", false)) or bool(hero.get("extracted", false)):
		return false
	if int(hero.get("ap", 0)) <= 0:
		action_rejected.emit("Not enough AP", dest)
		return false
	if (hero.get("statuses", {}) as Dictionary).has("stunned"):
		action_rejected.emit("Unit is Stunned", dest)
		return false
	if not TP.is_inside(dest) or not TP.is_walkable(map_data, tile_overrides, dest):
		action_rejected.emit("Impassable terrain", dest)
		return false

	var occ: Dictionary = _get_occupied_positions(str(hero.get("uid", "")))
	if occ.has(dest):
		action_rejected.emit("Tile occupied", dest)
		return false
	var path: Array[Vector2i] = TP.find_path(map_data, tile_overrides, hero["pos"], dest, occ, get_effective_move_range(hero))
	if path.size() <= 1:
		action_rejected.emit("Out of Move Range", dest)
		return false

	var prev_pos: Vector2i = hero["pos"]
	var prev_facing: Vector2i = hero.get("facing", Vector2i(1, 0))
	var prev_ap: int = int(hero["ap"])
	var prev_has_moved: bool = bool(hero.get("has_moved", false))
	var delta: Vector2i = dest - prev_pos
	if delta != Vector2i.ZERO:
		hero["facing"] = delta
	hero["pos"] = dest
	hero["has_moved"] = true
	hero["ap"] = maxi(0, prev_ap - 1)
	squad[hero_idx] = hero

	_undo_move_state = {
		"hero_idx": hero_idx,
		"uid": str(hero.get("uid", "")),
		"prev_pos": prev_pos,
		"prev_facing": prev_facing,
		"prev_ap": prev_ap,
		"prev_has_moved": prev_has_moved
	}

	unit_moved.emit(str(hero["uid"]), path, true)
	_add_log("%s advances to (%d,%d)" % [str(hero["name"]), dest.x, dest.y], Color(0.75, 0.90, 0.78))

	# Hazard damage check
	if get_tile_kind(dest) == "hazard":
		_undo_move_state.clear()
		_apply_damage_to_hero(hero_idx, 8, true, "HAZARD")

	# Cipher recovery check
	var had_cipher: bool = relic_recovered
	_check_tile_objective_pickup(hero_idx, dest)
	if relic_recovered != had_cipher:
		_undo_move_state.clear()

	# Extraction check
	var prev_extracted_count: int = extracted_heroes.size()
	_check_extraction(hero_idx, dest)
	if extracted_heroes.size() != prev_extracted_count:
		_undo_move_state.clear()

	_update_enemy_engagement(false, true)
	_compute_enemy_intents()
	action_mode = "move"
	_check_mission_end()
	state_changed.emit()
	return true


func can_undo_move() -> bool:
	if mission_status != "active" or phase != "squad" or _undo_move_state.is_empty():
		return false
	var idx: int = int(_undo_move_state.get("hero_idx", -1))
	if idx < 0 or idx >= squad.size():
		return false
	var h: Dictionary = squad[idx]
	return bool(h.get("alive", false)) and str(h.get("uid", "")) == str(_undo_move_state.get("uid", ""))


func undo_last_move() -> bool:
	if not can_undo_move():
		return false
	var idx: int = int(_undo_move_state["hero_idx"])
	var hero: Dictionary = squad[idx]
	var cur_pos: Vector2i = hero["pos"]
	var prev_pos: Vector2i = _undo_move_state["prev_pos"] as Vector2i
	hero["pos"] = prev_pos
	hero["facing"] = _undo_move_state["prev_facing"] as Vector2i
	hero["ap"] = int(_undo_move_state["prev_ap"])
	hero["has_moved"] = bool(_undo_move_state["prev_has_moved"])
	squad[idx] = hero
	selected_hero_index = idx
	action_mode = "move"
	selected_skill_id = ""
	_undo_move_state.clear()
	unit_moved.emit(str(hero["uid"]), [cur_pos, prev_pos], true)
	_add_log("%s repositions back." % str(hero["name"]), Color(0.68, 0.88, 0.96))
	_compute_enemy_intents()
	state_changed.emit()
	return true


func attack_basic(target_pos: Vector2i) -> bool:
	if mission_status != "active" or phase != "squad":
		return false
	var hero: Dictionary = get_selected_hero()
	if not _is_hero_controllable(hero):
		return false
	if int(hero.get("ap", 0)) <= 0:
		action_rejected.emit("Not enough AP", target_pos)
		return false

	var origin: Vector2i = hero["pos"]
	var dist: int = TP.manhattan(origin, target_pos)
	var eff_range: int = _get_effective_range_to(origin, int(hero.get("weapon_range", 4)), target_pos)
	if dist > eff_range:
		action_rejected.emit("Out of Range (%d/%d) — Move closer!" % [dist, eff_range], target_pos)
		return false
	if not TP.has_line_of_sight(map_data, tile_overrides, origin, target_pos):
		action_rejected.emit("Line of Sight blocked", target_pos)
		return false

	var enemy_idx: int = _find_enemy_index_at(target_pos)
	var is_struct: bool = _is_destroyable_structure_at(target_pos)
	if enemy_idx < 0 and not is_struct:
		action_rejected.emit("No valid target here", target_pos)
		return false

	_undo_move_state.clear()
	var prev_info: Dictionary = preview_attack(target_pos)
	var used_force: bool = bool(prev_info.get("force_strike", false))
	if used_force:
		command_points = maxi(0, command_points - FORCE_STRIKE_CP_COST)
	hero["force_strike_armed"] = false
	hero["facing"] = target_pos - origin
	hero["ap"] = maxi(0, int(hero["ap"]) - 1)
	hero["has_acted"] = true
	squad[selected_hero_index] = hero

	var hid: String = str(hero.get("id", ""))
	var atk_vfx_type: String = "bolter_shot"
	var vfx_color: Color = Color(1.0, 0.78, 0.34)
	if hid == "rusk":
		atk_vfx_type = "melee_slash"
		vfx_color = Color(1.0, 0.88, 0.28) if used_force else Color(0.42, 0.88, 1.0)
	elif hid == "azrael_varro" and dist <= 1:
		atk_vfx_type = "melee_slash"
		vfx_color = Color(1.0, 0.80, 0.24)
	elif hid == "galen":
		atk_vfx_type = "psychic_beam"
		vfx_color = Color(1.0, 0.88, 0.28) if used_force else Color(0.32, 0.86, 1.0)
	elif hid == "iolan" or used_force:
		atk_vfx_type = "plasma_bolt"
		vfx_color = Color(1.0, 0.88, 0.28) if used_force else Color(0.26, 0.90, 1.0)
	vfx_triggered.emit({
		"type": atk_vfx_type,
		"from": origin,
		"to": target_pos,
		"tiles": [target_pos],
		"text": "FORCE STRIKE!" if used_force else "",
		"color": vfx_color,
		"is_crit": used_force
	})

	if enemy_idx >= 0:
		var rolled: int = _rng.randi_range(int(prev_info.get("min_dmg", 1)), int(prev_info.get("max_dmg", 1)))
		var is_crit: bool = (_rng.randi_range(1, 100) <= int(prev_info.get("crit_chance", 15)))
		if is_crit:
			rolled = int(round(float(rolled) * 1.5))
		_apply_damage_to_enemy(enemy_idx, rolled, is_crit, str(hero.get("name", "")))
		if bool(enemies[enemy_idx].get("alive", false)):
			var stun_amt: int = 1 + (1 if is_crit else 0) + (FORCE_STRIKE_STUN_BONUS if used_force else 0)
			_apply_stun_to_enemy(enemy_idx, stun_amt)
	elif is_struct:
		_damage_structure_at(target_pos, int(prev_info.get("avg_dmg", 20)))

	_check_mission_end()
	if mission_status == "active" and action_mode == "attack" and int(squad[selected_hero_index].get("ap", 0)) > 0:
		action_mode = "attack"
	state_changed.emit()
	return true


func use_skill(target_pos: Vector2i) -> bool:
	if mission_status != "active" or phase != "squad":
		return false
	var hero: Dictionary = get_selected_hero()
	if not _is_hero_controllable(hero):
		return false
	var sk: Dictionary = get_selected_skill()
	if sk.is_empty():
		return false

	var sk_id: String = str(sk.get("id", ""))
	var cds: Dictionary = hero.get("cooldowns", {})
	var cd_left: int = int(cds.get(sk_id, 0))
	if cd_left > 0:
		action_rejected.emit("Skill on Cooldown (%dt)" % cd_left, target_pos)
		return false
	var ap_cost: int = int(sk.get("ap_cost", 1))
	var cp_cost: int = int(sk.get("cp_cost", 0))
	if int(hero.get("ap", 0)) < ap_cost:
		action_rejected.emit("Not enough AP", target_pos)
		return false
	if command_points < cp_cost:
		action_rejected.emit("Need %d CP for %s" % [cp_cost, str(sk.get("name", "Skill"))], target_pos)
		return false

	var origin: Vector2i = hero["pos"]
	var ttype: String = str(sk.get("target_type", "enemy"))
	var dist: int = TP.manhattan(origin, target_pos)
	var eff_range: int = _get_effective_range_to(origin, int(sk.get("range", 0)), target_pos)
	if ttype != "self" and dist > eff_range:
		action_rejected.emit("Out of Range (%d/%d) — Move closer!" % [dist, eff_range], target_pos)
		return false
	if ttype == "ally" and _find_hero_index_at(target_pos) < 0:
		action_rejected.emit("Select a friendly unit", target_pos)
		return false
	if ttype == "enemy" and _find_enemy_index_at(target_pos) < 0 and not _is_destroyable_structure_at(target_pos):
		action_rejected.emit("Select an enemy target", target_pos)
		return false
	if ttype == "tile":
		if not TP.is_walkable(map_data, tile_overrides, target_pos) or not get_hero_at(target_pos).is_empty() or not get_enemy_at(target_pos).is_empty():
			action_rejected.emit("Select an empty walkable tile", target_pos)
			return false

	_undo_move_state.clear()
	var effect_kind: String = str(sk.get("effect_kind", ""))
	var sk_color: Color = sk.get("color", Color(0.4, 0.9, 1.0))
	var shape: String = str(sk.get("shape", "single"))
	var aoe_tiles: Array[Vector2i] = TP.get_aoe_tiles(map_data, origin, target_pos, shape)

	# Spend resources & set cooldown
	hero["ap"] = maxi(0, int(hero["ap"]) - ap_cost)
	command_points -= cp_cost
	cds[sk_id] = int(sk.get("cooldown", 1))
	hero["cooldowns"] = cds
	hero["has_acted"] = true
	if target_pos != origin:
		hero["facing"] = target_pos - origin
	squad[selected_hero_index] = hero

	match effect_kind:
		"plasma_shot":
			vfx_triggered.emit({
				"type": "plasma_bolt",
				"from": origin,
				"to": target_pos,
				"tiles": [target_pos],
				"text": "PLASMA VOLLEY",
				"color": sk_color,
				"is_crit": false
			})
			_resolve_skill_damage_on_tiles(sk, aoe_tiles, origin, true)

		"aura_litany":
			vfx_triggered.emit({
				"type": "aura_pulse",
				"from": origin,
				"to": origin,
				"tiles": aoe_tiles,
				"text": "LION'S LITANY! +1 AP • +15 SHD",
				"color": sk_color,
				"is_crit": false
			})
			for i: int in range(squad.size()):
				var ally: Dictionary = squad[i]
				if not bool(ally.get("alive", false)) or not bool(ally.get("deployed", false)):
					continue
				if TP.manhattan(origin, ally["pos"]) <= 3:
					var sts: Dictionary = ally.get("statuses", {})
					sts["litany"] = int(sk.get("status_turns", 2))
					ally["statuses"] = sts
					ally["ap"] = int(ally.get("ap", 0)) + 1
					ally["shield"] = int(ally.get("shield", 0)) + 15
					squad[i] = ally
			_add_log("%s proclaims Lion's Litany! Nearby squad gains +25%% DMG, +1 AP & +15 Shield." % str(hero["name"]), sk_color)

		"orbital_lance":
			vfx_triggered.emit({
				"type": "orbital_lance",
				"from": target_pos,
				"to": target_pos,
				"caster_pos": origin,
				"tiles": aoe_tiles,
				"text": "ORBITAL LANCE!",
				"color": sk_color,
				"is_crit": true
			})
			_resolve_skill_damage_on_tiles(sk, aoe_tiles, origin, true, true)
			_add_log("%s calls an Orbital Lance strike at (%d,%d)!" % [str(hero["name"]), target_pos.x, target_pos.y], sk_color)

		"plasma_aoe":
			vfx_triggered.emit({
				"type": "plasma_explosion",
				"from": origin,
				"to": target_pos,
				"tiles": aoe_tiles,
				"text": "OVERCHARGE!",
				"color": sk_color,
				"is_crit": false
			})
			_resolve_skill_damage_on_tiles(sk, aoe_tiles, origin, true)

		"thermal_vent":
			var vent_tiles: Array[Vector2i] = TP.get_aoe_tiles(map_data, origin, origin, "ring1")
			hero = squad[selected_hero_index]
			hero["shield"] = int(hero.get("shield", 0)) + 20
			squad[selected_hero_index] = hero
			vfx_triggered.emit({
				"type": "thermal_vent",
				"from": origin,
				"to": origin,
				"caster_pos": origin,
				"tiles": vent_tiles,
				"text": "THERMAL VENT +20 SHIELD",
				"color": sk_color,
				"is_crit": false
			})
			_resolve_skill_damage_on_tiles(sk, vent_tiles, origin, true)
			# Knockback 1 away from hero
			for p: Vector2i in vent_tiles:
				var ei: int = _find_enemy_index_at(p)
				if ei >= 0:
					_knockback_enemy(ei, origin, 1)

		"heal_cleanse":
			var ally_idx: int = _find_hero_index_at(target_pos)
			if ally_idx >= 0:
				var ally: Dictionary = squad[ally_idx]
				var heal_amt: int = int(sk.get("heal_amount", 55))
				var before: int = int(ally["hp"])
				ally["hp"] = mini(int(ally["max_hp"]), before + heal_amt)
				ally["shield"] = int(ally.get("shield", 0)) + 15
				var sts: Dictionary = ally.get("statuses", {})
				for bad: String in ["burning", "stunned", "suppressed", "hexed"]:
					sts.erase(bad)
				ally["statuses"] = sts
				squad[ally_idx] = ally
				vfx_triggered.emit({
					"type": "heal_beam",
					"from": origin,
					"to": target_pos,
					"tiles": [target_pos],
					"text": "+%d HP +15 SHD" % (int(ally["hp"]) - before),
					"color": sk_color,
					"is_crit": false
				})
				_add_log("%s mends %s (+%d HP, +15 Shield, cleansed)." % [str(hero["name"]), str(ally["name"]), int(ally["hp"]) - before], sk_color)

		"stimm_surge":
			var ally_idx_s: int = _find_hero_index_at(target_pos)
			if ally_idx_s >= 0:
				var ally_s: Dictionary = squad[ally_idx_s]
				ally_s["ap"] = int(ally_s.get("ap", 0)) + 1
				var sts_s: Dictionary = ally_s.get("statuses", {})
				sts_s["stimm"] = int(sk.get("status_turns", 2))
				ally_s["statuses"] = sts_s
				squad[ally_idx_s] = ally_s
				vfx_triggered.emit({
					"type": "buff_pulse",
					"from": origin,
					"to": target_pos,
					"tiles": [target_pos],
					"text": "STIMM SURGE +1 AP",
					"color": sk_color,
					"is_crit": false
				})
				_add_log("%s injects Stimm Surge into %s (+1 AP, +2 MOV, +20%% CRIT)." % [str(hero["name"]), str(ally_s["name"])], sk_color)

		"shadow_leap":
			if TP.is_walkable(map_data, tile_overrides, target_pos) and get_hero_at(target_pos).is_empty() and get_enemy_at(target_pos).is_empty():
				hero = squad[selected_hero_index]
				hero["pos"] = target_pos
				hero["shield"] = int(hero.get("shield", 0)) + 20
				squad[selected_hero_index] = hero
				unit_moved.emit(str(hero["uid"]), [origin, target_pos], true)
				vfx_triggered.emit({
					"type": "shadow_leap",
					"from": origin,
					"to": target_pos,
					"tiles": [target_pos],
					"text": "SHADOW LEAP! +20 SHD",
					"color": sk_color,
					"is_crit": true
				})
				# Slash adjacent highest-HP enemy
				var best_ei: int = -1
				var best_hp: int = -1
				for i: int in range(enemies.size()):
					var e: Dictionary = enemies[i]
					if bool(e.get("alive", false)) and TP.manhattan(target_pos, e["pos"]) <= 1:
						if int(e.get("hp", 0)) > best_hp:
							best_hp = int(e.get("hp", 0))
							best_ei = i
				if best_ei >= 0:
					var target_e: Dictionary = enemies[best_ei]
					var ap_val: int = int(sk.get("armor_pierce", 6))
					var eff_armor: int = maxi(0, int(target_e.get("armor", 0)) - ap_val)
					var leap_dmg: int = maxi(2, int(sk.get("base_damage", 48)) - eff_armor)
					_apply_damage_to_enemy(best_ei, leap_dmg, true, str(hero["name"]))
					if bool(enemies[best_ei].get("alive", false)):
						_apply_stun_to_enemy(best_ei, 2)
				else:
					for d_sl: Vector2i in TP.DIRS_4:
						var nb_sl: Vector2i = target_pos + d_sl
						if _is_destroyable_structure_at(nb_sl):
							_damage_structure_at(nb_sl, int(sk.get("base_damage", 48)))
							break
				_check_tile_objective_pickup(selected_hero_index, target_pos)
				_check_extraction(selected_hero_index, target_pos)

		"smoke_grenade":
			for sp: Vector2i in aoe_tiles:
				smoke_tiles.append({"pos": sp, "turns": int(sk.get("status_turns", 2))})
			vfx_triggered.emit({
				"type": "smoke_cloud",
				"from": origin,
				"to": target_pos,
				"tiles": aoe_tiles,
				"text": "SHROUD SMOKE",
				"color": sk_color,
				"is_crit": false
			})
			_add_log("%s deploys Shroud Grenade at (%d,%d)." % [str(hero["name"]), target_pos.x, target_pos.y], sk_color)

		"suppress_line":
			vfx_triggered.emit({
				"type": "bolter_barrage",
				"from": origin,
				"to": target_pos,
				"tiles": aoe_tiles,
				"text": "SUPPRESSING!",
				"color": sk_color,
				"is_crit": false
			})
			_resolve_skill_damage_on_tiles(sk, aoe_tiles, origin, false)

		"fortified_overwatch":
			hero = squad[selected_hero_index]
			hero["overwatch_shots"] = 2
			hero["overwatch_dmg"] = int(sk.get("base_damage", 26))
			hero["shield"] = int(hero.get("shield", 0)) + 15
			var sts_ow: Dictionary = hero.get("statuses", {})
			sts_ow["overwatch"] = 1
			hero["statuses"] = sts_ow
			squad[selected_hero_index] = hero
			vfx_triggered.emit({
				"type": "buff_pulse",
				"from": origin,
				"to": origin,
				"tiles": [origin],
				"text": "FORTIFIED OVERWATCH +15 SHD",
				"color": sk_color,
				"is_crit": false
			})
			_add_log("%s braces in Fortified Overwatch (2 reaction shots, +15 Shield)." % str(hero["name"]), sk_color)

		"mind_worm":
			var ei_m: int = _find_enemy_index_at(target_pos)
			vfx_triggered.emit({
				"type": "psychic_beam",
				"from": origin,
				"to": target_pos,
				"tiles": [target_pos],
				"text": "MIND WORM!",
				"color": sk_color,
				"is_crit": true
			})
			if ei_m >= 0:
				var e_m: Dictionary = enemies[ei_m]
				var ests: Dictionary = e_m.get("statuses", {})
				ests["stunned"] = int(sk.get("status_turns", 1))
				e_m["statuses"] = ests
				e_m["stun_hp"] = 0
				var interrupted: bool = false
				if bool(e_m.get("is_boss", false)):
					var prev_slam: Array = e_m.get("charged_slam_tiles", [])
					if not prev_slam.is_empty():
						interrupted = true
					var empty_slam: Array[Vector2i] = []
					e_m["charged_slam_tiles"] = empty_slam
				enemies[ei_m] = e_m
				_apply_damage_to_enemy(ei_m, int(sk.get("base_damage", 36)), false, str(hero["name"]), true)
				if interrupted:
					_add_log("%s pierces %s with Mind Worm (Stunned 1t) — Slam interrupted!" % [str(hero["name"]), str(e_m["name"])], sk_color)
				else:
					_add_log("%s pierces %s with Mind Worm (Stunned 1t)." % [str(hero["name"]), str(e_m["name"])], sk_color)
				_compute_enemy_intents()
			elif _is_destroyable_structure_at(target_pos):
				_damage_structure_at(target_pos, int(sk.get("base_damage", 36)))

		"aversion_hex":
			vfx_triggered.emit({
				"type": "psychic_pulse",
				"from": origin,
				"to": target_pos,
				"tiles": aoe_tiles,
				"text": "AVERSION HEX",
				"color": sk_color,
				"is_crit": false
			})
			var hex_dmg: int = int(sk.get("base_damage", 16))
			for p: Vector2i in aoe_tiles:
				var ei_h: int = _find_enemy_index_at(p)
				if ei_h >= 0:
					var e_h: Dictionary = enemies[ei_h]
					var ests_h: Dictionary = e_h.get("statuses", {})
					ests_h["hexed"] = int(sk.get("status_turns", 2))
					e_h["statuses"] = ests_h
					enemies[ei_h] = e_h
					if hex_dmg > 0:
						_apply_damage_to_enemy(ei_h, hex_dmg, false, str(sk.get("name", "Aversion Hex")), true)
				if hex_dmg > 0 and _is_destroyable_structure_at(p):
					_damage_structure_at(p, hex_dmg)
			_add_log("%s casts Aversion Hex at (%d,%d) (%d psychic dmg, Hexed 2t)." % [str(hero["name"]), target_pos.x, target_pos.y, hex_dmg], sk_color)

	selected_skill_id = ""
	action_mode = "move"
	_check_mission_end()
	state_changed.emit()
	return true


func _resolve_skill_damage_on_tiles(
	sk: Dictionary,
	tiles: Array[Vector2i],
	origin: Vector2i,
	shatters_pillars: bool,
	destroys_cover: bool = false
) -> void:
	var base_dmg: float = float(sk.get("base_damage", 0))
	var ap: int = int(sk.get("armor_pierce", 0))
	var ignores_cover: bool = bool(sk.get("ignores_cover", false))
	var status_applied: String = str(sk.get("status_applied", ""))
	var status_turns: int = int(sk.get("status_turns", 0))
	var ek_stun: String = str(sk.get("effect_kind", ""))
	var sk_stun_amt: int = 2 if (ek_stun == "thermal_vent" or ek_stun == "shadow_leap" or ek_stun == "suppress_line" or ek_stun == "orbital_lance") else (1 if base_dmg > 0.0 else 0)
	var att_elev: int = get_tile_elevation(origin)

	for p: Vector2i in tiles:
		# Destructible pillars / cover
		var kind: String = get_tile_kind(p)
		if shatters_pillars and kind == "pillar":
			tile_overrides[p] = "cover"
			vfx_triggered.emit({
				"type": "pillar_shatter",
				"from": p,
				"to": p,
				"tiles": [p],
				"text": "SHATTERED!",
				"color": Color(0.85, 0.72, 0.52),
				"is_crit": false
			})
			_add_log("Gothic pillar shattered into rubble cover at (%d,%d)!" % [p.x, p.y], Color(0.85, 0.75, 0.55))
		elif destroys_cover and kind == "cover":
			tile_overrides[p] = "floor"
			vfx_triggered.emit({
				"type": "pillar_shatter",
				"from": p,
				"to": p,
				"tiles": [p],
				"text": "OBLITERATED!",
				"color": Color(0.95, 0.65, 0.35),
				"is_crit": false
			})

		# Damage destroyable bases/relays
		if _is_destroyable_structure_at(p) and base_dmg > 0.0:
			_damage_structure_at(p, int(round(base_dmg * (1.25 if destroys_cover else 1.0))))

		# Damage enemies
		var ei: int = _find_enemy_index_at(p)
		if ei >= 0:
			var e: Dictionary = enemies[ei]
			var mult: float = 1.0
			if att_elev > get_tile_elevation(p):
				mult *= HIGH_GROUND_DMG_MULT
			if not ignores_cover and TP.has_directional_cover(map_data, tile_overrides, drop_pods, smoke_tiles, p, origin):
				mult *= COVER_DMG_MULT
			if (e.get("statuses", {}) as Dictionary).has("hexed"):
				mult *= 1.25
			var eff_armor: int = maxi(0, int(e.get("armor", 0)) - ap)
			var final_dmg: int = maxi(2, int(round(base_dmg * mult)) - eff_armor)
			if not status_applied.is_empty() and status_turns > 0:
				var ests: Dictionary = e.get("statuses", {})
				ests[status_applied] = status_turns
				e["statuses"] = ests
				enemies[ei] = e
			_apply_damage_to_enemy(ei, final_dmg, false, str(sk.get("name", "")))
			if sk_stun_amt > 0 and bool(enemies[ei].get("alive", false)):
				_apply_stun_to_enemy(ei, sk_stun_amt)


func _knockback_enemy(enemy_idx: int, from_pos: Vector2i, dist: int) -> void:
	if enemy_idx < 0 or enemy_idx >= enemies.size():
		return
	var e: Dictionary = enemies[enemy_idx]
	if not bool(e.get("alive", false)):
		return
	var cur: Vector2i = e["pos"]
	var delta: Vector2i = cur - from_pos
	var dir: Vector2i = Vector2i(signi(delta.x), signi(delta.y))
	if dir == Vector2i.ZERO:
		return
	var dest: Vector2i = cur + dir * dist
	if TP.is_inside(dest) and TP.is_walkable(map_data, tile_overrides, dest) and TP.can_step_elevation(map_data, cur, dest):
		var occ: Dictionary = _get_occupied_positions(str(e.get("uid", "")))
		if not occ.has(dest):
			e["pos"] = dest
			enemies[enemy_idx] = e
			unit_moved.emit(str(e["uid"]), [cur, dest], false)


func set_overwatch() -> bool:
	var hero: Dictionary = get_selected_hero()
	if not _is_hero_controllable(hero) or int(hero.get("ap", 0)) <= 0:
		return false
	_undo_move_state.clear()
	hero["ap"] = maxi(0, int(hero["ap"]) - 1)
	hero["overwatch_shots"] = 1
	hero["overwatch_dmg"] = int(hero.get("base_damage", 20))
	hero["shield"] = int(hero.get("shield", 0)) + 15
	var sts: Dictionary = hero.get("statuses", {})
	sts["overwatch"] = 1
	hero["statuses"] = sts
	squad[selected_hero_index] = hero
	vfx_triggered.emit({
		"type": "buff_pulse",
		"from": hero["pos"],
		"to": hero["pos"],
		"tiles": [hero["pos"]],
		"text": "OVERWATCH +15 SHD",
		"color": Color(0.95, 0.84, 0.38),
		"is_crit": false
	})
	_add_log("%s enters Overwatch (+15 Shield)." % str(hero["name"]), Color(0.95, 0.84, 0.38))
	action_mode = "move"
	state_changed.emit()
	return true


func use_med_stim() -> bool:
	if mission_status != "active" or phase != "squad":
		return false
	var hero: Dictionary = get_selected_hero()
	if not _is_hero_controllable(hero):
		return false
	var hero_pos: Vector2i = hero["pos"]
	if int(hero.get("med_stim_cd", 0)) > 0:
		action_rejected.emit("Med-Stim on Cooldown (%dt)" % int(hero.get("med_stim_cd", 0)), hero_pos)
		return false
	if int(hero.get("ap", 0)) < 1:
		action_rejected.emit("Not enough AP", hero_pos)
		return false
	if command_points < MED_STIM_CP_COST:
		action_rejected.emit("Need %d CP for Med-Stim" % MED_STIM_CP_COST, hero_pos)
		return false
	_undo_move_state.clear()
	hero["ap"] = maxi(0, int(hero["ap"]) - 1)
	command_points -= MED_STIM_CP_COST
	hero["med_stim_cd"] = MED_STIM_CD
	var before_hp: int = int(hero["hp"])
	hero["hp"] = mini(int(hero["max_hp"]), before_hp + MED_STIM_HEAL)
	var gained: int = int(hero["hp"]) - before_hp
	hero["shield"] = int(hero.get("shield", 0)) + MED_STIM_SHIELD
	var sts: Dictionary = hero.get("statuses", {})
	for bad: String in ["burning", "stunned", "suppressed", "hexed"]:
		sts.erase(bad)
	hero["statuses"] = sts
	squad[selected_hero_index] = hero
	vfx_triggered.emit({
		"type": "heal_beam",
		"from": hero_pos,
		"to": hero_pos,
		"tiles": [hero_pos],
		"text": "+%d HP +%d SHD" % [gained, MED_STIM_SHIELD],
		"color": Color(0.28, 0.96, 0.58),
		"is_crit": false
	})
	_add_log("%s uses Field Med-Stim (+%d HP, +%d Shield, cleansed)." % [str(hero["name"]), gained, MED_STIM_SHIELD], Color(0.32, 0.96, 0.62))
	action_mode = "move"
	state_changed.emit()
	return true


func plant_bomb(pos: Vector2i) -> bool:
	var hero: Dictionary = get_selected_hero()
	if not _is_hero_controllable(hero):
		return false
	if int(hero.get("ap", 0)) <= 0:
		action_rejected.emit("Not enough AP", pos)
		return false
	if TP.manhattan(hero["pos"], pos) > 2:
		action_rejected.emit("Select a tile within 2 of hero", pos)
		return false
	if not TP.is_inside(pos):
		action_rejected.emit("Invalid tile", pos)
		return false

	_undo_move_state.clear()
	hero["ap"] = maxi(0, int(hero["ap"]) - 1)
	squad[selected_hero_index] = hero
	planted_bombs.append({
		"id": _new_id("bomb"),
		"pos": pos,
		"turns_left": MELTA_BOMB_TURNS,
		"damage": MELTA_BOMB_DAMAGE
	})
	vfx_triggered.emit({
		"type": "bomb_planted",
		"from": hero["pos"],
		"to": pos,
		"tiles": [pos],
		"text": "MELTA BOMB (%dt)" % MELTA_BOMB_TURNS,
		"color": Color(1.0, 0.45, 0.14),
		"is_crit": false
	})
	_add_log("%s plants a Melta Bomb at (%d,%d)! Detonates next turn." % [str(hero["name"]), pos.x, pos.y], Color(1.0, 0.50, 0.18))
	action_mode = "move"
	state_changed.emit()
	return true


func deploy_beacon(pos: Vector2i) -> bool:
	var hero: Dictionary = get_selected_hero()
	if not _is_hero_controllable(hero):
		return false
	if _beacon_deployed_this_turn:
		action_rejected.emit("Drop Beacon already deployed this turn", pos)
		return false
	if TP.manhattan(hero["pos"], pos) > 6:
		action_rejected.emit("Select a tile within 6 of hero", pos)
		return false
	if not TP.is_walkable(map_data, tile_overrides, pos):
		action_rejected.emit("Tile is not walkable", pos)
		return false

	_undo_move_state.clear()
	_beacon_deployed_this_turn = true
	if not drop_beacons.has(pos):
		drop_beacons.append(pos)
	vfx_triggered.emit({
		"type": "beacon_deployed",
		"from": hero["pos"],
		"to": pos,
		"tiles": [pos],
		"text": "FREE DROP BEACON",
		"color": Color(0.32, 0.85, 1.0),
		"is_crit": false
	})
	_add_log("%s deploys a FREE Drop Beacon at (%d,%d) (0 AP)." % [str(hero["name"]), pos.x, pos.y], Color(0.32, 0.85, 1.0))
	action_mode = "move"
	state_changed.emit()
	return true


func deploy_reserve_at(reserve_idx: int, pos: Vector2i) -> bool:
	if mission_status != "active" or phase != "squad":
		return false
	if command_points < RESERVE_DROP_CP_COST:
		action_rejected.emit("Need %d CP for Drop Pod" % RESERVE_DROP_CP_COST, pos)
		_add_log("Insufficient Command Points! Reserve Drop requires %d CP." % RESERVE_DROP_CP_COST, Color(0.95, 0.35, 0.35))
		return false
	if reserve_idx < 0 or reserve_idx >= reserve_squad.size():
		action_rejected.emit("No reserve unit selected", pos)
		return false
	var valid_tiles: Array[Vector2i] = get_deployable_drop_tiles()
	if not valid_tiles.has(pos):
		action_rejected.emit("Select a valid Drop Zone tile", pos)
		return false

	_undo_move_state.clear()
	command_points -= RESERVE_DROP_CP_COST
	var hero: Dictionary = reserve_squad[reserve_idx]
	reserve_squad.remove_at(reserve_idx)
	hero["pos"] = pos
	hero["deployed"] = true
	hero["ap"] = HERO_BASE_AP
	hero["has_moved"] = false
	hero["has_acted"] = false
	squad.append(hero)
	drop_pods.append(pos)

	selected_hero_index = squad.size() - 1
	selected_reserve_index = -1
	action_mode = "move"

	vfx_triggered.emit({
		"type": "drop_pod",
		"from": pos,
		"to": pos,
		"tiles": TP.get_aoe_tiles(map_data, pos, pos, "radius1"),
		"text": "DROP POD IMPACT!",
		"color": Color(0.98, 0.72, 0.25),
		"is_crit": true
	})
	_add_log("DROP POD! %s slams onto (%d,%d) (-%d CP)." % [str(hero["name"]), pos.x, pos.y, RESERVE_DROP_CP_COST], Color(0.98, 0.78, 0.32))

	# Impact splash on adjacent enemies
	var ring: Array[Vector2i] = TP.get_aoe_tiles(map_data, pos, pos, "ring1")
	for p: Vector2i in ring:
		var ei: int = _find_enemy_index_at(p)
		if ei >= 0:
			_apply_damage_to_enemy(ei, 14, false, "Drop Pod Impact")

	_check_mission_end()
	state_changed.emit()
	return true


func is_enemy_executable(enemy: Dictionary) -> bool:
	if enemy.is_empty() or not bool(enemy.get("alive", false)):
		return false
	var sts: Dictionary = enemy.get("statuses", {}) as Dictionary
	return int(enemy.get("stun_hp", 1)) <= 0 or sts.has("stunned")


func _find_execute_approach_tile(hero: Dictionary, enemy_pos: Vector2i) -> Vector2i:
	var hpos: Vector2i = hero.get("pos", Vector2i(-1, -1)) as Vector2i
	if TP.manhattan(hpos, enemy_pos) <= 1:
		return hpos
	var occ: Dictionary = _get_occupied_positions(str(hero.get("uid", "")))
	var reach: Array[Vector2i] = TP.get_reachable_tiles(map_data, tile_overrides, hpos, get_effective_move_range(hero), occ)
	var best_tile: Vector2i = Vector2i(-1, -1)
	var best_dist: int = 99999
	for r: Vector2i in reach:
		if TP.manhattan(r, enemy_pos) <= 1:
			var d: int = TP.manhattan(hpos, r)
			if d < best_dist:
				best_dist = d
				best_tile = r
	return best_tile


func can_execute_enemy(hero: Dictionary, enemy: Dictionary) -> bool:
	if hero.is_empty() or not bool(hero.get("alive", false)) or not bool(hero.get("deployed", false)) or bool(hero.get("extracted", false)):
		return false
	if int(hero.get("ap", 0)) < 1:
		return false
	if (hero.get("statuses", {}) as Dictionary).has("stunned"):
		return false
	if not is_enemy_executable(enemy):
		return false
	var epos: Vector2i = enemy.get("pos", Vector2i(-99, -99)) as Vector2i
	var hpos: Vector2i = hero.get("pos", Vector2i(-1, -1)) as Vector2i
	if TP.manhattan(hpos, epos) <= 1:
		return true
	if TP.manhattan(hpos, epos) > maxi(EXECUTE_MAX_RANGE, get_effective_move_range(hero) + 1):
		return false
	return _find_execute_approach_tile(hero, epos) != Vector2i(-1, -1)


func execute_enemy(target_pos: Vector2i) -> bool:
	if mission_status != "active" or phase != "squad":
		return false
	var hero: Dictionary = get_selected_hero()
	if not _is_hero_controllable(hero):
		return false
	var ei: int = _find_enemy_index_at(target_pos)
	if ei < 0:
		action_rejected.emit("No executable target here", target_pos)
		return false
	var enemy: Dictionary = enemies[ei]
	if not is_enemy_executable(enemy):
		action_rejected.emit("Enemy must be STUNNED to Execute!", target_pos)
		return false
	if not can_execute_enemy(hero, enemy):
		action_rejected.emit("Cannot reach target to Execute!", target_pos)
		return false

	_undo_move_state.clear()
	var origin: Vector2i = hero["pos"] as Vector2i
	var approach: Vector2i = _find_execute_approach_tile(hero, target_pos)
	hero["ap"] = maxi(0, int(hero["ap"]) - 1)
	hero["force_strike_armed"] = false
	hero["has_acted"] = true

	if approach != origin and approach != Vector2i(-1, -1):
		var occ: Dictionary = _get_occupied_positions(str(hero.get("uid", "")))
		var path: Array[Vector2i] = TP.find_path(map_data, tile_overrides, origin, approach, occ, get_effective_move_range(hero))
		hero["pos"] = approach
		if path.size() > 1:
			unit_moved.emit(str(hero["uid"]), path, true)
		else:
			unit_moved.emit(str(hero["uid"]), [origin, approach], true)

	hero["facing"] = target_pos - (hero["pos"] as Vector2i)
	squad[selected_hero_index] = hero

	var is_boss_tgt: bool = bool(enemy.get("is_boss", false))
	var dmg: int = EXECUTE_BOSS_DAMAGE if is_boss_tgt else 9999
	var will_kill: bool = (not is_boss_tgt) or (int(enemy.get("hp", 0)) <= EXECUTE_BOSS_DAMAGE)

	unit_executed.emit(str(hero["uid"]), target_pos, will_kill)
	vfx_triggered.emit({
		"type": "execution",
		"from": hero["pos"],
		"to": target_pos,
		"tiles": [target_pos],
		"text": "EXECUTION! +1 SQUAD AP",
		"color": Color(1.0, 0.86, 0.22),
		"is_crit": true
	})

	_apply_damage_to_enemy(ei, dmg, true, "%s EXECUTION" % str(hero.get("name", "Marine")), true)

	# If boss survives execution, reset its stun guard bar cleanly
	var e_after: Dictionary = enemies[ei]
	if bool(e_after.get("alive", false)):
		e_after["stun_hp"] = int(e_after.get("max_stun", 5))
		var sts_a: Dictionary = e_after.get("statuses", {}) as Dictionary
		sts_a.erase("stunned")
		e_after["statuses"] = sts_a
		enemies[ei] = e_after
		# Boss survival didn't trigger kill-momentum CP, so grant the Execution +1 CP explicitly
		command_points = mini(max_command_points, command_points + 1)

	# Chaos Gate Execution Reward: +1 AP to EVERY living deployed non-extracted hero!
	for i: int in range(squad.size()):
		var ally: Dictionary = squad[i]
		if bool(ally.get("alive", false)) and bool(ally.get("deployed", false)) and not bool(ally.get("extracted", false)):
			var ap_cap: int = int(ally.get("max_ap", HERO_BASE_AP)) + 1
			ally["ap"] = mini(ap_cap, int(ally.get("ap", 0)) + 1)
			squad[i] = ally

	_add_log("EXECUTION! %s devastates %s — Squad gains +1 AP & +1 CP!" % [str(hero["name"]), str(enemy["name"])], Color(1.0, 0.88, 0.24))
	_compute_enemy_intents()
	_check_mission_end()
	action_mode = "move"
	state_changed.emit()
	return true


func get_aegis_cp_cost() -> int:
	var gd: Node = _get_gd()
	if gd != null and gd.has_method("get_difficulty_mult"):
		var dm: Dictionary = gd.call("get_difficulty_mult", difficulty) as Dictionary
		if bool(dm.get("aegis_free_cp", false)):
			return 0
	return AEGIS_CP_COST


func use_aegis_shield() -> bool:
	if mission_status != "active" or phase != "squad":
		return false
	var hero: Dictionary = get_selected_hero()
	if not _is_hero_controllable(hero):
		return false
	var hpos: Vector2i = hero["pos"] as Vector2i
	var cd_left: int = int(hero.get("aegis_cd", 0))
	if cd_left > 0:
		action_rejected.emit("Aegis Shield on Cooldown (%dt)" % cd_left, hpos)
		return false
	if int(hero.get("ap", 0)) < 1:
		action_rejected.emit("Not enough AP", hpos)
		return false
	var cp_cost: int = get_aegis_cp_cost()
	if command_points < cp_cost:
		action_rejected.emit("Need %d CP for Aegis Shield" % cp_cost, hpos)
		return false

	_undo_move_state.clear()
	hero["ap"] = maxi(0, int(hero["ap"]) - 1)
	command_points = maxi(0, command_points - cp_cost)
	hero["aegis_cd"] = AEGIS_CD
	var gain: int = AEGIS_SHIELD_DEATHWING if str(hero.get("wing", "")) == "deathwing" else AEGIS_SHIELD_BASE
	hero["shield"] = int(hero.get("shield", 0)) + gain
	squad[selected_hero_index] = hero

	vfx_triggered.emit({
		"type": "buff_pulse",
		"from": hpos,
		"to": hpos,
		"tiles": [hpos],
		"text": "AEGIS SHIELD +%d" % gain,
		"color": Color(0.32, 0.90, 1.0),
		"is_crit": false
	})
	_add_log("%s raises Aegis Shield (+%d Shield%s)." % [str(hero["name"]), gain, ", FREE" if cp_cost == 0 else (", -%d CP" % cp_cost)], Color(0.36, 0.92, 1.0))
	action_mode = "move"
	state_changed.emit()
	return true


func toggle_force_strike() -> bool:
	if mission_status != "active" or phase != "squad":
		return false
	var hero: Dictionary = get_selected_hero()
	if not _is_hero_controllable(hero):
		return false
	var armed: bool = bool(hero.get("force_strike_armed", false))
	if armed:
		hero["force_strike_armed"] = false
		squad[selected_hero_index] = hero
		state_changed.emit()
		return true
	var hpos: Vector2i = hero["pos"] as Vector2i
	if int(hero.get("ap", 0)) < 1:
		action_rejected.emit("Not enough AP", hpos)
		return false
	if command_points < FORCE_STRIKE_CP_COST:
		action_rejected.emit("Need %d CP for Force Strike" % FORCE_STRIKE_CP_COST, hpos)
		return false
	hero["force_strike_armed"] = true
	squad[selected_hero_index] = hero
	action_mode = "attack"
	_add_log("%s channels FORCE STRIKE (+%d DMG, +%d Stun on next shot)." % [str(hero["name"]), FORCE_STRIKE_DMG_BONUS, FORCE_STRIKE_STUN_BONUS], Color(1.0, 0.88, 0.28))
	state_changed.emit()
	return true


func _apply_stun_to_enemy(enemy_idx: int, stun_amt: int) -> void:
	if enemy_idx < 0 or enemy_idx >= enemies.size() or stun_amt <= 0:
		return
	var e: Dictionary = enemies[enemy_idx]
	if not bool(e.get("alive", false)):
		return
	var max_s: int = int(e.get("max_stun", 5 if bool(e.get("is_boss", false)) else 2))
	var cur_s: int = int(e.get("stun_hp", max_s))
	var new_s: int = maxi(0, cur_s - stun_amt)
	e["stun_hp"] = new_s
	var ests: Dictionary = e.get("statuses", {}) as Dictionary
	if new_s <= 0 and not ests.has("stunned"):
		ests["stunned"] = 1
		e["statuses"] = ests
		if bool(e.get("is_boss", false)):
			var empty_slam: Array[Vector2i] = []
			e["charged_slam_tiles"] = empty_slam
		enemies[enemy_idx] = e
		vfx_triggered.emit({
			"type": "aura_pulse",
			"from": e["pos"],
			"to": e["pos"],
			"tiles": [e["pos"]],
			"text": "STUNNED! EXECUTE!",
			"color": Color(1.0, 0.85, 0.22),
			"is_crit": true
		})
		_add_log("%s is STUNNED and exposed for EXECUTION!" % str(e["name"]), Color(1.0, 0.85, 0.22))
	else:
		enemies[enemy_idx] = e


func _activate_pod(pod_id: int, allow_ap_refill: bool = true) -> void:
	var pod_count: int = 0
	for j: int in range(enemies.size()):
		var ej: Dictionary = enemies[j]
		if bool(ej.get("alive", false)) and int(ej.get("pod_id", 0)) == pod_id:
			ej["engaged"] = true
			enemies[j] = ej
			pod_count += 1
	if allow_ap_refill and not _activated_pods.has(pod_id):
		_activated_pods[pod_id] = true
		for i: int in range(squad.size()):
			var h: Dictionary = squad[i]
			if bool(h.get("alive", false)) and bool(h.get("deployed", false)) and not bool(h.get("extracted", false)):
				h["ap"] = maxi(int(h.get("ap", 0)), int(h.get("max_ap", HERO_BASE_AP)))
				squad[i] = h
		var anchor_pos: Vector2i = get_selected_hero().get("pos", Vector2i(2, 6)) as Vector2i
		vfx_triggered.emit({
			"type": "aura_pulse",
			"from": anchor_pos,
			"to": anchor_pos,
			"tiles": [anchor_pos],
			"text": "POD ENGAGED — AP REFILLED!",
			"color": Color(1.0, 0.88, 0.28),
			"is_crit": true
		})
		_add_log("POD ENGAGED (%d foes)! Squad AP refilled to 3/3!" % pod_count, Color(1.0, 0.86, 0.28))
		pod_activated.emit(pod_id, pod_count)


# ---------- Turn Cycle & Enemy AI ----------

func begin_enemy_turn() -> Array[int]:
	var alive_indices: Array[int] = []
	if mission_status != "active" or phase != "squad":
		return alive_indices
	_undo_move_state.clear()
	_enemy_turn_hit_counts.clear()
	_enemy_overwatch_triggered_this_turn.clear()
	phase = "enemies"
	phase_changed.emit("enemies", turn_number, "ENEMY TURN")
	state_changed.emit()
	for i: int in range(enemies.size()):
		if bool(enemies[i].get("alive", false)):
			alive_indices.append(i)
	return alive_indices


func step_single_enemy(enemy_idx: int) -> bool:
	if mission_status != "active" or enemy_idx < 0 or enemy_idx >= enemies.size():
		return false
	var e: Dictionary = enemies[enemy_idx]
	if not bool(e.get("alive", false)):
		return false

	var ests: Dictionary = e.get("statuses", {})
	if ests.has("burning"):
		_apply_damage_to_enemy(enemy_idx, 10, false, "Burning", true)
		e = enemies[enemy_idx]
		if not bool(e.get("alive", false)):
			_compute_enemy_intents()
			_check_mission_end()
			state_changed.emit()
			return true

	if ests.has("stunned"):
		var interrupted: bool = false
		if bool(e.get("is_boss", false)):
			var prev_slam: Array = e.get("charged_slam_tiles", [])
			if not prev_slam.is_empty():
				interrupted = true
			var empty_slam: Array[Vector2i] = []
			e["charged_slam_tiles"] = empty_slam
		_tick_status_dict(ests)
		e["statuses"] = ests
		if not ests.has("stunned") and int(e.get("stun_hp", 0)) <= 0:
			e["stun_hp"] = int(e.get("max_stun", 5 if bool(e.get("is_boss", false)) else 2))
		enemies[enemy_idx] = e
		if interrupted:
			_add_log("%s is STUNNED — Slam interrupted!" % str(e["name"]), Color(0.45, 0.78, 1.0))
		else:
			_add_log("%s is STUNNED and skips action." % str(e["name"]), Color(0.45, 0.78, 1.0))
		_compute_enemy_intents()
		state_changed.emit()
		return true

	_execute_enemy_action(enemy_idx)
	e = enemies[enemy_idx]
	if bool(e.get("alive", false)):
		_tick_status_dict(e.get("statuses", {}))
		enemies[enemy_idx] = e
	_compute_enemy_intents()
	_check_mission_end()
	state_changed.emit()
	return true


func finish_enemy_turn() -> void:
	if mission_status != "active":
		state_changed.emit()
		return

	turn_number += 1
	command_points = mini(max_command_points, command_points + CP_REGEN_PER_TURN)
	_tick_bombs()
	_tick_smoke()
	_refresh_squad_for_new_turn()
	_compute_enemy_intents()
	_check_mission_end()

	if mission_status == "active":
		_ensure_valid_selected_hero()
		phase = "squad"
		phase_changed.emit("squad", turn_number, "TURN %d — SQUAD PHASE" % turn_number)
	state_changed.emit()


func end_squad_turn() -> void:
	if mission_status != "active" or phase != "squad":
		return
	var indices: Array[int] = begin_enemy_turn()
	for i: int in indices:
		if mission_status != "active":
			break
		step_single_enemy(i)
	finish_enemy_turn()


func _execute_enemy_action(enemy_idx: int) -> void:
	var e: Dictionary = enemies[enemy_idx]
	if not bool(e.get("alive", false)):
		return
	var is_boss: bool = bool(e.get("is_boss", false))
	var ekind: String = str(e.get("kind", ""))
	var e_range: int = int(e.get("weapon_range", 3))
	var closest_idx: int = _pick_closest_hero(e["pos"])
	if closest_idx < 0:
		return

	# Paced Engagement: rear garrison holds position until approached, damaged, or Turn >= 4
	if not bool(e.get("engaged", false)):
		var dist_closest: int = TP.manhattan(e["pos"], squad[closest_idx]["pos"])
		if turn_number >= 4 or dist_closest <= AGGRO_RADIUS:
			e["engaged"] = true
			enemies[enemy_idx] = e
		else:
			return

	var target_idx: int = _pick_enemy_target_hero(e["pos"], e_range, is_boss)
	if target_idx < 0:
		target_idx = closest_idx

	var target_hero: Dictionary = squad[target_idx]
	var t_pos: Vector2i = target_hero["pos"]
	var e_pos: Vector2i = e["pos"]
	var eff_range: int = _get_effective_range_to(e_pos, e_range, t_pos)

	# Fair 2-Step Boss Telegraph: tick cooldown and detonate locked Slam if charged
	if is_boss:
		e["slam_cooldown"] = maxi(0, int(e.get("slam_cooldown", 0)) - 1)
		enemies[enemy_idx] = e
		var charged_raw: Array = e.get("charged_slam_tiles", [])
		if not charged_raw.is_empty():
			var slam_tiles: Array[Vector2i] = []
			for t_var: Variant in charged_raw:
				if t_var is Vector2i:
					slam_tiles.append(t_var as Vector2i)
			vfx_triggered.emit({
				"type": "boss_slam",
				"from": e_pos,
				"to": slam_tiles[0] if not slam_tiles.is_empty() else t_pos,
				"tiles": slam_tiles,
				"is_psychic": (ekind == "broodlord"),
				"text": str(e.get("telegraph_name", "SEISMIC SLAM")).to_upper(),
				"color": e.get("accent", Color(1.0, 0.3, 0.15)),
				"is_crit": true
			})
			_add_log("%s unleashes %s!" % [str(e["name"]), str(e.get("telegraph_name", "Seismic Slam"))], e.get("accent", Color(1.0, 0.35, 0.2)))
			for p: Vector2i in slam_tiles:
				var hi: int = _find_hero_index_at(p)
				if hi >= 0:
					var dmg: int = _calc_enemy_damage(e, squad[hi]) + 4
					_apply_damage_to_hero(hi, dmg, false, str(e["name"]))
			var empty_slam: Array[Vector2i] = []
			e["charged_slam_tiles"] = empty_slam
			e["slam_cooldown"] = 2
			enemies[enemy_idx] = e
			return

	# Move closer if out of range or blocked LOS
	var moved_dist: int = 0
	var ow_triggered: bool = false
	var e_uid: String = str(e.get("uid", ""))
	if TP.manhattan(e_pos, t_pos) > eff_range or not TP.has_line_of_sight(map_data, tile_overrides, e_pos, t_pos):
		var occ: Dictionary = _get_occupied_positions(e_uid)
		var move_rng: int = int(e.get("move_range", 3))
		if (e.get("statuses", {}) as Dictionary).has("suppressed"):
			move_rng = maxi(1, move_rng - 2)
		var reach: Array[Vector2i] = TP.get_reachable_tiles(map_data, tile_overrides, e_pos, move_rng, occ)
		var best_tile: Vector2i = e_pos
		var best_score: int = 99999
		for r: Vector2i in reach:
			var d: int = TP.manhattan(r, t_pos)
			if d < best_score:
				best_score = d
				best_tile = r
		if best_tile != e_pos:
			var path: Array[Vector2i] = TP.find_path(map_data, tile_overrides, e_pos, best_tile, occ, move_rng)
			if path.size() > 1:
				moved_dist = path.size() - 1
				e["facing"] = best_tile - e_pos
				e["pos"] = best_tile
				enemies[enemy_idx] = e
				unit_moved.emit(e_uid, path, false)
				_trigger_overwatch_against(enemy_idx)
				ow_triggered = true
				_enemy_overwatch_triggered_this_turn[e_uid] = true
				e = enemies[enemy_idx]
				if not bool(e.get("alive", false)):
					return

	# Attack if now in range
	e_pos = e["pos"]
	eff_range = _get_effective_range_to(e_pos, e_range, t_pos)
	if TP.manhattan(e_pos, t_pos) <= eff_range and TP.has_line_of_sight(map_data, tile_overrides, e_pos, t_pos):
		if not ow_triggered and not _enemy_overwatch_triggered_this_turn.has(e_uid):
			_trigger_overwatch_against(enemy_idx)
			_enemy_overwatch_triggered_this_turn[e_uid] = true
			e = enemies[enemy_idx]
			if not bool(e.get("alive", false)):
				return
		var dmg_basic: int = _calc_enemy_damage(e, squad[target_idx], moved_dist)
		var dist_e: int = TP.manhattan(e_pos, t_pos)
		var enemy_ev_type: String = "enemy_melee" if (ekind in ["genestealer", "broodlord"] or (dist_e <= 1 and ekind in ["ork_boy", "ork_nob", "ork_warboss", "fallen_lord"])) else "enemy_shot"
		vfx_triggered.emit({
			"type": enemy_ev_type,
			"from": e_pos,
			"to": t_pos,
			"tiles": [t_pos],
			"text": "",
			"color": e.get("accent", Color(1.0, 0.35, 0.25)),
			"is_crit": false
		})
		_apply_damage_to_hero(target_idx, dmg_basic, false, str(e["name"]))
		# Boss Step 1: lock Seismic Slam tiles for next turn if cooldown ready
		if is_boss and int(e.get("slam_cooldown", 0)) == 0:
			var t_shape: String = str(e.get("telegraph_shape", "radius1"))
			var lock_tiles: Array[Vector2i] = TP.get_aoe_tiles(map_data, e_pos, t_pos, t_shape)
			e["charged_slam_tiles"] = lock_tiles
			enemies[enemy_idx] = e
			_add_log("Boss telegraphs Seismic Slam!" if str(e.get("telegraph_name", "")).is_empty() else "%s telegraphs %s!" % [str(e["name"]), str(e["telegraph_name"])], Color(1.0, 0.55, 0.18))


func _calc_enemy_damage(enemy: Dictionary, hero: Dictionary, moved_dist: int = 0) -> int:
	var dmg: float = float(enemy.get("base_damage", 14))
	var ests: Dictionary = enemy.get("statuses", {})
	if ests.has("suppressed"):
		dmg *= 0.70
	if ests.has("hexed"):
		dmg *= 0.75
	# Snap-shot penalty (-25%) if non-boss ranged enemy moved > 2 tiles before firing
	if not bool(enemy.get("is_boss", false)) and int(enemy.get("weapon_range", 3)) > 2 and moved_dist > 2:
		dmg *= 0.75
	var e_pos: Vector2i = enemy["pos"]
	var h_pos: Vector2i = hero["pos"]
	if get_tile_elevation(e_pos) > get_tile_elevation(h_pos):
		dmg *= HIGH_GROUND_DMG_MULT
	var in_smoke: bool = TP.is_in_smoke(smoke_tiles, h_pos)
	var in_cover: bool = TP.has_directional_cover(map_data, tile_overrides, drop_pods, smoke_tiles, h_pos, e_pos)
	if in_smoke:
		dmg *= SMOKE_DMG_MULT
	elif in_cover:
		dmg *= COVER_DMG_MULT
	var eff: int = int(round(dmg)) - int(hero.get("armor", 0))
	if (in_smoke or in_cover) and str(hero.get("id", "")) == "soren":
		eff -= 2
	return maxi(2, eff)


func _trigger_overwatch_against(enemy_idx: int) -> void:
	if enemy_idx < 0 or enemy_idx >= enemies.size():
		return
	var e: Dictionary = enemies[enemy_idx]
	if not bool(e.get("alive", false)):
		return
	var e_pos: Vector2i = e["pos"]

	for hi: int in range(squad.size()):
		var h: Dictionary = squad[hi]
		if not bool(h.get("alive", false)) or not bool(h.get("deployed", false)):
			continue
		var shots: int = int(h.get("overwatch_shots", 0))
		if shots <= 0:
			continue
		var h_pos: Vector2i = h["pos"]
		var eff_range: int = _get_effective_range_to(h_pos, int(h.get("weapon_range", 4)), e_pos)
		if TP.manhattan(h_pos, e_pos) <= eff_range and TP.has_line_of_sight(map_data, tile_overrides, h_pos, e_pos):
			h["overwatch_shots"] = shots - 1
			if shots - 1 <= 0:
				(h.get("statuses", {}) as Dictionary).erase("overwatch")
			squad[hi] = h
			vfx_triggered.emit({
				"type": "bolter_shot",
				"from": h_pos,
				"to": e_pos,
				"tiles": [e_pos],
				"text": "OVERWATCH!",
				"color": Color(1.0, 0.88, 0.35),
				"is_crit": false
			})
			_apply_damage_to_enemy(enemy_idx, int(h.get("overwatch_dmg", h.get("base_damage", 20))), false, "%s Overwatch" % str(h["name"]))
			if not bool(enemies[enemy_idx].get("alive", false)):
				return


func _pick_closest_hero(from_pos: Vector2i) -> int:
	var best_idx: int = -1
	var best_dist: int = 99999
	for i: int in range(squad.size()):
		var h: Dictionary = squad[i]
		if not bool(h.get("alive", false)) or not bool(h.get("deployed", false)) or bool(h.get("extracted", false)):
			continue
		var d: int = TP.manhattan(from_pos, h["pos"])
		if d < best_dist:
			best_dist = d
			best_idx = i
	return best_idx


func _pick_enemy_target_hero(from_pos: Vector2i, _weapon_range: int, is_boss: bool) -> int:
	var best_idx: int = -1
	var best_score: int = 99999
	var spread_weight: int = 2 if is_boss else 3
	for i: int in range(squad.size()):
		var h: Dictionary = squad[i]
		if not bool(h.get("alive", false)) or not bool(h.get("deployed", false)) or bool(h.get("extracted", false)):
			continue
		var h_uid: String = str(h.get("uid", ""))
		var hit_cnt: int = int(_enemy_turn_hit_counts.get(h_uid, 0))
		var score: int = TP.manhattan(from_pos, h["pos"]) + hit_cnt * spread_weight
		if score < best_score:
			best_score = score
			best_idx = i
	return best_idx


func _update_enemy_engagement(alert_all: bool = false, allow_ap_refill: bool = true) -> void:
	var triggered_pods: Dictionary = {}
	for i: int in range(enemies.size()):
		var e: Dictionary = enemies[i]
		if not bool(e.get("alive", false)) or bool(e.get("engaged", false)):
			continue
		if alert_all or turn_number >= 4:
			e["engaged"] = true
			enemies[i] = e
			triggered_pods[int(e.get("pod_id", 0))] = true
			continue
		var hi: int = _pick_closest_hero(e["pos"])
		if hi >= 0 and TP.manhattan(e["pos"], squad[hi]["pos"]) <= AGGRO_RADIUS:
			e["engaged"] = true
			enemies[i] = e
			triggered_pods[int(e.get("pod_id", 0))] = true
	for pid_var: Variant in triggered_pods.keys():
		_activate_pod(int(pid_var), allow_ap_refill)


func _tick_bombs() -> void:
	var remaining: Array[Dictionary] = []
	for bomb: Dictionary in planted_bombs:
		var left: int = int(bomb.get("turns_left", 1)) - 1
		if left <= 0:
			var bpos: Vector2i = bomb["pos"]
			var dmg: int = int(bomb.get("damage", MELTA_BOMB_DAMAGE))
			var blast_tiles: Array[Vector2i] = TP.get_aoe_tiles(map_data, bpos, bpos, "radius1")
			vfx_triggered.emit({
				"type": "melta_explosion",
				"from": bpos,
				"to": bpos,
				"tiles": blast_tiles,
				"text": "MELTA DETONATION!",
				"color": Color(1.0, 0.42, 0.08),
				"is_crit": true
			})
			_add_log("MELTA BOMB detonates at (%d,%d)!" % [bpos.x, bpos.y], Color(1.0, 0.48, 0.14))
			for p: Vector2i in blast_tiles:
				if get_tile_kind(p) == "pillar":
					tile_overrides[p] = "cover"
					vfx_triggered.emit({
						"type": "pillar_shatter",
						"from": p,
						"to": p,
						"tiles": [p],
						"text": "SHATTERED!",
						"color": Color(0.85, 0.72, 0.52),
						"is_crit": false
					})
				if _is_destroyable_structure_at(p):
					_damage_structure_at(p, dmg)
				var ei: int = _find_enemy_index_at(p)
				if ei >= 0:
					_apply_damage_to_enemy(ei, dmg, true, "Melta Bomb", true)
		else:
			bomb["turns_left"] = left
			remaining.append(bomb)
	planted_bombs = remaining


func _tick_smoke() -> void:
	var kept: Array[Dictionary] = []
	for s: Dictionary in smoke_tiles:
		var t: int = int(s.get("turns", 1)) - 1
		if t > 0:
			s["turns"] = t
			kept.append(s)
	smoke_tiles = kept


func _tick_status_dict(sts: Dictionary) -> void:
	var to_erase: Array[String] = []
	for k_var: Variant in sts.keys():
		var k: String = str(k_var)
		var v: int = int(sts[k]) - 1
		if v <= 0:
			to_erase.append(k)
		else:
			sts[k] = v
	for k: String in to_erase:
		sts.erase(k)


func _refresh_squad_for_new_turn() -> void:
	_beacon_deployed_this_turn = false
	for i: int in range(squad.size()):
		var h: Dictionary = squad[i]
		if not bool(h.get("alive", false)) or not bool(h.get("deployed", false)) or bool(h.get("extracted", false)):
			continue
		h["ap"] = int(h.get("max_ap", HERO_BASE_AP))
		h["has_moved"] = false
		h["has_acted"] = false
		h["overwatch_shots"] = 0
		h["overwatch_dmg"] = 0
		h["aegis_cd"] = maxi(0, int(h.get("aegis_cd", 0)) - 1)
		h["force_strike_armed"] = false
		h["med_stim_cd"] = maxi(0, int(h.get("med_stim_cd", 0)) - 1)
		var sts: Dictionary = h.get("statuses", {})
		_tick_status_dict(sts)
		h["statuses"] = sts

		var cds: Dictionary = h.get("cooldowns", {})
		for sk_var: Variant in cds.keys():
			var sk_id: String = str(sk_var)
			cds[sk_id] = maxi(0, int(cds[sk_id]) - 1)
		h["cooldowns"] = cds

		# Marek passive: +12 HP to self and wounded allies within Manhattan radius 2
		if str(h.get("id", "")) == "marek":
			squad[i] = h
			for j: int in range(squad.size()):
				var ally: Dictionary = squad[j]
				if bool(ally.get("alive", false)) and bool(ally.get("deployed", false)) and not bool(ally.get("extracted", false)):
					if TP.manhattan(h["pos"], ally["pos"]) <= 2 and int(ally["hp"]) < int(ally["max_hp"]):
						var healed: int = mini(int(ally["max_hp"]), int(ally["hp"]) + 12) - int(ally["hp"])
						ally["hp"] = int(ally["hp"]) + healed
						squad[j] = ally
						if healed > 0:
							vfx_triggered.emit({
								"type": "heal_beam",
								"from": h["pos"],
								"to": ally["pos"],
								"tiles": [ally["pos"]],
								"text": "+%d HP" % healed,
								"color": Color(0.28, 0.96, 0.58),
								"is_crit": false
							})
			h = squad[i]
		squad[i] = h


func _compute_enemy_intents() -> void:
	enemy_intents.clear()
	for e: Dictionary in enemies:
		if not bool(e.get("alive", false)):
			continue
		var hi: int = _pick_closest_hero(e["pos"])
		if hi < 0:
			continue
		var target_pos: Vector2i = squad[hi]["pos"]
		var shape: String = str(e.get("telegraph_shape", "single"))
		var is_boss: bool = bool(e.get("is_boss", false))
		var charged_raw: Array = e.get("charged_slam_tiles", [])
		var is_charged: bool = is_boss and not charged_raw.is_empty()
		var tiles: Array[Vector2i] = []
		if is_charged:
			for t_var: Variant in charged_raw:
				if t_var is Vector2i:
					tiles.append(t_var as Vector2i)
			if not tiles.is_empty():
				target_pos = tiles[0]
		else:
			tiles = TP.get_aoe_tiles(map_data, e["pos"], target_pos, shape)
		var label_str: String = str(e.get("telegraph_name", "Attack"))
		if is_charged:
			label_str = "CHARGED: %s" % label_str
		var is_engaged: bool = bool(e.get("engaged", false))
		var dist_to_target: int = TP.manhattan(e["pos"], target_pos)
		var can_attack_now: bool = is_charged or (is_engaged and dist_to_target <= int(e.get("move_range", 3)) + int(e.get("weapon_range", 3)))
		enemy_intents.append({
			"enemy_uid": str(e["uid"]),
			"enemy_name": str(e["name"]),
			"is_boss": is_boss,
			"is_charged": is_charged,
			"is_engaged": is_engaged,
			"can_attack_now": can_attack_now,
			"from": e["pos"],
			"to": target_pos,
			"tiles": tiles,
			"damage": int(e.get("base_damage", 14)) + (4 if is_charged else 0),
			"label": label_str,
			"color": e.get("accent", Color(1.0, 0.25, 0.2))
		})


# ---------- Damage / Death / Objectives ----------

func _find_enemy_index_at(pos: Vector2i) -> int:
	for i: int in range(enemies.size()):
		if bool(enemies[i].get("alive", false)) and enemies[i]["pos"] == pos:
			return i
	return -1


func _apply_damage_to_enemy(enemy_idx: int, amount: int, is_crit: bool, source_name: String, ignore_armor: bool = false) -> void:
	if enemy_idx < 0 or enemy_idx >= enemies.size():
		return
	var e: Dictionary = enemies[enemy_idx]
	if not bool(e.get("alive", false)):
		return
	var dmg: int = maxi(1, amount)
	if ignore_armor:
		dmg = maxi(1, amount)
	e["hp"] = maxi(0, int(e["hp"]) - dmg)
	var was_unengaged: bool = not bool(e.get("engaged", false))
	e["engaged"] = true
	var pod_id: int = int(e.get("pod_id", 0))
	total_damage += dmg

	# Alert nearby allies within Manhattan 4 and wake the entire pod when struck
	var e_origin_pos: Vector2i = e["pos"]
	enemies[enemy_idx] = e
	for j: int in range(enemies.size()):
		if j == enemy_idx:
			continue
		var other_e: Dictionary = enemies[j]
		if bool(other_e.get("alive", false)) and TP.manhattan(e_origin_pos, other_e["pos"]) <= 4:
			other_e["engaged"] = true
			enemies[j] = other_e
	if was_unengaged:
		_activate_pod(pod_id, true)
		e = enemies[enemy_idx]

	vfx_triggered.emit({
		"type": "damage_number",
		"from": e["pos"],
		"to": e["pos"],
		"tiles": [e["pos"]],
		"text": ("%d!" % dmg) if is_crit else ("%d" % dmg),
		"color": Color(1.0, 0.88, 0.22) if is_crit else Color(1.0, 0.42, 0.36),
		"is_crit": is_crit
	})
	_add_log("%s hits %s for %d%s." % [source_name, str(e["name"]), dmg, " CRIT!" if is_crit else ""], Color(1.0, 0.85, 0.45) if is_crit else Color(0.92, 0.62, 0.55))

	if int(e["hp"]) <= 0:
		e["alive"] = false
		enemies_killed += 1
		var is_boss_kill: bool = bool(e.get("is_boss", false))
		if is_boss_kill:
			boss_defeated = true
		var empty_slam: Array[Vector2i] = []
		e["charged_slam_tiles"] = empty_slam
		var cp_gain: int = 2 if is_boss_kill else 1
		command_points = mini(max_command_points, command_points + cp_gain)
		vfx_triggered.emit({
			"type": "unit_death",
			"from": e["pos"],
			"to": e["pos"],
			"tiles": [e["pos"]],
			"text": "SLAIN!" if is_boss_kill else "KO",
			"color": Color(1.0, 0.32, 0.22),
			"is_crit": is_boss_kill
		})
		vfx_triggered.emit({
			"type": "damage_number",
			"from": e["pos"],
			"to": e["pos"],
			"tiles": [e["pos"]],
			"text": "+%d CP" % cp_gain,
			"color": Color(0.24, 0.92, 1.0),
			"is_crit": is_boss_kill
		})
		_add_log("%s is SLAIN! (+%d CP Momentum)" % [str(e["name"]), cp_gain], Color(1.0, 0.48, 0.25))
	enemies[enemy_idx] = e


func _apply_damage_to_hero(hero_idx: int, amount: int, _is_hazard: bool, source_name: String) -> void:
	if hero_idx < 0 or hero_idx >= squad.size():
		return
	var h: Dictionary = squad[hero_idx]
	if not bool(h.get("alive", false)):
		return
	var h_uid: String = str(h.get("uid", ""))
	_enemy_turn_hit_counts[h_uid] = int(_enemy_turn_hit_counts.get(h_uid, 0)) + 1
	var hp_before: int = int(h.get("hp", 0))
	var dmg: int = maxi(1, amount)
	var shield: int = int(h.get("shield", 0))
	if shield > 0:
		var absorbed: int = mini(shield, dmg)
		h["shield"] = shield - absorbed
		dmg -= absorbed
	if dmg > 0:
		h["hp"] = maxi(0, int(h["hp"]) - dmg)

	vfx_triggered.emit({
		"type": "damage_number",
		"from": h["pos"],
		"to": h["pos"],
		"tiles": [h["pos"]],
		"text": "-%d" % amount,
		"color": Color(1.0, 0.28, 0.28),
		"is_crit": false
	})
	_add_log("%s hits %s for %d dmg." % [source_name, str(h["name"]), amount], Color(0.95, 0.42, 0.42))

	if int(h["hp"]) <= 0:
		var min_resolve_hp: int = int(round(float(h.get("max_hp", 100)) * 0.20))
		if not bool(h.get("second_wind_used", false)) and hp_before >= min_resolve_hp:
			h["second_wind_used"] = true
			h["hp"] = 15
			h["shield"] = int(h.get("shield", 0)) + 20
			vfx_triggered.emit({
				"type": "aura_pulse",
				"from": h["pos"],
				"to": h["pos"],
				"tiles": [h["pos"]],
				"text": "ASTARTES RESOLVE!",
				"color": Color(1.0, 0.86, 0.30),
				"is_crit": true
			})
			_add_log("%s refuses to fall — ASTARTES RESOLVE! (15 HP, +20 Shield)" % str(h["name"]), Color(1.0, 0.86, 0.32))
		else:
			h["alive"] = false
			_add_log("%s has FALLEN!" % str(h["name"]), Color(1.0, 0.22, 0.22))
	squad[hero_idx] = h
	if not bool(h.get("alive", false)):
		_ensure_valid_selected_hero()


func _damage_structure_at(pos: Vector2i, dmg: int) -> void:
	if base_hp.has(pos):
		var new_hp: int = maxi(0, int(base_hp[pos]) - dmg)
		base_hp[pos] = new_hp
		total_damage += dmg
		vfx_triggered.emit({
			"type": "damage_number",
			"from": pos,
			"to": pos,
			"tiles": [pos],
			"text": "-%d" % dmg,
			"color": Color(1.0, 0.65, 0.22),
			"is_crit": false
		})
		for i: int in range(objectives.size()):
			if objectives[i]["pos"] == pos:
				objectives[i]["hp"] = new_hp
				if new_hp <= 0 and not bool(objectives[i]["completed"]):
					objectives[i]["completed"] = true
					active_bases.erase(pos)
					tile_overrides[pos] = "cover"
					if not _cleared_drop_tiles.has(pos):
						_cleared_drop_tiles.append(pos)
					_add_log("ENEMY BASE DESTROYED at (%d,%d)!" % [pos.x, pos.y], Color(1.0, 0.78, 0.22))
		return

	for i: int in range(objectives.size()):
		var obj: Dictionary = objectives[i]
		if not bool(obj.get("completed", false)) and obj.get("pos", Vector2i(-99, -99)) == pos and str(obj.get("type", "")) == "destroy_structure":
			var new_hp_o: int = maxi(0, int(obj.get("hp", RELAY_HP_MAX)) - dmg)
			obj["hp"] = new_hp_o
			total_damage += dmg
			vfx_triggered.emit({
				"type": "damage_number",
				"from": pos,
				"to": pos,
				"tiles": [pos],
				"text": "-%d" % dmg,
				"color": Color(0.95, 0.55, 1.0),
				"is_crit": false
			})
			if new_hp_o <= 0:
				obj["completed"] = true
				tile_overrides[pos] = "floor"
				if not _cleared_drop_tiles.has(pos):
					_cleared_drop_tiles.append(pos)
				_add_log("%s DESTROYED!" % str(obj.get("label", "Objective")), Color(1.0, 0.85, 0.35))
			objectives[i] = obj
			return


func _check_tile_objective_pickup(hero_idx: int, pos: Vector2i) -> void:
	for i: int in range(objectives.size()):
		var obj: Dictionary = objectives[i]
		if not bool(obj.get("completed", false)) and str(obj.get("type", "")) == "cipher" and obj["pos"] == pos:
			obj["completed"] = true
			objectives[i] = obj
			relic_recovered = true
			var hero_name: String = str(squad[hero_idx].get("name", "Hero"))
			vfx_triggered.emit({
				"type": "aura_pulse",
				"from": pos,
				"to": pos,
				"tiles": [pos],
				"text": "CIPHER RECOVERED!",
				"color": Color(0.98, 0.86, 0.32),
				"is_crit": true
			})
			_add_log("%s recovered the Fallen Cipher!" % hero_name, Color(0.98, 0.86, 0.32))


func _check_extraction(hero_idx: int, pos: Vector2i) -> void:
	if not relic_recovered:
		return
	if get_tile_kind(pos) == "extraction":
		var h: Dictionary = squad[hero_idx]
		if not bool(h.get("extracted", false)):
			h["extracted"] = true
			squad[hero_idx] = h
			extracted_heroes.append(str(h["id"]))
			_add_log("%s extracted with the Strike Cruiser!" % str(h["name"]), Color(0.45, 0.98, 0.72))
			_ensure_valid_selected_hero()


func _check_mission_end() -> void:
	if mission_status != "active":
		return

	# Check victory
	var obj_type: String = str(map_data.get("objective_type", ""))
	var victory: bool = false
	match obj_type:
		"destroy_bases_and_boss":
			victory = active_bases.is_empty() and boss_defeated
		"destroy_beacon_and_boss":
			victory = _all_structure_objectives_done() and boss_defeated
		"recover_cipher_and_extract":
			victory = relic_recovered and (extracted_heroes.size() >= 2 or (extracted_heroes.size() >= 1 and _count_remaining_extractable_heroes() == 0))
		"destroy_relays_and_boss":
			victory = _all_structure_objectives_done() and boss_defeated
		_:
			victory = _all_enemies_dead()

	if victory:
		_finish_mission(true)
		return

	# Check defeat: all deployed heroes dead AND cannot drop reserves
	var any_alive_deployed: bool = false
	for h: Dictionary in squad:
		if _is_hero_controllable(h):
			any_alive_deployed = true
			break
	if not any_alive_deployed:
		var can_drop: bool = (not reserve_squad.is_empty() and command_points >= RESERVE_DROP_CP_COST)
		if not can_drop and extracted_heroes.size() < 2:
			_finish_mission(false)
			return

	# Post-enemy-clear Sector Sweep Assist: refill squad AP to 3/3 and announce remaining objectives once
	if _all_enemies_dead() and not _enemy_clear_announced and not enemies.is_empty():
		_enemy_clear_announced = true
		for i: int in range(squad.size()):
			var h_c: Dictionary = squad[i]
			if _is_hero_controllable(h_c):
				h_c["ap"] = maxi(int(h_c.get("ap", 0)), int(h_c.get("max_ap", HERO_BASE_AP)))
				squad[i] = h_c
		_ensure_valid_selected_hero()
		var dir_info: Dictionary = get_remaining_objective_directive()
		var dir_text: String = str(dir_info.get("text", "FINISH REMAINING OBJECTIVES"))
		var dir_pos: Vector2i = dir_info.get("focus_pos", Vector2i(-1, -1)) as Vector2i
		_add_log("ALL HOSTILES PURGED! Squad AP refilled — %s" % dir_text, Color(1.0, 0.88, 0.28))
		all_enemies_cleared.emit(dir_text, dir_pos)

	_check_story_beats()


func _is_boss_wounded(threshold_ratio: float) -> bool:
	for e: Dictionary in enemies:
		if bool(e.get("is_boss", false)) and bool(e.get("alive", false)):
			var max_hp_v: int = maxi(1, int(e.get("max_hp", 1)))
			if float(int(e.get("hp", max_hp_v))) / float(max_hp_v) <= threshold_ratio:
				return true
	return false


func _emit_story_beat_once(beat_id: String) -> void:
	if _triggered_story_beats.has(beat_id):
		return
	_triggered_story_beats[beat_id] = true
	story_beat_triggered.emit(beat_id)


func _check_story_beats() -> void:
	if mission_status != "active":
		return
	match mission_index:
		0:
			if (active_bases.is_empty() and not boss_defeated) or _is_boss_wounded(0.60):
				_emit_story_beat_once("op1_mid_bases")
		1:
			if (_all_structure_objectives_done() and not boss_defeated) or _is_boss_wounded(0.60):
				_emit_story_beat_once("op2_mid_beacon")
		2:
			if relic_recovered:
				_emit_story_beat_once("op3_mid_cipher")
		3:
			if (_all_structure_objectives_done() and not boss_defeated) or _is_boss_wounded(0.60):
				_emit_story_beat_once("op4_mid_relays")


func _all_structure_objectives_done() -> bool:
	for obj: Dictionary in objectives:
		if str(obj.get("type", "")) == "destroy_structure" and not bool(obj.get("completed", false)):
			return false
	return true


func _all_enemies_dead() -> bool:
	for e: Dictionary in enemies:
		if bool(e.get("alive", false)):
			return false
	return true


func _finish_mission(victory: bool) -> void:
	mission_status = "victory" if victory else "defeat"
	var gd: Node = _get_gd()
	var rp_mult: float = 1.0
	if gd != null and gd.has_method("get_difficulty_mult"):
		rp_mult = float((gd.call("get_difficulty_mult", difficulty) as Dictionary).get("rp_mult", 1.0))

	var base_rp: int = int(map_data.get("base_rp", 100))
	var par_turns: int = int(map_data.get("par_turns", 10))
	var alive_count: int = 0
	for h: Dictionary in squad:
		if bool(h.get("alive", false)):
			alive_count += 1

	if victory:
		earned_stars = 1
		if turn_number <= par_turns:
			earned_stars += 1
		if alive_count >= maxi(1, squad.size() - 1):
			earned_stars += 1
		earned_rp = int(round(float(base_rp + enemies_killed * 8 + earned_stars * 15) * rp_mult))
	else:
		earned_stars = 0
		earned_rp = maxi(20, int(round(float(enemies_killed * 5) * rp_mult)))

	var xp_awards: Dictionary = {}
	for h: Dictionary in squad:
		var base_xp: int = 50 if victory else 20
		if bool(h.get("alive", false)):
			base_xp += 20
		xp_awards[str(h["id"])] = base_xp + enemies_killed * 6

	var summary: Dictionary = {
		"mission_index": mission_index,
		"mission_id": str(map_data.get("id", "")),
		"mission_title": str(map_data.get("title", "")),
		"victory": victory,
		"turns": turn_number,
		"enemies_killed": enemies_killed,
		"total_damage": total_damage,
		"boss_defeated": boss_defeated,
		"relic_recovered": relic_recovered,
		"heroes_alive": alive_count,
		"heroes_total": squad.size(),
		"earned_rp": earned_rp,
		"earned_stars": earned_stars,
		"xp_awards": xp_awards,
		"difficulty": difficulty
	}

	var cm: Node = _get_cm()
	if cm != null and cm.has_method("record_mission_result"):
		cm.call("record_mission_result", summary)

	phase_changed.emit(mission_status, turn_number, "VICTORY!" if victory else "DEFEAT")
	mission_ended.emit(victory, summary)


func _add_log(text: String, color: Color = Color(0.88, 0.88, 0.84)) -> void:
	var entry: Dictionary = {
		"turn": turn_number,
		"text": text,
		"color": color
	}
	combat_log.append(entry)
	if combat_log.size() > 60:
		combat_log.remove_at(0)
	log_added.emit(entry)


func trigger_qa_combat_demo() -> void:
	if squad.is_empty() or enemies.is_empty():
		return
	var hero_pos: Vector2i = squad[0]["pos"]
	# Pick the foreground/lowest-x alive non-boss Ork so the kneeling Stun Halo & EXECUTE! badge are completely unoccluded!
	var stun_idx: int = -1
	var best_x: int = 999
	for i: int in range(enemies.size()):
		if not bool(enemies[i].get("is_boss", false)) and bool(enemies[i].get("alive", false)):
			var ex: int = (enemies[i]["pos"] as Vector2i).x
			if ex < best_x:
				best_x = ex
				stun_idx = i
	if stun_idx < 0:
		stun_idx = 0
	var st_e: Dictionary = enemies[stun_idx]
	st_e["stun_hp"] = 0
	var st_sts: Dictionary = st_e.get("statuses", {}) as Dictionary
	st_sts["stunned"] = 1
	st_e["statuses"] = st_sts
	enemies[stun_idx] = st_e
	var enemy_pos: Vector2i = st_e["pos"] as Vector2i
	# Place Orbital Lance on a distinct northern tile away from the stunned Ork so the golden Stun Halo reads cleanly!
	var lance_center: Vector2i = Vector2i(clampi(enemy_pos.x + 2, 1, TP.MAP_WIDTH - 2), clampi(enemy_pos.y - 3, 2, TP.MAP_HEIGHT - 2))
	var lance_tiles: Array[Vector2i] = TP.get_aoe_tiles(map_data, hero_pos, lance_center, "cross3")
	vfx_triggered.emit({
		"type": "orbital_lance",
		"from": lance_center,
		"to": lance_center,
		"tiles": lance_tiles,
		"text": "ORBITAL LANCE!",
		"color": Color(1.0, 0.88, 0.42),
		"is_crit": true
	})
	vfx_triggered.emit({
		"type": "damage_number",
		"from": enemy_pos,
		"to": enemy_pos,
		"tiles": [enemy_pos],
		"text": "STUNNED!",
		"color": Color(1.0, 0.88, 0.22),
		"is_crit": true
	})
	state_changed.emit()
