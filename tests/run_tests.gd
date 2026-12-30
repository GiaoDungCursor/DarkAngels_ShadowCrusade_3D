extends SceneTree

const _GD = preload("res://scripts/autoload/game_data.gd")
const _CM = preload("res://scripts/autoload/campaign_manager.gd")
const TP = preload("res://scripts/core/tactical_pathfinder.gd")
const _BE = preload("res://scripts/core/battle_engine.gd")
const _UMB = preload("res://scripts/3d/unit_mesh_builder.gd")
const _SS = preload("res://scripts/core/story_script.gd")

var _passed: int = 0
var _failed: int = 0

var _gd: Node
var _cm: Node


func _init() -> void:
	_gd = _GD.new()
	_cm = _CM.new()
	_cm.call("set_game_data_ref", _gd)

	print("=== Dark Angels: Shadow Crusade 3D — Core Test Suite ===")
	_test_catalog_counts()
	_test_maps_and_connectivity()
	_test_astar_elevation_traversal()
	_test_high_ground_bonus()
	_test_directional_cover_and_smoke()
	_test_all_hero_skills()
	_test_pillar_destruction()
	_test_melta_bomb_countdown()
	_test_reserve_drop_pod_cp()
	_test_boss_telegraph_and_turn_cycle()
	_test_victory_defeat_detection()
	_test_campaign_save_load()
	_test_rebalance_constants_and_difficulties()
	_test_free_dash_and_smart_click()
	_test_kill_momentum_cp()
	_test_boss_two_step_and_stun_interrupt()
	_test_sequential_enemy_turn_api()
	_test_ready_hero_auto_cycle()
	_test_bomb_beacon_highlights_and_smoke_dmg()
	_test_med_stim_and_undo_move()
	_test_second_wind_and_free_beacon()
	_test_paced_engagement_and_overwatch()
	_test_stun_and_execution_loop()
	_test_pod_activation_ap_refill()
	_test_aegis_shield_and_force_strike()
	_test_3d_models_and_animations()
	_test_post_enemy_clear_base_destruction()
	_test_story_script_and_cutscenes()
	_test_map_topology_diversity()
	call_deferred("_run_scene_regression_and_quit")


func _run_scene_regression_and_quit() -> void:
	await _test_enemy_wipe_and_mission_end_freeze_regression()
	print("========================================================")
	print("RESULT: %d PASSED, %d FAILED" % [_passed, _failed])
	if _cm != null:
		_cm.free()
	if _gd != null:
		_gd.free()
	if _failed == 0:
		quit(0)
	else:
		quit(1)


func _assert_true(cond: bool, label: String, detail: String = "") -> void:
	if cond:
		_passed += 1
		print("  [PASS] %s" % label)
	else:
		_failed += 1
		print("  [FAIL] %s %s" % [label, ("— " + detail) if not detail.is_empty() else ""])


func _make_engine(mission_idx: int = 0) -> Node:
	var be: Node = _BE.new()
	be.call("set_game_data_ref", _gd)
	be.call("set_deterministic_seed", 1337)
	be.call("start_mission", mission_idx, ["azrael_varro", "iolan", "marek", "rusk"], ["soren", "galen"], Vector2i(2, 6), "veteran", _cm)
	return be


func _test_catalog_counts() -> void:
	print("\n[1] Catalog Integrity")
	var heroes: Array = _gd.call("get_heroes")
	var skill_total: int = 0
	var hero_ids: Array[String] = []
	for h: Variant in heroes:
		var hd: Dictionary = h as Dictionary
		hero_ids.append(str(hd["id"]))
		skill_total += (hd["skills"] as Array).size()

	_assert_true(heroes.size() == 6, "6 heroes defined", "got %d" % heroes.size())
	_assert_true(hero_ids == ["azrael_varro", "iolan", "marek", "rusk", "soren", "galen"], "Hero order exact match", str(hero_ids))
	_assert_true(skill_total == 13, "13 hero skills defined", "got %d" % skill_total)
	_assert_true((_gd.call("get_enemies") as Array).size() == 10, "10 enemy archetypes defined")
	_assert_true((_gd.call("get_relics") as Array).size() == 12, "12 relics defined")
	_assert_true((_gd.call("get_maps") as Array).size() == 4, "4 campaign maps defined")

	var wp: Vector3 = _gd.call("grid_to_world", Vector2i(8, 6), 2)
	_assert_true(absf(wp.x - (-1.0)) < 0.001 and absf(wp.y - 1.9) < 0.001 and absf(wp.z - (-1.0)) < 0.001, "grid_to_world exact formula", str(wp))


func _test_maps_and_connectivity() -> void:
	print("\n[2] 4 Elevated 18x14 Maps & 3D Connectivity")
	var maps: Array = _gd.call("get_maps")
	for m_var: Variant in maps:
		var m: Dictionary = m_var as Dictionary
		var mid: String = str(m["id"])
		var layout: Array = m["layout"]
		var elev: Array = m["elevation"]
		var dims_ok: bool = (layout.size() == 14 and elev.size() == 14)
		for y: int in range(layout.size()):
			if str(layout[y]).length() != 18:
				dims_ok = false
		for y: int in range(elev.size()):
			if str(elev[y]).length() != 18:
				dims_ok = false
		_assert_true(dims_ok, "%s dimensions 18x14" % mid)

		# Flood-fill all reachable tiles from first drop zone using 3D elevation step <= 1
		var start_dz: Vector2i = Vector2i(-1, -1)
		var check_targets: Array[Vector2i] = []
		var base_targets: Array[Vector2i] = []
		for y: int in range(14):
			for x: int in range(18):
				var p: Vector2i = Vector2i(x, y)
				var k: String = TP.get_tile_kind(m, {}, p)
				if k == "drop_zone" and start_dz.x < 0:
					start_dz = p
				elif k == "objective" or k == "enemy_spawn" or k == "boss_spawn" or k == "extraction":
					check_targets.append(p)
				elif k == "enemy_base":
					base_targets.append(p)

		var visited: Dictionary = {start_dz: true}
		var queue: Array[Vector2i] = [start_dz]
		while not queue.is_empty():
			var cur: Vector2i = queue.pop_front()
			for d: Vector2i in TP.DIRS_4:
				var np: Vector2i = cur + d
				if not visited.has(np) and TP.is_walkable(m, {}, np) and TP.can_step_elevation(m, cur, np):
					visited[np] = true
					queue.append(np)

		var all_ok: bool = true
		var fail_msg: String = ""
		for t: Vector2i in check_targets:
			if not visited.has(t):
				all_ok = false
				fail_msg += "unreachable target %s; " % str(t)
		for b: Vector2i in base_targets:
			var adj_ok: bool = false
			for d: Vector2i in TP.DIRS_4:
				if visited.has(b + d):
					adj_ok = true
			if not adj_ok:
				all_ok = false
				fail_msg += "unreachable base %s; " % str(b)
		_assert_true(all_ok, "%s 3D reachability (|dElev|<=1)" % mid, fail_msg)


func _test_astar_elevation_traversal() -> void:
	print("\n[3] A* 3D Elevation Traversal")
	var cliff_map: Dictionary = {
		"layout": [
			"##################",
			"#................#",
			"#................#",
			"#................#",
			"#................#",
			"#................#",
			"#................#",
			"#................#",
			"#................#",
			"#................#",
			"#................#",
			"#................#",
			"#................#",
			"##################"
		],
		"elevation": [
			"000000000000000000",
			"000002222200000000",
			"000002222200000000",
			"000002222200000000",
			"000002222200000000",
			"000002222200000000",
			"000002222200000000",
			"000002222200000000",
			"000002222200000000",
			"000002222200000000",
			"000002222200000000",
			"000002222200000000",
			"000002222200000000",
			"000000000000000000"
		]
	}
	var blocked_path: Array[Vector2i] = TP.find_path(cliff_map, {}, Vector2i(3, 5), Vector2i(7, 5), {})
	_assert_true(blocked_path.is_empty(), "Cannot jump 0 -> 2 elevation cliff directly")

	# Add a ramp tile of elev 1 at (5,5)
	var rows: Array = cliff_map["elevation"]
	rows[5] = "000001222200000000"
	cliff_map["elevation"] = rows
	var ramp_path: Array[Vector2i] = TP.find_path(cliff_map, {}, Vector2i(3, 5), Vector2i(7, 5), {})
	_assert_true(not ramp_path.is_empty() and ramp_path.has(Vector2i(5, 5)), "Traverses 0 -> 1 -> 2 via step ramp")

	# Ridge blocks LOS between equal low elevations
	var los_clear: bool = TP.has_line_of_sight(cliff_map, {}, Vector2i(3, 2), Vector2i(11, 2))
	_assert_true(not los_clear, "Higher terrain ridge blocks LOS between lower tiles")


func _test_high_ground_bonus() -> void:
	print("\n[4] High Ground 3D Bonus (+15% dmg, +10% crit, +1 range)")
	var be: Node = _make_engine(0)
	# Put Azrael on elev 1 tile (2,6) and an enemy on elev 0 tile (8,6)
	be.squad[0]["pos"] = Vector2i(2, 6)
	be.enemies[0]["pos"] = Vector2i(8, 6) # distance 6 (normal range 5, +1 HG = 6!)
	be.tile_overrides[Vector2i(6, 6)] = "floor"
	be.selected_hero_index = 0
	be.action_mode = "attack"
	var atk_tiles: Array[Vector2i] = be.get_attackable_tiles()
	_assert_true(atk_tiles.has(Vector2i(8, 6)), "High Ground grants +1 range (5 -> 6)")

	var hg_prev: Dictionary = be.preview_attack(Vector2i(8, 6))
	_assert_true(bool(hg_prev.get("high_ground", false)), "preview_attack flags high_ground = true")

	# Compare same distance on equal elevation (elev 0 -> elev 0)
	be.squad[0]["pos"] = Vector2i(4, 6)
	be.enemies[0]["pos"] = Vector2i(8, 6)
	var eq_prev: Dictionary = be.preview_attack(Vector2i(8, 6))
	be.squad[0]["pos"] = Vector2i(3, 6) # elev 1 -> elev 0 (dist 5)
	var hg_prev2: Dictionary = be.preview_attack(Vector2i(8, 6))

	_assert_true(int(hg_prev2["avg_dmg"]) > int(eq_prev["avg_dmg"]), "High Ground increases damage (%d > %d)" % [int(hg_prev2["avg_dmg"]), int(eq_prev["avg_dmg"])])
	_assert_true(int(hg_prev2["crit_chance"]) == int(eq_prev["crit_chance"]) + 10, "High Ground adds +10%% crit (%d vs %d)" % [int(hg_prev2["crit_chance"]), int(eq_prev["crit_chance"])])
	be.free()


func _test_directional_cover_and_smoke() -> void:
	print("\n[5] Directional Cover, Flanking & Smoke")
	var be: Node = _make_engine(0)
	var flat_map: Dictionary = be.map_data.duplicate(true)
	var overrides: Dictionary = {Vector2i(6, 6): "floor", Vector2i(7, 6): "cover", Vector2i(5, 6): "floor", Vector2i(8, 6): "floor"}
	var has_cov_front: bool = TP.has_directional_cover(flat_map, overrides, [], [], Vector2i(6, 6), Vector2i(9, 6))
	var flanked_back: bool = TP.has_directional_cover(flat_map, overrides, [], [], Vector2i(6, 6), Vector2i(3, 6))
	_assert_true(has_cov_front, "Cover tile between target and attacker provides directional cover")
	_assert_true(not flanked_back, "Attacking from opposite side flanks target (no cover)")

	var smoke_cov: bool = TP.has_directional_cover(flat_map, overrides, [], [{"pos": Vector2i(6, 6), "turns": 2}], Vector2i(6, 6), Vector2i(3, 6))
	_assert_true(smoke_cov, "Smoke tile grants cover even when flanked")
	be.free()


func _test_all_hero_skills() -> void:
	print("\n[6] All 6 Heroes' Signature Skills")
	var be: Node = _make_engine(0)
	# Ensure all 6 heroes deployed for testing onto open drop zone tiles
	var dz_open: Array[Vector2i] = be.call("get_deployable_drop_tiles")
	be.command_points = 8
	be.deploy_reserve_at(0, dz_open[0]) # soren
	dz_open = be.call("get_deployable_drop_tiles")
	be.deploy_reserve_at(0, dz_open[0]) # galen
	be.command_points = 8

	var tested_skills: int = 0
	var target_e: Vector2i = Vector2i(5, 6)
	be.enemies[0]["pos"] = target_e
	be.enemies[0]["hp"] = 500
	be.enemies[0]["max_hp"] = 500
	be.enemies[1]["pos"] = Vector2i(5, 7)
	be.enemies[1]["hp"] = 500
	be.enemies[1]["max_hp"] = 500

	for hi: int in range(be.squad.size()):
		be.squad[hi]["pos"] = Vector2i(3, 6)
		be.squad[hi]["ap"] = 4
		var sks: Array = be.squad[hi]["skills"]
		for sk_var: Variant in sks:
			var sk: Dictionary = sk_var as Dictionary
			var sk_id: String = str(sk["id"])
			be.command_points = 8
			be.squad[hi]["ap"] = 4
			be.selected_hero_index = hi
			var ttype: String = str(sk["target_type"])
			var tgt: Vector2i = target_e
			if ttype == "self":
				tgt = be.squad[hi]["pos"]
			elif ttype == "ally":
				tgt = be.squad[0]["pos"]
			elif ttype == "tile":
				tgt = Vector2i(4, 6)
			be.squad[hi]["pos"] = Vector2i(3, 6)
			if ttype == "ally":
				be.squad[0]["hp"] = maxi(1, int(be.squad[0]["hp"]) - 20)
			be.selected_skill_id = sk_id
			be.action_mode = "skill"
			var ok: bool = be.use_skill(tgt)
			_assert_true(ok, "Skill executed: %s (%s)" % [sk_id, str(be.squad[hi]["id"])])
			if ok:
				tested_skills += 1
	_assert_true(tested_skills == 13, "All 13 signature skills executed", "got %d" % tested_skills)
	be.free()


func _test_pillar_destruction() -> void:
	print("\n[7] Destructible Pillars")
	var be: Node = _make_engine(0)
	var pillar_pos: Vector2i = Vector2i(6, 6) # 'P' on op1_ashen_landing
	_assert_true(be.get_tile_kind(pillar_pos) == "pillar", "Initial tile (6,6) is pillar")

	var shatter_emitted: Array[bool] = [false]
	be.vfx_triggered.connect(func(ev: Dictionary) -> void:
		if str(ev.get("type", "")) == "pillar_shatter":
			shatter_emitted[0] = true
	)

	be.squad[0]["pos"] = Vector2i(3, 6)
	be.squad[0]["ap"] = 3
	be.command_points = 6
	be.selected_hero_index = 0
	be.selected_skill_id = "orbital_lance"
	be.action_mode = "skill"
	be.use_skill(pillar_pos)

	_assert_true(be.get_tile_kind(pillar_pos) == "cover", "Orbital Lance turns pillar into cover rubble")
	_assert_true(shatter_emitted[0], "pillar_shatter VFX event emitted")
	be.free()


func _test_melta_bomb_countdown() -> void:
	print("\n[8] Melta Bomb 1-Turn Countdown")
	var be: Node = _make_engine(0)
	var base_pos: Vector2i = be.active_bases[0]
	var adj: Vector2i = base_pos + Vector2i(-1, 0)
	be.squad[0]["pos"] = adj
	be.squad[0]["ap"] = 2
	be.selected_hero_index = 0
	var planted: bool = be.plant_bomb(base_pos)
	_assert_true(planted and be.planted_bombs.size() == 1, "Melta bomb planted at %s" % str(base_pos))
	_assert_true(int(be.planted_bombs[0]["turns_left"]) == 1, "Countdown starts at 1 turn")

	be.end_squad_turn()
	_assert_true(be.planted_bombs.is_empty(), "Melta bomb detonated at start of next turn")
	_assert_true(not be.active_bases.has(base_pos), "Melta bomb destroyed target enemy base")
	be.free()


func _test_reserve_drop_pod_cp() -> void:
	print("\n[9] Reserve Drop Pod 2 CP Enforcement")
	var be: Node = _make_engine(0)
	var dz_open: Array[Vector2i] = be.call("get_deployable_drop_tiles")
	_assert_true(not dz_open.is_empty(), "Open drop zone tiles available (%d)" % dz_open.size())
	var drop_tile: Vector2i = dz_open[0]

	be.command_points = 1
	var blocked_drop: bool = be.deploy_reserve_at(0, drop_tile)
	_assert_true(not blocked_drop and be.reserve_squad.size() == 2, "Drop Pod blocked at 1 CP")

	be.command_points = 2
	var bad_tile_drop: bool = be.deploy_reserve_at(0, Vector2i(1, 5))
	_assert_true(not bad_tile_drop and be.command_points == 2, "Drop Pod rejected on non-drop-zone tile")

	var ok_drop: bool = be.deploy_reserve_at(0, drop_tile)
	_assert_true(ok_drop, "Drop Pod succeeds at 2 CP on valid drop zone %s" % str(drop_tile))
	_assert_true(be.command_points == 0, "Drop Pod spends exactly 2 CP")
	_assert_true(be.reserve_squad.size() == 1 and be.squad.size() == 5, "Reserve hero moved into active squad")
	_assert_true(be.drop_pods.has(drop_tile), "Drop Pod persisted as cover")
	be.free()


func _test_boss_telegraph_and_turn_cycle() -> void:
	print("\n[10] Boss Telegraph & End-Turn Cycle")
	var be: Node = _make_engine(0)
	var has_boss_intent: bool = false
	for intent: Dictionary in be.enemy_intents:
		if bool(intent.get("is_boss", false)):
			has_boss_intent = true
			_assert_true((intent["tiles"] as Array).size() > 1, "Boss telegraphs AoE slam tiles")
	_assert_true(has_boss_intent, "Boss intent computed at mission start")

	var start_turn: int = be.turn_number
	be.end_squad_turn()
	_assert_true(be.turn_number == start_turn + 1, "Turn incremented after end_squad_turn()")
	_assert_true(be.phase == "squad", "Phase returned to squad")
	_assert_true(int(be.squad[0]["ap"]) == 3, "Hero AP refreshed to 3 (Chaos Gate 3-AP economy)", "got %d" % int(be.squad[0]["ap"]))
	be.free()


func _test_victory_defeat_detection() -> void:
	print("\n[11] Victory & Defeat Detection")
	# Victory test on op1
	var be_v: Node = _make_engine(0)
	var won: Array[bool] = [false]
	be_v.mission_ended.connect(func(v: bool, _s: Dictionary) -> void:
		won[0] = v
	)
	var bases_copy: Array[Vector2i] = be_v.active_bases.duplicate()
	for bp: Vector2i in bases_copy:
		be_v._damage_structure_at(bp, 200)
	for i: int in range(be_v.enemies.size()):
		if bool(be_v.enemies[i]["is_boss"]):
			be_v._apply_damage_to_enemy(i, 999, true, "Test", true)
	be_v._check_mission_end()
	_assert_true(be_v.mission_status == "victory" and won[0], "Victory triggers when all bases & boss destroyed")
	be_v.free()

	# Defeat test
	var be_d: Node = _make_engine(0)
	var lost: Array[bool] = [false]
	be_d.mission_ended.connect(func(v: bool, _s: Dictionary) -> void:
		lost[0] = not v
	)
	be_d.command_points = 0
	for i: int in range(be_d.squad.size()):
		be_d.squad[i]["alive"] = false
		be_d.squad[i]["hp"] = 0
	be_d._check_mission_end()
	_assert_true(be_d.mission_status == "defeat" and lost[0], "Defeat triggers when squad dead and cannot drop reserves")
	be_d.free()


func _test_campaign_save_load() -> void:
	print("\n[12] CampaignManager Save / Load & Relics")
	var test_path: String = "user://test_save_crusade.json"
	var cm1: Node = _CM.new()
	cm1.call("set_game_data_ref", _gd)
	cm1.requisition_points = 250
	var bought: bool = bool(cm1.call("buy_and_equip_relic", "azrael_varro", "w_caliban_blade"))
	_assert_true(bought, "Bought and equipped Calibanite Warblade")
	var stats: Dictionary = cm1.call("get_hero_effective_stats", "azrael_varro")
	_assert_true(int(stats["base_damage"]) == 31, "Relic +5 dmg applied (26 -> 31)", "got %s" % str(stats["base_damage"]))

	cm1.call("record_mission_result", {
		"mission_index": 0,
		"mission_id": "op1_ashen_landing",
		"victory": true,
		"turns": 7,
		"earned_rp": 140,
		"earned_stars": 3,
		"xp_awards": {"azrael_varro": 120}
	})
	_assert_true(bool(cm1.call("is_mission_unlocked", 1)), "Clearing Mission 1 unlocks Mission 2")
	_assert_true(int(cm1.call("get_total_stars")) == 3, "Total stars equals 3")
	_assert_true(bool(cm1.call("save_game", test_path)), "save_game succeeds")

	var cm2: Node = _CM.new()
	cm2.call("set_game_data_ref", _gd)
	var loaded: bool = bool(cm2.call("load_save", test_path))
	_assert_true(loaded, "load_save succeeds")
	_assert_true(cm2.requisition_points == cm1.requisition_points, "RP restored across save/load")
	_assert_true(int(cm2.call("get_total_stars")) == 3, "Stars restored across save/load")
	var stats2: Dictionary = cm2.call("get_hero_effective_stats", "azrael_varro")
	_assert_true(int(stats2["rank"]) == 2 and int(stats2["base_damage"]) == 33, "Rank 2 (+2 dmg) + relic (+5 dmg) restored = 33", "got rank=%s dmg=%s" % [str(stats2["rank"]), str(stats2["base_damage"])])

	if FileAccess.file_exists(test_path):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(test_path))
	cm1.free()
	cm2.free()


func _test_rebalance_constants_and_difficulties() -> void:
	print("\n[13] Rebalance Constants & Difficulty Multipliers")
	var be_vet: Node = _make_engine(0)
	_assert_true(be_vet.BASE_HP_MAX == 60, "BASE_HP_MAX == 60", "got %d" % be_vet.BASE_HP_MAX)
	_assert_true(be_vet.RELAY_HP_MAX == 55, "RELAY_HP_MAX == 55", "got %d" % be_vet.RELAY_HP_MAX)
	_assert_true(be_vet.MELTA_BOMB_TURNS == 1, "MELTA_BOMB_TURNS == 1", "got %d" % be_vet.MELTA_BOMB_TURNS)
	_assert_true(absf(be_vet.COVER_DMG_MULT - 0.60) < 0.001, "COVER_DMG_MULT == 0.60")
	_assert_true(absf(be_vet.SMOKE_DMG_MULT - 0.55) < 0.001, "SMOKE_DMG_MULT == 0.55")
	_assert_true(be_vet.command_points == 6, "Veteran starts at 6 CP", "got %d" % be_vet.command_points)
	_assert_true(be_vet.max_command_points == 10, "Max CP is 10", "got %d" % be_vet.max_command_points)
	_assert_true(be_vet.HERO_BASE_AP == 3, "HERO_BASE_AP == 3")
	_assert_true(be_vet.CP_REGEN_PER_TURN == 3, "CP_REGEN_PER_TURN == 3")
	_assert_true(int(be_vet.base_hp[be_vet.active_bases[0]]) == 60, "Enemy base spawns with 60 HP")
	be_vet.enemies[0]["pos"] = Vector2i(6, 6)
	be_vet.squad[0]["pos"] = Vector2i(3, 6)
	var det_prev: Dictionary = be_vet.preview_attack(Vector2i(6, 6))
	_assert_true(int(det_prev.get("hit_chance", 0)) == 100, "Deterministic 100% hit guarantee active", "got %s" % str(det_prev.get("hit_chance", 0)))
	be_vet.free()

	var be_scout: Node = _BE.new()
	be_scout.call("set_game_data_ref", _gd)
	be_scout.call("set_deterministic_seed", 42)
	be_scout.call("start_mission", 0, ["azrael_varro", "iolan", "marek", "rusk"], ["soren", "galen"], Vector2i(2, 6), "scout", null)
	_assert_true(be_scout.command_points == 8, "Scout starts at 8 CP (6 + 2 bonus)", "got %d" % be_scout.command_points)
	_assert_true(int(be_scout.squad[0]["max_hp"]) == int(round(140.0 * 1.35)), "Scout scales hero max_hp by 1.35 (140 -> 189)", "got %d" % int(be_scout.squad[0]["max_hp"]))
	_assert_true(int(be_scout.get_aegis_cp_cost()) == 0, "Scout makes Aegis Shield FREE (0 CP)")
	be_scout.free()

	# Verify skill shield bonuses & Marek passive radius 2 (+12 HP to self & allies)
	var be_sk: Node = _make_engine(0)
	be_sk.squad[0]["pos"] = Vector2i(3, 6)
	be_sk.squad[1]["pos"] = Vector2i(4, 6)
	be_sk.selected_hero_index = 0
	be_sk.command_points = 8
	be_sk.selected_skill_id = "lions_litany"
	be_sk.use_skill(Vector2i(3, 6))
	_assert_true(int(be_sk.squad[0]["shield"]) == 15 and int(be_sk.squad[1]["shield"]) == 15, "Lion's Litany grants +15 Shield to self & allies")

	be_sk.squad[2]["pos"] = Vector2i(5, 6) # Marek, dist 2 from Azrael at (3,6)
	be_sk.squad[0]["hp"] = 100
	be_sk.squad[2]["hp"] = 90
	be_sk._refresh_squad_for_new_turn()
	_assert_true(int(be_sk.squad[0]["hp"]) == 112, "Marek passive heals +12 HP to ally within radius 2", "got %d" % int(be_sk.squad[0]["hp"]))
	_assert_true(int(be_sk.squad[2]["hp"]) == 102, "Marek passive heals +12 HP to self", "got %d" % int(be_sk.squad[2]["hp"]))
	be_sk.free()


func _test_free_dash_and_smart_click() -> void:
	print("\n[14] 3-AP Dash & Smart Context Click + action_rejected")
	var be: Node = _make_engine(0)
	# Pre-engage enemies to isolate basic 3-AP move/dash spending from Pod Activation AP refill (tested in [24])
	for i: int in range(be.enemies.size()):
		be.enemies[i]["engaged"] = true
	be.squad[0]["pos"] = Vector2i(3, 6)
	be.squad[0]["ap"] = 3
	be.selected_hero_index = 0
	be.tile_overrides[Vector2i(4, 6)] = "floor"
	be.tile_overrides[Vector2i(5, 6)] = "floor"
	be.tile_overrides[Vector2i(6, 6)] = "floor"

	var move1: bool = be.move_hero(0, Vector2i(4, 6))
	_assert_true(move1 and int(be.squad[0]["ap"]) == 2, "First move spends 1 AP (2 left)")
	var reach_after: Array[Vector2i] = be.get_reachable_tiles()
	_assert_true(not reach_after.is_empty(), "Reachable tiles remain available after 1st move (Dash allowed)")

	# Strict target safety in attack mode: empty tile click does NOT move hero
	var rej_atk_empty: Array[String] = [""]
	var conn_cb: Callable = func(reason: String, _tile: Vector2i) -> void:
		rej_atk_empty[0] = reason
	be.action_rejected.connect(conn_cb)
	be.action_mode = "attack"
	be.handle_tile_tap(Vector2i(5, 6))
	_assert_true(be.squad[0]["pos"] == Vector2i(4, 6) and int(be.squad[0]["ap"]) == 2 and be.action_mode == "attack" and rej_atk_empty[0].contains("No target"), "Attack mode rejects empty tile click without moving hero", "pos=%s ap=%d mode=%s msg='%s'" % [str(be.squad[0]["pos"]), int(be.squad[0]["ap"]), be.action_mode, rej_atk_empty[0]])
	be.action_rejected.disconnect(conn_cb)

	# Switching back to move mode dashes cleanly
	be.set_action_mode("move")
	be.handle_tile_tap(Vector2i(5, 6))
	_assert_true(be.squad[0]["pos"] == Vector2i(5, 6) and int(be.squad[0]["ap"]) == 1, "Switching back to move mode dashes cleanly (1 AP left)")

	# action_rejected fires when clicking out-of-range enemy
	var rej_reason: Array[String] = [""]
	be.action_rejected.connect(func(reason: String, _tile: Vector2i) -> void:
		rej_reason[0] = reason
	)
	be.squad[0]["ap"] = 1
	be.enemies[0]["pos"] = Vector2i(14, 6) # far away
	be.handle_tile_tap(Vector2i(14, 6))
	_assert_true(rej_reason[0].contains("Out of Range"), "action_rejected emits Out of Range on distant enemy click", "got '%s'" % rej_reason[0])

	# action_rejected fires when Drop Pod lacks CP
	rej_reason[0] = ""
	be.command_points = 1
	var dz_open: Array[Vector2i] = be.call("get_deployable_drop_tiles")
	be.deploy_reserve_at(0, dz_open[0])
	_assert_true(rej_reason[0].contains("CP"), "action_rejected emits CP reason for Drop Pod", "got '%s'" % rej_reason[0])
	be.free()


func _test_kill_momentum_cp() -> void:
	print("\n[15] Kill Momentum (+1 CP normal, +2 CP boss)")
	var be: Node = _make_engine(0)
	be.command_points = 3
	var normal_idx: int = -1
	var boss_idx: int = -1
	for i: int in range(be.enemies.size()):
		if bool(be.enemies[i]["is_boss"]):
			boss_idx = i
		elif normal_idx < 0:
			normal_idx = i
	var cp_popups: Array[String] = []
	be.vfx_triggered.connect(func(ev: Dictionary) -> void:
		var t: String = str(ev.get("text", ""))
		if t.contains("CP"):
			cp_popups.append(t)
	)
	be._apply_damage_to_enemy(normal_idx, 999, false, "Test", true)
	_assert_true(be.command_points == 4, "Killing normal enemy grants +1 CP (3 -> 4)", "got %d" % be.command_points)
	be._apply_damage_to_enemy(boss_idx, 999, true, "Test", true)
	_assert_true(be.command_points == 6, "Killing boss grants +2 CP (4 -> 6)", "got %d" % be.command_points)
	_assert_true(cp_popups.has("+1 CP") and cp_popups.has("+2 CP"), "Kill Momentum emits +1 CP / +2 CP popups", str(cp_popups))
	be.free()


func _test_boss_two_step_and_stun_interrupt() -> void:
	print("\n[16] Fair 2-Step Boss Telegraph & Stun Interrupt")
	var be: Node = _make_engine(0)
	var boss_idx: int = -1
	for i: int in range(be.enemies.size()):
		if bool(be.enemies[i]["is_boss"]):
			boss_idx = i
		else:
			be.enemies[i]["alive"] = false
	be.squad[0]["pos"] = Vector2i(13, 6)
	be.enemies[boss_idx]["pos"] = Vector2i(15, 6)
	be.tile_overrides[Vector2i(14, 6)] = "floor"
	be.enemies[boss_idx]["slam_cooldown"] = 0
	be.enemies[boss_idx]["charged_slam_tiles"] = [] as Array[Vector2i]

	# Step 1: Boss strikes once AND charges slam tiles
	be._execute_enemy_action(boss_idx)
	var charged: Array = be.enemies[boss_idx]["charged_slam_tiles"]
	_assert_true(charged.size() > 1, "Boss locks charged_slam_tiles on first turn in range", "size=%d" % charged.size())
	be._compute_enemy_intents()
	var found_charged_intent: bool = false
	for intent: Dictionary in be.enemy_intents:
		if bool(intent.get("is_boss", false)) and bool(intent.get("is_charged", false)):
			found_charged_intent = true
	_assert_true(found_charged_intent, "enemy_intents syncs charged_slam_tiles")

	# Hero dodges out of locked slam tiles -> takes 0 damage on detonation!
	var hp_before_dodge: int = int(be.squad[0]["hp"])
	be.squad[0]["pos"] = Vector2i(4, 6)
	be._execute_enemy_action(boss_idx)
	_assert_true(int(be.squad[0]["hp"]) == hp_before_dodge, "Dodging locked slam tiles avoids Boss AoE damage")
	_assert_true((be.enemies[boss_idx]["charged_slam_tiles"] as Array).is_empty(), "Boss clears charged_slam_tiles after detonation")
	_assert_true(int(be.enemies[boss_idx]["slam_cooldown"]) == 2, "Boss enters slam_cooldown = 2 after detonation")

	# Mind Worm interrupts charging slam!
	var galen_be: Node = _make_engine(0)
	var dz_open: Array[Vector2i] = galen_be.call("get_deployable_drop_tiles")
	galen_be.command_points = 8
	galen_be.deploy_reserve_at(0, dz_open[0]) # soren
	dz_open = galen_be.call("get_deployable_drop_tiles")
	galen_be.deploy_reserve_at(0, dz_open[0]) # galen
	var g_idx: int = galen_be.squad.size() - 1
	var b_idx: int = -1
	for i: int in range(galen_be.enemies.size()):
		if bool(galen_be.enemies[i]["is_boss"]):
			b_idx = i
	galen_be.squad[g_idx]["pos"] = Vector2i(11, 6)
	galen_be.enemies[b_idx]["pos"] = Vector2i(15, 6)
	galen_be.enemies[b_idx]["charged_slam_tiles"] = [Vector2i(12, 6), Vector2i(11, 6)] as Array[Vector2i]
	galen_be.selected_hero_index = g_idx
	galen_be.command_points = 8
	galen_be.squad[g_idx]["ap"] = 2
	galen_be.selected_skill_id = "mind_worm"
	galen_be.action_mode = "skill"
	var worm_ok: bool = galen_be.use_skill(Vector2i(15, 6))
	_assert_true(worm_ok, "Galen casts Mind Worm on Boss")
	_assert_true((galen_be.enemies[b_idx]["charged_slam_tiles"] as Array).is_empty(), "Mind Worm cancels Boss charged_slam_tiles")
	_assert_true((galen_be.enemies[b_idx]["statuses"] as Dictionary).has("stunned"), "Mind Worm applies stunned to Boss")
	be.free()
	galen_be.free()


func _test_sequential_enemy_turn_api() -> void:
	print("\n[17] Sequential Enemy Turn API")
	var be: Node = _make_engine(0)
	var alive_list: Array[int] = be.begin_enemy_turn()
	_assert_true(be.phase == "enemies", "begin_enemy_turn sets phase = 'enemies'")
	_assert_true(alive_list.size() == be.enemies.size(), "begin_enemy_turn returns all alive enemy indices")

	# Mark one enemy with burning (10 dmg/t) and check tick
	var first_idx: int = alive_list[0]
	var hp_before: int = int(be.enemies[first_idx]["hp"])
	be.enemies[first_idx]["statuses"] = {"burning": 2}
	var acted: bool = be.step_single_enemy(first_idx)
	_assert_true(acted, "step_single_enemy returns true for alive enemy")
	_assert_true(int(be.enemies[first_idx]["hp"]) == maxi(0, hp_before - 10), "Burning ticks for 10 dmg per turn", "before=%d after=%d" % [hp_before, int(be.enemies[first_idx]["hp"])])

	for i: int in range(1, alive_list.size()):
		be.step_single_enemy(alive_list[i])
	var dead_skipped: bool = be.step_single_enemy(999)
	_assert_true(not dead_skipped, "step_single_enemy returns false for invalid/dead index")

	var prev_turn: int = be.turn_number
	be.finish_enemy_turn()
	_assert_true(be.turn_number == prev_turn + 1 and be.phase == "squad", "finish_enemy_turn advances turn and returns to squad phase")
	be.free()


func _test_ready_hero_auto_cycle() -> void:
	print("\n[18] Ready Hero Check & Auto-Cycle")
	var be: Node = _make_engine(0)
	_assert_true(be.has_any_ready_hero(), "has_any_ready_hero() true at turn start")
	be.selected_hero_index = 0
	be.squad[0]["ap"] = 0
	var cycled: bool = be.select_next_ready_hero()
	_assert_true(cycled and be.selected_hero_index == 1, "select_next_ready_hero() advances to hero 1 with AP > 0")
	for i: int in range(be.squad.size()):
		be.squad[i]["ap"] = 0
	_assert_true(not be.has_any_ready_hero(), "has_any_ready_hero() false when all heroes exhausted")
	_assert_true(not be.select_next_ready_hero(), "select_next_ready_hero() returns false when all heroes exhausted")
	be.free()


func _test_bomb_beacon_highlights_and_smoke_dmg() -> void:
	print("\n[19] Bomb/Beacon Tile Highlights & Smoke -45% Damage")
	var be: Node = _make_engine(0)
	be.squad[0]["pos"] = Vector2i(4, 6)
	be.selected_hero_index = 0
	be.action_mode = "plant_bomb"
	var bomb_tiles: Array[Vector2i] = be.get_attackable_tiles()
	var bomb_ok: bool = not bomb_tiles.is_empty()
	for p: Vector2i in bomb_tiles:
		if TP.manhattan(Vector2i(4, 6), p) > 2:
			bomb_ok = false
	_assert_true(bomb_ok, "plant_bomb highlights valid tiles within Manhattan 2")

	be.action_mode = "deploy_beacon"
	var beacon_tiles: Array[Vector2i] = be.get_attackable_tiles()
	var beacon_ok: bool = not beacon_tiles.is_empty()
	for p: Vector2i in beacon_tiles:
		if TP.manhattan(Vector2i(4, 6), p) > 6 or not TP.is_walkable(be.map_data, be.tile_overrides, p):
			beacon_ok = false
	_assert_true(beacon_ok, "deploy_beacon highlights walkable tiles within Manhattan 6")

	# Smoke damage reduction vs open damage
	var e_dummy: Dictionary = {"base_damage": 20, "weapon_range": 5, "is_boss": false, "pos": Vector2i(8, 6), "statuses": {}}
	var h_dummy: Dictionary = {"id": "azrael_varro", "armor": 0, "pos": Vector2i(5, 6)}
	be.tile_overrides[Vector2i(5, 6)] = "floor"
	be.tile_overrides[Vector2i(6, 6)] = "floor"
	be.tile_overrides[Vector2i(7, 6)] = "floor"
	var dmg_open: int = be._calc_enemy_damage(e_dummy, h_dummy, 0)
	var dmg_snap: int = be._calc_enemy_damage(e_dummy, h_dummy, 3)
	be.smoke_tiles.append({"pos": Vector2i(5, 6), "turns": 2})
	var dmg_smoke: int = be._calc_enemy_damage(e_dummy, h_dummy, 0)
	_assert_true(dmg_smoke == 11, "Smoke reduces 20 dmg by 45% to 11", "got %d (open=%d)" % [dmg_smoke, dmg_open])
	_assert_true(dmg_snap == 15, "Snap-Shot (>2 tiles moved) reduces 20 dmg by 25% to 15", "got %d" % dmg_snap)
	be.free()


func _test_med_stim_and_undo_move() -> void:
	print("\n[20] Field Med-Stim & Undo Last Move")
	var be: Node = _make_engine(0)
	be.selected_hero_index = 0
	be.squad[0]["hp"] = 60
	be.squad[0]["statuses"] = {"burning": 2}
	be.command_points = 2
	be.squad[0]["ap"] = 2

	var stim_ok: bool = be.use_med_stim()
	_assert_true(stim_ok, "use_med_stim succeeds with 1 AP, 1 CP")
	_assert_true(int(be.squad[0]["hp"]) == 95, "Med-Stim restores +35 HP (60 -> 95)", "got %d" % int(be.squad[0]["hp"]))
	_assert_true(int(be.squad[0]["shield"]) == 15, "Med-Stim grants +15 Shield")
	_assert_true(not (be.squad[0]["statuses"] as Dictionary).has("burning"), "Med-Stim cleanses burning")
	_assert_true(be.command_points == 1 and int(be.squad[0]["ap"]) == 1, "Med-Stim spends 1 AP & 1 CP")
	_assert_true(not be.use_med_stim(), "Med-Stim blocked while on cooldown")

	# Undo Last Move
	be.tile_overrides[Vector2i(4, 6)] = "floor"
	be.tile_overrides[Vector2i(5, 6)] = "floor"
	be.squad[0]["pos"] = Vector2i(4, 6)
	be.squad[0]["ap"] = 2
	var moved: bool = be.move_hero(0, Vector2i(5, 6))
	_assert_true(moved and be.can_undo_move(), "can_undo_move() true right after move")
	var undone: bool = be.undo_last_move()
	_assert_true(undone and be.squad[0]["pos"] == Vector2i(4, 6) and int(be.squad[0]["ap"]) == 2, "undo_last_move() restores pos & AP")
	_assert_true(not be.can_undo_move(), "can_undo_move() false after undo consumed")

	# Attack clears undo state
	be.move_hero(0, Vector2i(5, 6))
	be.enemies[0]["pos"] = Vector2i(6, 6)
	be.attack_basic(Vector2i(6, 6))
	_assert_true(not be.can_undo_move(), "Attack clears undo move state")
	be.free()


func _test_second_wind_and_free_beacon() -> void:
	print("\n[21] Astartes Resolve (Second Wind) & Free Drop Beacon")
	var be: Node = _make_engine(0)
	be.squad[0]["hp"] = 50 # >= 20% of max_hp
	be.squad[0]["shield"] = 0
	be.squad[0]["second_wind_used"] = false
	be._apply_damage_to_hero(0, 999, false, "Test Blow")
	_assert_true(bool(be.squad[0]["alive"]) and int(be.squad[0]["hp"]) == 15 and int(be.squad[0]["shield"]) == 20, "Astartes Resolve prevents death once at 15 HP + 20 Shield")
	_assert_true(bool(be.squad[0]["second_wind_used"]), "second_wind_used flagged true")

	be._apply_damage_to_hero(0, 999, false, "Second Blow")
	_assert_true(not bool(be.squad[0]["alive"]) and int(be.squad[0]["hp"]) == 0, "Second lethal hit kills hero normally")

	# Free 0-AP Drop Beacon within range 6 & radius-3 drop zone
	be.squad[1]["pos"] = Vector2i(4, 6)
	be.squad[1]["ap"] = 1
	be.selected_hero_index = 1
	be.tile_overrides[Vector2i(7, 6)] = "floor"
	be.tile_overrides[Vector2i(10, 6)] = "floor"
	var beacon_ok: bool = be.deploy_beacon(Vector2i(7, 6))
	_assert_true(beacon_ok and int(be.squad[1]["ap"]) == 1, "Drop Beacon costs 0 AP")
	_assert_true(not be.deploy_beacon(Vector2i(6, 6)), "Only 1 free Drop Beacon per turn")
	var drop_tiles: Array[Vector2i] = be.get_deployable_drop_tiles()
	_assert_true(drop_tiles.has(Vector2i(10, 6)), "Drop Beacon opens radius-3 drop tiles (dist 3 from 7,6)")
	be.free()


func _test_paced_engagement_and_overwatch() -> void:
	print("\n[22] Paced Engagement, Target Spread & Improved Overwatch")
	var be: Node = _make_engine(0)
	var boss_idx: int = -1
	for i: int in range(be.enemies.size()):
		if bool(be.enemies[i]["is_boss"]):
			boss_idx = i
	be.enemies[boss_idx]["engaged"] = false
	var boss_start: Vector2i = be.enemies[boss_idx]["pos"]
	be.turn_number = 1
	be._execute_enemy_action(boss_idx)
	_assert_true(be.enemies[boss_idx]["pos"] == boss_start and not bool(be.enemies[boss_idx]["engaged"]), "Unengaged distant Boss holds stronghold on Turn 1")

	# Taking damage engages enemy immediately
	be._apply_damage_to_enemy(boss_idx, 5, false, "Sniper", true)
	_assert_true(bool(be.enemies[boss_idx]["engaged"]), "Damaging unengaged enemy engages it immediately")

	# Overwatch grants +15 Shield and triggers before enemy attacks
	be.squad[0]["pos"] = Vector2i(10, 6)
	be.squad[0]["ap"] = 2
	be.squad[0]["shield"] = 0
	be.selected_hero_index = 0
	be.set_overwatch()
	_assert_true(int(be.squad[0]["shield"]) == 15, "Standard Overwatch grants +15 Shield")
	be.enemies[0]["pos"] = Vector2i(12, 6)
	be.enemies[0]["hp"] = 50
	be.enemies[0]["engaged"] = true
	be.tile_overrides[Vector2i(11, 6)] = "floor"
	be._execute_enemy_action(0)
	_assert_true(int(be.enemies[0]["hp"]) < 50, "Overwatch fires reaction shot before stationary enemy attack", "hp=%d" % int(be.enemies[0]["hp"]))
	be.free()


func _test_stun_and_execution_loop() -> void:
	print("\n[23] Chaos Gate Stun Meter & Melee Execution (+1 Squad AP)")
	var be: Node = _make_engine(0)
	var normal_idx: int = -1
	var boss_idx: int = -1
	for i: int in range(be.enemies.size()):
		if bool(be.enemies[i]["is_boss"]):
			boss_idx = i
		elif normal_idx < 0:
			normal_idx = i

	_assert_true(int(be.enemies[normal_idx]["max_stun"]) >= 2 and int(be.enemies[normal_idx]["stun_hp"]) == int(be.enemies[normal_idx]["max_stun"]), "Normal enemy spawns with full stun bar")
	_assert_true(int(be.enemies[boss_idx]["max_stun"]) == 5, "Boss spawns with 5 stun pips")

	# Deplete normal enemy stun bar
	be._apply_stun_to_enemy(normal_idx, int(be.enemies[normal_idx]["max_stun"]))
	_assert_true(int(be.enemies[normal_idx]["stun_hp"]) == 0 and (be.enemies[normal_idx]["statuses"] as Dictionary).has("stunned"), "Stun depletion applies stunned state")

	# Dash-execute normal enemy
	be.tile_overrides[Vector2i(5, 6)] = "floor"
	be.tile_overrides[Vector2i(6, 6)] = "floor"
	be.squad[0]["pos"] = Vector2i(4, 6)
	be.squad[0]["ap"] = 3
	be.squad[1]["ap"] = 1
	be.squad[2]["ap"] = 3
	be.enemies[normal_idx]["pos"] = Vector2i(6, 6)
	be.enemies[normal_idx]["hp"] = 200
	be.enemies[normal_idx]["engaged"] = true
	be.command_points = 4
	be.selected_hero_index = 0
	var exec_seen: Array[bool] = [false]
	be.unit_executed.connect(func(_hu: String, _tp: Vector2i, _k: bool) -> void: exec_seen[0] = true)
	_assert_true(be.can_execute_enemy(be.squad[0], be.enemies[normal_idx]), "can_execute_enemy() true for stunned foe in dash range")
	var ok_exec: bool = be.execute_enemy(Vector2i(6, 6))
	_assert_true(ok_exec and exec_seen[0], "execute_enemy() runs and emits unit_executed")
	_assert_true(not bool(be.enemies[normal_idx]["alive"]), "Execution instant-kills stunned normal enemy")
	_assert_true(int(be.squad[0]["ap"]) == 3 and int(be.squad[1]["ap"]) == 2 and int(be.squad[2]["ap"]) == 4, "Execution grants +1 AP to every living hero (capped at 4)", "aps=%d,%d,%d" % [int(be.squad[0]["ap"]), int(be.squad[1]["ap"]), int(be.squad[2]["ap"])])
	_assert_true(be.command_points == 5, "Execution grants +1 CP momentum (4 -> 5)", "got %d" % be.command_points)

	# Boss stun cancels slam and execution deals 80 true DMG & resets stun bar
	be.enemies[boss_idx]["pos"] = Vector2i(7, 6)
	be.enemies[boss_idx]["hp"] = 150
	be.enemies[boss_idx]["max_hp"] = 150
	be.enemies[boss_idx]["engaged"] = true
	be.enemies[boss_idx]["charged_slam_tiles"] = [Vector2i(6, 6)] as Array[Vector2i]
	be._apply_stun_to_enemy(boss_idx, 5)
	_assert_true((be.enemies[boss_idx]["charged_slam_tiles"] as Array).is_empty(), "Breaking boss stun bar cancels charged slam")
	be.squad[0]["ap"] = 2
	be.command_points = 5
	var boss_exec: bool = be.execute_enemy(Vector2i(7, 6))
	_assert_true(boss_exec and bool(be.enemies[boss_idx]["alive"]) and int(be.enemies[boss_idx]["hp"]) == 70, "Boss execution deals exactly 80 true DMG (150 -> 70)", "hp=%d" % int(be.enemies[boss_idx]["hp"]))
	_assert_true(int(be.enemies[boss_idx]["stun_hp"]) == int(be.enemies[boss_idx]["max_stun"]) and not (be.enemies[boss_idx]["statuses"] as Dictionary).has("stunned"), "Surviving boss resets stun bar & clears stunned")
	_assert_true(be.command_points == 6, "Surviving boss execution grants +1 CP (5 -> 6)", "got %d" % be.command_points)
	be.free()


func _test_pod_activation_ap_refill() -> void:
	print("\n[24] Pod Activation Full 3/3 Squad AP Refill")
	var be: Node = _make_engine(0)
	var pod1_idx: int = -1
	var pod1_other: int = -1
	for i: int in range(be.enemies.size()):
		if int(be.enemies[i].get("pod_id", 0)) == 1 and not bool(be.enemies[i]["is_boss"]):
			if pod1_idx < 0:
				pod1_idx = i
			elif pod1_other < 0:
				pod1_other = i
	if pod1_idx < 0:
		for i: int in range(be.enemies.size()):
			if bool(be.enemies[i]["is_boss"]):
				pod1_idx = i
				break
	be.enemies[pod1_idx]["engaged"] = false
	for i: int in range(be.squad.size()):
		be.squad[i]["ap"] = 1
	var pod_events: Array[int] = [0]
	be.pod_activated.connect(func(_pid: int, _cnt: int) -> void: pod_events[0] += 1)

	be._apply_damage_to_enemy(pod1_idx, 5, false, "Opening Shot", true)
	_assert_true(pod_events[0] == 1, "pod_activated signal fires when waking pod 1", "count=%d" % pod_events[0])
	_assert_true(int(be.squad[0]["ap"]) == 3 and int(be.squad[1]["ap"]) == 3 and int(be.squad[2]["ap"]) == 3, "All deployed heroes refilled to 3/3 AP on pod activation")

	# Same pod does NOT refill twice
	for i: int in range(be.squad.size()):
		be.squad[i]["ap"] = 1
	if pod1_other >= 0:
		be.enemies[pod1_other]["engaged"] = false
		be._apply_damage_to_enemy(pod1_other, 5, false, "Followup", true)
	else:
		be._activate_pod(1, true)
	_assert_true(int(be.squad[0]["ap"]) == 1 and pod_events[0] == 1, "Already-activated pod does not refill AP twice")
	be.free()


func _test_aegis_shield_and_force_strike() -> void:
	print("\n[25] Aegis Shield & Force Strike")
	var be_s: Node = _BE.new()
	be_s.call("set_game_data_ref", _gd)
	be_s.call("set_deterministic_seed", 77)
	be_s.call("start_mission", 0, ["azrael_varro", "iolan", "marek", "rusk"], ["soren", "galen"], Vector2i(2, 6), "scout", null)
	be_s.command_points = 5
	be_s.selected_hero_index = 0 # Azrael (deathwing)
	be_s.squad[0]["shield"] = 0
	_assert_true(be_s.use_aegis_shield(), "Scout Aegis Shield casts cleanly")
	_assert_true(int(be_s.squad[0]["shield"]) == 35 and be_s.command_points == 5, "Deathwing Aegis grants +35 Shield for 0 CP on Scout", "shd=%d cp=%d" % [int(be_s.squad[0]["shield"]), be_s.command_points])
	_assert_true(not be_s.use_aegis_shield(), "Aegis Shield blocked while on 1t cooldown")
	be_s.selected_hero_index = 1 # Iolan (greenwing)
	be_s.squad[1]["shield"] = 0
	_assert_true(be_s.use_aegis_shield() and int(be_s.squad[1]["shield"]) == 25, "Non-Deathwing Aegis grants +25 Shield")
	be_s.free()

	var be_v: Node = _make_engine(0)
	be_v.command_points = 4
	be_v.selected_hero_index = 0
	_assert_true(be_v.use_aegis_shield() and be_v.command_points == 3, "Veteran Aegis Shield costs 1 CP (4 -> 3)")

	# Force Strike toggle & attack
	be_v.tile_overrides[Vector2i(5, 6)] = "floor"
	be_v.tile_overrides[Vector2i(6, 6)] = "floor"
	be_v.squad[0]["pos"] = Vector2i(4, 6)
	be_v.squad[0]["ap"] = 3
	be_v.enemies[0]["pos"] = Vector2i(6, 6)
	be_v.enemies[0]["hp"] = 120
	be_v.enemies[0]["max_hp"] = 120
	be_v.enemies[0]["max_stun"] = 4
	be_v.enemies[0]["stun_hp"] = 4
	var base_prev: Dictionary = be_v.preview_attack(Vector2i(6, 6))
	_assert_true(be_v.toggle_force_strike() and bool(be_v.squad[0]["force_strike_armed"]), "toggle_force_strike() arms Force Strike")
	var fs_prev: Dictionary = be_v.preview_attack(Vector2i(6, 6))
	_assert_true(bool(fs_prev["force_strike"]) and int(fs_prev["avg_dmg"]) > int(base_prev["avg_dmg"]) + 8 and int(fs_prev["stun_damage"]) == 3, "Force Strike preview adds +12 base DMG and +2 Stun (3 total)")
	var cp_before: int = be_v.command_points
	_assert_true(be_v.attack_basic(Vector2i(6, 6)), "Basic shot with Force Strike armed executes")
	_assert_true(not bool(be_v.squad[0]["force_strike_armed"]) and be_v.command_points == cp_before - 1, "Force Strike consumes 1 CP and disarms after shot")
	_assert_true(int(be_v.enemies[0]["stun_hp"]) <= 1, "Force Strike deals at least 3 stun damage (4 -> <=1)", "stun_hp=%d" % int(be_v.enemies[0]["stun_hp"]))
	be_v.free()


func _test_3d_models_and_animations() -> void:
	print("\n[26] 3D Custom Models & Animation Coverage")
	var heroes: Array[String] = ["azrael_varro", "iolan", "marek", "rusk", "soren", "galen"]
	var enemies: Array[String] = ["ork_boy", "ork_loota", "ork_nob", "ork_warboss", "cultist", "genestealer", "broodlord", "heretic_astartes", "chaos_havoc", "fallen_lord"]
	var bosses: Array[String] = ["ork_warboss", "broodlord", "fallen_lord"]
	var required_clips: Array[String] = ["idle", "walk", "shoot", "melee", "cast", "hit", "stun", "execute", "death"]

	var all_ids: Array[String] = []
	for h: String in heroes:
		all_ids.append(h)
	for e: String in enemies:
		all_ids.append(e)

	for uid: String in all_ids:
		var is_hero: bool = uid in heroes
		var is_boss: bool = uid in bosses
		var rig: Dictionary = _UMB.build_unit({"id": uid, "is_boss": is_boss}, is_hero)
		var ap: AnimationPlayer = rig.get("anim_player") as AnimationPlayer
		var amap: Dictionary = rig.get("anim_map", {}) as Dictionary
		_assert_true(ap != null, "%s has AnimationPlayer" % uid)
		var missing_or_bad: Array[String] = []
		if ap != null:
			for req: String in required_clips:
				var clip_name: String = str(amap.get(req, ""))
				if clip_name.is_empty() or not ap.has_animation(clip_name):
					missing_or_bad.append("%s(missing)" % req)
					continue
				var anim: Animation = ap.get_animation(clip_name)
				if anim == null or anim.length <= 0.1 or anim.get_track_count() <= 0:
					missing_or_bad.append("%s(len=%.2f,tracks=%d)" % [req, anim.length if anim != null else 0.0, anim.get_track_count() if anim != null else 0])
			_assert_true(missing_or_bad.is_empty(), "%s all 9 animation clips valid" % uid, ", ".join(missing_or_bad))
		else:
			_assert_true(false, "%s all 9 animation clips valid" % uid, "AnimationPlayer is null")
		var root_node: Node = rig.get("root") as Node
		if root_node != null:
			root_node.free()

	# All 9 Space Marines share the validated V2 18-clip combat animation contract
	# while the shared 9-clip contract above remains valid for all 16 units.
	var v2_marines: Array[String] = ["azrael_varro", "iolan", "marek", "rusk", "soren", "galen", "heretic_astartes", "chaos_havoc", "fallen_lord"]
	for m_id: String in v2_marines:
		var m_hero: bool = m_id in heroes
		var m_boss: bool = m_id in bosses
		var m_rig: Dictionary = _UMB.build_unit({"id": m_id, "is_boss": m_boss}, m_hero)
		var m_ap: AnimationPlayer = m_rig.get("anim_player") as AnimationPlayer
		var m_map: Dictionary = m_rig.get("anim_map", {}) as Dictionary
		var m_v2_missing: Array[String] = []
		for req: String in ["idle_combat", "overwatch", "reload", "melee_alt", "victory", "land", "death_fall"]:
			var m_clip: String = str(m_map.get(req, ""))
			if m_ap == null or m_clip.is_empty() or not m_ap.has_animation(m_clip):
				m_v2_missing.append(req)
		_assert_true(m_v2_missing.is_empty(), "%s V2 combat clips valid" % m_id, ", ".join(m_v2_missing))
		var m_walk: String = str(m_map.get("walk", ""))
		var m_run: String = str(m_map.get("run", ""))
		var m_len_bad: Array[String] = []
		if m_ap != null:
			for c_var: Variant in m_ap.get_animation_list():
				var c_name: String = str(c_var)
				if c_name == "RESET":
					continue
				var c_anim: Animation = m_ap.get_animation(c_name)
				if c_anim == null or c_anim.length < 0.35 or c_anim.length > 2.50:
					m_len_bad.append("%s=%.2fs" % [c_name, c_anim.length if c_anim != null else 0.0])
		_assert_true(m_ap != null and not m_walk.is_empty() and not m_run.is_empty() and m_walk != m_run, "%s Walk and Run mapped distinctly" % m_id, "walk=%s run=%s" % [m_walk, m_run])
		_assert_true(m_len_bad.is_empty(), "%s clip durations in [0.35, 2.50]s" % m_id, ", ".join(m_len_bad))
		var m_root: Node = m_rig.get("root") as Node
		if m_root != null:
			m_root.free()


func _test_post_enemy_clear_base_destruction() -> void:
	print("\n[27] Post-Enemy-Clear Ork Base Targeting & Destruction Regression")
	var be: Node = _make_engine(0)
	# Kill all 6 enemies (including Warboss Grimjaw)
	for i: int in range(be.enemies.size()):
		be._apply_damage_to_enemy(i, 9999, true, "Sweep", true)
	_assert_true(be.boss_defeated and be.mission_status == "active", "Killing all enemies leaves mission active while Bases remain")

	# Destroy Base #1 at (13, 1)
	be._damage_structure_at(Vector2i(13, 1), 999)
	be._check_mission_end()
	_assert_true(be.active_bases.size() == 2 and be.mission_status == "active", "After destroying 1 Base, 2 Bases remain active", "left=%d status=%s" % [be.active_bases.size(), be.mission_status])

	# Place Azrael Varro in weapon range & LOS of Base (13, 6)
	be.squad[0]["pos"] = Vector2i(10, 6)
	be.squad[0]["ap"] = 3
	be.selected_hero_index = 0
	be.set_action_mode("attack")
	var atk_tiles: Array[Vector2i] = be.get_attackable_tiles()
	_assert_true(atk_tiles.has(Vector2i(13, 6)), "Ork Base (13,6) is listed in get_attackable_tiles()", str(atk_tiles))

	# Empty click in attack mode must NOT move hero
	be.handle_tile_tap(Vector2i(9, 6))
	_assert_true(be.squad[0]["pos"] == Vector2i(10, 6) and be.action_mode == "attack", "Missed click in attack mode keeps hero stationary and armed")

	# Clicking Base (13,6) damages it and keeps attack mode active while AP > 0
	var hp_before: int = int(be.base_hp[Vector2i(13, 6)])
	be.handle_tile_tap(Vector2i(13, 6))
	var hp_after_shot: int = int(be.base_hp[Vector2i(13, 6)])
	_assert_true(hp_after_shot < hp_before and be.action_mode == "attack" and int(be.squad[0]["ap"]) == 2, "handle_tile_tap(Base) damages base and keeps attack mode armed", "hp %d->%d ap=%d mode=%s" % [hp_before, hp_after_shot, int(be.squad[0]["ap"]), be.action_mode])

	# Plasma Volley skill damages Base (13, 6)
	be.selected_skill_id = "plasma_volley"
	be.action_mode = "skill"
	_assert_true(be.use_skill(Vector2i(13, 6)) and int(be.base_hp[Vector2i(13, 6)]) < hp_after_shot, "Plasma Volley damages Ork Base")

	# Galen's Mind Worm & Aversion Hex also damage structures
	var be_g: Node = _BE.new()
	be_g.call("set_game_data_ref", _gd)
	be_g.call("set_deterministic_seed", 99)
	be_g.call("start_mission", 0, ["galen", "azrael_varro", "iolan", "rusk"], [], Vector2i(2, 6), "scout", _cm)
	be_g.squad[0]["pos"] = Vector2i(10, 6)
	be_g.squad[0]["ap"] = 3
	be_g.command_points = 8
	be_g.selected_hero_index = 0
	var g_hp0: int = int(be_g.base_hp[Vector2i(13, 6)])
	be_g.selected_skill_id = "mind_worm"
	be_g.action_mode = "skill"
	var mw_ok: bool = be_g.use_skill(Vector2i(13, 6))
	var g_hp1: int = int(be_g.base_hp[Vector2i(13, 6)])
	_assert_true(mw_ok and g_hp1 < g_hp0, "Mind Worm damages destroyable structure", "hp %d->%d" % [g_hp0, g_hp1])
	be_g.selected_skill_id = "aversion_hex"
	be_g.action_mode = "skill"
	var ah_ok: bool = be_g.use_skill(Vector2i(13, 6))
	var g_hp2: int = int(be_g.base_hp[Vector2i(13, 6)])
	_assert_true(ah_ok and g_hp2 < g_hp1, "Aversion Hex damages destroyable structure", "hp %d->%d" % [g_hp1, g_hp2])
	be_g.free()

	# Destroy remaining 2 bases -> Victory triggers cleanly
	be._damage_structure_at(Vector2i(13, 6), 999)
	be._damage_structure_at(Vector2i(13, 11), 999)
	be._check_mission_end()
	_assert_true(be.active_bases.is_empty() and be.mission_status == "victory", "Destroying final 2 bases triggers clean Victory", "bases=%d status=%s" % [be.active_bases.size(), be.mission_status])
	be.free()


func _test_story_script_and_cutscenes() -> void:
	print("\n[28] Story Script & Cutscene Suite Integrity")
	var catalog: Array[Dictionary] = _SS.get_theater_catalog()
	var all_ids: Array[String] = _SS.get_all_scene_ids()
	_assert_true(catalog.size() == 14, "14 theater story scenes defined", "got %d" % catalog.size())
	_assert_true(all_ids.size() == 18, "18 total scene IDs defined (14 main + 4 defeat)", "got %d" % all_ids.size())
	_assert_true(_SS.get_codex_story_chapters().size() == 4, "4 codex story chronicle acts defined")

	var all_shots_ok: bool = true
	var shot_bad_detail: String = ""
	var total_shots: int = 0
	for sid: String in all_ids:
		var sc: Dictionary = _SS.get_scene(sid)
		var shots: Array = sc.get("shots", []) as Array
		if shots.is_empty():
			all_shots_ok = false
			shot_bad_detail = "%s has 0 shots" % sid
			break
		for i: int in range(shots.size()):
			var s: Dictionary = shots[i] as Dictionary
			total_shots += 1
			if str(s.get("speaker", "")).is_empty() or str(s.get("text", "")).is_empty():
				all_shots_ok = false
				shot_bad_detail = "%s[%d] empty speaker/text" % [sid, i]
				break
			if float(s.get("dur", 0.0)) <= 0.0:
				all_shots_ok = false
				shot_bad_detail = "%s[%d] invalid dur" % [sid, i]
				break
			var p_path: String = str(s.get("portrait", ""))
			if p_path.is_empty() or not ResourceLoader.exists(p_path):
				all_shots_ok = false
				shot_bad_detail = "%s[%d] missing portrait %s" % [sid, i, p_path]
				break
			if str(sc.get("mode", "3d")) == "storyboard":
				var bg_p: String = str(s.get("bg", ""))
				if bg_p.is_empty() or not ResourceLoader.exists(bg_p):
					all_shots_ok = false
					shot_bad_detail = "%s[%d] missing backdrop %s" % [sid, i, bg_p]
					break
			var sfx_k: String = str(s.get("sfx", ""))
			if not (_SS.VALID_SFX.has(sfx_k)):
				all_shots_ok = false
				shot_bad_detail = "%s[%d] invalid sfx %s" % [sid, i, sfx_k]
				break
			var vfx_k: String = str(s.get("vfx", ""))
			if not (_SS.VALID_VFX.has(vfx_k)):
				all_shots_ok = false
				shot_bad_detail = "%s[%d] invalid vfx %s" % [sid, i, vfx_k]
				break
		if not all_shots_ok:
			break
	_assert_true(all_shots_ok, "All %d story shots have valid portraits/backdrops/SFX/VFX/duration" % total_shots, shot_bad_detail)

	var debrief_ok: bool = true
	for mi: int in range(4):
		for vflag: bool in [true, false]:
			var db: Dictionary = _SS.get_debrief(mi, vflag)
			if str(db.get("speaker", "")).is_empty() or str(db.get("quote", "")).is_empty():
				debrief_ok = false
	_assert_true(debrief_ok, "All 4 operations have victory & defeat debrief quotes")

	# Op I mid-battle beat emits once when bases cleared while Grimjaw lives
	var b0: Node = _make_engine(0)
	var beats0: Array[String] = []
	b0.story_beat_triggered.connect(func(bid: String) -> void: beats0.append(bid))
	for bp: Vector2i in b0.active_bases.duplicate():
		b0._damage_structure_at(bp, 999)
	b0._check_mission_end()
	b0._check_mission_end()
	_assert_true(beats0 == ["op1_mid_bases"], "Op I emits op1_mid_bases exactly once when bases fall", str(beats0))
	b0.free()

	# Op I simultaneous victory does NOT emit mid-battle beat
	var b0v: Node = _make_engine(0)
	var beats0v: Array[String] = []
	b0v.story_beat_triggered.connect(func(bid: String) -> void: beats0v.append(bid))
	for i: int in range(b0v.enemies.size()):
		b0v._apply_damage_to_enemy(i, 9999, true, "Sweep", true)
	for bp: Vector2i in b0v.active_bases.duplicate():
		b0v._damage_structure_at(bp, 999)
	b0v._check_mission_end()
	_assert_true(b0v.mission_status == "victory" and beats0v.is_empty(), "Op I instant victory skips mid-battle beat", str(beats0v))
	b0v.free()

	# Op II mid-battle beat emits when Synaptic Beacon destroyed
	var b1: Node = _make_engine(1)
	var beats1: Array[String] = []
	b1.story_beat_triggered.connect(func(bid: String) -> void: beats1.append(bid))
	for obj: Dictionary in b1.objectives:
		if str(obj.get("type", "")) == "destroy_structure":
			obj["completed"] = true
	b1._check_mission_end()
	_assert_true(beats1 == ["op2_mid_beacon"], "Op II emits op2_mid_beacon when beacon falls", str(beats1))
	b1.free()

	# Op III mid-battle beat emits when Cipher recovered
	var b2: Node = _make_engine(2)
	var beats2: Array[String] = []
	b2.story_beat_triggered.connect(func(bid: String) -> void: beats2.append(bid))
	b2.relic_recovered = true
	b2._check_mission_end()
	_assert_true(beats2 == ["op3_mid_cipher"], "Op III emits op3_mid_cipher when cipher recovered", str(beats2))
	b2.free()

	# Op IV mid-battle beat emits when Warp Relays destroyed
	var b3: Node = _make_engine(3)
	var beats3: Array[String] = []
	b3.story_beat_triggered.connect(func(bid: String) -> void: beats3.append(bid))
	for obj: Dictionary in b3.objectives:
		if str(obj.get("type", "")) == "destroy_structure":
			obj["completed"] = true
	b3._check_mission_end()
	_assert_true(beats3 == ["op4_mid_relays"], "Op IV emits op4_mid_relays when relays fall", str(beats3))
	b3.free()


func _test_map_topology_diversity() -> void:
	print("\n[29] Map Topology & Biome Diversity")
	var maps: Array = _gd.call("get_maps")
	var chasm_counts: Dictionary = {}
	var all_spawns_valid: bool = true
	var spawn_err: String = ""
	var dz_centroids: Array[Vector2] = []
	for m_var: Variant in maps:
		var m: Dictionary = m_var as Dictionary
		var mid: String = str(m.get("id", ""))
		var c_cnt: int = 0
		var dz_sum: Vector2 = Vector2.ZERO
		var dz_n: int = 0
		for y: int in range(14):
			for x: int in range(18):
				var p: Vector2i = Vector2i(x, y)
				var k: String = TP.get_tile_kind(m, {}, p)
				if k == "chasm":
					c_cnt += 1
				elif k == "drop_zone":
					dz_sum += Vector2(float(x), float(y))
					dz_n += 1
		chasm_counts[c_cnt] = mid
		if dz_n > 0:
			dz_centroids.append(dz_sum / float(dz_n))
		var spawns: Array = m.get("spawns", []) as Array
		for sp_v: Variant in spawns:
			var sp: Dictionary = sp_v as Dictionary
			var spos: Vector2i = sp.get("pos", Vector2i(-1, -1)) as Vector2i
			var skind: String = TP.get_tile_kind(m, {}, spos)
			if not TP.is_walkable(m, {}, spos):
				all_spawns_valid = false
				spawn_err = "%s spawn %s (%s) on non-walkable %s" % [mid, str(sp.get("kind", "")), str(spos), skind]
			var tpl: Dictionary = _gd.call("get_enemy_template", str(sp.get("kind", "")))
			if bool(tpl.get("is_boss", false)) and skind != "boss_spawn":
				all_spawns_valid = false
				spawn_err = "%s boss %s at %s expected boss_spawn, got %s" % [mid, str(sp.get("kind", "")), str(spos), skind]
	_assert_true(chasm_counts.size() == 4, "All 4 maps have distinct chasm silhouettes", str(chasm_counts))
	_assert_true(all_spawns_valid, "All enemy & boss spawns sit on valid walkable tiles", spawn_err)
	var dz_spread: bool = false
	for i: int in range(dz_centroids.size()):
		for j: int in range(i + 1, dz_centroids.size()):
			if dz_centroids[i].distance_to(dz_centroids[j]) >= 2.0:
				dz_spread = true
	_assert_true(dz_spread, "At least one map uses an alternate drop-zone quadrant", str(dz_centroids))


func _test_enemy_wipe_and_mission_end_freeze_regression() -> void:
	print("\n[30] Enemy-Wipe & Mission-End Freeze Regression")
	# 1. All-enemies-cleared on Op I (0), Op II (1), Op IV (3) refills AP to 3/3 & emits signal once
	for m_idx: int in [0, 1, 3]:
		var be: Node = _make_engine(m_idx)
		var sig_events: Array[Dictionary] = []
		be.all_enemies_cleared.connect(func(d_txt: String, f_pos: Vector2i) -> void:
			sig_events.append({"text": d_txt, "pos": f_pos})
		)
		for hi: int in range(be.squad.size()):
			be.squad[hi]["ap"] = 0
		for i: int in range(be.enemies.size()):
			be._apply_damage_to_enemy(i, 9999, true, "Sweep", true)
		be._check_mission_end()
		be._check_mission_end()
		var all_refilled: bool = true
		for h: Dictionary in be.squad:
			if bool(h.get("alive", false)) and bool(h.get("deployed", false)) and int(h.get("ap", 0)) < 3:
				all_refilled = false
		_assert_true(be.mission_status == "active" and be.are_all_enemies_dead(), "Op %d stays active after enemy wipe while structures remain" % (m_idx + 1))
		_assert_true(all_refilled, "Op %d refills controllable squad AP to 3/3 on enemy wipe" % (m_idx + 1))
		_assert_true(sig_events.size() == 1 and TP.is_inside(sig_events[0]["pos"] as Vector2i), "Op %d emits all_enemies_cleared once with valid focus_pos" % (m_idx + 1), str(sig_events))
		be.free()

	# 2. Selected hero death during enemy turn (with simultaneous last-enemy kill via Burning) switches to living hero
	var be_die: Node = _make_engine(0)
	be_die.selected_hero_index = 0
	be_die.squad[0]["second_wind_used"] = true
	be_die.squad[0]["hp"] = 5
	be_die.squad[0]["shield"] = 0
	for i: int in range(be_die.enemies.size() - 1):
		be_die.enemies[i]["alive"] = false
	var last_e: int = be_die.enemies.size() - 1
	be_die.enemies[last_e]["hp"] = 5
	be_die.enemies[last_e]["statuses"] = {"burning": 2}
	be_die._apply_damage_to_hero(0, 999, false, "Enemy Volley")
	be_die.step_single_enemy(last_e)
	be_die.finish_enemy_turn()
	var sel_after_die: Dictionary = be_die.get_selected_hero()
	_assert_true(bool(sel_after_die.get("alive", false)) and be_die.selected_hero_index != 0, "Selected hero death auto-switches to a living hero", "idx=%d" % be_die.selected_hero_index)
	_assert_true(not (be_die.get_reachable_tiles() as Array).is_empty(), "Living fallback hero has reachable tiles after enemy wipe")
	be_die.free()

	# 3. Op III extraction of selected hero with AP >= 1 auto-switches cleanly (no ghost reachable tiles)
	var be3: Node = _make_engine(2)
	be3.relic_recovered = true
	be3.selected_hero_index = 0
	be3.squad[0]["ap"] = 3
	be3.squad[0]["pos"] = Vector2i(15, 3) # adjacent to 'X' at (16, 3)
	be3.tile_overrides[Vector2i(15, 3)] = "floor"
	var moved_ext: bool = be3.move_hero(0, Vector2i(16, 3))
	_assert_true(moved_ext and bool(be3.squad[0]["extracted"]), "Op III hero extracts cleanly at (16,3)")
	_assert_true(be3.selected_hero_index != 0 and not bool(be3.get_selected_hero().get("extracted", false)), "Op III extraction auto-switches away from extracted hero", "idx=%d" % be3.selected_hero_index)
	# Verify querying reachable/attackable tiles on an extracted hero returns empty
	be3.selected_hero_index = 0
	_assert_true((be3.get_reachable_tiles() as Array).is_empty() and (be3.get_attackable_tiles() as Array).is_empty(), "Extracted hero produces zero ghost reachable/attackable tiles")
	be3.free()

	# 4. Op III sole-survivor extraction with Cipher triggers victory instead of softlock/defeat
	var be3_solo: Node = _make_engine(2)
	be3_solo.relic_recovered = true
	be3_solo.command_points = 0
	be3_solo.reserve_squad.clear()
	for hi: int in range(1, be3_solo.squad.size()):
		be3_solo.squad[hi]["alive"] = false
		be3_solo.squad[hi]["hp"] = 0
	be3_solo.selected_hero_index = 0
	be3_solo.squad[0]["ap"] = 3
	be3_solo.squad[0]["pos"] = Vector2i(15, 3)
	be3_solo.tile_overrides[Vector2i(15, 3)] = "floor"
	be3_solo.move_hero(0, Vector2i(16, 3))
	_assert_true(be3_solo.mission_status == "victory", "Op III sole-survivor extraction with Cipher triggers victory", "status=%s" % be3_solo.mission_status)
	be3_solo.free()

	# 5. Live Battlefield Scene: Execute final Boss -> victory cutscene stays faded past 1.15s timer -> ResultOverlay shows
	var cm_live: Node = root.get_node_or_null("CampaignManager")
	var had_save_file: bool = FileAccess.file_exists("user://save_crusade.json")
	var saved_raw: String = ""
	if had_save_file:
		var rf: FileAccess = FileAccess.open("user://save_crusade.json", FileAccess.READ)
		if rf != null:
			saved_raw = rf.get_as_text()
			rf.close()
	var prev_pending_idx: int = int(cm_live.get("pending_mission_index")) if cm_live != null else 0
	var prev_auto_cs: bool = true
	if cm_live != null:
		cm_live.set("pending_mission_index", 0)
		cm_live.set("pending_active_hero_ids", ["azrael_varro", "iolan", "marek", "rusk"])
		if cm_live.get("settings") is Dictionary:
			prev_auto_cs = bool((cm_live.get("settings") as Dictionary).get("auto_cutscenes", true))
			(cm_live.get("settings") as Dictionary)["auto_cutscenes"] = true
	var packed: PackedScene = load("res://scenes/battlefield.tscn") as PackedScene
	if packed == null:
		_assert_true(false, "battlefield.tscn loads for mission-end test")
		return
	var scene: Node = packed.instantiate()
	root.add_child(scene)
	current_scene = scene
	var wait_init: int = 0
	while scene.get("_is_initializing") and wait_init < 240:
		await process_frame
		wait_init += 1
	if scene.cutscene != null and scene.cutscene.is_playing:
		scene.cutscene.skip()
		await process_frame
	var eng: BattleEngine = scene.engine
	for bp: Vector2i in eng.active_bases.duplicate():
		eng._damage_structure_at(bp, 9999)
	for oi: int in range(eng.objectives.size()):
		if str(eng.objectives[oi].get("type", "")) == "destroy_structure":
			eng._damage_structure_at(eng.objectives[oi]["pos"] as Vector2i, 9999)
	var boss_idx: int = -1
	for i: int in range(eng.enemies.size()):
		if bool(eng.enemies[i].get("is_boss", false)):
			boss_idx = i
		else:
			eng._apply_damage_to_enemy(i, 9999, true, "Test", true)
	var bpos: Vector2i = eng.enemies[boss_idx]["pos"] as Vector2i
	eng.enemies[boss_idx]["hp"] = 5
	eng.enemies[boss_idx]["stun_hp"] = 0
	eng.enemies[boss_idx]["statuses"]["stunned"] = 1
	eng.squad[0]["pos"] = bpos + Vector2i(-1, 0)
	eng.squad[0]["ap"] = 3
	eng.selected_hero_index = 0
	var ok_exec: bool = eng.execute_enemy(bpos)
	_assert_true(ok_exec and eng.mission_status == "victory", "Live Battlefield execute on final Boss triggers victory", "ok=%s status=%s mission=%d bases=%d" % [str(ok_exec), eng.mission_status, eng.mission_index, eng.active_bases.size()])
	# Wait 1.45s so the 1.15s execution timer would have fired if unguarded
	await create_timer(1.45).timeout
	_assert_true(bool(scene.get("_mission_end_handled")) and scene.hud._hud_root.modulate.a < 0.05, "HUD remains faded past 1.15s execution timer during victory outro", "alpha=%.3f" % scene.hud._hud_root.modulate.a)
	if scene.cutscene != null and scene.cutscene.is_playing:
		scene.cutscene.skip()
	await create_timer(0.15).timeout
	_assert_true(bool(scene.hud.call("is_result_visible")), "ResultOverlay becomes visible after victory outro")
	scene.queue_free()
	for _f: int in range(6):
		await process_frame
	if cm_live != null:
		cm_live.set("pending_mission_index", prev_pending_idx)
		if cm_live.get("settings") is Dictionary:
			(cm_live.get("settings") as Dictionary)["auto_cutscenes"] = prev_auto_cs
	if had_save_file:
		var wf: FileAccess = FileAccess.open("user://save_crusade.json", FileAccess.WRITE)
		if wf != null:
			wf.store_string(saved_raw)
			wf.close()
	elif FileAccess.file_exists("user://save_crusade.json"):
		DirAccess.remove_absolute(ProjectSettings.globalize_path("user://save_crusade.json"))
