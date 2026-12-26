class_name CutsceneDirector3D
extends Node

signal cutscene_started(kind: String)
signal cutscene_finished(kind: String)

var is_playing: bool = false
var _overlay: CutsceneOverlay = null
var _camera_rig: TacticalCamera = null
var _play_serial: int = 0
var _active_kind: String = ""
var _drift_yaw_rate: float = 0.0
var _restore_pivot: Vector3 = Vector3.ZERO
var _restore_dist: float = 24.0
var _restore_pitch: float = deg_to_rad(-42.0)
var _restore_yaw: float = deg_to_rad(30.0)


func _ready() -> void:
	_overlay = CutsceneOverlay.new()
	_overlay.name = "CutsceneOverlay"
	_overlay.skip_requested.connect(skip)
	add_child(_overlay)


func _process(dt: float) -> void:
	if is_playing and _camera_rig != null and absf(_drift_yaw_rate) > 0.0001:
		_camera_rig.target_yaw += _drift_yaw_rate * dt


func get_overlay() -> CutsceneOverlay:
	return _overlay


func skip() -> void:
	if not is_playing:
		return
	_play_serial += 1
	_finish_cleanly(true)


func _finish_cleanly(instant_bars: bool = false) -> void:
	var finished_kind: String = _active_kind
	is_playing = false
	_active_kind = ""
	_drift_yaw_rate = 0.0
	if _overlay != null:
		_overlay.close_bars(instant_bars)
	if _camera_rig != null:
		_camera_rig.cinema_mode = false
		_camera_rig.target_pivot = _restore_pivot
		_camera_rig.target_distance = _restore_dist
		_camera_rig.target_pitch = _restore_pitch
		_camera_rig.target_yaw = _restore_yaw
	cutscene_finished.emit(finished_kind)


func _play_sfx(method_name: String) -> void:
	var am: Node = get_node_or_null("/root/AudioManager")
	if am != null and am.has_method(method_name):
		am.call(method_name)


func _find_actor_by_kind(actors: Dictionary, is_boss_only: bool, hero_flag: bool) -> UnitActor3D:
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a):
			if is_boss_only and a.is_boss:
				return a
			if hero_flag and a.is_hero:
				return a
	return null


func _get_squad_center(actors: Dictionary) -> Vector3:
	var sum: Vector3 = Vector3.ZERO
	var cnt: int = 0
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a) and a.is_hero:
			sum += a.global_position
			cnt += 1
	if cnt > 0:
		return sum / float(cnt)
	return Vector3(-6.0, 0.5, 0.0)


func _get_primary_landmark(engine: BattleEngine) -> Vector3:
	if engine != null:
		for obj: Dictionary in engine.objectives:
			if not bool(obj.get("completed", false)):
				var pv: Variant = obj.get("pos", null)
				if pv is Vector2i:
					var p: Vector2i = pv as Vector2i
					return GameData.grid_to_world(p, engine.get_tile_elevation(p))
	return Vector3(6.0, 0.5, 0.0)


func _get_mission_scripts(mission_idx: int) -> Dictionary:
	match mission_idx:
		1:
			return {
				"title": "OPERATION II • HIVE CATACOMBS",
				"subtitle": "SUB-SECTOR IX",
				"intro": [
					{
						"focus": "overview", "yaw": 38.0, "pitch": -36.0, "dist": 27.0, "drift": -0.07, "dur": 2.7,
						"speaker": "Brother Iolan", "role": "Hellblaster Purifier",
						"portrait": "res://assets/images/portraits/iolan.png", "color": GothicStyle.ICE_CYAN_BRIGHT,
						"text": "Acid vents below, xenos biofilm ahead. Watch the catwalks — they ambush from the dark.",
						"sfx": "play_turn_horn"
					},
					{
						"focus": "boss", "yaw": -132.0, "pitch": -22.0, "dist": 13.5, "drift": 0.08, "dur": 2.9,
						"speaker": "Broodlord Patriarch", "role": "Hive Apex",
						"portrait": "res://assets/images/portraits/boss_patriarch.png", "color": GothicStyle.TOXIC_GREEN,
						"text": "...The Hive Mind feels your footsteps. Feed the brood, sons of steel...",
						"sfx": "play_psychic", "vfx": "psychic"
					},
					{
						"focus": "squad", "yaw": 48.0, "pitch": -25.0, "dist": 13.0, "drift": -0.05, "dur": 2.6,
						"speaker": "Brother Iolan", "role": "Hellblaster Purifier",
						"portrait": "res://assets/images/portraits/iolan.png", "color": GothicStyle.ICE_CYAN_BRIGHT,
						"text": "Shatter the Synaptic Beacon and burn the Patriarch. Plasma coils hot!",
						"vfx": "heal"
					}
				],
				"victory": {
					"speaker": "Brother Iolan", "role": "Hellblaster Purifier",
					"portrait": "res://assets/images/portraits/iolan.png", "color": GothicStyle.GOLD_BRIGHT,
					"text": "The brood-link is severed. These catacombs will burn clean."
				},
				"defeat": {
					"speaker": "Broodlord Patriarch", "role": "Hive Apex",
					"portrait": "res://assets/images/portraits/boss_patriarch.png", "color": GothicStyle.CRIMSON,
					"text": "...Biomass reclaimed. The catacombs belong to the Hive..."
				}
			}
		2:
			return {
				"title": "OPERATION III • GOTHIC BASILICA",
				"subtitle": "SANCTUM NAVE",
				"intro": [
					{
						"focus": "overview", "yaw": 34.0, "pitch": -36.0, "dist": 27.0, "drift": -0.06, "dur": 2.7,
						"speaker": "Apothecary Marek", "role": "Inner Circle",
						"portrait": "res://assets/images/portraits/marek.png", "color": GothicStyle.GOLD_BRIGHT,
						"text": "The Fallen Cipher lies inside the nave. Take the high ground and guard every flank.",
						"sfx": "play_turn_horn"
					},
					{
						"focus": "landmark", "yaw": -35.0, "pitch": -26.0, "dist": 15.0, "drift": 0.07, "dur": 2.8,
						"speaker": "Sergeant Rusk", "role": "Ravenwing Shadowblade",
						"portrait": "res://assets/images/portraits/rusk.png", "color": GothicStyle.ICE_CYAN_BRIGHT,
						"text": "Heretic pickets ahead. Get the Cipher out — two brothers to extraction seals it.",
						"vfx": "heal"
					},
					{
						"focus": "squad", "yaw": 48.0, "pitch": -25.0, "dist": 13.0, "drift": -0.05, "dur": 2.5,
						"speaker": "Captain Azrael Varro", "role": "Strike Force Master",
						"portrait": "res://assets/images/portraits/azrael_varro.png", "color": GothicStyle.GOLD_BRIGHT,
						"text": "None shall read our secrets. Move swiftly, brothers!"
					}
				],
				"victory": {
					"speaker": "Apothecary Marek", "role": "Inner Circle",
					"portrait": "res://assets/images/portraits/marek.png", "color": GothicStyle.GOLD_BRIGHT,
					"text": "Cipher secured. The Chapter's honour remains unbroken."
				},
				"defeat": {
					"speaker": "Sergeant Rusk", "role": "Ravenwing Shadowblade",
					"portrait": "res://assets/images/portraits/rusk.png", "color": GothicStyle.CRIMSON,
					"text": "Fall back... the nave is overrun. We will return with fire."
				}
			}
		3:
			return {
				"title": "OPERATION IV • WARP SANCTUM",
				"subtitle": "THE RIFT HEART",
				"intro": [
					{
						"focus": "overview", "yaw": 34.0, "pitch": -36.0, "dist": 27.0, "drift": -0.06, "dur": 2.7,
						"speaker": "Codicier Galen", "role": "Librarian of Interromancy",
						"portrait": "res://assets/images/portraits/galen.png", "color": GothicStyle.WARP_VIOLET,
						"text": "The veil is tearing apart! Shatter both Warp Relays before the rift consumes this world.",
						"sfx": "play_turn_horn"
					},
					{
						"focus": "boss", "yaw": -128.0, "pitch": -21.0, "dist": 13.5, "drift": 0.08, "dur": 3.0,
						"speaker": "Fallen Lord Malakor", "role": "Lord of Betrayal",
						"portrait": "res://assets/images/portraits/boss_malakor.png", "color": GothicStyle.WARP_VIOLET,
						"text": "At last, my 'brothers' come to kneel! Caliban's ashes shall swallow you whole!",
						"sfx": "play_psychic", "vfx": "psychic"
					},
					{
						"focus": "squad", "yaw": 48.0, "pitch": -24.0, "dist": 12.8, "drift": -0.05, "dur": 2.6,
						"speaker": "Captain Azrael Varro", "role": "Strike Force Master",
						"portrait": "res://assets/images/portraits/azrael_varro.png", "color": GothicStyle.GOLD_BRIGHT,
						"text": "Your treachery ends tonight, Malakor. For the Lion — EXECUTE!"
					}
				],
				"victory": {
					"speaker": "Captain Azrael Varro", "role": "Strike Force Master",
					"portrait": "res://assets/images/portraits/azrael_varro.png", "color": GothicStyle.GOLD_BRIGHT,
					"text": "The rift collapses. Justice is delivered — sector purged!"
				},
				"defeat": {
					"speaker": "Fallen Lord Malakor", "role": "Lord of Betrayal",
					"portrait": "res://assets/images/portraits/boss_malakor.png", "color": GothicStyle.CRIMSON,
					"text": "The Lion sleeps... and the Warp claims his sons!"
				}
			}
		_:
			return {
				"title": "OPERATION I • ASHEN LANDING",
				"subtitle": "CALIBAN ECHO SECTOR",
				"intro": [
					{
						"focus": "overview", "yaw": 36.0, "pitch": -38.0, "dist": 27.5, "drift": -0.07, "dur": 2.7,
						"speaker": "Captain Azrael Varro", "role": "Strike Force Master",
						"portrait": "res://assets/images/portraits/azrael_varro.png", "color": GothicStyle.ICE_CYAN_BRIGHT,
						"text": "Three Ork bastions fortify the magma ridge. Breach the bridges and break their line.",
						"sfx": "play_turn_horn"
					},
					{
						"focus": "boss", "yaw": -125.0, "pitch": -22.0, "dist": 13.5, "drift": 0.08, "dur": 3.0,
						"speaker": "Warboss Grimjaw", "role": "Ork Warlord",
						"portrait": "res://assets/images/portraits/boss_grimjaw.png", "color": Color(1.0, 0.50, 0.16),
						"text": "WAAAGH! Tin-cans dropped right into da furnace! Crump 'em all, boyz!",
						"sfx": "play_explosion", "vfx": "explosion"
					},
					{
						"focus": "squad", "yaw": 48.0, "pitch": -25.0, "dist": 13.0, "drift": -0.05, "dur": 2.6,
						"speaker": "Captain Azrael Varro", "role": "Strike Force Master",
						"portrait": "res://assets/images/portraits/azrael_varro.png", "color": GothicStyle.GOLD_BRIGHT,
						"text": "Sons of the Lion — advance and purge. No mercy, no retreat!",
						"sfx": "play_orbital_drop", "vfx": "drop_pod"
					}
				],
				"victory": {
					"speaker": "Captain Azrael Varro", "role": "Strike Force Master",
					"portrait": "res://assets/images/portraits/azrael_varro.png", "color": GothicStyle.GOLD_BRIGHT,
					"text": "The ash ridge is ours. Return to Swordfall — the crusade presses onward!"
				},
				"defeat": {
					"speaker": "Warboss Grimjaw", "role": "Ork Warlord",
					"portrait": "res://assets/images/portraits/boss_grimjaw.png", "color": GothicStyle.CRIMSON,
					"text": "Ha! Too slow, beakies! Da ridge burns red for da WAAAGH!"
				}
			}


func play_intro(mission_idx: int, engine: BattleEngine, camera_rig: TacticalCamera, actors: Dictionary, vfx: VfxManager3D) -> void:
	if camera_rig == null or _overlay == null:
		return
	_play_serial += 1
	var serial: int = _play_serial
	is_playing = true
	_active_kind = "intro"
	_camera_rig = camera_rig

	_restore_pivot = camera_rig.target_pivot
	_restore_dist = camera_rig.target_distance
	_restore_pitch = camera_rig.target_pitch
	_restore_yaw = camera_rig.target_yaw

	cutscene_started.emit("intro")
	_overlay.open_bars()

	var data: Dictionary = _get_mission_scripts(mission_idx)
	_overlay.show_title_card(str(data["title"]), str(data["subtitle"]), 2.5)

	var squad_pos: Vector3 = _get_squad_center(actors)
	var boss_actor: UnitActor3D = _find_actor_by_kind(actors, true, false)
	var boss_pos: Vector3 = boss_actor.global_position if boss_actor != null else _get_primary_landmark(engine)
	var landmark_pos: Vector3 = _get_primary_landmark(engine)

	var shots: Array = data["intro"] as Array
	for i: int in range(shots.size()):
		if serial != _play_serial or not is_inside_tree():
			return
		var s: Dictionary = shots[i] as Dictionary
		var focus_key: String = str(s.get("focus", "overview"))
		var target_pt: Vector3 = Vector3(0.0, 0.5, 0.0)
		match focus_key:
			"boss":
				target_pt = boss_pos + Vector3(0.0, 1.0, 0.0)
			"squad":
				target_pt = squad_pos + Vector3(0.4, 0.85, 0.0)
			"landmark":
				target_pt = landmark_pos + Vector3(0.0, 0.9, 0.0)
			_:
				target_pt = squad_pos.lerp(landmark_pos, 0.45) + Vector3(0.0, 0.6, 0.0)

		camera_rig.set_cinema_shot(
			target_pt,
			deg_to_rad(float(s.get("yaw", 32.0))),
			deg_to_rad(float(s.get("pitch", -30.0))),
			float(s.get("dist", 20.0)),
			i == 0
		)
		_drift_yaw_rate = float(s.get("drift", 0.0))

		var sfx_name: String = str(s.get("sfx", ""))
		if not sfx_name.is_empty():
			_play_sfx(sfx_name)

		var vfx_key: String = str(s.get("vfx", ""))
		if vfx != null:
			if vfx_key == "explosion":
				vfx.spawn_explosion(boss_pos, Color(1.0, 0.55, 0.16), false)
				if boss_actor != null:
					boss_actor.play_melee_anim(boss_pos + Vector3(-1.5, 0.0, 0.0))
			elif vfx_key == "psychic":
				vfx.spawn_psychic_wave(boss_pos, s.get("color", GothicStyle.WARP_VIOLET) as Color)
				if boss_actor != null:
					boss_actor.play_cast_anim(boss_pos + Vector3(-1.5, 0.0, 0.0))
			elif vfx_key == "drop_pod":
				vfx.spawn_drop_pod(squad_pos + Vector3(1.2, 0.0, 1.2))
			elif vfx_key == "heal":
				vfx.spawn_heal_beam(target_pt, s.get("color", GothicStyle.ICE_CYAN_BRIGHT) as Color)

		var dur: float = float(s.get("dur", 2.6))
		_overlay.show_shot(
			str(s["speaker"]),
			str(s["role"]),
			str(s["text"]),
			str(s["portrait"]),
			s["color"] as Color,
			minf(1.3, dur * 0.55)
		)

		await get_tree().create_timer(dur).timeout

	if serial == _play_serial and is_inside_tree():
		_finish_cleanly(false)


func play_outro(victory: bool, mission_idx: int, _engine: BattleEngine, camera_rig: TacticalCamera, actors: Dictionary, vfx: VfxManager3D) -> void:
	if camera_rig == null or _overlay == null:
		return
	_play_serial += 1
	var serial: int = _play_serial
	is_playing = true
	_active_kind = "victory" if victory else "defeat"
	_camera_rig = camera_rig

	_restore_pivot = camera_rig.target_pivot
	_restore_dist = camera_rig.target_distance
	_restore_pitch = camera_rig.target_pitch
	_restore_yaw = camera_rig.target_yaw

	cutscene_started.emit(_active_kind)
	_overlay.open_bars()

	var data: Dictionary = _get_mission_scripts(mission_idx)
	var line_data: Dictionary = data["victory" if victory else "defeat"] as Dictionary
	var squad_pos: Vector3 = _get_squad_center(actors)
	var lead_hero: UnitActor3D = _find_actor_by_kind(actors, false, true)

	_overlay.show_title_card(
		"VICTORY — FOR THE LION" if victory else "SQUAD OVERWHELMED",
		str(data["title"]),
		2.8
	)

	if victory:
		camera_rig.set_cinema_shot(squad_pos + Vector3(0.0, 0.9, 0.0), deg_to_rad(44.0), deg_to_rad(-22.0), 12.2, false)
		_drift_yaw_rate = 0.14
		if lead_hero != null:
			lead_hero.play_cast_anim(squad_pos + Vector3(2.0, 0.0, 0.0))
		if vfx != null:
			vfx.spawn_heal_beam(squad_pos, GothicStyle.GOLD_BRIGHT)
	else:
		camera_rig.set_cinema_shot(squad_pos + Vector3(0.0, 0.5, 0.0), deg_to_rad(28.0), deg_to_rad(-48.0), 30.0, false)
		_drift_yaw_rate = -0.06

	_overlay.show_shot(
		str(line_data["speaker"]),
		str(line_data["role"]),
		str(line_data["text"]),
		str(line_data["portrait"]),
		line_data["color"] as Color,
		1.25
	)

	await get_tree().create_timer(3.6).timeout
	if serial == _play_serial and is_inside_tree():
		_finish_cleanly(false)
