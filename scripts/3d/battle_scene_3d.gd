class_name BattleScene3D
extends Node3D

var engine: BattleEngine = null
var diorama: DioramaBuilder = null
var camera_rig: TacticalCamera = null
var overlay: TacticalOverlay3D = null
var vfx: VfxManager3D = null
var cutscene: CutsceneDirector3D = null
var actors_root: Node3D = null
var hud: CanvasLayer = null
var markers: Control = null

var actors: Dictionary = {} # uid -> UnitActor3D

var _right_dragging: bool = false
var _middle_dragging: bool = false
var _last_mouse_pos: Vector2 = Vector2.ZERO
var _qa_capture_active: bool = false
var _qa_cutscene_verify: bool = false
var _is_initializing: bool = true
var _mission_end_handled: bool = false
var _enemy_turn_running: bool = false
var _auto_select_serial: int = 0
var _prev_selected_hero_uid: String = ""
var _prev_selected_hero_ap: int = -1
var _force_strike_prev: Dictionary = {}


func _ready() -> void:
	call_deferred("_init_battle_async")


func _set_load_progress(pct: float, msg: String) -> void:
	if has_node("/root/SceneTransition"):
		get_node("/root/SceneTransition").call("set_progress", pct, msg)


func _finish_load_overlay() -> void:
	if has_node("/root/SceneTransition"):
		get_node("/root/SceneTransition").call("finish_transition")


func _init_battle_async() -> void:
	_is_initializing = true
	_mission_end_handled = false

	engine = BattleEngine.new()
	engine.name = "BattleEngine"
	add_child(engine)

	diorama = DioramaBuilder.new()
	diorama.name = "DioramaBuilder"
	add_child(diorama)

	camera_rig = TacticalCamera.new()
	camera_rig.name = "TacticalCamera"
	add_child(camera_rig)

	overlay = TacticalOverlay3D.new()
	overlay.name = "TacticalOverlay3D"
	add_child(overlay)

	actors_root = Node3D.new()
	actors_root.name = "Actors"
	add_child(actors_root)

	vfx = VfxManager3D.new()
	vfx.name = "VfxManager3D"
	vfx.camera_rig = camera_rig
	add_child(vfx)

	cutscene = CutsceneDirector3D.new()
	cutscene.name = "CutsceneDirector3D"
	cutscene.cutscene_started.connect(_on_cutscene_started)
	cutscene.cutscene_finished.connect(_on_cutscene_finished)
	add_child(cutscene)

	engine.state_changed.connect(_on_state_changed)
	engine.unit_moved.connect(_on_unit_moved)
	engine.vfx_triggered.connect(_on_vfx_triggered)
	engine.phase_changed.connect(_on_phase_changed)
	engine.mission_ended.connect(_on_mission_ended)
	if engine.has_signal("action_rejected"):
		engine.connect("action_rejected", _on_action_rejected)
	if engine.has_signal("unit_executed"):
		engine.connect("unit_executed", _on_unit_executed)
	if engine.has_signal("pod_activated"):
		engine.connect("pod_activated", _on_pod_activated)
	if engine.has_signal("story_beat_triggered"):
		engine.connect("story_beat_triggered", _on_story_beat_triggered)
	if engine.has_signal("all_enemies_cleared"):
		engine.connect("all_enemies_cleared", _on_all_enemies_cleared)

	var uargs: PackedStringArray = OS.get_cmdline_user_args()
	var qa_mode: bool = "--qa-capture" in uargs
	var qa_master_mode: bool = "--qa-master" in uargs
	var qa_v2_showcase: bool = "--qa-v2-showcase" in uargs
	var qa_base_verify: bool = "--qa-base-target-verify" in uargs
	var qa_gameplay_reel: bool = "--qa-gameplay-reel" in uargs
	var qa_cs_suite: bool = "--qa-cutscene-suite" in uargs
	var qa_map_showcase: bool = "--qa-map-showcase" in uargs
	var qa_master_marine: bool = "--qa-master-marine" in uargs
	var qa_anim_azrael: bool = "--qa-anim-azrael" in uargs
	_qa_cutscene_verify = "--qa-cutscene-verify" in uargs
	_qa_capture_active = qa_mode or _qa_cutscene_verify or qa_master_mode or qa_v2_showcase or qa_base_verify or qa_gameplay_reel or qa_cs_suite or qa_map_showcase or qa_master_marine or qa_anim_azrael

	var preview_scene_id: String = ""
	var preview_return_scene: String = "res://scenes/war_room.tscn"
	var mission_idx: int = 0
	var active_ids: Array = ["azrael_varro", "iolan", "marek", "rusk"]
	var reserve_ids: Array = ["soren", "galen"]
	var drop_zone: Vector2i = Vector2i(2, 6)
	var diff: String = "scout"
	var cm: Node = get_node_or_null("/root/CampaignManager")
	if cm != null:
		if not _qa_capture_active:
			var req_v: Variant = cm.get("cutscene_preview_request")
			if req_v is Dictionary and not (req_v as Dictionary).is_empty():
				var req: Dictionary = (req_v as Dictionary).duplicate(true)
				cm.set("cutscene_preview_request", {})
				preview_scene_id = str(req.get("scene_id", ""))
				preview_return_scene = str(req.get("return_scene", "res://scenes/war_room.tscn"))
				mission_idx = clampi(int(req.get("mission_idx", 0)), 0, 3)
				match mission_idx:
					2:
						active_ids = ["azrael_varro", "marek", "rusk", "soren"]
					3:
						active_ids = ["azrael_varro", "galen", "soren", "iolan"]
					_:
						active_ids = ["azrael_varro", "iolan", "marek", "rusk"]
				reserve_ids = []
		if preview_scene_id.is_empty():
			mission_idx = int(cm.get("pending_mission_index"))
			var pa: Variant = cm.get("pending_active_hero_ids")
			if pa is Array and not (pa as Array).is_empty():
				active_ids = (pa as Array).duplicate()
			var pr: Variant = cm.get("pending_reserve_hero_ids")
			if pr is Array:
				reserve_ids = (pr as Array).duplicate()
			var pdz: Variant = cm.get("pending_drop_zone")
			if pdz is Vector2i:
				drop_zone = pdz as Vector2i
		var st: Dictionary = cm.get("settings") as Dictionary
		if st != null:
			diff = str(st.get("difficulty", "scout"))

	if _qa_capture_active:
		mission_idx = 0
		active_ids = ["azrael_varro", "iolan", "marek", "rusk"]
		drop_zone = Vector2i(2, 6)

	_set_load_progress(42.0, "Initializing tactical simulation...")
	engine.start_mission(mission_idx, active_ids, reserve_ids, drop_zone, diff, cm)
	await get_tree().process_frame
	if not is_inside_tree():
		return

	_set_load_progress(52.0, "Constructing gothic diorama...")
	diorama.build_diorama(engine.map_data, engine.tile_overrides)
	await get_tree().process_frame
	if not is_inside_tree():
		return

	# Batch-spawn 3D .glb miniatures (2 per frame) so OS window stays 100% responsive!
	await _sync_actors_async()
	if not is_inside_tree():
		return

	_set_load_progress(88.0, "Deploying tactical overlays...")
	diorama.sync_dynamic_props(engine)
	overlay.refresh(engine)
	await get_tree().process_frame
	if not is_inside_tree():
		return

	if ResourceLoader.exists("res://scripts/ui/unit_markers_overlay.gd"):
		var markers_script: Script = load("res://scripts/ui/unit_markers_overlay.gd") as Script
		if markers_script != null:
			var ml: CanvasLayer = CanvasLayer.new()
			ml.layer = 2
			add_child(ml)
			markers = markers_script.new() as Control
			markers.set_anchors_preset(Control.PRESET_FULL_RECT)
			markers.mouse_filter = Control.MOUSE_FILTER_IGNORE
			ml.add_child(markers)
			if markers.has_method("setup"):
				markers.call("setup", engine, camera_rig, actors)

	if ResourceLoader.exists("res://scripts/ui/battle_hud.gd"):
		var hud_script: Script = load("res://scripts/ui/battle_hud.gd") as Script
		if hud_script != null:
			hud = hud_script.new() as CanvasLayer
			hud.layer = 5
			add_child(hud)
			if hud.has_method("setup"):
				hud.call("setup", engine, camera_rig)

	# Focus initial camera heroically on the deployed squad cluster (Chaos Gate framing)
	var start_focus: Vector3 = Vector3.ZERO
	var start_cnt: int = 0
	for a_var: Variant in actors.values():
		var a_init: UnitActor3D = a_var as UnitActor3D
		if a_init != null and is_instance_valid(a_init) and a_init.is_hero:
			start_focus += a_init.global_position
			start_cnt += 1
	if start_cnt > 0:
		camera_rig.focus_world((start_focus / float(start_cnt)) + Vector3(3.2, 0.25, 0.0), 24.0)
		camera_rig.target_pitch = deg_to_rad(-42.0)
		camera_rig.snap_to_targets()

	_play_sfx("play_battle_music")
	_record_selected_hero_ap()
	_publish_playtest_state()
	_is_initializing = false
	_finish_load_overlay()

	if qa_map_showcase:
		call_deferred("_run_qa_map_showcase")
	elif qa_cs_suite:
		call_deferred("_run_qa_cutscene_suite")
	elif _qa_cutscene_verify:
		call_deferred("_run_qa_cutscene_verify")
	elif qa_base_verify:
		call_deferred("_run_qa_base_target_verify")
	elif qa_gameplay_reel:
		call_deferred("_run_qa_gameplay_reel")
	elif qa_v2_showcase:
		call_deferred("_run_qa_v2_showcase")
	elif qa_anim_azrael:
		call_deferred("_run_qa_anim_azrael")
	elif qa_master_marine:
		call_deferred("_run_qa_master_marine")
	elif qa_master_mode:
		call_deferred("_run_qa_master_capture")
	elif qa_mode:
		call_deferred("_run_qa_capture")
	elif not preview_scene_id.is_empty():
		if hud != null and hud.has_method("hide_phase_banner"):
			hud.call("hide_phase_banner")
		if hud != null:
			hud.visible = false
		if markers != null:
			markers.visible = false
		if overlay != null:
			overlay.visible = false
		await cutscene.play_scene_by_id(preview_scene_id, mission_idx, engine, camera_rig, actors, vfx)
		if is_inside_tree():
			if has_node("/root/SceneTransition"):
				get_node("/root/SceneTransition").call("transition_to_scene", preview_return_scene, "RETURNING TO BRIDGE...")
			else:
				get_tree().change_scene_to_file(preview_return_scene)
		return
	else:
		# Launch real-time 3D Intro Cutscene if enabled in Settings!
		var auto_cs: bool = true
		if cm != null and cm.get("settings") is Dictionary:
			auto_cs = bool((cm.get("settings") as Dictionary).get("auto_cutscenes", true))
		if auto_cs and cutscene != null:
			if hud != null and hud.has_method("hide_phase_banner"):
				hud.call("hide_phase_banner")
			cutscene.play_intro(mission_idx, engine, camera_rig, actors, vfx)


func _on_story_beat_triggered(beat_id: String) -> void:
	if _qa_capture_active or _mission_end_handled or cutscene == null or cutscene.is_playing:
		return
	var auto_cs: bool = true
	var cm: Node = get_node_or_null("/root/CampaignManager")
	if cm != null and cm.get("settings") is Dictionary:
		auto_cs = bool((cm.get("settings") as Dictionary).get("auto_cutscenes", true))
	if not auto_cs:
		return
	if hud != null and hud.has_method("hide_phase_banner"):
		hud.call("hide_phase_banner")
	cutscene.play_mid_battle(beat_id, engine.mission_index, engine, camera_rig, actors, vfx)


func _on_cutscene_started(_kind: String) -> void:
	if hud != null and hud.has_method("set_cinematic_fade"):
		hud.call("set_cinematic_fade", true)
	if markers != null:
		markers.visible = false
	if overlay != null:
		overlay.visible = false


func _on_all_enemies_cleared(directive_text: String, focus_pos: Vector2i) -> void:
	if _qa_capture_active or _mission_end_handled or engine == null:
		return
	if camera_rig != null and TacticalPathfinder.is_inside(focus_pos):
		var fw: Vector3 = GameData.grid_to_world(focus_pos, engine.get_tile_elevation(focus_pos))
		camera_rig.focus_world(fw, 22.0)
	if hud != null:
		if hud.has_method("show_phase_banner"):
			hud.call("show_phase_banner", "SECTOR CLEAR — " + directive_text, false)
		if hud.has_method("show_action_toast"):
			hud.call("show_action_toast", "ALL HOSTILES PURGED! 3/3 AP REFILLED • " + directive_text, false, 4.5)
		if hud.has_method("expand_objectives_panel"):
			hud.call("expand_objectives_panel")


func _on_cutscene_finished(kind: String) -> void:
	if _mission_end_handled:
		return
	if kind == "intro" or kind == "mid":
		if hud != null and hud.has_method("set_cinematic_fade"):
			hud.call("set_cinematic_fade", false)
		if markers != null:
			markers.visible = true
		if overlay != null:
			overlay.visible = true
		if hud != null and hud.has_method("update_all"):
			hud.call("update_all")


func _sync_actors_async() -> void:
	var alive_uids: Dictionary = {}
	var sel_hero: Dictionary = engine.get_selected_hero()
	var sel_uid: String = str(sel_hero.get("uid", ""))

	var spawn_jobs: Array[Dictionary] = []
	for h: Dictionary in engine.squad:
		if not bool(h.get("alive", false)) or not bool(h.get("deployed", false)) or bool(h.get("extracted", false)):
			continue
		var uid: String = str(h.get("uid", ""))
		alive_uids[uid] = true
		if not actors.has(uid):
			spawn_jobs.append({"data": h, "is_hero": true, "uid": uid})
	for e: Dictionary in engine.enemies:
		if not bool(e.get("alive", false)):
			continue
		var euid: String = str(e.get("uid", ""))
		alive_uids[euid] = true
		if not actors.has(euid):
			spawn_jobs.append({"data": e, "is_hero": false, "uid": euid})

	var total_jobs: int = maxi(1, spawn_jobs.size())
	var done_jobs: int = 0
	for job: Dictionary in spawn_jobs:
		var u_data: Dictionary = job["data"] as Dictionary
		var hero_flag: bool = bool(job["is_hero"])
		var u_id: String = str(job["uid"])
		var actor: UnitActor3D = UnitActor3D.new()
		actor.build(u_data, hero_flag)
		actors_root.add_child(actor)
		var pos: Vector2i = u_data["pos"] as Vector2i
		var uw: Vector3 = GameData.grid_to_world(pos, engine.get_tile_elevation(pos))
		actor.set_grid_position_immediate(pos, engine.get_tile_elevation(pos))
		actor.face_world(uw + (Vector3(1.0, 0.0, 0.0) if hero_flag else Vector3(-1.0, 0.0, 0.0)))
		if hero_flag:
			actor.set_selected(u_id == sel_uid)
			var ow_async: bool = int((u_data.get("statuses", {}) as Dictionary).get("overwatch", 0)) > 0
			actor.set_overwatching(ow_async)
			_force_strike_prev[u_id] = bool(u_data.get("force_strike_armed", false))
		actors[u_id] = actor
		done_jobs += 1
		if done_jobs % 2 == 0 or done_jobs == total_jobs:
			var pct: float = lerpf(56.0, 86.0, float(done_jobs) / float(total_jobs))
			_set_load_progress(pct, "Deploying miniatures (%d/%d)..." % [done_jobs, total_jobs])
			await get_tree().process_frame
			if not is_inside_tree():
				return


func _play_sfx(method_name: String) -> void:
	var am: Node = get_node_or_null("/root/AudioManager")
	if am != null and am.has_method(method_name):
		am.call(method_name)


func _play_deny_sfx() -> void:
	var am: Node = get_node_or_null("/root/AudioManager")
	if am == null:
		return
	if am.has_method("play_deny"):
		am.call("play_deny")
	elif am.has_method("play_click"):
		am.call("play_click")


func _record_selected_hero_ap() -> void:
	if engine == null:
		_prev_selected_hero_uid = ""
		_prev_selected_hero_ap = -1
		return
	var hero: Dictionary = engine.get_selected_hero()
	if hero.is_empty():
		_prev_selected_hero_uid = ""
		_prev_selected_hero_ap = -1
		return
	_prev_selected_hero_uid = str(hero.get("uid", ""))
	_prev_selected_hero_ap = int(hero.get("ap", 0))


func _schedule_auto_select_next_hero() -> void:
	if _qa_capture_active or _enemy_turn_running or engine == null:
		return
	if not engine.has_method("select_next_ready_hero"):
		return
	_auto_select_serial += 1
	var serial: int = _auto_select_serial
	await get_tree().create_timer(0.32).timeout
	if not is_inside_tree() or serial != _auto_select_serial:
		return
	if engine == null or _qa_capture_active or _enemy_turn_running:
		return
	if engine.phase != "squad" or engine.mission_status != "active":
		return
	var cur: Dictionary = engine.get_selected_hero()
	var needs_advance: bool = cur.is_empty() or not bool(cur.get("alive", false)) or bool(cur.get("extracted", false)) or int(cur.get("ap", 0)) <= 0
	if needs_advance:
		engine.call("select_next_ready_hero")


func _schedule_auto_end_empty_turn() -> void:
	if _qa_capture_active or _enemy_turn_running or _mission_end_handled or engine == null:
		return
	if engine.phase != "squad" or engine.mission_status != "active":
		return
	if not engine.are_all_enemies_dead() or engine.has_any_ready_hero():
		return
	_auto_select_serial += 1
	var serial: int = _auto_select_serial
	await get_tree().create_timer(0.45).timeout
	if not is_inside_tree() or serial != _auto_select_serial:
		return
	if _qa_capture_active or _enemy_turn_running or _mission_end_handled or engine == null:
		return
	if engine.phase != "squad" or engine.mission_status != "active":
		return
	if engine.are_all_enemies_dead() and not engine.has_any_ready_hero():
		await request_end_turn()


func request_end_turn() -> void:
	if _enemy_turn_running or _mission_end_handled or engine == null:
		return
	if engine.phase != "squad" or engine.mission_status != "active":
		return
	_enemy_turn_running = true
	_auto_select_serial += 1
	_prev_selected_hero_uid = ""
	_prev_selected_hero_ap = -1

	if engine.has_method("begin_enemy_turn") and engine.has_method("step_single_enemy") and engine.has_method("finish_enemy_turn"):
		var order_var: Variant = engine.call("begin_enemy_turn")
		var order: Array = order_var if order_var is Array else []
		for idx_var: Variant in order:
			if _mission_end_handled or not is_inside_tree() or engine == null or engine.mission_status != "active":
				break
			var idx: int = int(idx_var)
			if idx >= 0 and idx < engine.enemies.size():
				var e: Dictionary = engine.enemies[idx]
				if bool(e.get("alive", false)) and camera_rig != null:
					var epos: Vector2i = e.get("pos", Vector2i.ZERO) as Vector2i
					var ew: Vector3 = GameData.grid_to_world(epos, engine.get_tile_elevation(epos))
					var blended: Vector3 = camera_rig.target_pivot.lerp(ew, 0.42)
					camera_rig.focus_world(blended)
			var acted: bool = bool(engine.call("step_single_enemy", idx))
			if _mission_end_handled or not is_inside_tree() or engine == null or engine.mission_status != "active":
				break
			if acted and is_inside_tree():
				await get_tree().create_timer(0.38).timeout
		if not _mission_end_handled and is_inside_tree() and engine != null and engine.mission_status == "active":
			engine.call("finish_enemy_turn")
	else:
		engine.end_squad_turn()

	_enemy_turn_running = false
	if is_inside_tree() and engine != null:
		_record_selected_hero_ap()
		if not _mission_end_handled and hud != null and hud.has_method("update_all"):
			hud.call("update_all")


func _on_action_rejected(reason: String, tile: Vector2i) -> void:
	if _qa_capture_active:
		return
	if hud != null and hud.has_method("show_action_toast"):
		hud.call("show_action_toast", reason, true)
	if is_inside_tree() and markers != null and markers.has_method("spawn_floating_text") and TacticalPathfinder.is_inside(tile):
		var tw: Vector3 = GameData.grid_to_world(tile, engine.get_tile_elevation(tile))
		markers.call("spawn_floating_text", tw + Vector3(0.0, 1.9, 0.0), reason, Color(1.0, 0.72, 0.22), false)
	_play_deny_sfx()


func _sync_actors() -> void:
	var alive_uids: Dictionary = {}
	var sel_hero: Dictionary = engine.get_selected_hero()
	var sel_uid: String = str(sel_hero.get("uid", ""))

	for h: Dictionary in engine.squad:
		if not bool(h.get("alive", false)) or not bool(h.get("deployed", false)) or bool(h.get("extracted", false)):
			continue
		var uid: String = str(h.get("uid", ""))
		alive_uids[uid] = true
		if not actors.has(uid):
			var actor: UnitActor3D = UnitActor3D.new()
			actor.build(h, true)
			actors_root.add_child(actor)
			var pos: Vector2i = h["pos"] as Vector2i
			var hw: Vector3 = GameData.grid_to_world(pos, engine.get_tile_elevation(pos))
			actor.set_grid_position_immediate(pos, engine.get_tile_elevation(pos))
			actor.face_world(hw + Vector3(1.0, 0.0, 0.0))
			actors[uid] = actor
			if not _is_initializing:
				actor.play_land_anim()
		var a_node: UnitActor3D = actors[uid] as UnitActor3D
		a_node.set_selected(uid == sel_uid)
		var ow_active: bool = int((h.get("statuses", {}) as Dictionary).get("overwatch", 0)) > 0
		a_node.set_overwatching(ow_active)
		var fs_now: bool = bool(h.get("force_strike_armed", false))
		var fs_before: bool = bool(_force_strike_prev.get(uid, false))
		_force_strike_prev[uid] = fs_now
		if fs_now and not fs_before and not _is_initializing:
			a_node.play_reload_anim()

	for e: Dictionary in engine.enemies:
		if not bool(e.get("alive", false)):
			continue
		var euid: String = str(e.get("uid", ""))
		alive_uids[euid] = true
		if not actors.has(euid):
			var ea: UnitActor3D = UnitActor3D.new()
			ea.build(e, false)
			actors_root.add_child(ea)
			var epos: Vector2i = e["pos"] as Vector2i
			var ew: Vector3 = GameData.grid_to_world(epos, engine.get_tile_elevation(epos))
			ea.set_grid_position_immediate(epos, engine.get_tile_elevation(epos))
			ea.face_world(ew + Vector3(-1.0, 0.0, 0.0))
			actors[euid] = ea
		var e_node: UnitActor3D = actors[euid] as UnitActor3D
		if e_node != null and is_instance_valid(e_node) and e_node.has_method("set_stunned"):
			e_node.call("set_stunned", engine.is_enemy_executable(e))

	for uid_key: Variant in actors.keys().duplicate():
		var k: String = str(uid_key)
		if not alive_uids.has(k):
			var dead_actor: UnitActor3D = actors[k] as UnitActor3D
			actors.erase(k)
			if dead_actor != null and is_instance_valid(dead_actor):
				dead_actor.play_death_anim()

	if markers != null and markers.has_method("update_markers"):
		markers.call("update_markers")


func _on_state_changed() -> void:
	_sync_actors()
	diorama.sync_dynamic_props(engine)
	overlay.refresh(engine)
	if hud != null and hud.has_method("update_all"):
		hud.call("update_all")
	_publish_playtest_state()

	if not _qa_capture_active and not _enemy_turn_running and not _mission_end_handled and engine != null and engine.phase == "squad" and engine.mission_status == "active":
		var hero: Dictionary = engine.get_selected_hero()
		var cur_uid: String = str(hero.get("uid", "")) if not hero.is_empty() else ""
		var cur_ap: int = int(hero.get("ap", 0)) if not hero.is_empty() else 0
		var invalid_hero: bool = hero.is_empty() or not bool(hero.get("alive", false)) or bool(hero.get("extracted", false))
		if invalid_hero:
			_schedule_auto_select_next_hero()
		elif cur_uid != _prev_selected_hero_uid:
			_auto_select_serial += 1
		elif not cur_uid.is_empty() and _prev_selected_hero_ap > 0 and cur_ap <= 0:
			_schedule_auto_select_next_hero()
		if not engine.has_any_ready_hero() and engine.are_all_enemies_dead():
			_schedule_auto_end_empty_turn()
		_prev_selected_hero_uid = cur_uid
		_prev_selected_hero_ap = cur_ap
	else:
		_prev_selected_hero_uid = ""
		_prev_selected_hero_ap = -1


func _on_unit_moved(unit_id: String, path: Array, _is_hero: bool) -> void:
	if actors.has(unit_id):
		var a: UnitActor3D = actors[unit_id] as UnitActor3D
		if a != null and is_instance_valid(a):
			a.walk_path(path, engine.map_data)


func _on_vfx_triggered(event: Dictionary) -> void:
	var ev_type: String = str(event.get("type", ""))
	var from_p: Vector2i = event.get("from", Vector2i.ZERO) as Vector2i
	var to_p: Vector2i = event.get("to", Vector2i.ZERO) as Vector2i
	var from_w: Vector3 = GameData.grid_to_world(from_p, engine.get_tile_elevation(from_p))
	var to_w: Vector3 = GameData.grid_to_world(to_p, engine.get_tile_elevation(to_p))
	var col: Color = event.get("color", Color.WHITE) as Color
	var txt: String = str(event.get("text", ""))
	var is_crit: bool = bool(event.get("is_crit", false))

	match ev_type:
		"bolter_shot", "bolter_barrage", "enemy_shot":
			var attacker: UnitActor3D = _find_actor_at(from_p)
			var muzzle: Vector3 = attacker.get_muzzle_world_pos() if attacker != null else Vector3.INF
			vfx.spawn_bolter_burst(from_w, to_w, col, muzzle)
			if attacker != null:
				attacker.play_shoot_anim(to_w)
			_play_sfx("play_bolter")
		"plasma_bolt", "plasma_explosion":
			var attacker_p: UnitActor3D = _find_actor_at(from_p)
			var muzzle_p: Vector3 = attacker_p.get_muzzle_world_pos() if attacker_p != null else Vector3.INF
			var is_aoe_p: bool = (ev_type == "plasma_explosion")
			vfx.spawn_plasma_blast(from_w, to_w, col, is_aoe_p, muzzle_p)
			if attacker_p != null:
				attacker_p.play_shoot_anim(to_w)
			_play_sfx("play_explosion" if is_aoe_p else "play_plasma")
		"melee_slash", "enemy_melee":
			vfx.spawn_melee_slash(from_w, to_w, col)
			_trigger_attacker_anim(from_p, to_w, true)
			if camera_rig != null:
				camera_rig.shake(0.24, 0.18)
			_play_sfx("play_melee")
		"orbital_lance":
			vfx.spawn_orbital_lance(to_w, col)
			var caster_p_ol: Vector2i = event.get("caster_pos", from_p) as Vector2i
			_trigger_caster_anim(caster_p_ol, to_w)
			_play_sfx("play_explosion")
		"drop_pod":
			vfx.spawn_drop_pod(to_w)
			_play_sfx("play_orbital_drop")
		"heal_beam":
			vfx.spawn_heal_beam(to_w, col)
			_trigger_caster_anim(from_p, to_w)
			_play_sfx("play_heal")
		"buff_pulse", "aura_pulse":
			vfx.spawn_heal_beam(to_w, col)
			var ow_handled: bool = false
			if ev_type == "buff_pulse" and txt.find("LITANY") == -1:
				for h_bp: Dictionary in engine.squad:
					if bool(h_bp.get("alive", false)) and (h_bp.get("pos", Vector2i(-1, -1)) as Vector2i) == from_p:
						if int((h_bp.get("statuses", {}) as Dictionary).get("overwatch", 0)) > 0:
							var ow_actor: UnitActor3D = _find_actor_at(from_p)
							if ow_actor != null:
								ow_actor.set_overwatching(true)
								ow_actor.play_overwatch_anim()
								ow_handled = true
						break
			if not ow_handled:
				_trigger_caster_anim(from_p, to_w)
			_play_sfx("play_heal")
		"psychic_beam", "psychic_pulse":
			vfx.spawn_psychic_wave(to_w, col)
			_trigger_caster_anim(from_p, to_w)
			_play_sfx("play_psychic")
		"thermal_vent":
			vfx.spawn_thermal_vent(to_w)
			var caster_p_tv: Vector2i = event.get("caster_pos", from_p) as Vector2i
			_trigger_caster_anim(caster_p_tv, to_w)
			_play_sfx("play_explosion")
		"shadow_leap":
			vfx.spawn_psychic_wave(to_w, col)
			_trigger_attacker_anim(to_p, to_w, true)
			_play_sfx("play_melee")
		"boss_slam":
			vfx.spawn_explosion(to_w, col, true)
			if bool(event.get("is_psychic", false)):
				_trigger_caster_anim(from_p, to_w)
			else:
				_trigger_attacker_anim(from_p, to_w, true)
			_play_sfx("play_explosion")
		"melta_explosion":
			vfx.spawn_explosion(to_w, col, true)
			_trigger_attacker_anim(from_p, to_w, true)
			_play_sfx("play_explosion")
		"execution":
			vfx.spawn_explosion(to_w, Color(1.0, 0.86, 0.22), true)
			if camera_rig != null:
				camera_rig.shake(0.46, 0.34)
			_play_sfx("play_melee")
		"pillar_shatter":
			vfx.spawn_explosion(to_w, col, false)
			diorama.destroy_pillar(to_p)
			_play_sfx("play_explosion")
		"damage_number":
			_trigger_hit_flash(to_p)

	if not txt.is_empty() and markers != null and markers.has_method("spawn_floating_text"):
		markers.call("spawn_floating_text", to_w + Vector3(0, 2.35, 0), txt, col, is_crit)


func _find_actor_at(pos: Vector2i) -> UnitActor3D:
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a) and a.grid_pos == pos:
			return a
	return null


func _trigger_attacker_anim(from_p: Vector2i, target_w: Vector3, is_melee: bool) -> void:
	var a: UnitActor3D = _find_actor_at(from_p)
	if a != null:
		a.play_attack_anim(target_w, is_melee)


func _trigger_caster_anim(from_p: Vector2i, target_w: Vector3) -> void:
	var a: UnitActor3D = _find_actor_at(from_p)
	if a != null:
		a.play_cast_anim(target_w)


func _trigger_hit_flash(pos: Vector2i) -> void:
	var a: UnitActor3D = _find_actor_at(pos)
	if a != null:
		a.play_hit_flash()


func _on_unit_executed(hero_uid: String, target_pos: Vector2i, _is_kill: bool) -> void:
	var target_w: Vector3 = GameData.grid_to_world(target_pos, engine.get_tile_elevation(target_pos))
	if actors.has(hero_uid):
		var a: UnitActor3D = actors[hero_uid] as UnitActor3D
		if a != null and is_instance_valid(a) and a.has_method("play_execute_anim"):
			a.call("play_execute_anim", target_w)
	vfx.spawn_explosion(target_w, Color(1.0, 0.86, 0.22), true)
	_play_sfx("play_melee")
	if not _qa_capture_active:
		if _mission_end_handled or (engine != null and engine.mission_status != "active"):
			return
		if camera_rig != null and camera_rig.has_method("play_execution_cam"):
			camera_rig.call("play_execution_cam", target_w, 1.15)
		if hud != null and hud.has_method("set_cinematic_fade"):
			hud.call("set_cinematic_fade", true)
			get_tree().create_timer(1.15).timeout.connect(func() -> void:
				if _mission_end_handled or (cutscene != null and cutscene.is_playing):
					return
				if hud != null and is_instance_valid(hud) and hud.has_method("set_cinematic_fade"):
					hud.call("set_cinematic_fade", false)
			)


func _on_pod_activated(_pod_id: int, _enemy_count: int) -> void:
	if not _qa_capture_active:
		_play_sfx("play_turn_horn")


func _on_phase_changed(phase: String, turn: int, banner_text: String) -> void:
	if phase == "enemies":
		_auto_select_serial += 1
		_prev_selected_hero_uid = ""
		_prev_selected_hero_ap = -1
	else:
		_record_selected_hero_ap()
		if turn >= 2 and not _qa_capture_active and camera_rig != null and engine != null:
			var sel_h: Dictionary = engine.get_selected_hero()
			if not sel_h.is_empty():
				var hp_t: Vector2i = sel_h.get("pos", Vector2i.ZERO) as Vector2i
				var hw_t: Vector3 = GameData.grid_to_world(hp_t, engine.get_tile_elevation(hp_t))
				camera_rig.focus_world(hw_t + Vector3(2.4, 0.25, 0.0))
	if _qa_capture_active:
		return
	_play_sfx("play_turn_horn")
	if hud != null and hud.has_method("show_phase_banner"):
		hud.call("show_phase_banner", banner_text, phase == "enemies")
	_publish_playtest_state()


func _on_mission_ended(victory: bool, summary: Dictionary) -> void:
	if _mission_end_handled:
		return
	_mission_end_handled = true
	_enemy_turn_running = false
	_auto_select_serial += 1
	_play_sfx("play_victory" if victory else "play_defeat")
	if victory:
		for actor_v: Variant in actors.values():
			var hero_actor: UnitActor3D = actor_v as UnitActor3D
			if hero_actor != null and is_instance_valid(hero_actor) and hero_actor.is_hero:
				hero_actor.play_victory_anim()

	if hud != null and hud.has_method("hide_phase_banner"):
		hud.call("hide_phase_banner")
	if hud != null and hud.has_method("set_cinematic_fade"):
		hud.call("set_cinematic_fade", true)
	if markers != null:
		markers.visible = false
	if overlay != null:
		overlay.visible = false
	_publish_playtest_state()

	if _qa_cutscene_verify:
		return

	if cutscene != null and cutscene.is_playing:
		cutscene.skip()

	# Let final impact/death animation land cleanly, then run Victory/Defeat Outro Cutscene if enabled!
	if is_inside_tree():
		await get_tree().create_timer(0.35).timeout
	var auto_cs_out: bool = true
	var cm_out: Node = get_node_or_null("/root/CampaignManager")
	if cm_out != null and cm_out.get("settings") is Dictionary:
		auto_cs_out = bool((cm_out.get("settings") as Dictionary).get("auto_cutscenes", true))
	if auto_cs_out and is_inside_tree() and cutscene != null and not _qa_capture_active:
		await cutscene.play_outro(victory, engine.mission_index, engine, camera_rig, actors, vfx)
		if victory and engine.mission_index == 3 and is_inside_tree() and cutscene != null:
			await cutscene.play_storyboard("epilogue")

	if is_inside_tree() and hud != null and hud.has_method("show_mission_result"):
		hud.call("show_mission_result", victory, summary)
	_publish_playtest_state()


func _publish_playtest_state() -> void:
	if not OS.has_feature("web") or engine == null:
		return
	var sel: Dictionary = engine.get_selected_hero()
	var hp_pos: Vector2i = sel.get("pos", Vector2i(-1, -1)) as Vector2i
	var alive_enemies: int = 0
	var boss_hp: int = 0
	for e: Dictionary in engine.enemies:
		if bool(e.get("alive", false)):
			alive_enemies += 1
			if bool(e.get("is_boss", false)):
				boss_hp = int(e.get("hp", 0))
	var payload: String = JSON.stringify({
		"scene": "battlefield",
		"mission_id": str(engine.map_data.get("id", "")),
		"turn": engine.turn_number,
		"phase": engine.phase,
		"cp": engine.command_points,
		"action_mode": engine.action_mode,
		"selected_hero": str(sel.get("id", "")),
		"hero_ap": int(sel.get("ap", 0)),
		"hero_pos": [hp_pos.x, hp_pos.y],
		"enemies_alive": alive_enemies,
		"bases_left": engine.active_bases.size(),
		"boss_hp": boss_hp,
		"mission_status": engine.mission_status,
		"result_visible": (hud != null and hud.has_method("is_result_visible") and bool(hud.call("is_result_visible")))
	})
	JavaScriptBridge.eval("window.__OHMYGAME_PLAYTEST__ = () => (%s);" % payload)


func _get_pickable_3d_targets() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if engine == null:
		return out
	var added_bases: Dictionary = {}
	for bp: Vector2i in engine.active_bases:
		added_bases[bp] = true
		out.append({
			"pos": bp,
			"world": GameData.grid_to_world(bp, engine.get_tile_elevation(bp)),
			"radius": 1.15,
			"height": 2.95
		})
	for obj: Dictionary in engine.objectives:
		if bool(obj.get("completed", false)) or str(obj.get("type", "")) != "destroy_structure":
			continue
		var op: Vector2i = obj.get("pos", Vector2i(-99, -99)) as Vector2i
		if added_bases.has(op) or not TacticalPathfinder.is_inside(op):
			continue
		out.append({
			"pos": op,
			"world": GameData.grid_to_world(op, engine.get_tile_elevation(op)),
			"radius": 1.05,
			"height": 2.75
		})
	for e: Dictionary in engine.enemies:
		if not bool(e.get("alive", false)):
			continue
		var ep: Vector2i = e.get("pos", Vector2i(-99, -99)) as Vector2i
		var is_b: bool = bool(e.get("is_boss", false))
		out.append({
			"pos": ep,
			"world": GameData.grid_to_world(ep, engine.get_tile_elevation(ep)),
			"radius": 1.05 if is_b else 0.78,
			"height": 2.85 if is_b else 2.15
		})
	for h: Dictionary in engine.squad:
		if not bool(h.get("alive", false)) or not bool(h.get("deployed", false)) or bool(h.get("extracted", false)):
			continue
		var hp_pos: Vector2i = h.get("pos", Vector2i(-99, -99)) as Vector2i
		out.append({
			"pos": hp_pos,
			"world": GameData.grid_to_world(hp_pos, engine.get_tile_elevation(hp_pos)),
			"radius": 0.76,
			"height": 2.15
		})
	return out


func _process(dt: float) -> void:
	if _is_initializing or _qa_capture_active or _mission_end_handled or camera_rig == null:
		return
	if cutscene != null and cutscene.is_playing:
		return

	var pan: Vector2 = Vector2.ZERO
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		pan.y += 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		pan.y -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		pan.x += 1.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		pan.x -= 1.0
	if pan != Vector2.ZERO:
		camera_rig.pan_local(pan.normalized(), dt)

	if Input.is_key_pressed(KEY_Z):
		camera_rig.orbit(-1.5 * dt)
	if Input.is_key_pressed(KEY_X):
		camera_rig.orbit(1.5 * dt)


func _unhandled_input(event: InputEvent) -> void:
	if _is_initializing or _qa_capture_active or _mission_end_handled or engine == null or camera_rig == null:
		return
	if cutscene != null and cutscene.is_playing:
		return

	if event is InputEventMouseButton:
		var mb: InputEventMouseButton = event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_RIGHT:
			_right_dragging = mb.pressed
			_last_mouse_pos = mb.position
		elif mb.button_index == MOUSE_BUTTON_MIDDLE:
			_middle_dragging = mb.pressed
			_last_mouse_pos = mb.position
		elif mb.button_index == MOUSE_BUTTON_WHEEL_UP and mb.pressed:
			camera_rig.zoom(-2.4)
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN and mb.pressed:
			camera_rig.zoom(2.4)
		elif mb.button_index == MOUSE_BUTTON_LEFT and mb.pressed:
			if _enemy_turn_running:
				return
			var gp: Vector2i = camera_rig.screen_to_grid(mb.position, engine.map_data, engine.tile_overrides, _get_pickable_3d_targets())
			if TacticalPathfinder.is_inside(gp):
				_play_sfx("play_click")
				engine.handle_tile_tap(gp)

	elif event is InputEventMouseMotion:
		var mm: InputEventMouseMotion = event as InputEventMouseMotion
		if _right_dragging:
			var delta: Vector2 = mm.position - _last_mouse_pos
			_last_mouse_pos = mm.position
			camera_rig.orbit(-delta.x * 0.007, -delta.y * 0.005)
		elif _middle_dragging:
			var delta_m: Vector2 = mm.position - _last_mouse_pos
			_last_mouse_pos = mm.position
			camera_rig.pan_local(Vector2(-delta_m.x * 0.08, delta_m.y * 0.08), 1.0, 1.0)
		else:
			var hov: Vector2i = camera_rig.screen_to_grid(mm.position, engine.map_data, engine.tile_overrides, _get_pickable_3d_targets())
			if hov != engine.hovered_tile:
				engine.set_hovered_tile(hov)
				_sync_hover_actor(hov)

	elif event is InputEventKey and event.pressed and not event.echo:
		var ke: InputEventKey = event as InputEventKey
		match ke.keycode:
			KEY_1:
				engine.select_hero(0)
			KEY_2:
				engine.select_hero(1)
			KEY_3:
				engine.select_hero(2)
			KEY_4:
				engine.select_hero(3)
			KEY_TAB:
				engine.cycle_hero()
			KEY_M:
				engine.set_action_mode("move")
			KEY_F:
				engine.set_action_mode("attack")
			KEY_Q:
				_trigger_skill_hotkey(0)
			KEY_E:
				_trigger_skill_hotkey(1)
			KEY_R:
				_trigger_skill_hotkey(2)
			KEY_O:
				if engine.set_overwatch():
					var selected_actor: UnitActor3D = _find_actor_at(engine.get_selected_hero().get("pos", Vector2i(-1, -1)) as Vector2i)
					if selected_actor != null:
						selected_actor.play_overwatch_anim()
			KEY_T:
				engine.use_aegis_shield()
			KEY_K:
				engine.toggle_force_strike()
			KEY_G:
				engine.use_med_stim()
			KEY_U:
				engine.undo_last_move()
			KEY_V:
				engine.set_action_mode("deploy_beacon")
			KEY_B:
				engine.set_action_mode("plant_bomb")
			KEY_SPACE:
				request_end_turn()
			KEY_C, KEY_HOME:
				camera_rig.reset_overview()
			KEY_H:
				if hud != null and hud.has_method("toggle_help"):
					hud.call("toggle_help")
			KEY_ESCAPE:
				if hud != null and hud.has_method("is_help_open") and bool(hud.call("is_help_open")):
					hud.call("toggle_help")
				elif engine.action_mode != "move":
					engine.cancel_action()
				elif hud != null and hud.has_method("toggle_pause"):
					hud.call("toggle_pause")


func _trigger_skill_hotkey(idx: int) -> void:
	var hero: Dictionary = engine.get_selected_hero()
	if hero.is_empty():
		return
	var skills: Array = hero.get("skills", [])
	if idx >= 0 and idx < skills.size():
		var sk: Dictionary = skills[idx] as Dictionary
		engine.select_skill(str(sk.get("id", "")))


func _sync_hover_actor(hov: Vector2i) -> void:
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a):
			a.set_hovered(TacticalPathfinder.is_inside(hov) and a.grid_pos == hov)


func _refresh_actor_facings() -> void:
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a):
			var target_dir: Vector3 = Vector3(1.0, 0.0, 0.0) if a.is_hero else Vector3(-1.0, 0.0, 0.0)
			a.face_world_dir(target_dir)


func _qa_switch_mission(mission_idx: int) -> void:
	for old_a: Variant in actors.values():
		var oa: UnitActor3D = old_a as UnitActor3D
		if oa != null and is_instance_valid(oa):
			oa.queue_free()
	actors.clear()

	var cm: Node = get_node_or_null("/root/CampaignManager")
	engine.start_mission(mission_idx, ["azrael_varro", "iolan", "marek", "rusk"], ["soren", "galen"], Vector2i(2, 6), "scout", cm)
	diorama.build_diorama(engine.map_data, engine.tile_overrides)
	_sync_actors()
	diorama.sync_dynamic_props(engine)
	overlay.refresh(engine)
	if hud != null and hud.has_method("update_all"):
		hud.call("update_all")
	if markers != null and markers.has_method("update_markers"):
		markers.call("update_markers")


func _run_qa_cutscene_verify() -> void:
	var out_dir: String = "C:/Users/Admin/.gemini/antigravity/brain/f4f34b2f-8bc9-4728-a487-1e1dcefbf91f/qa_captures"
	DirAccess.make_dir_recursive_absolute(out_dir)

	# 1. Start Op I Intro Cutscene & capture Shot 2 (Warboss Grimjaw Boss Reveal)
	cutscene.play_intro(0, engine, camera_rig, actors, vfx)
	await get_tree().create_timer(3.4).timeout
	for _i: int in range(6):
		await get_tree().process_frame
	var path1: String = out_dir + "/qa_cutscene_intro_boss.png"
	get_viewport().get_texture().get_image().save_png(path1)
	print("QA_SAVED: ", path1)

	# 2. Verify instant skip safety (no hang / clean return to gameplay)
	cutscene.skip()
	for _s: int in range(6):
		await get_tree().process_frame

	# 3. Trigger Victory Outro Cutscene & capture
	var fake_summary: Dictionary = {
		"mission_index": 0,
		"mission_id": "op1_ashen_landing",
		"mission_title": "I. Ashen Landing",
		"victory": true,
		"turns": 6,
		"enemies_killed": 7,
		"total_damage": 310,
		"heroes_alive": 4,
		"heroes_total": 4,
		"earned_rp": 185,
		"earned_stars": 3,
		"xp_awards": {"azrael_varro": 112, "iolan": 112, "marek": 112, "rusk": 112}
	}
	cutscene.play_outro(true, 0, engine, camera_rig, actors, vfx)
	await get_tree().create_timer(1.5).timeout
	for _v: int in range(6):
		await get_tree().process_frame
	var path2: String = out_dir + "/qa_cutscene_victory.png"
	get_viewport().get_texture().get_image().save_png(path2)
	print("QA_SAVED: ", path2)

	# 4. Skip outro & capture overhauled ResultOverlay
	cutscene.skip()
	if hud != null and hud.has_method("show_mission_result"):
		hud.call("show_mission_result", true, fake_summary)
	await get_tree().create_timer(0.45).timeout
	for _r: int in range(6):
		await get_tree().process_frame
	var path3: String = out_dir + "/qa_result_overlay.png"
	get_viewport().get_texture().get_image().save_png(path3)
	print("QA_SAVED: ", path3)

	get_tree().quit(0)


func _run_qa_gameplay_reel() -> void:
	var out_dir: String = "C:/Users/Admin/.gemini/antigravity/brain/f4f34b2f-8bc9-4728-a487-1e1dcefbf91f/scratch/reel_frames"
	DirAccess.make_dir_recursive_absolute(out_dir)
	if hud != null and hud.has_method("hide_phase_banner"):
		hud.call("hide_phase_banner")
	if hud != null:
		hud.visible = true
		var tc_reel: Node = hud.find_child("TutorialCoach", true, false)
		if tc_reel is CanvasItem:
			(tc_reel as CanvasItem).visible = false
	if markers != null:
		markers.visible = true

	# Dramatic mid-battle Op I Ashen Landing framing: squad advancing on Ork Nob, Base & Warboss
	engine.squad[0]["pos"] = Vector2i(9, 6)
	engine.squad[0]["ap"] = 3
	if engine.squad.size() > 1:
		engine.squad[1]["pos"] = Vector2i(9, 7)
	if engine.squad.size() > 2:
		engine.squad[2]["pos"] = Vector2i(8, 5)
	if engine.squad.size() > 3:
		engine.squad[3]["pos"] = Vector2i(8, 7)
	engine.command_points = 10
	engine.selected_hero_index = 0
	engine.set_action_mode("attack")
	engine.set_hovered_tile(Vector2i(12, 7))
	_sync_actors()
	diorama.sync_dynamic_props(engine)
	overlay.refresh(engine)
	_refresh_actor_facings()
	if hud != null and hud.has_method("update_all"):
		hud.call("update_all")

	var focus_pt: Vector3 = GameData.grid_to_world(Vector2i(11, 6), 1) + Vector3(0.4, 0.35, 0.0)
	camera_rig.focus_world(focus_pt, 22.5)
	camera_rig.target_yaw = deg_to_rad(28.0)
	camera_rig.target_pitch = deg_to_rad(-38.0)
	camera_rig.snap_to_targets()

	for _w: int in range(10):
		await get_tree().process_frame

	var frame_idx: int = 0
	var base_yaw: float = deg_to_rad(28.0)

	# Beat 1 (frames 0..7): Target Lock & Preview Card on Ork Nob
	for i: int in range(8):
		camera_rig.target_yaw = base_yaw - deg_to_rad(float(i) * 0.45)
		await get_tree().process_frame
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var im1: Image = get_viewport().get_texture().get_image()
		if im1 != null:
			im1.save_png("%s/f_%02d.png" % [out_dir, frame_idx])
		frame_idx += 1

	# Beat 2 (frames 8..21): Azrael Varro fires Plasma Volley at (12, 7)
	engine.set_hovered_tile(Vector2i(-1, -1))
	engine.action_mode = "skill"
	engine.selected_skill_id = "plasma_volley"
	engine.use_skill(Vector2i(12, 7))
	overlay.refresh(engine)
	for i: int in range(14):
		camera_rig.target_yaw = base_yaw - deg_to_rad(3.6 + float(i) * 0.55)
		await get_tree().process_frame
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var im2: Image = get_viewport().get_texture().get_image()
		if im2 != null:
			im2.save_png("%s/f_%02d.png" % [out_dir, frame_idx])
		frame_idx += 1

	# Beat 3 (frames 22..39): Azrael Varro calls Orbital Lance onto Ork Base (13, 6)
	engine.squad[0]["ap"] = 3
	engine.command_points = 10
	engine.action_mode = "skill"
	engine.selected_skill_id = "orbital_lance"
	engine.use_skill(Vector2i(13, 6))
	overlay.refresh(engine)
	for i: int in range(18):
		camera_rig.target_yaw = base_yaw - deg_to_rad(11.3 + float(i) * 0.42)
		await get_tree().process_frame
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var im3: Image = get_viewport().get_texture().get_image()
		if im3 != null:
			im3.save_png("%s/f_%02d.png" % [out_dir, frame_idx])
		frame_idx += 1

	print("REEL_DONE: %d frames" % frame_idx)
	get_tree().quit(0)


func _run_qa_base_target_verify() -> void:
	var out_dir: String = "C:/Users/Admin/.gemini/antigravity/brain/f4f34b2f-8bc9-4728-a487-1e1dcefbf91f/qa_captures"
	DirAccess.make_dir_recursive_absolute(out_dir)
	if hud != null and hud.has_method("hide_phase_banner"):
		hud.call("hide_phase_banner")
	if hud != null:
		hud.visible = true
		var tc_reel: Node = hud.find_child("TutorialCoach", true, false)
		if tc_reel is CanvasItem:
			(tc_reel as CanvasItem).visible = false
	if markers != null:
		markers.visible = true
	# Reproduce exact user screenshot scenario: 0 enemies alive, 1 base destroyed, Varro targeting Base (13,6)
	for i: int in range(engine.enemies.size()):
		engine.enemies[i]["alive"] = false
	engine._damage_structure_at(Vector2i(13, 1), 999)
	engine.squad[0]["pos"] = Vector2i(10, 6)
	engine.squad[0]["ap"] = 3
	engine.selected_hero_index = 0
	engine.set_action_mode("attack")
	engine.set_hovered_tile(Vector2i(13, 6))
	_sync_actors()
	diorama.sync_dynamic_props(engine)
	overlay.refresh(engine)
	if hud != null and hud.has_method("update_all"):
		hud.call("update_all")
	var base_w: Vector3 = GameData.grid_to_world(Vector2i(13, 6), engine.get_tile_elevation(Vector2i(13, 6)))
	camera_rig.focus_world(base_w + Vector3(-2.6, 0.3, 0.0), 22.5)
	camera_rig.target_yaw = deg_to_rad(28.0)
	camera_rig.target_pitch = deg_to_rad(-40.0)
	camera_rig.snap_to_targets()
	for _i: int in range(20):
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img_b: Image = get_viewport().get_texture().get_image()
	if img_b != null:
		var pb: String = out_dir + "/qa_base_target_fix.png"
		img_b.save_png(pb)
		print("QA_SAVED: ", pb)
	get_tree().quit(0)


func _run_qa_capture() -> void:
	var out_dir: String = "C:/Users/Admin/.gemini/antigravity/brain/f4f34b2f-8bc9-4728-a487-1e1dcefbf91f/qa_captures"
	DirAccess.make_dir_recursive_absolute(out_dir)

	# 1. Op I: Heroic Chaos Gate view with full 7-zone HUD, perimeter contour & glowing movement path spline
	if hud != null and hud.has_method("hide_phase_banner"):
		hud.call("hide_phase_banner")
	if hud != null:
		hud.visible = true
		var tc_reel: Node = hud.find_child("TutorialCoach", true, false)
		if tc_reel is CanvasItem:
			(tc_reel as CanvasItem).visible = false
	if markers != null:
		markers.visible = true
	var reach1: Array[Vector2i] = engine.get_reachable_tiles()
	var hov_move: Vector2i = Vector2i(-1, -1)
	var hero_pos: Vector2i = Vector2i(2, 6)
	var sel_h: Dictionary = engine.get_selected_hero()
	if not sel_h.is_empty():
		hero_pos = sel_h.get("pos", Vector2i(2, 6)) as Vector2i
	var best_dist: int = -1
	for rp: Vector2i in reach1:
		var dd: int = abs(rp.x - hero_pos.x) + abs(rp.y - hero_pos.y)
		if dd > best_dist and rp.x >= hero_pos.x:
			best_dist = dd
			hov_move = rp
	engine.set_action_mode("move")
	if TacticalPathfinder.is_inside(hov_move):
		engine.set_hovered_tile(hov_move)
	camera_rig.focus_world(GameData.grid_to_world(hero_pos, engine.get_tile_elevation(hero_pos)) + Vector3(3.6, 0.25, -0.4), 24.0)
	camera_rig.target_yaw = deg_to_rad(30.0)
	camera_rig.target_pitch = deg_to_rad(-42.0)
	camera_rig.snap_to_targets()
	_refresh_actor_facings()
	overlay.refresh(engine)
	for _i: int in range(20):
		await get_tree().process_frame
	var path1: String = out_dir + "/qa_cg_op1_battle.png"
	get_viewport().get_texture().get_image().save_png(path1)
	print("QA_SAVED: ", path1)

	# 2. Op I: Target preview card hovering an alive enemy in attack mode
	engine.set_action_mode("attack")
	var atk_tiles: Array[Vector2i] = engine.get_attackable_tiles()
	var target_tile: Vector2i = Vector2i(-1, -1)
	for at: Vector2i in atk_tiles:
		if not engine.get_enemy_at(at).is_empty():
			target_tile = at
			break
	if not TacticalPathfinder.is_inside(target_tile) and not engine.enemies.is_empty():
		# Move hero close to first enemy purely for QA framing
		var e0: Dictionary = engine.enemies[0]
		var epos: Vector2i = e0.get("pos", Vector2i(8, 6)) as Vector2i
		engine.squad[0]["pos"] = Vector2i(maxi(1, epos.x - 3), epos.y)
		_sync_actors()
		target_tile = epos
	if TacticalPathfinder.is_inside(target_tile):
		engine.set_hovered_tile(target_tile)
		_sync_hover_actor(target_tile)
		var tw: Vector3 = GameData.grid_to_world(target_tile, engine.get_tile_elevation(target_tile))
		camera_rig.focus_world(tw + Vector3(-1.4, 0.3, 0.0), 21.5)
		camera_rig.target_yaw = deg_to_rad(28.0)
		camera_rig.target_pitch = deg_to_rad(-38.0)
		camera_rig.snap_to_targets()
	overlay.refresh(engine)
	if hud != null and hud.has_method("update_all"):
		hud.call("update_all")
	for _j: int in range(18):
		await get_tree().process_frame
	var path2: String = out_dir + "/qa_cg_op1_target_preview.png"
	get_viewport().get_texture().get_image().save_png(path2)
	print("QA_SAVED: ", path2)

	# 3. Op II: Hive Catacombs with volumetric lighting + Chaos Gate HUD
	_qa_switch_mission(1)
	if hud != null and hud.has_method("hide_phase_banner"):
		hud.call("hide_phase_banner")
	camera_rig.focus_world(Vector3(-1.0, 0.4, 0.2), 24.5)
	camera_rig.target_yaw = deg_to_rad(30.0)
	camera_rig.target_pitch = deg_to_rad(-42.0)
	camera_rig.snap_to_targets()
	_refresh_actor_facings()
	for _k: int in range(20):
		await get_tree().process_frame
	var path3: String = out_dir + "/qa_cg_op2_catacombs.png"
	get_viewport().get_texture().get_image().save_png(path3)
	print("QA_SAVED: ", path3)

	# 4. Op IV: Warp Sanctum with purple warp glow + Chaos Gate HUD
	_qa_switch_mission(3)
	if hud != null and hud.has_method("hide_phase_banner"):
		hud.call("hide_phase_banner")
	camera_rig.focus_world(Vector3(1.5, 0.6, 0.0), 24.5)
	camera_rig.target_yaw = deg_to_rad(30.0)
	camera_rig.target_pitch = deg_to_rad(-40.0)
	camera_rig.snap_to_targets()
	_refresh_actor_facings()
	for _m: int in range(20):
		await get_tree().process_frame
	var path4: String = out_dir + "/qa_cg_op4_warp.png"
	get_viewport().get_texture().get_image().save_png(path4)
	print("QA_SAVED: ", path4)

	get_tree().quit(0)


func _run_qa_anim_azrael() -> void:
	var out_dir: String = "C:/Users/Admin/.gemini/antigravity-cli/brain/90440371-bba1-487b-a83c-8b028a14e066/scratch/qa_anim_azrael"
	DirAccess.make_dir_recursive_absolute(out_dir)
	var tag: String = "after"
	for ua: String in OS.get_cmdline_user_args():
		if ua.begins_with("--tag="):
			tag = ua.substr(6)
	var az: UnitActor3D = null
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a):
			if a.unit_kind == "azrael_varro":
				az = a
			else:
				a.visible = false
	if az == null or az._anim_player == null:
		push_error("QA_ANIM_AZRAEL: azrael_varro or AnimationPlayer missing!")
		get_tree().quit(1)
		return
	if hud != null:
		hud.visible = false
	if markers != null:
		markers.visible = false
	az.set_process(false)
	var ap: AnimationPlayer = az._anim_player
	var clips: Array = []
	for c_var: Variant in ap.get_animation_list():
		var cn: String = str(c_var)
		if cn != "RESET":
			clips.append(cn)
	clips.sort()
	print("QA_ANIM_CLIPS: ", clips)
	camera_rig.focus_world(az.global_position + Vector3(0.0, 1.0, 0.0))
	camera_rig.target_distance = 5.2
	camera_rig.target_yaw = deg_to_rad(118.0)
	camera_rig.target_pitch = deg_to_rad(-8.0)
	camera_rig.snap_to_targets()
	var frames_per_clip: int = 6
	var cell_w: int = 300
	var cell_h: int = 420
	var sheet_clips: int = 6
	var sheet_idx: int = 0
	var sheet: Image = null
	var row: int = 0
	for ci: int in range(clips.size()):
		if row == 0:
			sheet = Image.create(cell_w * frames_per_clip, cell_h * sheet_clips, false, Image.FORMAT_RGB8)
			sheet.fill(Color(0.07, 0.08, 0.1))
		var cn2: String = str(clips[ci])
		ap.play(cn2)
		ap.pause()
		var anim: Animation = ap.get_animation(cn2)
		var ln: float = anim.length
		print("QA_ANIM_CLIP: ", cn2, " len=", snappedf(ln, 0.001), " loop=", anim.loop_mode)
		for fi: int in range(frames_per_clip):
			var t: float = ln * float(fi) / float(frames_per_clip - 1) if frames_per_clip > 1 else 0.0
			ap.seek(minf(t, ln - 0.001), true)
			for _w: int in range(3):
				await get_tree().process_frame
			var img: Image = get_viewport().get_texture().get_image()
			img.convert(Image.FORMAT_RGB8)
			var vw: int = img.get_width()
			var vh: int = img.get_height()
			var cw: int = int(float(vh) * float(cell_w) / float(cell_h))
			var crop: Image = img.get_region(Rect2i((vw - cw) / 2, 0, cw, vh))
			crop.resize(cell_w, cell_h, Image.INTERPOLATE_LANCZOS)
			sheet.blit_rect(crop, Rect2i(0, 0, cell_w, cell_h), Vector2i(fi * cell_w, row * cell_h))
		row += 1
		if row == sheet_clips or ci == clips.size() - 1:
			var p: String = out_dir + "/anim_" + tag + "_" + str(sheet_idx) + ".png"
			sheet.save_png(p)
			print("QA_ANIM_SHEET: ", p)
			sheet_idx += 1
			row = 0
	get_tree().quit(0)


func _run_qa_master_marine() -> void:
	var out_dir: String = "C:/Users/Admin/.gemini/antigravity-cli/brain/90440371-bba1-487b-a83c-8b028a14e066/scratch/qa_master_marine"
	DirAccess.make_dir_recursive_absolute(out_dir)
	var az: UnitActor3D = null
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a) and a.unit_kind == "azrael_varro":
			az = a
			break
	if az == null:
		push_error("QA_MASTER_MARINE: azrael_varro not found!")
		get_tree().quit(1)
		return
	if hud != null and hud.has_method("hide_phase_banner"):
		hud.call("hide_phase_banner")
	if hud != null:
		var tc: Node = hud.find_child("TutorialCoach", true, false)
		if tc is CanvasItem:
			(tc as CanvasItem).visible = false
	_refresh_actor_facings()

	# 1. Close front-3/4 zoom (no HUD/markers)
	if markers != null:
		markers.visible = false
	if hud != null:
		hud.visible = false
	camera_rig.focus_world(az.global_position + Vector3(0.0, 1.05, 0.0))
	camera_rig.target_distance = 4.6
	camera_rig.target_yaw = deg_to_rad(118.0)
	camera_rig.target_pitch = deg_to_rad(-10.0)
	camera_rig.snap_to_targets()
	await _qa_save_shot(out_dir + "/sm_godot_close.png")

	# 2. Medium squad stature comparison zoom
	camera_rig.focus_world(az.global_position + Vector3(0.4, 0.85, 0.0))
	camera_rig.target_distance = 10.5
	camera_rig.target_yaw = deg_to_rad(118.0)
	camera_rig.target_pitch = deg_to_rad(-22.0)
	camera_rig.snap_to_targets()
	await _qa_save_shot(out_dir + "/sm_godot_medium.png")

	# 3. Distant isometric tactical gameplay view (with HUD & markers)
	if markers != null:
		markers.visible = true
	if hud != null:
		hud.visible = true
	camera_rig.reset_overview()
	camera_rig.snap_to_targets()
	await _qa_save_shot(out_dir + "/sm_godot_distant.png")

	# 4. Action Melee swing zoom
	if markers != null:
		markers.visible = false
	if hud != null:
		hud.visible = false
	camera_rig.focus_world(az.global_position + Vector3(0.25, 1.0, 0.0))
	camera_rig.target_distance = 5.4
	camera_rig.target_yaw = deg_to_rad(98.0)
	camera_rig.target_pitch = deg_to_rad(-12.0)
	camera_rig.snap_to_targets()
	az.play_melee_anim(az.global_position + Vector3(3.0, 0.0, 0.0))
	for _a: int in range(12):
		await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png(out_dir + "/sm_godot_action.png")
	print("QA_MASTER_MARINE_SAVED: ", out_dir + "/sm_godot_action.png")
	get_tree().quit(0)


func _run_qa_master_capture() -> void:
	var out_dir: String = "C:/Users/Admin/.gemini/antigravity/brain/f4f34b2f-8bc9-4728-a487-1e1dcefbf91f/qa_captures"
	DirAccess.make_dir_recursive_absolute(out_dir)

	var iolan_actor: UnitActor3D = null
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a) and a.unit_kind == "iolan":
			iolan_actor = a
			break
	if iolan_actor == null:
		push_error("QA_MASTER: iolan actor not found!")
		get_tree().quit(1)
		return

	if hud != null and hud.has_method("hide_phase_banner"):
		hud.call("hide_phase_banner")
	if hud != null:
		var tc: Node = hud.find_child("TutorialCoach", true, false)
		if tc is CanvasItem:
			(tc as CanvasItem).visible = false
	_refresh_actor_facings()

	# 1. Unobstructed close front-3/4 zoom on Master Tactical Marine V2 (clear of pillars!)
	if markers != null:
		markers.visible = false
	if hud != null:
		hud.visible = false
	camera_rig.focus_world(iolan_actor.global_position + Vector3(0.0, 0.96, 0.0))
	camera_rig.target_distance = 5.0
	camera_rig.target_yaw = deg_to_rad(56.0)
	camera_rig.target_pitch = deg_to_rad(-12.0)
	camera_rig.snap_to_targets()
	for _c: int in range(20):
		await get_tree().process_frame
	var p_close: String = out_dir + "/qa_iolan_v2_godot_close.png"
	get_viewport().get_texture().get_image().save_png(p_close)
	print("QA_MASTER_SAVED: ", p_close)

	# 2. Medium zoom showing V2 Tactical Marine in squad context
	camera_rig.focus_world(iolan_actor.global_position + Vector3(-0.35, 0.72, 0.0))
	camera_rig.target_distance = 13.5
	camera_rig.target_yaw = deg_to_rad(38.0)
	camera_rig.target_pitch = deg_to_rad(-32.0)
	camera_rig.snap_to_targets()
	for _m: int in range(18):
		await get_tree().process_frame
	var p_med: String = out_dir + "/qa_iolan_v2_godot_medium.png"
	get_viewport().get_texture().get_image().save_png(p_med)
	print("QA_MASTER_SAVED: ", p_med)

	# 3. Distant isometric gameplay camera focused cleanly on squad (HUD & markers visible)
	if markers != null:
		markers.visible = true
	if hud != null:
		hud.visible = true
	camera_rig.focus_world(iolan_actor.global_position + Vector3(2.8, 0.3, 0.0), 23.0)
	camera_rig.target_yaw = deg_to_rad(30.0)
	camera_rig.target_pitch = deg_to_rad(-42.0)
	camera_rig.snap_to_targets()
	for _d: int in range(18):
		await get_tree().process_frame
	var p_dist: String = out_dir + "/qa_iolan_v2_godot_distant.png"
	get_viewport().get_texture().get_image().save_png(p_dist)
	print("QA_MASTER_SAVED: ", p_dist)

	# 4. Unobstructed close-medium action check (Shoot clip + raised muzzle plasma VFX)
	if markers != null:
		markers.visible = false
	if hud != null:
		hud.visible = false
	camera_rig.focus_world(iolan_actor.global_position + Vector3(0.45, 0.90, 0.0))
	camera_rig.target_distance = 6.2
	camera_rig.target_yaw = deg_to_rad(52.0)
	camera_rig.target_pitch = deg_to_rad(-14.0)
	camera_rig.snap_to_targets()
	var tgt_w: Vector3 = iolan_actor.global_position + Vector3(4.2, 0.0, 0.0)
	iolan_actor.play_shoot_anim(tgt_w)
	vfx.spawn_plasma_blast(iolan_actor.global_position, tgt_w, Color(0.24, 0.94, 1.0), false, iolan_actor.get_muzzle_world_pos())
	for _a: int in range(10):
		await get_tree().process_frame
	var p_act: String = out_dir + "/qa_iolan_v2_godot_action.png"
	get_viewport().get_texture().get_image().save_png(p_act)
	print("QA_MASTER_SAVED: ", p_act)

	get_tree().quit(0)


func _qa_switch_mission_heroes(mission_idx: int, active_ids: Array) -> void:
	for old_a: Variant in actors.values():
		var oa: UnitActor3D = old_a as UnitActor3D
		if oa != null and is_instance_valid(oa):
			oa.queue_free()
	actors.clear()
	var cm: Node = get_node_or_null("/root/CampaignManager")
	engine.start_mission(mission_idx, active_ids, [], Vector2i(2, 6), "scout", cm)
	diorama.build_diorama(engine.map_data, engine.tile_overrides)
	_sync_actors()
	diorama.sync_dynamic_props(engine)
	overlay.refresh(engine)
	if hud != null and hud.has_method("update_all"):
		hud.call("update_all")
	if markers != null and markers.has_method("update_markers"):
		markers.call("update_markers")


func _qa_save_shot(out_path: String) -> void:
	for _i: int in range(18):
		await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png(out_path)
	print("QA_V2_SAVED: ", out_path)


func _qa_frame_group(filter_hero: bool, dist: float, yaw_deg: float, pitch_deg: float, y_off: float = 0.85) -> void:
	var c: Vector3 = Vector3.ZERO
	var n: int = 0
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a) and a.is_hero == filter_hero:
			c += a.global_position
			n += 1
	if n > 0:
		c /= float(n)
	camera_rig.focus_world(c + Vector3(0.0, y_off, 0.0))
	camera_rig.target_distance = dist
	camera_rig.target_yaw = deg_to_rad(yaw_deg)
	camera_rig.target_pitch = deg_to_rad(pitch_deg)
	camera_rig.snap_to_targets()
	_refresh_actor_facings()


func _run_qa_v2_showcase() -> void:
	var out_dir: String = "C:/Users/Admin/.gemini/antigravity-cli/brain/90440371-bba1-487b-a83c-8b028a14e066/scratch/qa_v2_full"
	DirAccess.make_dir_recursive_absolute(out_dir)
	if hud != null and hud.has_method("hide_phase_banner"):
		hud.call("hide_phase_banner")

	# 1. Op I Full Gameplay Overview with HUD
	if markers != null:
		markers.visible = true
	if hud != null:
		hud.visible = true
	camera_rig.reset_overview()
	camera_rig.snap_to_targets()
	_refresh_actor_facings()
	await _qa_save_shot(out_dir + "/godot_v2_gameplay_overview.png")

	# 2. Op I Primary Heroes Close-up (Azrael, Iolan, Marek, Rusk)
	if markers != null:
		markers.visible = false
	if hud != null:
		hud.visible = false
	_qa_frame_group(true, 9.2, 118.0, -16.0, 0.90)
	await _qa_save_shot(out_dir + "/godot_v2_heroes_closeup.png")

	# 3. Op I Orks Close-up (Warboss Grimjaw, Nob, Loota, Boy)
	_qa_frame_group(false, 12.2, -52.0, -18.0, 0.92)
	await _qa_save_shot(out_dir + "/godot_v2_orks_closeup.png")

	# 4. Reserve Heroes Close-up (Soren, Galen, Azrael, Iolan)
	_qa_switch_mission_heroes(0, ["soren", "galen", "azrael_varro", "iolan"])
	_qa_frame_group(true, 9.4, 116.0, -16.0, 0.90)
	await _qa_save_shot(out_dir + "/godot_v2_reserves_closeup.png")

	# 5. Op II Tyranids Close-up (Broodlord Patriarch + Genestealers)
	_qa_switch_mission_heroes(1, ["azrael_varro", "iolan", "marek", "rusk"])
	_qa_frame_group(false, 11.8, -48.0, -18.0, 0.92)
	await _qa_save_shot(out_dir + "/godot_v2_tyranids_closeup.png")

	# 6. Op IV Chaos & Cultist Close-up (Fallen Lord, Chaos Havoc, Heretic Astartes, Cultist)
	_qa_switch_mission_heroes(3, ["azrael_varro", "iolan", "marek", "rusk"])
	_qa_frame_group(false, 12.0, -52.0, -18.0, 0.92)
	await _qa_save_shot(out_dir + "/godot_v2_chaos_closeup.png")

	get_tree().quit(0)


func _run_qa_cutscene_suite() -> void:
	var out_dir: String = "C:/Users/Admin/.gemini/antigravity-cli/brain/90440371-bba1-487b-a83c-8b028a14e066/scratch/qa_cutscenes"
	DirAccess.make_dir_recursive_absolute(out_dir)
	if hud != null:
		hud.visible = false
	if markers != null:
		markers.visible = false
	if overlay != null:
		overlay.visible = false

	# 1. Prologue Storyboard (Shot 1/5)
	cutscene.stage_shot_instant("prologue", 0, engine, null, actors, vfx)
	await get_tree().create_timer(0.45).timeout
	await _qa_save_shot(out_dir + "/qa_cs_prologue.png")

	# 2. Op I 3D Intro — Warboss Grimjaw reveal (Shot 3/5)
	cutscene.stage_shot_instant("op1_intro", 2, engine, camera_rig, actors, vfx)
	await get_tree().create_timer(0.45).timeout
	await _qa_save_shot(out_dir + "/qa_cs_op1_intro.png")

	# 3. Op I Mid-Battle — Apothecary Marek realizes Fallen link (Shot 2/3)
	cutscene.stage_shot_instant("op1_mid_bases", 1, engine, camera_rig, actors, vfx)
	await get_tree().create_timer(0.45).timeout
	await _qa_save_shot(out_dir + "/qa_cs_op1_mid.png")

	# 4. Op IV Climax — Fallen Lord Malakor in Warp Sanctum (Shot 2/5)
	_qa_switch_mission_heroes(3, ["azrael_varro", "galen", "soren", "iolan"])
	if hud != null:
		hud.visible = false
	if markers != null:
		markers.visible = false
	if overlay != null:
		overlay.visible = false
	cutscene.stage_shot_instant("op4_intro", 1, engine, camera_rig, actors, vfx)
	await get_tree().create_timer(0.45).timeout
	await _qa_save_shot(out_dir + "/qa_cs_op4_climax.png")

	get_tree().quit(0)


func _run_qa_map_showcase() -> void:
	var out_dir: String = "C:/Users/Admin/.gemini/antigravity-cli/brain/90440371-bba1-487b-a83c-8b028a14e066/scratch/qa_maps"
	DirAccess.make_dir_recursive_absolute(out_dir)
	if hud != null:
		hud.visible = false
	if markers != null:
		markers.visible = false
	if overlay != null:
		overlay.visible = false

	var specs: Array[Dictionary] = [
		{"idx": 0, "name": "map1_ashen", "ov_p": Vector3(0.5, 0.5, 0.0), "ov_d": 35.0, "ov_yaw": 28.0, "ov_pit": -48.0, "dt_p": Vector3(6.5, 1.2, -1.0), "dt_d": 15.5, "dt_yaw": -40.0, "dt_pit": -26.0},
		{"idx": 1, "name": "map2_catacombs", "ov_p": Vector3(0.5, 0.5, 0.0), "ov_d": 35.0, "ov_yaw": 28.0, "ov_pit": -48.0, "dt_p": Vector3(9.5, 1.4, -4.5), "dt_d": 16.0, "dt_yaw": -35.0, "dt_pit": -24.0},
		{"idx": 2, "name": "map3_basilica", "ov_p": Vector3(0.5, 0.6, 0.0), "ov_d": 35.0, "ov_yaw": 28.0, "ov_pit": -48.0, "dt_p": Vector3(3.5, 1.5, 0.0), "dt_d": 15.0, "dt_yaw": 48.0, "dt_pit": -24.0},
		{"idx": 3, "name": "map4_warp", "ov_p": Vector3(0.5, 0.5, 0.0), "ov_d": 36.5, "ov_yaw": 28.0, "ov_pit": -48.0, "dt_p": Vector3(7.5, 1.5, 0.0), "dt_d": 16.5, "dt_yaw": -42.0, "dt_pit": -25.0},
	]
	for sp: Dictionary in specs:
		var mi: int = int(sp["idx"])
		var squad_ids: Array = ["azrael_varro", "iolan", "marek", "rusk"]
		if mi == 2:
			squad_ids = ["azrael_varro", "marek", "rusk", "soren"]
		elif mi == 3:
			squad_ids = ["azrael_varro", "galen", "soren", "iolan"]
		_qa_switch_mission_heroes(mi, squad_ids)
		if hud != null:
			hud.visible = false
		if markers != null:
			markers.visible = false
		if overlay != null:
			overlay.visible = false
		camera_rig.focus_world(sp["ov_p"] as Vector3)
		camera_rig.target_distance = float(sp["ov_d"])
		camera_rig.target_yaw = deg_to_rad(float(sp["ov_yaw"]))
		camera_rig.target_pitch = deg_to_rad(float(sp["ov_pit"]))
		camera_rig.snap_to_targets()
		await _qa_save_shot("%s/%s_overview.png" % [out_dir, str(sp["name"])])

		camera_rig.focus_world(sp["dt_p"] as Vector3)
		camera_rig.target_distance = float(sp["dt_d"])
		camera_rig.target_yaw = deg_to_rad(float(sp["dt_yaw"]))
		camera_rig.target_pitch = deg_to_rad(float(sp["dt_pit"]))
		camera_rig.snap_to_targets()
		await _qa_save_shot("%s/%s_detail.png" % [out_dir, str(sp["name"])])

	get_tree().quit(0)
